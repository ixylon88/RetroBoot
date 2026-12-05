"""Boot the packaged shared-volume formatter on an enrolled three-system disk."""
import argparse
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

from build_dos_guest import freedos, kernel_parts
from build_drive_view import FLOPPY as DRIVE_CHECK, package as drive_kit
from build_hdd import ROOT, SECTOR
from install_reference import DISK_ID, TARGET_SERIALS
from osr2_loader import dual_messages, menu_messages, shared_messages, three_messages
from rescue_text import load_catalog
from setup_toolchain import sha256
from test_drive_view import fixture
from test_fat_format_plan import builds, LANGUAGES
from test_fat_format_write import Reference, formatted_fat32
from test_install_media import boot, write_kit
from test_install_plan import TABLES
from test_install_target import sector_change
from test_installed_mbr import exchange
from test_menu import screen_rows
from test_osr2_hdd import store, writes
from test_three_hdd import BACKUP
from test_win98_p3 import P3

KIT, FLOPPY = 'RetroBoot-Datenlaufwerke.zip', 'datenlaufwerke.img'
END, READY, BLOCKED = ('RB SHARED DATA ' + s for s in ('END', 'READY', 'BLOCKED'))
L1, L1_LENGTH = 10474443, 1044162
L3 = Reference(32, 3, 11647188, 3967992, 11654970, 11654978,
               (11647189, 11647190, 11647195, 11647196, 11647220, 11651095, 11647194, 11647188), (), ())
ORDER = (10474444, 10474699, L1, *L3.order)


def expected_sectors():
    boot = bytearray(SECTOR)
    struct.pack_into('<3s8sHBHBHHBHHHII', boot, 0, b'\xeb\x3c\x90', b'RETROBT1',
                     512, 16, 1, 2, 512, 0, 0xf8, 255, 63, 255, L1, L1_LENGTH)
    struct.pack_into('<BBBI11s8s', boot, 36, 0x80, 0, 0x29, DISK_ID ^ L1, b'NO NAME    ', b'FAT16   ')
    boot[62:66], boot[510:] = b'\xcd\x18\xeb\xfe', b'\x55\xaa'
    fat = b'\xf8\xff\xff\xff'.ljust(SECTOR, b'\0')
    return {ORDER[0]: fat, ORDER[1]: fat, L1: bytes(boot), **formatted_fat32(L3, DISK_ID)}


