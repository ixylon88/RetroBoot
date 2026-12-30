"""Exercise the sealed F1 switch on disposable disks with two approved systems."""
import argparse
from contextlib import contextmanager
from pathlib import Path
import subprocess
import tempfile

from build_hdd import ROOT, SECTOR, write_fixture
from config_records import seal
from install_reference import DISK_ID
from rescue_text import load_catalog
from setup_toolchain import sha256
from test_fat_format_plan import LANGUAGES, builds
from test_install_plan import END, START, SYSTEMS
from test_installer import CD, STATE_B, boot, check_changes, package
from test_installer_follow import LBAS, history, progress
from test_installer_restart import REFS, change
from test_installer_second import MEDIA, changes, fixture
from test_installer_switch import JOURNAL, expected_sectors
from test_installer_verify import CONFIG, enter

THIRD = CONFIG[1] + 1


def three_systems(third, last):
    # The first order repeats Windows 95 B. The second adopts a DOS serial.
    # The last is the conventional DOS, Windows 95 B, Windows 98 SE layout.
    return {1: [(2, 2), (3, 2)], 2: [(3, 3), (1, 1)], 3: [(1, 1), (2, 2)]}[third] + [(third, last)]


def approved(work, order):
    (second, profile), (third, _) = order[1:]
    serial = 0x93456781 if second == 1 else None
    size, base = history(work, second, profile, serial, order=order)
    records = progress(base, second, serial, False)
    base.update({lba * SECTOR: data for lba, data in zip(LBAS, records)})
    after, intent = expected_sectors(base, second, changes(second, third),
                                     history=(base[JOURNAL * SECTOR], records[2]))
    return size, base, after, intent


