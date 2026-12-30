"""One controlled boot, cold confirmation and recovery on disposable installer disks."""
import argparse
from contextlib import contextmanager
from itertools import permutations
from pathlib import Path
import struct
import subprocess
import tempfile
from zlib import crc32

from build_hdd import ROOT, SECTOR, write_fixture
from config_records import encode, seal
from installer_identity import SetupVolume, draft_record, plan_record
from install_reference import DISK_ID
from installer_draft import UUIDS, fixture
from package_mbr_recovery import set_fixture_identity
from rescue_text import load_catalog
from setup_toolchain import sha256
from state_records import encode as legacy_state
from test_dos_countdown import compare
from test_fat_format_plan import LANGUAGES, builds
from test_install_plan import END, HIDE_P1, SHOW_P3, START, SYSTEMS
from test_installer import BACKUP, CD, STATE_A, STATE_B, boot, check_changes, package, reverse
from test_installer_prepare import history
from test_installer_restart import (PASS, PLANS, REFS, RELEASE_CD, change, check_cd_release, check_order,
                                    review, target, volume_prompt, with_freedos)

CONFIG = (11518953, 11518957)


def legacy_dos():
    """The single P1 entry used before independent installation revisions."""
    return dict(install_id=0x0000000200010001, slot=1, start=START[1],
                sectors=END[1] - START[1] + 1, type=6, revision=1, profile_code=1)


def records(work, slot, generation=2, dos=False, serial=None, legacy=False, *, order=None):
    """Use the host codecs as an oracle, independently of the C16 state writer."""
    order = order or PLANS[slot]
    size, base, _ = target(work, slot, order)
    if dos:
        base = with_freedos(work, base)
    _, _, binding, files = fixture()
    if files != (*CONFIG, STATE_A, STATE_B):
        raise ValueError('Reference disk file locations changed')

    def entries(gen):
        if legacy:
            return [legacy_dos()]
        result = [dict(install_id=n, revision=1, profile_code=os, slot=i, start=START[i],
                       sectors=END[i] - START[i] + 1, type=6 if i == 1 else 11)
                  for n, (i, os) in enumerate(order, 1)]
        # A previous draft on P2 selected Win98. Exercise a non-default
        # revision through verification, approval and HDD deployment.
        if generation > 2 and slot == 2:
            if gen == generation:
                result[0]['revision'] = 2
            else:
                result[0]['profile_code'] = 3
        return result

    def config(gen, approved=False):
        if gen == 1:
            return encode(**binding)
        profiles = [dict(item, id=item['slot'], name=SYSTEMS[item['profile_code']-1])
                    for item in entries(gen)]
        if approved:
            profiles[0].update(installed=2, approved=1)
        if legacy:
            return encode(**binding, profiles=profiles, generation=gen + int(approved))
        return draft_record(**binding, profiles=profiles, last_id=len(order),
                            generation=gen + int(approved))

    volume = None
    if serial is not None:
        boot = bytearray(base[START[slot] * SECTOR])
        struct.pack_into('<I', boot, 39, serial)
        base[START[slot] * SECTOR] = bytes(boot)
        volume = SetupVolume(serial, *boot_fields(base, slot)[2:])
    vbr = crc32(base[START[slot] * SECTOR][:SECTOR])

    def state(gen, phase):
        items = [dict(e, phase=1) for e in entries(generation)]
        items[0].update(phase=phase, vbr_crc=vbr if phase == 6 else 0)
        if legacy and gen < 6:
            return legacy_state(**binding, generation=gen, installations=items)
        return plan_record(**binding, generation=gen, installations=items, draft_generation=generation,
                           volume=volume if gen >= 6 else None)

    older = CONFIG[generation & 1]
    base[older * SECTOR] = config(generation - 1)
    base[CONFIG[1 - (generation & 1)] * SECTOR] = config(generation)
    base[STATE_A * SECTOR] = state(5, 3)
    base[STATE_B * SECTOR] = state(6, 4)
    pending = {**base, STATE_A * SECTOR: state(7, 5)}
    staged = {**pending, older * SECTOR: config(generation, True)} if generation < 0xffffffff else {}
    ready = {**staged, STATE_B * SECTOR: state(8, 6)}
    return size, older, base, pending, staged, ready