def campaign(work, qemu, bios, shipped, build):
    nasm, _, kernel, _ = kernel_parts(work, ROOT / 'build/freedos-2046')
    disk, views, native95 = fixture(work, build, nasm, kernel)
    rescue = work / 'used-rescue.img'
    saved = rescue.read_bytes()
    store(disk, 0, views[2])
    expected = work / 'expected.raw'
    subprocess.run(['qemu-img', 'convert', '-f', 'raw', '-O', 'raw', disk, expected], check=True)
    formatted = expected_sectors()
    format_keys = (('SD_FORMAT', 'f'), ('SD_CONFIRM', 'ret'))

    def check(name, lang, markers, keys=(), wanted=(), *, backup=rescue, during=None, scans_both=False, **opts):
        ui = load_catalog(lang) | dual_messages(lang) | shared_messages(lang) | three_messages(lang)
        image = shipped / LANGUAGES[lang] / FLOPPY

        def swap(q, prompt):
            if prompt == ui['DU_REQUEST']:
                exchange(q, backup, False)
            if during and prompt == ui['SD_CONFIRM']:
                during(q)

        progress = ()
        if READY in markers or scans_both:
            # The CHS tracing ROM prints BIOS calls between the two volumes' progress lines.
            progress = (ui['SD_SCAN_L3'], ('25%', 2), ('50%', 2), ('75%', 2))
        boot(qemu, bios, work, name, disk, image, [ui.get(s, s) for s in markers],
             keys=[(ui['DU_REQUEST'], 'ret'), *((ui[k], key) for k, key in keys)],
             before_key=swap, hdd_sectors=len(wanted), serial=opts.pop('serial', TARGET_SERIALS[0]),
             timeout=240, progress=progress, **opts)
        writes(work, wanted)

    def compare():
        subprocess.run(['qemu-img', 'compare', '-q', '-f', 'raw', '-F', 'raw', disk, expected], check=True)

    check('cancel before preparation', 'de', [END], (('SD_FORMAT', 'f'), ('SD_CONFIRM', 'esc')))
    check('wrong external rescue', 'en', ['DU_BACKUP', BLOCKED], backup=build / 'installed-mbr.img')
    check('different ATA disk', 'de', ['FR_SOURCE_BAD', BLOCKED], serial=TARGET_SERIALS[1])
    check('rescue removed before confirmation', 'de', ['DU_BACKUP', BLOCKED], format_keys,
          during=lambda q: exchange(q, shipped / LANGUAGES['de'] / FLOPPY, False))
    for name, lba, offset, change, reason in (
            ('unknown EBR byte', TABLES[2], 31, b'!', 'IB_CHANGED'),
            ('changed P3 enrollment', BACKUP + 1, 54, b'!', 'TM_CHANGED'),
            ('foreign P3 system bytes', P3.root + 8, 6, b'!', 'TM_CHANGED'),
            ('foreign L1 header', L1, 37, b'!', 'SD_OCCUPIED'),
            ('L3 metadata without predecessor', L3.order[1], 0, formatted[L3.order[1]], 'SD_OCCUPIED')):
        with sector_change(disk, lba, offset, change) as inject:
            inject()
            check(name, 'en', [reason, BLOCKED])
    with sector_change(disk, 0, 0, native95) as inject:
        inject()
        check('native MBR without HDD menu', 'de', [BLOCKED])

    last = L3.start + L3.length - 1
    with sector_change(disk, last, 511, b'!') as inject:
        inject()
        check('last byte of L3 occupied before any L1 write', 'de',
              ['SD_OCCUPIED', f'LBA 0x{last:08X}', BLOCKED], format_keys, scans_both=True)
    compare()

    check('prepare L1 and L3', 'de', ['SD_READY', READY, END], format_keys, ORDER)
    for lba, block in formatted.items():
        store(expected, lba, block)
    compare()
    check('repeat with zero writes', 'en', [READY, END], format_keys)
    with sector_change(disk, L1 + 511, 0, b'SAVED   TXT') as inject:
        inject()
        check('used FAT16 root', 'en', ['SD_OCCUPIED', BLOCKED], format_keys)

    # Check the installed menu and the actual DOS drive namespace after preparation.
    probe_dir = work / 'drive-check'
    probe_dir.mkdir()
    _, probes = drive_kit(probe_dir)
    floppy = probes / LANGUAGES['de'] / DRIVE_CHECK
    ui = menu_messages('de') | three_messages('de')
    for prompt, key, slot in [('TM_LAST', 'd', 1), ('HM_LAST_D', 'w', 2), ('HM_LAST_W', '8', 3)]:
        boot(qemu, bios, work, f'boot P{slot} with hidden shares', disk, floppy, ['RB VIEW TEST END'],
             keys=[(ui[prompt], key), ('RB VIEW TEST SHELL', key)], boot_order='c',
             serial=TARGET_SERIALS[0], hdd_sectors=1)
        log = (work / 'debug.log').read_text(encoding='cp437').splitlines()
        screen = [s.rstrip() for s in screen_rows((work / 'vga.bin').read_bytes())]
        if (f'RB HDD MENU P{slot} HANDOFF' not in log or 'RB VIEW EXIT 0' not in log
                or f'RB DRIVE P{slot} PASS' not in screen):
            raise ValueError(f'Unexpected P{slot} handoff or mounted drive list')
        writes(work, [0])
    compare()

    # Simulate a stop after L1 and the first L3 metadata sector.
    for lba in ORDER[4:]:
        store(disk, lba, bytes(SECTOR))
    store(disk, 0, views[0])
    store(expected, 0, views[0])
    check('resume from P1 with CHS', 'en', [READY, END], format_keys, ORDER[4:],
          rom=build / 'int13-no-edd.rom')
    compare()
    if rescue.read_bytes() != saved:
        raise ValueError('The external rescue disk changed')


def run(qemu, bios):
    out = ROOT / 'build/shared-data'
    out.mkdir(exist_ok=True)
    controls = builds('shared-data')
    freedos(ROOT / 'build/freedos-2046')
    with tempfile.TemporaryDirectory(dir=out) as temp:
        work = Path(temp)
        members = {folder + '/' + FLOPPY: (controls[lang][0] / 'shared-data.img').read_bytes()
                   for lang, folder in LANGUAGES.items()}
        members['README.md'] = (ROOT / 'docs/SharedData.md').read_bytes()
        kit, shipped = write_kit(work, KIT, members)
        campaign(work, qemu, bios, shipped, controls['de'][0])
        kit.replace(out / KIT)
    print(f'{KIT} {sha256(out / KIT)}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    args = parser.parse_args()
    run(shutil.which(args.qemu) or args.qemu, args.bios)
