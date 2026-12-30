"""Exercise the sealed F4 formatter and separate media receipt on disposable QEMU disks."""
import argparse
from contextlib import contextmanager
from pathlib import Path
import struct
import subprocess
import tempfile

from build_hdd import ROOT, SECTOR, write_fixture
from config_records import seal
from install_reference import DISK_ID
from rescue_text import load_catalog
from setup_toolchain import sha256
from test_fat_format_plan import LANGUAGES, builds
from test_fat_format_write import formatted_fat16, formatted_fat32
from test_install_plan import END, SHOW_P2, SHOW_P3, SYSTEMS
from test_installer import CD, boot, package, reverse
from test_installer_prepare import external_boot
from test_installer_restart import REFS, change
from test_installer_switch import JOURNAL, campaign as switch_campaign, expected_sectors
from test_installer_verify import enter, records

HOLD, MEDIA = JOURNAL + 1, JOURNAL + 2


def fixture(work, slot, profile=2, *, pair_only=False):
    """Independent host records, FAT bytes and order. The first volume is already approved."""
    if slot == 1:
        size, _, base, _, _, ready = records(work, 3)
        after, intent = expected_sectors(base)
    elif slot == 2:
        size, _, base, _, _, ready = records(work, 3, order=[(3, 3), (2, profile), (1, 1)])
        after, intent = expected_sectors(base, 3, reverse(SHOW_P3) + SHOW_P2)
    else:
        order = [(2, 2), (3, profile)] + ([] if pair_only else [(1, 1)])
        size, _, base, _, _, ready = records(work, 2, order=order)
        after, intent = expected_sectors(base, 2, reverse(SHOW_P2) + SHOW_P3)
    ref = REFS[slot]
    body = intent[8:500] + struct.pack('<II', ref.start, ref.length) + bytes(4)
    fat = (formatted_fat16 if slot == 1 else formatted_fat32)(ref, DISK_ID)
    steps = [(HOLD, seal(b'RBFMT201' + body)), *((lba, data) for lba, data in fat.items() if any(data)),
             (MEDIA, seal(b'RBMED201' + body))]
    return size, {**ready, 0: after, JOURNAL * SECTOR: intent}, steps, base[0]