def boot_fields(base, slot, dos=False):
    """Independent file observations for the T07 and fragmented FreeDOS fixtures."""
    from test_installed_boot import io_sector
    digest = [0, 0]
    ref = REFS[slot]

    def sector(lba):
        if dos:
            offset = (lba - ref.start) * SECTOR
            return base[ref.start * SECTOR][offset:offset + SECTOR]
        return base.get(lba * SECTOR, b'').ljust(SECTOR, b'\0')

    def add(lba, length=SECTOR):
        data = sector(lba)[:length].ljust(SECTOR, b'\0')
        for n, part in enumerate((data[:508], data[508:])):
            digest[n] = crc32(struct.pack('<III', digest[n], lba, crc32(part)))

    if ref.bits == 32:
        add(ref.start + 2)
        add(ref.start + 8)
    if dos:
        sizes = [struct.unpack_from('<I', sector(lba), pos + 28)[0] for lba, pos in
                 ((ref.root, 0), (ref.root, 32), (ref.root + 16, 0))]
        for n in range((sizes[0] + SECTOR - 1) // SECTOR):
            add(io_sector(n), min(SECTOR, sizes[0] - n * SECTOR))
        add(ref.root + 4 * 8, sizes[1])
        add(ref.root + 6 * 8, sizes[2])
    else:
        sizes = [11] * 3
        data = ref.first_unowned if ref.bits == 16 else ref.root
        for cluster in range(5, 8):
            add(data + (cluster - 2) * (64 if ref.bits == 16 else 8))
    current = max((base[lba * SECTOR] for lba in CONFIG), key=lambda s: struct.unpack_from('<I', s, 16)[0])
    return crc32(current[:508]), crc32(base[0]), crc32(sector(ref.start)), *digest, *sizes


def reference_code(base, slot, dos=False):
    return f'{crc32(struct.pack("<8I", *boot_fields(base, slot, dos))):08X}'


def enter(page, value):
    for digit in value.lower():
        page(digit, 'DRAFT DIGIT')


def trial(page, ui):
    page(None, 'RESTART CONFIRM', ui['WZ_RESTART_NEXT'], ui['WZ_TRIAL_OFFER'])
    rows = page('v', 'TRIAL CONFIRM', ui['WZ_TRIAL_START'], ui['WZ_TRIAL_NOTE'], ui['WZ_TRIAL_RETURN'])
    code = rows[18][19:29]
    if (rows[16].split() != ['L2', 'RBSTATE.A', f'0x{STATE_A:08X}', '5', '->', '7']
            or code != f'0x{int(code, 16):08X}'):
        raise ValueError('Unexpected trial reference or sector')
    enter(page, f'{DISK_ID:08X}')
    page(None, 'TRIAL READY', ui['WZ_TRIAL_BOOT'])
    return code[2:]


def consent(page, ui, code, older, staged=False):
    rows = page(None, 'TRIAL RETURN', ui['WZ_TRIAL_PENDING'], ui['WZ_TRIAL_INPUT'])
    if (any(code in row for row in rows) or rows[17].split() != ['L2', 'RBSTATE.B', f'0x{STATE_B:08X}', '6', '->', '8']
            or (staged and ui['WZ_TRIAL_STAGED'] not in rows[16])
            or (not staged and rows[16].split()[:3] !=
                ['L2', 'RBCFG.A' if older == CONFIG[0] else 'RBCFG.B', f'0x{older:08X}'])):
        raise ValueError('Unexpected code disclosure or approval sector')
    enter(page, code)
    page(None, 'TRIAL MATCH', ui['WZ_TRIAL_REVIEW'])
    page('ret', 'APPROVE CONFIRM', ui['WZ_TRIAL_KEYS'], ui['WZ_TRIAL_ASK'])


def check_osr2_file(case, raw, size, base, pending, older):
    """Model the two equal-length OSR2 IO.SYS files without any guest bytes."""
    ref = REFS[2]
    length = 214836
    cluster_bytes = 8 * SECTOR
    # Keep the first cluster and skip MSDOS.SYS and COMMAND.COM in 6 and 7.
    chain = [5, *range(8, 8 + (length - 1) // cluster_bytes)]
    fat1, fat2 = ref.order[4:6]
    fat = bytearray(base[fat1 * SECTOR])
    for cluster, successor in zip(chain, chain[1:] + [0x0fffffff]):
        struct.pack_into('<I', fat, 4 * cluster, successor)
    root = bytearray(base[ref.root * SECTOR])
    struct.pack_into('<I', root, 28, length)
    files = {ref.root * SECTOR: bytes(root), fat1 * SECTOR: bytes(fat), fat2 * SECTOR: bytes(fat)}

    write_fixture(raw, size, {**base, **files})
    with case('OSR2 file trial') as (page, ui):
        code = trial(page, ui)

    # The first measured difference is in the sixth cluster. Only file
    # data counts, including the last byte in a partially occupied sector.
    for offset in (20982, length - 1, length):
        write_fixture(raw, size, {**pending, **files})
        index, within = divmod(offset, cluster_bytes)
        change(raw, ref.root + (chain[index] - 2) * 8, within, b'!')
        with case(f'OSR2 file offset {offset}') as (page, ui):
            if offset == length:
                consent(page, ui, code, older)
            else:
                page(None, 'TRIAL RETURN')
                enter(page, code)
                page('ret', 'DRAFT INVALID', ui['WZ_TRIAL_WRONG'])


def next_range(slot):
    return [f'FAT{REFS[slot].bits}', 'LBA', f'0x{START[slot]:08X}', '-', f'0x{END[slot]:08X}']


def check_approved(rows, ui, order):
    check_order(rows, order)
    if len(order) == 1:
        if rows[24].strip() != ui['WZ_PREP_EXIT'] or rows[12].strip():
            raise ValueError('Next target offered after the only selection')
    elif rows[24].strip() != ui['WZ_NEXT_KEYS'] or rows[12][40:].split() != next_range(order[1][0]):
        raise ValueError(f'Incorrect second target for {order}')


def check_next(case, work, raw):
    # Exercise the non-numeric order once on the real sector reader.
    # All other orders use the host span oracle to bound CI disk traffic.
    order = [(3, 3), (1, 1), (2, 2)]
    size, *_, ready = records(work, 3, order=order)
    write_fixture(raw, size, ready)
    with case('cancel second target', 'de') as (page, ui):
        page(None, 'APPROVED', ui['WZ_NEXT_KEYS'])
        page('n', 'NEXT CHECK', ui['WZ_NEXT_SCAN'], ui['WZ_CANCEL'])
        page('esc', 'BLOCKED', ui['WZ_NEXT_HOLD'], ui['FR_CANCEL'])
    with case('occupied second target') as (page, ui):
        page(None, 'APPROVED')
        change(raw, END[1], 511, b'!')
        page('n', 'BLOCKED', ui['WZ_NEXT_HOLD'], ui['WZ_USED'], f'0x{END[1]:08X}')
    write_fixture(raw, size, ready)
    with case('first system changed before preview') as (page, ui):
        page(None, 'APPROVED')
        change(raw, REFS[3].root + 24, 0, b'!')
        page('n', 'BLOCKED', ui['IP_CHANGED'])
    write_fixture(raw, size, ready)
    with case('full second target', 'de', minimum_reads=END[1] - START[1] + 1) as (page, ui):
        page(None, 'APPROVED')
        page('n', 'NEXT CHECK', ui['WZ_NEXT_SCAN'], ui['READ_ONLY'])
        rows = page(None, 'NEXT CLEAR', ui['WZ_NEXT_DONE'], ui['WZ_NEXT_LIMIT'],
                    ui['WZ_PREP_EXIT'], ui['READ_ONLY'], timeout=600)
        if rows[8].split() != ['P1', *SYSTEMS[0].split(), *next_range(1)]:
            raise ValueError('Wrong second target in the table preview')
        check_changes(rows, ui, reverse(HIDE_P1) + reverse(SHOW_P3))


def campaign(exe, bios, work, shipped, wizard, freedos, *, orders_only=False):
    restarts = builds('setup-restart', embedded=True)
    raw, expected, vdi = (work / name for name in ('trial.raw', 'expected.raw', 'trial.vdi'))

    @contextmanager
    def case(name, lang='en', path=raw, menu=False, **options):
        with boot(exe, bios, work, shipped / LANGUAGES[lang] / CD, path,
                  (wizard if menu else restarts)[lang][1], lang + ' verify ' + name,
                  None, restart=not menu, **options) as page:
            yield page, load_catalog(lang)

    def cycle(slot, generation, lang, dos=False, serial=None, legacy=False, *, order=None):
        size, older, base, pending, staged, ready = records(
            work, slot, generation, dos, serial, legacy, order=order)
        initial = base
        if serial is not None:
            if legacy:
                b4 = legacy_state(**fixture()[2], generation=4, installations=[dict(legacy_dos(), phase=2)])
            else:
                b4 = history(slot, handoff=True)[2][-2][1]
            initial = {**base, STATE_B * SECTOR: b4}
        write_fixture(raw, size, initial)
        subprocess.run(['qemu-img', 'convert', '-f', 'raw', '-O', 'vdi', raw, vdi], check=True)
        set_fixture_identity(vdi, UUIDS[0], size // SECTOR, heads=255)
        name = 'FreeDOS' if dos else f'P{slot}' + (' changed DOS serial' if serial else '')
        order = order or PLANS[slot]
        profile = order[0][1]
        name += ' ' + SYSTEMS[profile - 1] + ' ' + ''.join(str(s) for s, _ in order)
        other = 'en' if lang == 'de' else 'de'
        if serial is not None:
            with case('adopt changed DOS volume', lang, vdi, writes=(STATE_B,), guest=PASS) as (page, ui):
                volume_prompt(page, ui, serial)
                page(ui['WZ_TRIAL_KEY'].lower(), None)
                review(page, ui, slot)
                page('ret', 'RESTART BOOT')
            write_fixture(raw, size, base)
            compare(vdi, raw)
            with case('bound DOS repeat', other, vdi, guest=PASS) as (page, ui):
                review(page, ui, slot, first=False)
                page('ret', 'RESTART BOOT')
            compare(vdi, raw)
        if slot == 1 and len(order) == 1:
            with case('cancel trial', lang, vdi) as (page, ui):
                trial(page, ui)
            compare(vdi, raw)
        with case(name + ' boot', lang, vdi, writes=(STATE_A,), trial=True,
                  guest='RB P2 DOS PASS' if dos else PASS) as (page, ui):
            code = trial(page, ui)
            if code != reference_code(base, slot, dos):
                raise ValueError(f'Unexpected trial code {code}, expected {reference_code(base, slot, dos)}')
            page('ret', 'TRIAL BOOT')
        check_cd_release(work, profile in RELEASE_CD)
        write_fixture(expected, size, pending)
        compare(vdi, expected)
        if slot == 1 and len(order) == 1:
            with case('cancel after code', other, vdi) as (page, ui):
                consent(page, ui, code, older)
                for key in ('ret', 'v', 'y' if other == 'de' else 'j', '0'):
                    page(key, None)
            compare(vdi, expected)
        with case(name + ' approve', other, vdi, writes=(older, STATE_B)) as (page, ui):
            consent(page, ui, code, older)
            rows = page(ui['WZ_TRIAL_KEY'].lower(), 'APPROVED', ui['WZ_TRIAL_DONE'], ui['WZ_TRIAL_STOP'])
            check_approved(rows, ui, order)
            if rows[16].split() != ['VBR', 'CRC32', f'0x{crc32(base[START[slot] * SECTOR][:SECTOR]):08X}']:
                raise ValueError('Unexpected VBR checksum')
            if slot == 1 and len(order) > 1:
                # The P1 fixture retains data at the end of P2. It must
                # stop a P2 scan but leave a P3 scan available immediately.
                if order[1][0] == 2:
                    page('n', 'BLOCKED', ui['WZ_NEXT_HOLD'], ui['WZ_USED'], f'0x{END[2]:08X}')
                else:
                    page('n', 'NEXT CHECK', ui['WZ_NEXT_SCAN'], ui['READ_ONLY'])
                    page('esc', 'BLOCKED', ui['WZ_NEXT_HOLD'], ui['FR_CANCEL'])
        write_fixture(expected, size, ready)
        compare(vdi, expected)
        with case(name + ' cold readback', lang, vdi) as (page, ui):
            rows = page(None, 'APPROVED', ui['WZ_TRIAL_DONE'], ui['READ_ONLY'])
            check_approved(rows, ui, order)
            if len(order) == 1:
                page('n', None)
            for key in ('ret', 'v', 'y', 'j'):
                page(key, None)
        compare(vdi, expected)

    # Each run starts with A5/B6. Only the first VBR boots. Checking the
    # whole image also protects both later selections and their identities.
    for order in permutations(((1, 1), (2, 2), (3, 3))):
        first = order[0][0]
        cycle(first, 3 if first == 2 else 2, 'en' if first == 2 else 'de', order=order)
    check_next(case, work, raw)
    if orders_only:
        return

    cycle(1, 2, 'de')
    cycle(1, 2, 'en', serial=0x8A012345)
    cycle(1, 2, 'de', serial=0x5D9B9C0F, legacy=True)
    cycle(3, 2, 'en', order=[(3, 7)])
    if freedos:
        cycle(2, 2, 'de', dos=True)

    size, older, base, pending, staged, ready = records(work, 2)
    check_osr2_file(case, raw, size, base, pending, older)
    code = reference_code(base, 2)
    write_fixture(raw, size, pending)
    with case('no second trial') as (page, ui):
        page(None, 'TRIAL RETURN')
        page('v', 'DRAFT INVALID', ui['WZ_TRIAL_WRONG'])
        page('ret', 'DRAFT INVALID', ui['WZ_TRIAL_WRONG'])
    with case('backup attached', backup=shipped / BACKUP) as (page, ui):
        page(None, 'BLOCKED', ui['WZ_MEDIA_DISKS'])
    with case('wrong disk', serials=('OTHER-TARGET',)) as (page, ui):
        page(None, 'BLOCKED', ui['FR_SOURCE_BAD'])
    with case('wrong code') as (page, ui):
        page(None, 'TRIAL RETURN')
        enter(page, f'{int(code, 16) ^ 1:08X}')
        page('ret', 'DRAFT INVALID', ui['WZ_TRIAL_WRONG'])
        page('y', None)
    for blocks, label in ((pending, 'WZ_TRIAL_PENDING'), (ready, 'WZ_TRIAL_RECORDED')):
        write_fixture(raw, size, {**blocks, 0: bytes(440) + blocks[0][440:]})
        with case('wizard ' + label, menu=True) as (page, ui):
            page(None, 'RESTART PENDING', ui[label], ui['WZ_TRIAL_HINT'])
            page('f', None)
            page('h', None)

    def refused(name, blocks, reason):
        write_fixture(raw, size, blocks)
        with case(name) as (page, ui):
            page(None, 'BLOCKED', ui[reason])

    def altered(blocks, lba, offset, value, reseal=False):
        data = bytearray(blocks[lba * SECTOR])
        data[offset] = value
        return {**blocks, lba * SECTOR: seal(data) if reseal else bytes(data)}

    _, _, bound, verifying, _, complete = records(work, 1, serial=0x8A012345)
    for name, blocks in (('restart', bound), ('trial', verifying), ('ready', complete)):
        refused(name + ' volume replaced', altered(blocks, START[1], 39, 0), 'WZ_RESTART_VOLUME')
        refused(name + ' boot changed', altered(blocks, START[1], 43, 33), 'WZ_VOLUME_CHANGED')
        refused(name + ' IO.SYS changed', altered(blocks, REFS[1].first_unowned + 3*64, 0, 33),
                'WZ_VOLUME_CHANGED')
    refused('different A7/B6 serial', altered(verifying, STATE_A, 96, 7, True), 'WZ_PLAN_BAD')
    refused('different A7/B8 evidence', altered(complete, STATE_B, 104,
            complete[STATE_B*SECTOR][104] ^ 1, True), 'WZ_PLAN_BAD')
    refused('corrupt accepted serial', altered(bound, STATE_B, 96, 7), 'WZ_PLAN_BAD')
    refused('resealed different serial', altered(bound, STATE_B, 96, 7, True), 'WZ_RESTART_VOLUME')
    refused('removed binding', altered(bound, STATE_B, 8, 2, True), 'WZ_PLAN_BAD')

    refused('torn trial', altered(pending, STATE_A, 508, pending[STATE_A * SECTOR][508] ^ 1), 'WZ_PLAN_BAD')
    refused('B8 without A7', {**ready, STATE_A * SECTOR: base[STATE_A * SECTOR]}, 'WZ_PLAN_BAD')
    refused('ready without profile', {**pending, STATE_B * SECTOR: ready[STATE_B * SECTOR]}, 'WZ_PLAN_BAD')
    refused('profile before trial', {**base, older * SECTOR: staged[older * SECTOR]}, 'WZ_PLAN_BAD')
    refused('wrong profile flags', altered(ready, older, 80, 0, True), 'WZ_DRAFT_BAD')
    refused('second target ready', altered(ready, STATE_B, 83 + 64, 6, True), 'WZ_PLAN_BAD')
    refused('premature VBR claim', altered(pending, STATE_A, 84, 1, True), 'WZ_PLAN_BAD')
    refused('torn staged profile', altered(staged, older, 80, 0), 'WZ_PLAN_BAD')
    refused('torn final state', altered(ready, STATE_B, 83, 4), 'WZ_PLAN_BAD')
    refused('altered installation ID', altered(staged, older, 112, 5, True), 'WZ_DRAFT_BAD')
    refused('altered staged revision', altered(staged, older, 116, 2, True), 'WZ_DRAFT_BAD')
    refused('altered state revision', altered(ready, STATE_B, 88, 2, True), 'WZ_PLAN_BAD')
    refused('altered state profile code', altered(ready, STATE_B, 92, 3, True), 'WZ_PLAN_BAD')
    refused('altered draft reference', altered(ready, STATE_B, 38, 3, True), 'WZ_PLAN_BAD')
    refused('changed ready VBR', altered(altered(ready, START[2], 71, 33), START[2] + 6, 71, 33), 'WZ_TRIAL_CRC')
    write_fixture(raw, size, records(work, 2, 0xffffffff)[2])
    with case('generation limit') as (page, ui):
        page(None, 'RESTART CONFIRM')
        page('v', 'BLOCKED', ui['WZ_TRIAL_MAX'])

    write_fixture(raw, size, records(work, 2, 3)[3])
    with case('code from another installation') as (page, ui):
        page(None, 'TRIAL RETURN')
        enter(page, code)
        page('ret', 'DRAFT INVALID', ui['WZ_TRIAL_WRONG'])
    write_fixture(raw, size, pending)
    change(raw, START[2] + 1, 488, struct.pack('<I', 12345))
    change(raw, REFS[2].root, 18, b'\x21\x00')
    with case('normal access date and FSInfo changes') as (page, ui):
        consent(page, ui, code, older)

    for name, lba, offset in (('MBR', 0, 11), ('system file', REFS[2].root + 24, 0), ('VBR', START[2], 71)):
        write_fixture(raw, size, pending)
        change(raw, lba, offset, b'!')
        if name == 'VBR':
            change(raw, lba + 6, offset, b'!')
        with case(name + ' changed across boot') as (page, ui):
            page(None, 'TRIAL RETURN')
            enter(page, code)
            page('ret', 'DRAFT INVALID', ui['WZ_TRIAL_WRONG'])
    write_fixture(raw, size, base)
    with case('changed before trial') as (page, ui):
        trial(page, ui)
        change(raw, REFS[2].root + 24, 0, b'!')
        page('ret', 'BLOCKED', ui['IP_CHANGED'])
    write_fixture(raw, size, pending)
    with case('changed after code') as (page, ui):
        consent(page, ui, code, older)
        change(raw, REFS[2].root + 24, 0, b'!')
        page('y', 'BLOCKED', ui['IP_CHANGED'])

    for fault in ('write', 'flush'):
        write_fixture(raw, size, base)
        with case('trial ' + fault, writes=(STATE_A,), fault=fault) as (page, ui):
            trial(page, ui)
            page('ret', 'BLOCKED', ui['WZ_RESTART_IO'])
        with case('cold trial after ' + fault) as (page, ui):
            page(None, 'TRIAL RETURN' if fault == 'flush' else 'RESTART CONFIRM')
        for partial, blocks, lba in ((False, pending, older), (True, staged, STATE_B)):
            write_fixture(raw, size, blocks)
            with case(f'approval {lba} {fault}', writes=(lba,), fault=fault) as (page, ui):
                consent(page, ui, code, older, partial)
                page('y', 'BLOCKED', ui['WZ_RESTART_IO'])
            with case(f'cold approval after {lba} {fault}') as (page, ui):
                if partial and fault == 'flush':
                    page(None, 'APPROVED', ui['WZ_TRIAL_DONE'])
                else:
                    consent(page, ui, code, older, partial or fault == 'flush')
    write_fixture(raw, size, pending)
    with case('second write fails', writes=(older, STATE_B), fault='write') as (page, ui):
        consent(page, ui, code, older)
        page('y', 'BLOCKED', ui['WZ_RESTART_IO'])
    with case('resume after profile write', writes=(STATE_B,)) as (page, ui):
        consent(page, ui, code, older, staged=True)
        page('y', 'APPROVED', ui['WZ_TRIAL_DONE'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    parser.add_argument('--kit', type=Path)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument('--freedos', action='store_true')
    scope.add_argument('--orders-only', action='store_true',
                       help='Check six synthetic approval orders and the next-target preview')
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=ROOT / 'build') as tmp:
        folder = Path(tmp)
        binaries = builds('installer')
        kit, shipped, _, _ = package(folder, binaries)
        if options.kit and sha256(kit) != sha256(options.kit):
            raise ValueError('Installer package differs from the submitted kit')
        original = {p: sha256(p) for p in shipped.rglob('*') if p.is_file()}
        campaign(options.qemu, options.bios, folder, shipped, binaries, options.freedos,
                 orders_only=options.orders_only)
        if any(sha256(p) != h for p, h in original.items()):
            raise ValueError('A shipped file changed')
        result = 'six first-target orders' if options.orders_only else 'verification and approval checks'
        print(f'{kit.name} {sha256(kit)} {result} passed', flush=True)