def campaign(exe, bios, work, shipped, scope, *, raw=None, order=None, continued=False):
    programs = builds('setup-third', embedded=True)
    raw, oracle = raw or work / 'third.raw', work / 'expected.raw'
    order = order or (three_systems(1, 1) if scope == 'recovery' else three_systems(2, 2))
    (second, profile), (third, last) = order[1:]
    size, base, after, intent = approved(work, order)
    before = base[0]
    span = END[third] - START[third] + 1

    def image(mbr=before, journal=bytes(SECTOR), path=raw):
        write_fixture(path, size, {**base, 0: mbr, THIRD * SECTOR: journal})

    def compare(mbr, journal):
        image(mbr, journal, oracle)
        subprocess.run(['qemu-img', 'compare', '-q', '-f', 'raw', '-F', 'raw', raw, oracle], check=True)

    @contextmanager
    def case(name, lang='en', **options):
        with boot(exe, bios, work, shipped / LANGUAGES[lang] / CD, raw, programs[lang][1],
                  f'{lang} F1 {name}', None, third=True, **options) as page:
            yield page, load_catalog(lang)

    def review(page, ui, resume=False, cut=0):
        rows = page(None, 'SWITCH REVIEW', ui['WZ_SWITCH_RESUME' if resume else 'WZ_THIRD_NEW'],
                    ui['WZ_THIRD_STOP'], ui['WZ_HD_CONFIRM'], f'0x{THIRD:08X}')
        if (rows[8][:40].split() != [f'P{second}', *SYSTEMS[profile - 1].split()]
                or rows[9].split() != ['->', f'P{third}', *SYSTEMS[last - 1].split()]):
            raise ValueError('Wrong source or target in F1')
        check_changes(rows[:17], ui, [item for item in changes(second, third) if item[2] >= cut])

    def confirm(page, ui, **options):
        review(page, ui, **options)
        enter(page, f'{DISK_ID:08X}')
        page(None, 'SWITCH READY', ui['WZ_HD_KEYS'])
        page('ret', 'SWITCH CONFIRM', ui['WZ_HD_ASK'])

    def blocked(name, reason):
        with case(name) as (page, ui):
            page(None, 'BLOCKED', ui['WZ_THIRD_BLOCK'], ui[reason])

    def cold():
        with case('cold complete') as (page, ui):
            page(None, 'SWITCH INTACT', ui['WZ_THIRD_ACTIVE'], ui['WZ_THIRD_STOP'])
        compare(after, intent)

    partial = intent[:65] + bytes(447)
    if scope == 'guards':
        _, pair = history(work, 3, 2, pair_only=True)
        pair.update({lba * SECTOR: data for lba, data in zip(LBAS, progress(pair, 3, None, False))})
        write_fixture(raw, size, pair)
        blocked('two-entry plan', 'WZ_THIRD_NEED')
        for lba, reason in ((JOURNAL, 'WZ_SWITCH_BAD'), (MEDIA, 'WZ_FOLLOW_NEED'),
                            (LBAS[2], 'WZ_THIRD_NEED')):
            image()
            change(raw, lba, 0, bytes(SECTOR))
            blocked(f'missing history at {lba}', reason)
        image()
        change(raw, LBAS[2], 123, b'!')
        blocked('corrupt approval', 'WZ_FOLLOW_BAD')
        image()
        change(raw, STATE_B + 4, 0, before)
        blocked('HDD deployment started', 'WZ_HD_USED')
        image(bytes([before[0] ^ 1]) + before[1:])
        blocked('foreign bootstrap', 'WZ_HD_FOREIGN')
        # Drop four known nonzero signature bytes. Most bootstrap bytes
        # are already zero, so a gap there can be a complete record.
        image(journal=intent[:4] + bytes(4) + intent[8:])
        blocked('out-of-order journal', 'WZ_SWITCH_BAD')
        image(after)
        blocked('unauthorized switch', 'WZ_SWITCH_BAD')
        image(before[:452] + after[452:], intent)
        blocked('out-of-order MBR', 'WZ_SWITCH_BAD')
        image(after[:451] + before[451:], partial)
        blocked('two interrupted sectors', 'WZ_SWITCH_BAD')
        for offset in (52, 500, 504):
            image(journal=seal(intent[:offset] + bytes([intent[offset] ^ 1]) + intent[offset + 1:]))
            blocked(f'resealed wrong intent at byte {offset}', 'WZ_SWITCH_BAD')

        def other_blocked(program, key, reason, *details):
            with boot(exe, bios, work, shipped / LANGUAGES['en'] / CD, raw, builds(program, embedded=True)['en'][1],
                      program + ' after F1 intent', None, **{key: True}) as page:
                page(None, 'BLOCKED', load_catalog('en')[reason], *details, timeout=120)

        # Once the second OS exists, F7 already stops on occupied FAT
        # metadata. Isolate the L2 guard on a valid pre-F4 disk as well.
        _, switched, _, _ = fixture(work, 1, 1)
        write_fixture(raw, size, {**switched, THIRD * SECTOR: partial})
        for program, key in [('setup-switch', 'switch'), ('setup-target', 'second')]:
            other_blocked(program, key, 'WZ_HD_USED', f'0x{THIRD:08X}')
        image(journal=partial)
        other_blocked('setup-switch', 'switch', 'WZ_OCCUPIED')
        other_blocked('setup-target', 'second', 'WZ_HD_USED', f'0x{THIRD:08X}')
        other_blocked('setup-follow', 'follow', 'WZ_HD_USED')
        other_blocked('setup-pair', 'pair', 'WZ_HD_USED')
        with case('cancel at final prompt', 'de') as (page, ui):
            confirm(page, ui, resume=True)
            page('x', None)
        compare(before, partial)
        image()
        with case('cancel scan') as (page, ui):
            confirm(page, ui)
            page('y', 'SWITCH CHECK', ui['WZ_THIRD_SCAN'])
            page('esc', 'BLOCKED', ui['FR_CANCEL'])
        compare(before, bytes(SECTOR))
        for name, lba, offset, reason in [('first system', REFS[3].root + 24, 200, 'IP_CHANGED'),
                                          ('second system', REFS[1].first_unowned + 192, 200, 'IP_CHANGED'),
                                          ('approval', LBAS[2], 200, 'WZ_FOLLOW_BAD'),
                                          ('last byte', END[2], 511, 'WZ_USED')]:
            image()
            with case('late change to ' + name) as (page, ui):
                confirm(page, ui)
                change(raw, lba, offset, b'!')
                page('y', 'BLOCKED', ui[reason])
        return

    if scope == 'late':
        image()
        with case('changed approval during scan', minimum_reads=span) as (page, ui):
            confirm(page, ui)
            page('y', 'SWITCH CHECK', ui['WZ_THIRD_SCAN'])
            change(raw, LBAS[2], 123, b'!')
            page(None, 'BLOCKED', ui['WZ_FOLLOW_BAD'], timeout=900)
        return

    if scope in ('normal', 'recovery', 'journal'):
        cut = 451 if scope == 'recovery' else 0
        prior = intent if cut else partial if scope == 'journal' else bytes(SECTOR)
        if scope == 'journal':
            # Also demonstrate the opposite torn state, with no active primary.
            image(after[:451] + before[451:], intent)
            with case('no active primary') as (page, ui):
                review(page, ui, resume=True, cut=451)
        if continued:
            compare(before, bytes(SECTOR))
        else:
            image(after[:cut] + before[cut:], prior)
        writes = (0,) if cut else (THIRD, 0)
        with case(scope, 'en' if cut else 'de', writes=writes, minimum_reads=span) as (page, ui):
            confirm(page, ui, resume=any(prior), cut=cut)
            page(ui['WZ_TRIAL_KEY'].lower(), 'SWITCH CHECK', ui['WZ_THIRD_SCAN'])
            page(None, 'SWITCH DONE', ui['WZ_THIRD_ACTIVE'], ui['WZ_THIRD_STOP'], timeout=900)
        compare(after, intent)
        cold()
        return

    destination, fault = scope.split('-')
    lba = THIRD if destination == 'journal' else 0
    prior = partial if lba else intent
    image(journal=prior)
    with case(scope, writes=(lba,), fault=fault, minimum_reads=span) as (page, ui):
        confirm(page, ui, resume=True)
        page('y', 'SWITCH CHECK', ui['WZ_THIRD_SCAN'])
        page(None, 'BLOCKED', ui['WZ_SWITCH_IO'], timeout=900)
    # QEMU exposes the completed write even if the following flush fails.
    committed = fault == 'flush' and not lba
    compare(after if committed else before, intent if fault == 'flush' else prior)
    if committed:
        cold()
    else:
        with case('cold after ' + scope) as (page, ui):
            review(page, ui, resume=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    parser.add_argument('--kit', type=Path)
    cases = ('guards', 'normal', 'recovery', 'journal', 'late',
             'journal-write', 'journal-flush', 'mbr-write', 'mbr-flush')
    parser.add_argument('--case', default='all', choices=('all', *cases))
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=ROOT / 'build') as tmp:
        folder = Path(tmp)
        kit, shipped, _, _ = package(folder, builds('installer'))
        if options.kit and sha256(kit) != sha256(options.kit):
            raise ValueError('Installer package differs from the submitted kit')
        original = {p: sha256(p) for p in shipped.rglob('*') if p.is_file()}
        for scope in cases if options.case == 'all' else [options.case]:
            campaign(options.qemu, options.bios, folder, shipped, scope)
        if any(sha256(p) != h for p, h in original.items()):
            raise ValueError('A shipped file changed')
        print(f'{kit.name} {sha256(kit)} F1 {options.case} passed', flush=True)
