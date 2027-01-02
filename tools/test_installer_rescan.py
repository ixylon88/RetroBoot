"""Exercise the sealed R program on both installer CDs with writable fixture disks."""
import argparse
from pathlib import Path
import tempfile

from build_hdd import ROOT, SECTOR, write_fixture
from config_records import seal
from rescue_text import load_catalog
from test_fat_format_plan import LANGUAGES, builds
from test_install_plan import TABLES
from test_installer import CD, boot, package
from test_installer_changes import data_sector, edit, shared_headers, volume
from test_installer_hdd import SAVED, installation
from test_installer_pair import deployed_pair
from test_installer_restart import REFS, change
from test_installer_trio import B, PREPARED, deployed_trio, three_systems
from test_installer_warning import verify


def campaign(work, options):
    programs = builds('setup-rescan', embedded=True)
    _, shipped, _, _ = package(work, builds('installer'))
    raw = work / 'rescan.raw'
    for lang, folder in LANGUAGES.items():
        ui = load_catalog(lang)
        build, program = programs[lang]
        medium = shipped / folder / CD

        def case(name, image, **kwargs):
            write_fixture(raw, size, image)
            return boot(options.qemu, options.bios, work, medium, raw, program, lang + ' rescan ' + name,
                        None, rescan=True, **kwargs)

        def entry(page, key=None, *, foreign=False, state='RESCAN_MATCH', multiple=False):
            return page(key, 'RESCAN ENTRY', ui['WZ_RESCAN_TITLE'], ui['READ_ONLY'], ui['WZ_' + state],
                        ui['WZ_RESCAN_FOREIGN' if foreign else 'WZ_RESCAN_MBR'],
                        ui['WZ_RESCAN_KEYS' if multiple else 'WZ_RESCAN_RETRY'],
                        ui['WZ_RESCAN_HEADERS'], timeout=120)

        def stopped(page, reason, key=None, *extra):
            rows = page(key, 'RESCAN STOP', ui['WZ_RESCAN_' + reason], ui['READ_ONLY'],
                        ui['WZ_RESCAN_RETRY'], *extra, timeout=120)
            if ui['WZ_DIFF_SAVED'] in rows[6] or any(row.strip() for row in rows[8:19]):
                raise ValueError('Untrusted or stale evidence visible after failed scan')

        size, _, _, _, ready, steps = installation(work, build, 1, serial=0x5D9B9C0F, legacy=True)
        disk = {**ready, **{lba * SECTOR: value for lba, value in steps}}
        lost = edit(disk, 0, 0, bytes(440))
        with case('lost bootstrap only', lost) as page:
            page(None, 'RESCAN BEGIN', ui['WZ_CANCEL'])
            stopped(page, 'CANCELLED', 'esc')
            rows = entry(page, 'r', foreign=True)
            verify(rows, ui, disk, lost, 1, 1, 0x0000000200010001)
            for key in ('ret', '1', '3', ui['WZ_TRIAL_KEY'].lower(), 'f6', 'tab'):
                page(key, None)
            changed = edit(lost, data_sector(1), 0)
            change(raw, data_sector(1), 0, changed[data_sector(1) * SECTOR])
            rows = entry(page, 'r', foreign=True, state='DIFF_CHANGED')
            verify(rows, ui, disk, changed, 1, 1, 0x0000000200010001)
            change(raw, SAVED + 1, 7, b'0')
            stopped(page, 'HISTORY', 'r')

        size, _, _, disk, views = deployed_pair(work, build, 2, 3, 2, None, pair_only=True)
        changed = edit({**disk, 0: views[0]}, REFS[3].root, 0, b'X')
        with case('same profile, hidden file missing', changed) as page:
            verify(entry(page, multiple=True), ui, disk, changed, 2, 2, 1, counter='1/2')
            rows = entry(page, 'tab', multiple=True, state='DIFF_UNVERIFIED')
            verify(rows, ui, disk, changed, 3, 2, 2, counter='2/2', missing=True)
        with case('mixed switch', {**disk, 0: views[0][:467] + views[1][467:]}) as page:
            stopped(page, 'SWITCH')

        order = three_systems(2, 2)
        size, _, _, disk, _, journal = deployed_trio(work, build, order)
        disk, l1, l3 = shared_headers(disk)
        upgrade = edit(volume(disk, 2, 430), data_sector(2), 0, b'WIN98')
        changed = edit(upgrade, 0, 0, bytes(440))
        with case('external change, repeat, shared data', changed, minimum_reads=1000) as page:
            for i, (slot, profile) in enumerate(order, 1):
                rows = entry(page, 'tab' if i > 1 else None, foreign=True, multiple=True,
                             state='DIFF_CHANGED' if slot == 2 else 'RESCAN_MATCH')
                verify(rows, ui, disk, changed, slot, profile, i, counter=f'{i}/3')
                if any(ui['WZ_RESCAN_BASE'] not in rows[n] for n in (21, 22)):
                    raise ValueError('Unexpected saved shared baseline')
            verify(entry(page, 'tab', foreign=True, multiple=True), ui, disk, changed, 3, 3, 1, counter='1/3')
            for lba, offset in ((l1, 39), (l3, 65)):
                change(raw, lba, offset, bytes([changed[lba * SECTOR][offset] ^ 1]))
            rows = entry(page, 'r', foreign=True, multiple=True)
            if ui['WZ_RESCAN_CHANGED'] not in rows[21] or ui['WZ_RESCAN_SAME'] not in rows[22]:
                raise ValueError('L1 reformat or L3 status byte misclassified')
            change(raw, l3, 510, bytes(2))
            rows = entry(page, 'r', foreign=True, multiple=True)
            if ui['WZ_RESCAN_CHANGED'] not in rows[21] or ui['WZ_RESCAN_INVALID'] not in rows[22]:
                raise ValueError('Lost first shared observation or invalid L3')
        with case('cancel and retry', disk) as page:
            page(None, 'RESCAN BEGIN', ui['WZ_CANCEL'])
            stopped(page, 'CANCELLED', 'esc')
            verify(entry(page, 'r', multiple=True), ui, disk, disk, 3, 3, 1, counter='1/3')

        forged = edit(disk, SAVED + 1, 7, b'2')
        forged[(SAVED + 1) * SECTOR] = seal(forged[(SAVED + 1) * SECTOR])
        with case('resealed lower count', forged) as page:
            stopped(page, 'HISTORY')
        with case('changed partition', edit(disk, TABLES[1], 458)) as page:
            stopped(page, 'LAYOUT', None, ui['WZ_RESCAN_EXTENT'])
        prepared = journal(2, PREPARED, 2, 0)
        interrupted = {**disk, **{(B + n) * SECTOR: prepared[n * SECTOR:(n + 1) * SECTOR] for n in range(3)}}
        with case('interrupted journal', interrupted) as page:
            stopped(page, 'SWITCH')
        with case('wrong disk', disk, serials=('WRONG',)) as page:
            stopped(page, 'DEVICE')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    with tempfile.TemporaryDirectory(dir=ROOT / 'build') as folder:
        campaign(Path(folder), parser.parse_args())
    print('Read-only CD rescan checks passed for both languages')
