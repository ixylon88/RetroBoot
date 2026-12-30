"""Second Setup restart, trial, approval and third target preview on disposable QEMU disks."""
import argparse
from contextlib import contextmanager
from pathlib import Path
import struct
import subprocess
import tempfile
from zlib import crc32

from build_hdd import ROOT, SECTOR, write_fixture
from config_records import seal
from install_reference import DISK_ID
from rescue_text import load_catalog
from setup_toolchain import sha256
from test_fat_format_plan import LANGUAGES, builds
from test_install_plan import END, HIDE_P1, SHOW_P2, SHOW_P3, START, SYSTEMS
from test_installer import BACKUP, CD, STATE_A, boot, check_changes, package, reverse
from test_installer_restart import PASS, REFS, RELEASE_CD, change, check_cd_release, target, with_freedos
from test_installer_second import HOLD, MEDIA, fixture
from test_installer_switch import JOURNAL
from test_installer_verify import CONFIG, boot_fields, enter, next_range

LBAS = (STATE_A + 1, STATE_A + 2, STATE_A + 3)


def history(work, slot, profile, serial=None, dos=False, *, pair_only=False, order=None):
    """Overlay only a test volume on the confirmed F4 disk. Derive F3 sectors independently."""
    size, switched, steps, _ = fixture(work, slot, profile, pair_only=pair_only, order=order)
    base = {**switched, HOLD * SECTOR: steps[0][1], MEDIA * SECTOR: steps[-1][1]}
    overlay(work, base, slot, profile, serial, dos)
    return size, base


def overlay(work, base, slot, profile, serial, dos):
    """Only add files and boot code to the new primary."""
    _, volume, _ = target(work, slot, [(slot, profile)])
    if dos:
        volume = with_freedos(work, volume)
    start = START[slot]
    base.update({p: v for p, v in volume.items() if start * SECTOR <= p < (END[slot] + 1) * SECTOR})
    if serial is not None:
        vbr = bytearray(base[start * SECTOR])
        struct.pack_into('<I', vbr, 39, serial)
        base[start * SECTOR] = bytes(vbr)


def progress(base, slot, serial, dos, *, final=False):
    start = START[slot]
    _, mbr, *proof = boot_fields(base, slot, dos)
    media = crc32(base[(CONFIG[1] + 3 if final else MEDIA) * SECTOR][:508])
    header = struct.pack('<4I', media, mbr, start, serial or DISK_ID ^ start)
    files = struct.pack('<6I', *proof)
    tags = (b'RBRUN301', b'RBTRY301', b'RBAPP301') if final else (b'RBRUN201', b'RBTRY201', b'RBAPP201')
    return [seal((tag + header + (files if i or serial else b'')).ljust(SECTOR, b'\0'))
            for i, tag in enumerate(tags)]


