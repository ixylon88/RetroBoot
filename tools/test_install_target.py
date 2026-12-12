"""Build the isolated OSR2 setup target with the guest formatter and visibility writer."""
import argparse
from contextlib import contextmanager
from pathlib import Path
import shutil
import subprocess
import tempfile

from build_dos_guest import freedos, kernel_parts
from build_hdd import ROOT, SECTOR, write_fixture
from install_reference import DISK_ID, TARGET_SERIALS, media_states
from package_mbr_recovery import set_fixture_identity
from prepare_fat_format import ticketed_floppy
from rescue_text import load_catalog
from retroboot_layout import load_plan
from setup_toolchain import sha256
from test_dos_countdown import compare
from test_fat_format_plan import GEOMETRY, LANGUAGES, builds
from test_fat_format_review import paired_floppy
from test_fat_format_write import FAT32, formatted_fat32
from test_install_media import boot, probe_floppy, write_kit
from test_install_view import BACKUP, CHANGES, SYSTEM, reference_pair

KIT = 'RetroBoot-OSR2-Setupziel.zip'
DISK, CONTROL, DOS = 'OSR2-Setupziel.vdi', 'startfreigabe.img', 'zieltest.img'
UUIDS = ('52421201-d413-4b6c-a402-000011111111', '52421202-d413-4b6c-a402-000022222222')


