"""Check the read-only warning on real HDD menu boots with synthetic evidence."""
import argparse
from pathlib import Path
import tempfile

from build_hdd import ROOT, SECTOR, write_fixture
from rescue_text import load_catalog
from test_fat_format_plan import LANGUAGES, builds
from test_install_plan import SYSTEMS
from test_installer import boot
from test_installer_changes import data_sector, edit, expected, volume
from test_installer_hdd import SAVED, installation
from test_installer_pair import deployed_pair
from test_installer_restart import REFS, change
from test_installer_trio import A, deployed_trio, three_systems


def verify(rows, ui, original, current, slot, profile, identity, revision=1, *, counter='1/1', missing=False):
    """Check both columns against the independently generated disk fixture."""
    fields = [ui['WZ_DIFF_SAVED'], f'P{slot}', *SYSTEMS[profile - 1].split(), 'ID', f'0x{identity:016X}',
              ui['WZ_DRAFT_REV'], str(revision)]
    if rows[6].split() != fields or rows[2][71:74] != counter:
        raise ValueError(f'Wrong installation or counter: {rows[6]} / {rows[2]}')
    old, new = expected(original, slot), expected(current, slot)
    for row, indices in ((9, [1]), (10, [0]), (11, [2, 3]), (14, [4]), (15, [5]), (16, [6])):
        unavailable = missing and row >= 11
        before = [f'0x{old[n]:08X}' if n < 4 else str(old[n]) for n in indices]
        after = ['-' if unavailable else f'0x{new[n]:08X}' if n < 4 else str(new[n]) for n in indices]
        if (rows[row][26:50].split() != before or rows[row][52:].split() != after
                or rows[row][50] != ('!' if not unavailable and before != after else ' ')):
            raise ValueError(f'Wrong evidence on P{slot}: {rows[row]!r}, expected {before} / {after}')


def campaign(work, options):
    menus = [builds(name + '-stage2', embedded=True) for name in ('setup', 'setup-pair', 'setup-trio')]
    raw = work / 'menu.raw'
    for lang in LANGUAGES:
        ui = load_catalog(lang)
        yes = ui['WZ_TRIAL_KEY'].lower()
        build = menus[0][lang][0]

        def case(count, name, image):
            write_fixture(raw, size, image)
            return boot(options.qemu, options.bios, work, None, raw, menus[count - 1][lang][1],
                        f'{lang} HDD warning, {name}', None)

        def warning(page, key=None, *, multiple=False, missing=False):
            return page(key, 'BLOCKED', ui['WZ_HD_HOLD'], ui['READ_ONLY'], ui['WZ_DIFF_HELP'],
                        ui['WZ_DIFF_FILES'], ui['WZ_DIFF_CURRENT'],
                        ui['WZ_DIFF_UNVERIFIED' if missing else 'WZ_DIFF_CHANGED'],
                        ui['WZ_DIFF_KEYS' if multiple else 'WZ_PREP_EXIT'], timeout=120)

        def stop(page):
            for key in ('ret', '1', yes):
                page(key, None)
            page('esc', 'HDD STOP', ui['WZ_DIFF_STOP'])

        for slot, gen, serial in [(1, 2, 0x5D9B9C0F), (2, 3, None)]:
            size, _, _, _, ready, steps = installation(work, build, slot, gen, serial=serial, legacy=slot == 1)
            disk = {**ready, **{lba * SECTOR: value for lba, value in steps}}
            changed = edit(disk, data_sector(slot), 2)
            with case(1, f'single P{slot}', changed) as page:
                verify(warning(page), ui, disk, changed, slot, slot, 0x0000000200010001 if slot == 1 else 1, gen - 1)
                stop(page)

        size, _, _, disk, _ = deployed_pair(work, build, 2, 3, 2, None, pair_only=True)
        changed = edit(disk, REFS[3].root, 0, b'X')
        with case(2, 'missing file in second copy of same profile', changed) as page:
            verify(warning(page, missing=True), ui, disk, changed, 3, 2, 2, missing=True)
            stop(page)

        changed = volume(disk, 2, 67)
        with case(2, 'changed serial on hidden primary', changed) as page:
            verify(warning(page, missing=True), ui, disk, changed, 2, 2, 1, missing=True)
            stop(page)

        size, _, _, disk, _, _ = deployed_trio(work, build, three_systems(2, 2))
        upgrade = edit(volume(disk, 2, 430), data_sector(2), 0, b'WIN98')
        changed = edit(upgrade, data_sector(1), 0)
        with case(3, 'two changed systems in approval order', changed) as page:
            for key, slot, count in [(None, 1, '1/2'), ('tab', 2, '2/2'), ('tab', 1, '1/2')]:
                verify(warning(page, key, multiple=True), ui, disk, changed, slot, slot, slot + 1, counter=count)
            stop(page)

        with case(3, 'drift before switch confirmation', disk) as page:
            page(None, 'TRIO MENU', timeout=120)
            page('1', 'TRIO MENU')
            page('ret', 'TRIO CONFIRM')
            changed = edit(disk, data_sector(3), 0)
            change(raw, data_sector(3), 0, changed[data_sector(3) * SECTOR])
            verify(warning(page, yes), ui, disk, changed, 3, 3, 1)
            stop(page)

        for lba in (SAVED + 1, A):
            with case(3, f'untrusted history at {lba}', edit(upgrade, lba, 8)) as page:
                rows = page(None, 'BLOCKED', ui['WZ_HD_HOLD'], ui['WZ_PREP_EXIT'], timeout=120)
                if rows[7].strip() != ui['WZ_HD_HOLD'] or ui['WZ_DIFF_SAVED'] in rows[6]:
                    raise ValueError('Untrusted approval shown as evidence')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    with tempfile.TemporaryDirectory(dir=ROOT / 'build') as folder:
        campaign(Path(folder), parser.parse_args())
    print('HDD warning checks passed for both languages')