def third_target(exe, bios, work, shipped, programs):
    """Cold F3 approval, both installed volumes and a full read of position three."""
    raw, oracle = work / 'preview.raw', work / 'expected.raw'

    @contextmanager
    def case(name, lang='en', *, third=1, full=False):
        # P2 -> P3 (two copies of the Windows 95 B profile), optionally
        # followed by DOS on P1. The other fixture uses P3 -> P1 -> P2.
        second, profile = (1, 1) if third == 2 else (3, 2)
        size, base = history(work, second, profile, pair_only=third is None)
        base.update({lba * SECTOR: data for lba, data in zip(LBAS, progress(base, second, None, False))})
        for path in (raw, oracle):
            write_fixture(path, size, base)
        ui = load_catalog(lang)
        minimum = END[third] - START[third] + 1 if full else 0
        with boot(exe, bios, work, shipped / LANGUAGES[lang] / CD, raw, programs[lang][1],
                  f'{lang} F3 {name}', None, follow=True, minimum_reads=minimum) as page:
            rows = page(None, 'FOLLOW APPROVED', ui['WZ_FOLLOW_DONE'], ui['READ_ONLY'], timeout=120)
            if third is None:
                if rows[14].strip() or rows[24].strip() != ui['WZ_PREP_EXIT']:
                    raise ValueError('Third target offered for a two-entry plan')
            elif (rows[14].split() != ['3', f'P{third}', *SYSTEMS[third - 1].split(), *next_range(third)]
                  or rows[24].strip() != ui['WZ_NEXT_KEYS']):
                raise ValueError('Wrong third target after second approval')
            yield page, ui
        subprocess.run(['qemu-img', 'compare', '-q', '-f', 'raw', '-F', 'raw', raw, oracle], check=True)

    def alter(lba, offset=0):
        for path in (raw, oracle):
            change(path, lba, offset, b'!')

    with case('two entries', third=None) as (page, ui):
        page('n', None)
    with case('cancel third target', 'de', third=2) as (page, ui):
        page('n', 'THIRD CHECK', ui['WZ_THIRD_SCAN'], ui['WZ_CANCEL'], timeout=120)
        page('esc', 'BLOCKED', ui['WZ_THIRD_HOLD'], ui['FR_CANCEL'])
    with case('occupied last byte', 'de', third=2) as (page, ui):
        alter(END[2], 511)
        page('n', 'BLOCKED', ui['WZ_THIRD_HOLD'], ui['WZ_USED'], f'0x{END[2]:08X}', timeout=120)
    for name, lba, reason in [('changed first system', REFS[2].root + 24, 'IP_CHANGED'),
                              ('changed second system', REFS[3].root + 24, 'WZ_FOLLOW_BAD'),
                              ('changed approval', LBAS[2], 'WZ_FOLLOW_BAD')]:
        with case(name) as (page, ui):
            alter(lba)
            page('n', 'BLOCKED', ui['WZ_THIRD_HOLD'], ui[reason], timeout=120)
    with case('changed during scan', full=True) as (page, ui):
        page('n', 'THIRD CHECK', ui['WZ_THIRD_SCAN'], timeout=120)
        alter(REFS[2].root + 24)
        page(None, 'BLOCKED', ui['WZ_THIRD_HOLD'], ui['IP_CHANGED'], timeout=900)
    for lang, slot, changes in [('de', 2, HIDE_P1 + SHOW_P2), ('en', 1, reverse(HIDE_P1) + reverse(SHOW_P3))]:
        with case(f'preview P{slot}', lang, third=slot, full=True) as (page, ui):
            page('n', 'THIRD CHECK', ui['WZ_THIRD_SCAN'], ui['READ_ONLY'], timeout=120)
            rows = page(None, 'THIRD CLEAR', ui['WZ_THIRD_DONE'], ui['WZ_THIRD_LIMIT'],
                        ui['WZ_PREP_EXIT'], ui['READ_ONLY'], timeout=900)
            if rows[8].split() != [f'P{slot}', *SYSTEMS[slot - 1].split(), *next_range(slot)]:
                raise ValueError('Wrong third target in the table preview')
            check_changes(rows, ui, changes)


