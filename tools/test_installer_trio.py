"""Three-entry CD deployment, cold HDD handoffs and recorded interruptions in QEMU."""
import argparse
from contextlib import contextmanager
from pathlib import Path
import struct
import subprocess
import tempfile
from zlib import crc32

from build_hdd import ROOT, SECTOR, patch_mbr, write_fixture
from config_records import seal
from install_reference import DISK_ID
from installer_draft import fixture as template
from journal_records import encode, EMPTY, PREPARED, COMMITTED
from rescue_text import load_catalog
from setup_toolchain import sha256
from test_fat_format_plan import LANGUAGES, builds
from test_install_plan import START, SYSTEMS
from test_installer import BACKUP, CD, boot, package
from test_installer_final import campaign as complete, fixture
from test_installer_follow import LBAS, overlay, progress
from test_installer_hdd import SAVED, L2, deployment
from test_installer_restart import PASS, REFS, change
from test_installer_switch import JOURNAL
from test_installer_third import THIRD, three_systems
from test_installer_verify import CONFIG, boot_fields, enter

A, B = SAVED + 168, SAVED + 172


def deployed_trio(work, build, order, dos=False):
    slot, last = order[-1]
    size, base, formatted, _, _ = fixture(work, order)
    for lba, sector in (formatted[0], formatted[-1]):
        base[lba * SECTOR] = sector
    overlay(work, base, slot, last, None, dos)
    records = progress(base, slot, None, dos, final=True)
    for i, record in enumerate(records, 1):
        base[(CONFIG[0] + i) * SECTOR] = record
    config = crc32(base[CONFIG[1] * SECTOR][:508])
    _, mbr, *rest = boot_fields(base, order[0][0])
    proof = seal(struct.pack('<8s10I', b'RBHDD003', mbr, config, *rest, 2,
                             crc32(records[2][:508])).ljust(SECTOR, b'\0'))
    initial = patch_mbr(base[0], (build / 'restore-stage1.bin').read_bytes(), L2)
    views = []
    for primary, _ in order:
        other = bytearray(initial)
        if primary != slot:
            for p in (primary, slot):
                other[446 + (p - 1) * 16] ^= 0x80
                other[450 + (p - 1) * 16] ^= 0x10
        views.append(bytes(other))
    binding = template()[2]

    def journal(seq, phase, old, new):
        return encode(before=views[old], after=views[new], sequence=seq, phase=phase,
                      capacity=size // SECTOR, **binding)

    steps = deployment(build, base, proof, 'setup-trio-stage2', journal(1, EMPTY, 2, 2))
    final = {**base, **{lba * SECTOR: value for lba, value in steps}}
    return size, base, steps, final, views, journal


def campaign(exe, bios, work, shipped, scope):
    dos = scope in ('freedos', 'chain')
    if scope == 'chain':
        complete(exe, bios, work, shipped, 'chain', True)
    lang = 'de' if scope == 'duplicates' else 'en'
    slot, last = (1, 1) if scope == 'duplicates' else (2, 2)
    order = three_systems(slot, last)
    raw, oracle = work / 'complete.raw', work / 'expected.raw'
    build, installer = builds('setup-trio', embedded=True)[lang]
    _, menu = builds('setup-trio-stage2', embedded=True)[lang]
    ui = load_catalog(lang)
    yes = ui['WZ_TRIAL_KEY'].lower()
    size, base, steps, final, views, journal = deployed_trio(work, build, order, dos)

    @contextmanager
    def case(name, *, cd=False, **options):
        medium = shipped / LANGUAGES[lang] / CD if cd else None
        with boot(exe, bios, work, medium, raw, installer if cd else menu,
                  f'{lang} trio {scope} {name}', None, trio=cd, **options) as page:
            yield page

    def compare(expected):
        write_fixture(oracle, size, expected)
        subprocess.run(['qemu-img', 'compare', '-q', '-f', 'raw', '-F', 'raw', raw, oracle], check=True)

    def review(rows, active):
        for i, (primary, profile) in enumerate(order):
            fields = [str(i + 1), f'P{primary}', *SYSTEMS[profile - 1].split(), f'FAT{REFS[primary].bits}',
                      'VBR', f'0x{START[primary]:08X}']
            if i == active:
                fields.append(ui['WZ_PAIR_CURRENT'])
            if rows[10 + 2 * i].split() != fields:
                raise ValueError(f'Incorrect HDD entry {i + 1}: {rows[10 + 2 * i]}')

    def confirm(page, n):
        rows = page(None, 'HDD REVIEW', ui['WZ_HD_RESUME' if n else 'WZ_TRIO_INSTALL'],
                    ui['WZ_HD_TAIL'], ui['WZ_HD_CONFIRM'])
        review(rows, 2)
        if rows[16].split()[-1] != str(len(steps) - 1 - n):
            raise ValueError('Incorrect L2 sector count')
        enter(page, f'{DISK_ID:08X}')
        page(None, 'HDD READY', ui['WZ_HD_KEYS'])
        page('ret', 'HDD CONFIRM', ui['WZ_HD_ASK'], ui['WZ_HD_YES'])

    def select(page, active, target):
        review(page(None, 'TRIO MENU', ui['WZ_TRIO_MENU'], ui['WZ_TRIO_START'], ui['READ_ONLY']), active)
        for key in ('0', '4', 'v'):
            page(key, None)
        if target != active:
            page(str(target + 1), 'TRIO MENU')
            review(page('ret', 'TRIO CONFIRM', ui['WZ_TRIO_CHANGE'], ui['WZ_PAIR_CONFIRM']), active)
            return yes
        return 'ret'

    def writes(seq, old, new):
        for start, state in ((B, PREPARED), (A, COMMITTED)):
            record = journal(seq, state, old, new)
            for i in (1, 2, 0):
                yield start + i, record[512 * i:512 * (i + 1)]
            if state == PREPARED:
                yield 0, views[new]

    if scope == 'guards':
        for lba in (JOURNAL, LBAS[-1], THIRD, CONFIG[0] + 3, SAVED, SAVED + 1, A, B + 2):
            write_fixture(raw, size, final)
            change(raw, lba, 8, bytes([final[lba * SECTOR][8] ^ 1]))
            with case(f'bad proof {lba}') as page:
                page(None, 'BLOCKED', ui['WZ_HD_HOLD'])
        for primary, _ in order:
            write_fixture(raw, size, final)
            change(raw, START[primary], 510, bytes(2))
            with case(f'changed P{primary} VBR') as page:
                page(None, 'BLOCKED', ui['WZ_HD_HOLD'])
        for label, blocks in [('missing final approval', {**base, (CONFIG[0] + 3) * SECTOR: bytes(SECTOR)}),
                              ('non-prefix journal', {**base, A * SECTOR: final[A * SECTOR]})]:
            write_fixture(raw, size, blocks)
            with case(label, cd=True) as page:
                page(None, 'BLOCKED', ui['WZ_HD_HOLD'])
        # Even a complete, otherwise approved MBR must match the journal.
        write_fixture(raw, size, {**final, 0: views[1]})
        with case('unrecorded switch') as page:
            page(None, 'BLOCKED', ui['WZ_TRIO_BAD'])
        write_fixture(raw, size, final)
        with case('second disk attached', backup=shipped / BACKUP) as page:
            page(None, 'BLOCKED', ui['WZ_MEDIA_DISKS'])
        with case('cancel switch') as page:
            select(page, 2, 0)
            page('j', None)
            page('esc', 'HDD STOP', ui['WZ_PAIR_STOP'])
        compare(final)
        with case('already installed', cd=True) as page:
            page(None, 'HDD INTACT', ui['WZ_HD_OK'])
        return

    if scope == 'cuts':
        # The same partial sector can be ambiguous without the exact intent.
        # Cover both active flags set and neither active flag set.
        for old, new in ((2, 0), (2, 1), (0, 1), (0, 2), (1, 0), (1, 2)):
            prior = final.copy()
            seq = 2 if old == 2 else 3
            if seq == 3:
                prior.update({lba * SECTOR: value for lba, value in writes(2, 2, old)})
            steps = list(writes(seq, old, new))
            prepared = {**prior, **{lba * SECTOR: value for lba, value in steps[:3]}}
            committed = {**prior, **{lba * SECTOR: value for lba, value in steps}}
            cut = 446 + (min(order[old][0], order[new][0]) - 1) * 16 + 5
            torn = views[new][:cut] + views[old][cut:]
            if torn in views:
                raise ValueError('Expected a torn sector')
            write_fixture(raw, size, {**prepared, 0: torn})
            with case(f'resume {old + 1} -> {new + 1}', writes=tuple(dict(steps[3:])), guest=PASS) as page:
                review(page(None, 'TRIO CONFIRM', ui['WZ_TRIO_RESUME']), None)
                page(yes, 'HDD BOOT')
            compare(committed)
        return

    if scope == 'faults':
        steps = list(writes(2, 2, 0))

        def prefix(count):
            return {**final, **{lba * SECTOR: data for lba, data in steps[:count]}}

        for count in (2, 6):
            write_fixture(raw, size, prefix(count))
            with case(f'incomplete journal {count}') as page:
                page(None, 'BLOCKED', ui['WZ_TRIO_BAD'])
        for count in (3, 4):
            pending = prefix(count)
            title = ui['WZ_TRIO_COMMIT' if count == 4 else 'WZ_TRIO_RESUME']
            write_fixture(raw, size, pending)
            with case(f'cancel {count}') as page:
                review(page(None, 'TRIO CONFIRM', title), 0 if count == 4 else 2)
                for key in ('2', 'ret', 'j'):
                    page(key, None)
                page('esc', 'HDD STOP')
            compare(pending)
            with case(f'finish {count}', writes=tuple(dict(steps[count:])), guest=PASS) as page:
                page(None, 'TRIO CONFIRM', title)
                page(yes, 'HDD BOOT')
            compare(prefix(7))
        for count, fault in ((1, 'flush'), (3, 'write'), (4, 'write'), (7, 'write')):
            write_fixture(raw, size, final)
            with case(f'{fault} {count}', writes=tuple(dict(steps[:count])), fault=fault) as page:
                page(select(page, 2, 0), 'BLOCKED', ui['WZ_TRIO_IO'])
            compare(prefix(count - int(fault == 'write')))
        return

    # Leave only the first complete deployment record on the German copy.
    n = 5 if scope == 'duplicates' else 0
    if scope == 'chain':
        compare(base)
    else:
        write_fixture(raw, size, {**base, **{lba * SECTOR: value for lba, value in steps[:n]}})
    with case('install', cd=True, writes=tuple(dict(steps[n:])), minimum_reads=256000) as page:
        confirm(page, n)
        page(yes, 'HDD DONE', ui['WZ_HD_DONE'], ui['WZ_HD_NEXT'])
    compare(final)
    active, seq = 2, 1
    for target in (2, 0, 1, 2, 1, 0, 2):
        change_set = []
        if target != active:
            seq += 1
            change_set = list(writes(seq, active, target))
        guest = 'RB P2 DOS PASS' if dos and target == 2 else PASS
        with case(f'boot {active + 1} -> {target + 1}', writes=tuple(dict(change_set)), guest=guest) as page:
            page(select(page, active, target), 'HDD BOOT')
        final.update({lba * SECTOR: value for lba, value in change_set})
        compare(final)
        active = target

    # Back at the original position, the MBR looks freshly installed.
    # The CD must not replace the used journal with empty records.
    with case('used journal on installer CD', cd=True) as page:
        page(None, 'BLOCKED', ui['WZ_HD_HOLD'], ui['WZ_HD_USED'])
    compare(final)
    with case('still bootable after CD refusal') as page:
        review(page(None, 'TRIO MENU', ui['WZ_TRIO_MENU'], ui['READ_ONLY']), active)
        page('esc', 'HDD STOP', ui['WZ_PAIR_STOP'])
    compare(final)


CASES = ('normal', 'duplicates', 'cuts', 'faults', 'guards')
if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    parser.add_argument('--case', default='all', choices=('all', 'freedos', 'chain', *CASES))
    parser.add_argument('--freedos', action='store_true', help='Include a FreeDOS kernel transfer on P2')
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=ROOT / 'build') as tmp:
        folder = Path(tmp)
        kit, shipped, _, _ = package(folder, builds('installer'))
        original = {p: sha256(p) for p in shipped.rglob('*') if p.is_file()}
        for name in (CASES + ('freedos',) * options.freedos if options.case == 'all' else [options.case]):
            campaign(options.qemu, options.bios, folder, shipped, name)
        if any(sha256(p) != h for p, h in original.items()):
            raise ValueError('A shipped file changed')
        print(f'{kit.name} {sha256(kit)} trio {options.case} passed', flush=True)