def prepare(qemu, bios, work):
    raw, extents, _ = reference_pair(work, UUIDS, TARGET_SERIALS)
    target, backup = work / SYSTEM, work / BACKUP
    size = raw.stat().st_size
    plan = load_plan(ROOT / 'profiles/rb-8g-chs255.json')
    ui = load_catalog('en')

    def enrolled(stem):
        path = builds(stem)['en'][0] / (stem + '.img')
        return paired_floppy(path.read_bytes(), TARGET_SERIALS, size // SECTOR)

    formatter, view = work / 'format.img', work / 'view.img'
    with raw.open('rb') as original:
        formatter.write_bytes(ticketed_floppy(enrolled('fat32-format'), plan, original, 2, *GEOMETRY[1:]))
    view.write_bytes(enrolled('install-target-view'))

    def paired(name, floppy, lines, **options):
        boot(qemu, bios, work, name, target, floppy, lines, extra=backup,
             serial=TARGET_SERIALS[0], extra_serial=TARGET_SERIALS[1], timeout=120, **options)

    paired('unformatted target', view, [ui['IT_FOREIGN'], 'RB INSTALL VIEW BLOCKED'])
    paired('format P2', formatter, ['RB FAT32 FORMAT PASS', 'RB FAT32 END'], hdd_sectors=len(FAT32.order),
           keys=[(ui['FW32_FORMAT'], 'f'), (ui['FW_CONFIRM'], '2')])
    # Independent FAT/BPB oracle and partition byte list. Compare the entire
    # disk after each guest writer, including every byte outside its write set.
    expected = work / 'expected.raw'
    for lba, sector in formatted_fat32(FAT32, DISK_ID).items():
        extents[lba * SECTOR] = sector
    write_fixture(expected, size, extents)
    compare(target, expected)
    paired('isolate formatted P2', view, ['RB INSTALL VIEW APPLY PASS', 'RB INSTALL VIEW END'], hdd_sectors=3,
           keys=[(ui['IV_APPLY'], 'a'), (ui['FW_CONFIRM'], '2')])
    with expected.open('r+b') as image:
        for _, lba, offset, before, after in CHANGES:
            image.seek(lba * SECTOR + offset)
            if image.read(1) != bytes([before]):
                raise ValueError('Visibility oracle disagrees with the original table')
            image.seek(-1, 1)
            image.write(bytes([after]))
    compare(target, expected)
    published = work / DISK
    subprocess.run(['qemu-img', 'convert', '-f', 'vdi', '-O', 'vdi', target, published], check=True)
    set_fixture_identity(published, UUIDS[0], size // SECTOR, heads=GEOMETRY[1])
    compare(published, expected)
    paired('undo view', view, ['RB INSTALL VIEW RESTORE PASS', 'RB INSTALL VIEW END'], hdd_sectors=3,
           keys=[(ui['IV_RESTORE'], 'r'), (ui['FW_CONFIRM'], '2')])
    paired('undo format', formatter, ['RB FAT32 RESTORE PASS', 'RB FAT32 END'], hdd_sectors=len(FAT32.order),
           keys=[(ui['FW_RESTORE'], 'r'), (ui['FW_CONFIRM'], '2')])
    compare(target, raw)
    compare(backup, raw)
    return published, expected


def handoff_media(work):
    """Build the same P2 drive probe and writable handoff floppy for both installation orders."""
    cache = ROOT / 'build/freedos-2046'
    freedos(cache)
    nasm, loader, kernel, members = kernel_parts(work, cache)
    controls = builds('install-target')
    for lang, folder in LANGUAGES.items():
        members[f'{folder}/{CONTROL}'] = (controls[lang][0] / 'install-target.img').read_bytes()
        members[f'{folder}/{DOS}'] = probe_floppy(work, nasm, loader, kernel, lang,
                                                   volume_serial=DISK_ID ^ FAT32.start)
    return members


def package(qemu, bios, work):
    disk, expected = prepare(qemu, bios, work)
    members = handoff_media(work)
    members[DISK] = disk.read_bytes()
    members['README.md'] = (ROOT / 'docs/InstallationTarget.md').read_bytes()
    kit, shipped = write_kit(work, KIT, members)
    return kit, shipped, expected


@contextmanager
def sector_change(path, lba, offset, replacement):
    """Inject a change when requested, then restore the disposable raw reference."""
    with path.open('r+b', buffering=0) as image:
        position = lba * SECTOR + offset
        image.seek(position)
        saved = image.read(len(replacement))
        if len(saved) != len(replacement) or saved == replacement:
            raise ValueError('Fault does not alter the intended bytes')

        def change():
            image.seek(position)
            image.write(replacement)

        try:
            yield change
        finally:
            image.seek(position)
            image.write(saved)


def campaign(qemu, bios, work, shipped, expected, lang):
    ui = load_catalog(lang)
    directory = shipped / LANGUAGES[lang]
    disk = shipped / DISK
    control = work / CONTROL
    original = (directory / CONTROL).read_bytes()
    control.write_bytes(original)
    initial, armed = media_states(formatted=True)
    if original[-2 * SECTOR:] != initial * 2:
        raise ValueError('Unbound formatted-target control')
    keys = [(ui['IM_OFFER'], 'h'), (ui['IM_CONFIRM'], '2')]

    def test(name, target, floppy, lines, **options):
        boot(qemu, bios, work, lang + ' ' + name, target, floppy, lines,
             serial=options.pop('serial', TARGET_SERIALS[0]), timeout=120, **options)

    test('extra hard disk', disk, control, [ui['IM_BIOS_COUNT'] + ' 2', 'RB MEDIA BLOCKED'], extra=work / BACKUP)
    test('wrong disk identity', disk, control, [ui['FR_SOURCE_BAD'], 'RB MEDIA BLOCKED'], serial=TARGET_SERIALS[1])
    test('cancel', disk, control, ['RB MEDIA END'], keys=[keys[0], (ui['IM_CONFIRM'], 'esc')], readonly=False)
    if lang == 'de':
        # Last bytes of the first FAT, second FAT and root cluster catch scans
        # that verify only the start of each structure.
        for lba, offset, value in [(FAT32.start, 0, bytes(SECTOR)), (FAT32.start + 7, 488, b'!'),
                                   (FAT32.start + 6, 67, b'!'), (FAT32.order[5] - 1, 511, b'!'),
                                   (FAT32.root - 1, 511, b'!'), (FAT32.first_unowned - 1, 511, b'!')]:
            with sector_change(expected, lba, offset, value) as change:
                change()
                test(f'changed metadata at {lba}', expected, control,
                     [ui['IT_FOREIGN'], 'RB MEDIA BLOCKED'], readonly=False)

        with sector_change(expected, FAT32.root, 0, b'FILE') as change:
            def before(q, prompt):
                if prompt == ui['IM_CONFIRM']:
                    q.call('stop')
                    change()
                    q.call('cont')
            test('root changed at confirmation', expected, control, [ui['IT_FOREIGN'], 'RB MEDIA BLOCKED'],
                 keys=keys, readonly=False, before_key=before)

        file_entry = b'EXISTINGTXT' + bytes([0x20])
        for name, lba, offset, value in [('foreign DOS serial', FAT32.start, 67, b'!'),
                                         ('DOS sees a file', FAT32.root, 0, file_entry)]:
            with sector_change(expected, lba, offset, value) as change:
                change()
                test(name, expected, directory / DOS, [ui['IT_DOS_BAD'], 'RB SETUP TARGET BLOCKED'])
        mixed = work / 'other-phase.img'
        mixed.write_bytes(original[:-SECTOR] + media_states()[1])
        test('phase from unformatted kit', disk, mixed, [ui['IM_STATE'], 'RB MEDIA BLOCKED'])
    if control.read_bytes() != original:
        raise ValueError('A refusal or cancellation modified the handoff state')
    test('grant handoff', disk, control, [ui['IT_READY'], 'RB MEDIA HANDOFF ARMED', 'RB MEDIA END'],
         keys=keys, readonly=False, phase_write=True, secondary_readback=[0x7f] * 8)
    if control.read_bytes() != original[:-SECTOR] + armed:
        raise ValueError('Unexpected phase-sector content')
    test('DOS drive check', disk, directory / DOS, [ui['IT_DOS_OK'], 'RB SETUP TARGET PASS'])
    test('cold return', disk, control, ['RB MEDIA HANDOFF PENDING', ui['IT_READY'], 'RB MEDIA END'])
    if lang == 'de':
        with sector_change(expected, FAT32.root, 0, b'FILE') as change:
            change()
            test('changed target after handoff', expected, control,
                 ['RB MEDIA HANDOFF PENDING', ui['IT_FOREIGN'], 'RB MEDIA BLOCKED'])
    compare(disk, expected)


def run(qemu, bios):
    output = ROOT / 'build/install-target'
    output.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as folder:
        work = Path(folder)
        kit, shipped, expected = package(qemu, bios, work)
        for lang in LANGUAGES:
            campaign(qemu, bios, work, shipped, expected, lang)
        kit.replace(output / KIT)
    print(f'{KIT} {sha256(output / KIT)}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    args = parser.parse_args()
    run(shutil.which(args.qemu) or args.qemu, args.bios)