def campaign(exe, bios, work, shipped, scope, *, final=None, raw=None):
    programs = builds('setup-run3' if final else 'setup-follow', embedded=True)
    if scope == 'third':
        return third_target(exe, bios, work, shipped, programs)
    installed_disk = raw is not None
    raw, oracle = raw or work / 'follow.raw', work / 'expected.raw'
    serial = 0x93456781 if scope == 'adopt' else None
    if final:
        size, base, order = final
        slot, profile = order[-1]
        lbas = tuple(CONFIG[0] + i for i in (1, 2, 3))
        journal, hold, media = (CONFIG[1] + i for i in (1, 2, 3))
        key_name, select, event, label = 'F10', dict(run3=True), 'RUN3 ', 'WZ_RUN3_'
    else:
        slot, profile = {'fat16': (1, 1), 'adopt': (1, 1), 'win98': (2, 3),
                         'freedos': (2, 2)}.get(scope, (3, 2))
        size, base = history(work, slot, profile, serial, scope == 'freedos')
        order = [(2, 2) if slot == 3 else (3, 3), (slot, profile)]
        lbas = LBAS
        journal, hold, media = JOURNAL, HOLD, MEDIA
        key_name, select, event, label = 'F3', dict(follow=True), 'FOLLOW ', 'WZ_FOLLOW_'
    records = progress(base, slot, serial, scope == 'freedos', final=bool(final))
    code = f'{crc32(records[1][:508]):08X}'
    first = order[0][0]
    guest = 'RB P2 DOS PASS' if scope == 'freedos' else PASS

    def image(n=0, cut=0, path=raw):
        data = {**base, **{lba * SECTOR: value for lba, value in zip(lbas, records[:n])}}
        if cut:
            data[lbas[n] * SECTOR] = records[n][:cut]
        write_fixture(path, size, data)

    def compare(n, cut=0):
        image(n, cut, oracle)
        subprocess.run(['qemu-img', 'compare', '-q', '-f', 'raw', '-F', 'raw', raw, oracle], check=True)

    @contextmanager
    def case(name, lang='en', **options):
        with boot(exe, bios, work, shipped / LANGUAGES[lang] / CD, raw, programs[lang][1],
                  f'{lang} {key_name} {scope} {name}', None, **select, **options) as page:
            yield page, load_catalog(lang)

    def review(rows, n):
        for i, (part, os) in enumerate(order):
            suffix = [] if i < len(order) - 1 else [f'FAT{REFS[part].bits}', 'VBR', f'0x{START[part]:08X}']
            if rows[10 + 2 * i].split() != [str(i + 1), f'P{part}', *SYSTEMS[os - 1].split(), *suffix]:
                raise ValueError(f'Incorrect {key_name} target or installation order for {order}')
        if rows[16].split() != ([] if n is None else ['L2', 'LBA', f'0x{lbas[n]:08X}']):
            raise ValueError('Incorrect L2 write review')

    def confirm(page, ui, n, partial=False):
        if n == 2:
            rows = page(None, 'TRIAL RETURN', ui['WZ_TRIAL_PENDING'], ui[label + 'LIMIT'],
                        ui['WZ_TRIAL_INPUT'], timeout=120)
            review(rows, n)
            if any(code in row for row in rows):
                raise ValueError('Return code disclosed')
            enter(page, code)
            page(None, 'TRIAL MATCH', ui['WZ_TRIAL_REVIEW'])
            page('ret', 'APPROVE CONFIRM', ui[label + 'KEYS'], ui['WZ_TRIAL_ASK'])
            return ui['WZ_TRIAL_KEY'].lower()
        if n == 1 and partial:
            page(None, event + 'RESUME', ui['WZ_FOLLOW_RESUME'], timeout=120)
            page('ret', None)
        else:
            key = None
            if serial and n == 0:
                rows = page(None, 'VOLUME CONFIRM', ui['WZ_VOLUME_NOTICE'], ui['WZ_VOLUME_KEYS'],
                            f'0x{serial:08X}', f'0x{DISK_ID ^ START[slot]:08X}', timeout=120)
                review(rows, n)
                key = ui['WZ_TRIAL_KEY'].lower()
            rows = page(key, 'RESTART CONFIRM', ui[label + 'FIRST' if n == 0 else label + 'NEXT'],
                        ui['WZ_RESTART_CONFIRM'], ui['WZ_RESTART_DIRECT'], timeout=120)
            review(rows, 0 if n == 0 else None)
            if (ui['WZ_TRIAL_OFFER'] in rows[19]) != (n != 0):
                raise ValueError('Wrong trial availability')
        if n == 1:
            rows = page('v', 'TRIAL CONFIRM', ui['WZ_TRIAL_NOTE'], ui[label + 'RETURN'], '0x' + code)
            review(rows, n)
        enter(page, f'{DISK_ID:08X}')
        page(None, 'TRIAL READY' if n == 1 else 'RESTART READY', ui['WZ_TRIAL_BOOT' if n == 1 else 'WZ_RESTART_READY'])
        return 'ret'

    def advance(n, lang, partial=False):
        with case(f'advance {n}', lang, writes=(lbas[n],), guest=guest if n < 2 else None,
                  trial=n == 1) as (page, ui):
            key = confirm(page, ui, n, partial)
            if n == 2:
                page(key, event + 'APPROVED', ui['WZ_PREP_EXIT' if final else 'WZ_NEXT_KEYS'], ui['READ_ONLY'], timeout=120)
            else:
                page(key, ('RESTART BOOT', 'TRIAL BOOT')[n], timeout=120)
        check_cd_release(work, n < 2 and profile in RELEASE_CD)
        compare(n + 1)

    if scope == 'guards':
        extra = [('previous approval', 0, LBAS[2], 0, bytes(SECTOR), 'WZ_THIRD_NEED'),
                 ('second file', 1, REFS[1].first_unowned + 192, 0, b'!', 'WZ_FOLLOW_BAD'),
                 ('wrong active entry', 2, 0, 446, b'!', 'IP_LAYOUT')] if final else []
        for name, n, lba, offset, data, reason in (*extra,
                ('wrong bootstrap', 0, 0, 5, b'!', 'WZ_HD_FOREIGN'),
                ('missing switch', 0, journal, 0, bytes(SECTOR), 'WZ_HD_FOREIGN' if final else 'WZ_SWITCH_BAD'),
                ('missing preparation', 0, hold, 0, bytes(SECTOR), label + 'NEED'),
                ('missing receipt', 0, media, 0, bytes(SECTOR), label + 'NEED'),
                ('first file', 0, REFS[first].root + 24, 0, b'!', 'WZ_SWITCH_BAD'),
                ('FAT copy', 0, REFS[slot].order[4], 20, b'!', 'WZ_RESTART_FILES'),
                ('missing file', 0, REFS[slot].root, 32, b'\0', 'WZ_RESTART_FILES'),
                ('hole before trial', 0, lbas[1], 0, records[1], label + 'BAD'),
                ('swapped records', 1, lbas[1], 0, records[2], label + 'BAD'),
                ('foreign suffix', 2, lbas[2], 500, b'!', label + 'BAD'),
                ('trial file', 2, REFS[slot].root + 24, 0, b'!', label + 'BAD'),
                ('approved file', 3, REFS[slot].root + 24, 0, b'!', label + 'BAD'),
                ('HDD deployment', 2, MEDIA + 1, 0, b'!', 'WZ_HD_USED')):
            image(n)
            change(raw, lba, offset, data)
            with case(name) as (page, ui):
                page(None, 'BLOCKED', ui[label + 'HOLD'], ui[reason], timeout=120)
        image()
        with case('backup attached', backup=shipped / BACKUP) as (page, ui):
            page(None, 'BLOCKED', ui['WZ_MEDIA_DISKS'])
        for n, lba, offset in ((0, 0, 5), (0, media, 15), (1, REFS[first].root + 24, 0),
                               (1, lbas[1], 0), (2, REFS[slot].root + 24, 0), (2, STATE_A, 31)):
            image(n)
            with case(f'changed after review {lba}') as (page, ui):
                key = confirm(page, ui, n)
                change(raw, lba, offset, b'!')
                page(key, 'BLOCKED', ui[label + 'HOLD'], timeout=120)
        image(2)
        with case('wrong code') as (page, ui):
            page(None, 'TRIAL RETURN', timeout=120)
            enter(page, f'{int(code, 16) ^ 1:08X}')
            page('ret', 'DRAFT INVALID', ui['WZ_TRIAL_WRONG'])
        compare(2)
    elif scope == 'faults':
        for n in range(3):
            for fault in ('write', 'flush'):
                image(n)
                with case(f'{fault} {n}', writes=(lbas[n],), fault=fault) as (page, ui):
                    key = confirm(page, ui, n)
                    page(key, 'BLOCKED', ui['WZ_SWITCH_IO'], timeout=120)
                done = n + int(fault == 'flush')
                compare(done)
                with case(f'cold after {fault} {n}') as (page, ui):
                    if done == 3:
                        page(None, event + 'APPROVED', ui[label + 'DONE'], timeout=120)
                    else:
                        confirm(page, ui, done)
                compare(done)
    elif scope == 'resume':
        for n in range(3):
            image(n, 35)
            with case(f'cancel interrupted {n}') as (page, ui):
                confirm(page, ui, n, True)
            compare(n, 35)
            advance(n, 'de', True)
    else:
        if installed_disk:
            compare(0)
        else:
            image()
        advance(0, 'de')
        if scope == 'duplicates':
            # Setup may replace files after the first restart. A later
            # trial must bind the replacement and leave the first OS alone.
            lba = REFS[slot].root + 24
            base[lba * SECTOR] = b'!' + base[lba * SECTOR][1:]
            change(raw, lba, 0, b'!')
            records = progress(base, slot, serial, False, final=bool(final))
            code = f'{crc32(records[1][:508]):08X}'
        if scope in ('fat16', 'duplicates'):
            with case('repeat', guest=guest) as (page, ui):
                page(confirm(page, ui, None), 'RESTART BOOT', timeout=120)
            compare(1)
        if serial and not installed_disk:
            change(raw, REFS[slot].first_unowned + 3 * 64, 0, b'!')
            with case('changed DOS files') as (page, ui):
                page(None, 'BLOCKED', ui[label + 'BAD'], timeout=120)
            image(1)
        advance(1, 'en')
        with case('cancel approval', 'de') as (page, ui):
            confirm(page, ui, 2)
            page('y', None)
        compare(2)
        advance(2, 'de')
        with case('cold approval') as (page, ui):
            page(None, event + 'APPROVED', ui[label + 'DONE'], ui['READ_ONLY'], timeout=120)
        compare(3)


CASES = ('fat16', 'duplicates', 'adopt', 'win98', 'resume', 'faults', 'guards', 'third')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    parser.add_argument('--case', default='all', choices=('all', 'freedos', *CASES))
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
        print(f'{kit.name} {sha256(kit)} F3 {options.case} passed', flush=True)
