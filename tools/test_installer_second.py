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
from test_install_plan import END, HIDE_P1, SHOW_P2, SHOW_P3, SYSTEMS
from test_installer import CD, boot, package, reverse
from test_installer_prepare import external_boot
from test_installer_restart import REFS, change
from test_installer_switch import JOURNAL, campaign as switch_campaign, expected_sectors
from test_installer_verify import enter, records

HOLD, MEDIA = JOURNAL + 1, JOURNAL + 2


def changes(source, target):
    """The isolated MBR changes only the visibility of the two named primaries."""
    show = {1: reverse(HIDE_P1), 2: SHOW_P2, 3: SHOW_P3}
    return sorted(reverse(show[source]) + show[target], key=lambda item: item[2])


def fixture(work, slot, profile=2, *, pair_only=False, order=None):
    """Independent host records, FAT bytes and order. The first volume is already approved."""
    if order is None:
        order = {1: [(3, 3), (1, 1), (2, 2)],
                 2: [(3, 3), (2, profile), (1, 1)],
                 3: [(2, 2), (3, profile), (1, 1)]}[slot]
    first = order[0][0]
    size, _, base, _, _, ready = records(work, first, order=order[:2] if pair_only else order)
    if first == 1:
        # The F5 refusal fixture intentionally occupies the end of P2.
        # This independent approved layout needs that target to be empty.
        del ready[END[2] * SECTOR]
    after, intent = expected_sectors(base, first, changes(first, slot))
    ref = REFS[slot]
    body = intent[8:500] + struct.pack('<II', ref.start, ref.length) + bytes(4)
    fat = (formatted_fat16 if slot == 1 else formatted_fat32)(ref, DISK_ID)
    steps = [(HOLD, seal(b'RBFMT201' + body)), *((lba, data) for lba, data in fat.items() if any(data)),
             (MEDIA, seal(b'RBMED201' + body))]
    return size, {**ready, 0: after, JOURNAL * SECTOR: intent}, steps, base[0]


def campaign(exe, bios, work, shipped, scope, freedos=False, *, final=None, raw=None):
    programs = builds('setup-fat3' if final else 'setup-target', embedded=True)
    oracle = work / 'expected.raw'
    event, label = ('FAT3 ', 'WZ_FAT3_') if final else ('SECOND ', 'WZ_SECOND_')
    if final:
        size, switched, steps, before, order = final
        (first, source_profile), (slot, profile) = order[1:]
        journal, hold, receipt = (steps[0][0] + n for n in (-1, 0, 1))
        key, select = 'F9', dict(fat3=True)
    else:
        slot = 3 if scope == 'fat32' else 1
        size, switched, steps, before = fixture(work, slot)
        first, profile = (3, 1) if slot == 1 else (2, 2)
        source_profile = first
        journal, hold, receipt = JOURNAL, HOLD, MEDIA
        key, select = 'F4', dict(second=True)
    switched_disk = raw is not None
    raw = raw or work / 'second.raw'
    prev_file = REFS[first].first_unowned + 192 if first == 1 else REFS[first].root + 24
    ref = REFS[slot]
    lbas = tuple(lba for lba, _ in steps)
    prepared = len(steps) - 1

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
                  f'{lang} {key} {name}', None, **select, **options) as page:
            yield page, load_catalog(lang)

    def confirm(page, ui, done=0):
        media = done == prepared
        if media:
            page(None, event + 'PREPARED', ui[label + 'DONE'], ui['WZ_MEDIA_KEYS'], timeout=900)
        rows = page('h' if media else None, event + 'REVIEW', ui['WZ_MEDIA_TITLE' if media else label + 'TITLE'],
                    ui[label + 'MEDIA' if media else 'WZ_SECOND_LIMIT'], ui['WZ_HD_CONFIRM'],
                    f'FAT{ref.bits}', f'0x{DISK_ID ^ ref.start:08X}', timeout=120)
        if (rows[8].split() != [f'P{first}', *SYSTEMS[source_profile - 1].split()]
                or rows[9].split() != ['->', f'P{slot}', *SYSTEMS[profile - 1].split()]):
            raise ValueError('Wrong source or target profile')
        shown = [int(x, 16) for row in rows[16:18] for x in row.split() if x.startswith('0x')]
        if shown != list(lbas[done:len(steps) if media else prepared]):
            raise ValueError(f'Unexpected write review: {shown}')
        enter(page, f'{DISK_ID:08X}')
        page(None, event + 'READY', ui['WZ_HD_KEYS'])
        page('ret', event + 'CONFIRM', ui['WZ_HD_ASK'])

    def apply(page, ui, done):
        confirm(page, ui, done)
        page(ui['WZ_TRIAL_KEY'].lower(), event + 'CHECK', ui['WZ_THIRD_SCAN' if final else 'WZ_NEXT_SCAN'])

    def handoff(page, ui):
        page(None, event + 'MEDIA', ui['WZ_MEDIA_PENDING'], ui['WZ_FAT3_HINT' if final else 'WZ_FOLLOW_HINT'], ui['WZ_MEDIA_BOOT'],
             ui['WZ_MEDIA_FLOPPY'], f'0x{DISK_ID ^ ref.start:08X}', timeout=900)

    if scope == 'guards':
        for name, n, lba, offset, data, reason in (
                ('before switch', 0, 0, 0, before, label + 'NEED'),
                ('missing intent', 0, journal, 0, bytes(SECTOR), 'WZ_SWITCH_BAD'),
                ('foreign hold', 1, hold, 503, b'!', 'WZ_PREFIX'),
                ('FAT without hold', 0, lbas[1], 0, steps[1][1], 'WZ_PREFIX'),
                ('hole before VBR', 1, ref.start, 0, steps[-2][1], 'WZ_PREFIX'),
                ('receipt before VBR', 2, receipt, 0, steps[-1][1], 'WZ_PREFIX'),
                ('foreign suffix', 2, lbas[1], 500, b'!', 'WZ_PREFIX'),
                ('root after receipt', len(steps), ref.root, 0, b'!', 'WZ_USED'),
                ('changed previous file', 2, prev_file, 100, b'!', 'WZ_SWITCH_BAD'),
                ('HDD deployment', 0, MEDIA + 1, 0, before, 'WZ_HD_USED')):
            image(n)
            change(raw, lba, offset, data)
            with case(name) as (page, ui):
                page(None, 'BLOCKED', ui[label + 'HOLD'], ui[reason], timeout=120)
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
                page('y', 'BLOCKED', ui['WZ_USED'], f'0x{END[slot]:08X}', timeout=900)
        for lba, offset in ((0, 100), (journal, 62), (prev_file, 100), (hold, 2)):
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
        if switched_disk:
            compare(0)
        elif not final and slot == 1:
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
        done, cut, fault = {'resume': (2, 2, None), 'handoff': (prepared, 13, None),
                            'write': (0, 11, 'write'), 'flush': (prepared - 1, 45, 'flush')}[scope]
        image(done, cut)
        stop = done + 1 if fault else (len(steps) if done == prepared else prepared)
        with case(scope, writes=lbas[done:stop], minimum_reads=ref.length, fault=fault) as (page, ui):
            apply(page, ui, done)
            if fault:
                page(None, 'BLOCKED', ui['WZ_SWITCH_IO'], timeout=900)
            elif done == prepared:
                handoff(page, ui)
            else:
                page(None, event + 'PREPARED', ui[label + 'DONE'], ui['WZ_MEDIA_KEYS'], timeout=900)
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