def campaign(exe, bios, work, shipped, scope, freedos=False):
    programs = builds('setup-target', embedded=True)
    raw, oracle = work / 'second.raw', work / 'expected.raw'
    slot = 3 if scope == 'fat32' else 1
    ref = REFS[slot]
    size, switched, steps, before = fixture(work, slot)
    lbas = tuple(lba for lba, _ in steps)
    prepared = len(steps) - 1
    first, profile = (3, 1) if slot == 1 else (2, 2)

    def image(n=0, cut=0, path=raw):
        data = {**switched, **{lba * SECTOR: value for lba, value in steps[:n]}}
        if cut:
            lba, value = steps[n]
            data[lba * SECTOR] = value[:cut]
        write_fixture(path, size, data)

    def compare(n, cut=0):
        image(n, cut, oracle)
        subprocess.run(['qemu-img', 'compare', '-q', '-f', 'raw', '-F', 'raw', raw, oracle], check=True)

    @contextmanager
    def case(name, lang='en', **options):
        with boot(exe, bios, work, shipped / LANGUAGES[lang] / CD, raw, programs[lang][1],
                  lang + ' F4 ' + name, None, second=True, **options) as page:
            yield page, load_catalog(lang)

    def confirm(page, ui, done=0):
        media = done == prepared
        if media:
            page(None, 'SECOND PREPARED', ui['WZ_SECOND_DONE'], ui['WZ_MEDIA_KEYS'], timeout=900)
        rows = page('h' if media else None, 'SECOND REVIEW', ui['WZ_MEDIA_TITLE' if media else 'WZ_SECOND_TITLE'],
                    ui['WZ_SECOND_MEDIA' if media else 'WZ_SECOND_LIMIT'], ui['WZ_HD_CONFIRM'],
                    f'FAT{ref.bits}', f'0x{DISK_ID ^ ref.start:08X}', timeout=120)
        if (rows[8].split() != [f'P{first}', *SYSTEMS[first - 1].split()]
                or rows[9].split() != ['->', f'P{slot}', *SYSTEMS[profile - 1].split()]):
            raise ValueError('Wrong first or second profile')
        shown = [int(x, 16) for row in rows[16:18] for x in row.split() if x.startswith('0x')]
        if shown != list(lbas[done:len(steps) if media else prepared]):
            raise ValueError(f'Unexpected write review: {shown}')
        enter(page, f'{DISK_ID:08X}')
        page(None, 'SECOND READY', ui['WZ_HD_KEYS'])
        page('ret', 'SECOND CONFIRM', ui['WZ_HD_ASK'])

    def apply(page, ui, done):
        confirm(page, ui, done)
        page(ui['WZ_TRIAL_KEY'].lower(), 'SECOND CHECK', ui['WZ_NEXT_SCAN'])

    def handoff(page, ui):
        page(None, 'SECOND MEDIA', ui['WZ_MEDIA_PENDING'], ui['WZ_FOLLOW_HINT'], ui['WZ_MEDIA_BOOT'],
             ui['WZ_MEDIA_FLOPPY'], f'0x{DISK_ID ^ ref.start:08X}', timeout=900)

    if scope == 'guards':
        for name, n, lba, offset, data, reason in (
                ('before switch', 0, 0, 0, before, 'WZ_SECOND_NEED'),
                ('missing intent', 0, JOURNAL, 0, bytes(SECTOR), 'WZ_SWITCH_BAD'),
                ('foreign hold', 1, HOLD, 503, b'!', 'WZ_PREFIX'),
                ('FAT without hold', 0, lbas[1], 0, steps[1][1], 'WZ_PREFIX'),
                ('hole before VBR', 1, ref.start, 0, steps[-2][1], 'WZ_PREFIX'),
                ('receipt before VBR', 2, MEDIA, 0, steps[-1][1], 'WZ_PREFIX'),
                ('foreign suffix', 2, lbas[1], 500, b'!', 'WZ_PREFIX'),
                ('root after receipt', len(steps), ref.root, 0, b'!', 'WZ_USED'),
                ('changed first file', 2, REFS[first].root + 24, 100, b'!', 'WZ_SWITCH_BAD'),
                ('HDD deployment', 0, MEDIA + 1, 0, before, 'WZ_HD_USED')):
            image(n)
            change(raw, lba, offset, data)
            with case(name) as (page, ui):
                page(None, 'BLOCKED', ui['WZ_SECOND_HOLD'], ui[reason], timeout=120)
        for n in range(prepared + 1):
            image(n, 2)
            with case(f'cancel at cut {n}') as (page, ui):
                confirm(page, ui, n)
            compare(n, 2)
        for n in (0, prepared):
            image(n)
            with case(f'last sector at step {n}') as (page, ui):
                confirm(page, ui, n)
                change(raw, END[slot], 511, b'!')
                page('y', 'BLOCKED', ui['WZ_USED'], f'0x{END[slot]:08X}', timeout=120)
        for lba, offset in ((0, 100), (JOURNAL, 62), (REFS[first].root + 24, 100), (HOLD, 2)):
            image(0)
            with case(f'changed after review {lba}') as (page, ui):
                confirm(page, ui)
                change(raw, lba, offset, b'!')
                page('y', 'BLOCKED', timeout=120)
        image()
        with case('cancel scan') as (page, ui):
            apply(page, ui, 0)
            page('esc', 'BLOCKED', ui['FR_CANCEL'])
        compare(0)
    elif scope in ('fat16', 'fat32'):
        # P1 continues on the very disk switched and cold-checked by F7.
        # P3 exercises the same OS profile in both saved positions.
        if slot == 1:
            switch_campaign(exe, bios, work, shipped, 'normal', raw=raw)
        else:
            image()
        with case(scope, 'de' if slot == 1 else 'en', writes=lbas, minimum_reads=2 * ref.length) as (page, ui):
            apply(page, ui, 0)
            apply(page, ui, prepared)
            handoff(page, ui)
        compare(len(steps))
        if freedos:
            external_boot(exe, bios, work, raw, slot)
            compare(len(steps))
    elif scope == 'cold':
        image(len(steps))
        with case('cold receipt', minimum_reads=ref.length) as (page, ui):
            handoff(page, ui)
        compare(len(steps))
    else:
        done, cut, fault = {'resume': (2, 2, None), 'handoff': (prepared, 67, None),
                            'write': (0, 65, 'write'), 'flush': (prepared - 1, 45, 'flush')}[scope]
        image(done, cut)
        stop = done + 1 if fault else (len(steps) if done == prepared else prepared)
        with case(scope, writes=lbas[done:stop], minimum_reads=ref.length, fault=fault) as (page, ui):
            apply(page, ui, done)
            if fault:
                page(None, 'BLOCKED', ui['WZ_SWITCH_IO'], timeout=900)
            elif done == prepared:
                handoff(page, ui)
            else:
                page(None, 'SECOND PREPARED', ui['WZ_SECOND_DONE'], ui['WZ_MEDIA_KEYS'], timeout=900)
        if fault == 'write':
            compare(done, cut)
        else:
            compare(stop)
        if fault:
            with case('cold after ' + scope) as (page, ui):
                confirm(page, ui, done if fault == 'write' else stop)


CASES = ('guards', 'fat16', 'fat32', 'resume', 'handoff', 'write', 'flush', 'cold')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    parser.add_argument('--case', default='all', choices=('all', *CASES))
    parser.add_argument('--freedos', action='store_true', help='Verify C: on a separate FreeDOS boot after handoff')
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=ROOT / 'build') as tmp:
        folder = Path(tmp)
        kit, shipped, _, _ = package(folder, builds('installer'))
        original = {p: sha256(p) for p in shipped.rglob('*') if p.is_file()}
        for name in CASES if options.case == 'all' else [options.case]:
            campaign(options.qemu, options.bios, folder, shipped, name, options.freedos)
        if any(sha256(p) != h for p, h in original.items()):
            raise ValueError('A shipped file changed')
        print(f'{kit.name} {sha256(kit)} F4 {options.case} passed', flush=True)
