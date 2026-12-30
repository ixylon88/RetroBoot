"""Execute the packaged DOS command on each HDD boot profile and test its verdicts."""
import argparse
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

from build_dos_guest import freedos, kernel_parts
from build_drive_view import FLOPPY, KIT, OUT, catalog, package
from build_hdd import ROOT
from install_reference import DISK_ID, TARGET_SERIALS
from osr2_loader import menu_messages, three_messages
from setup_toolchain import sha256
from test_fat_format_plan import LANGUAGES, builds
from test_fat_format_write import formatted_fat32
from test_install_media import boot
from test_menu import screen_rows
from test_osr2_hdd import sector, store
from test_three_hdd import changes, p3_record
from test_win98_p3 import P3, dual_disk
from test_win98_setup import populated_p3
from test_dual_hdd import SAVED, new_volume, old_volume, p1_record
from test_dos_p1 import dos_setup_fixture


def fixture(work, build, nasm, kernel, *, p1_kernel=None, archived=False):
    output = work / 'drive-shell.com'
    subprocess.run([nasm, '-Werror', '-f', 'bin', ROOT / 'tests/format/drive_view_shell.asm', '-o', output], check=True)
    shell = output.read_bytes()
    disk, rescue, _ = dual_disk(work, build, disk_id=DISK_ID, shell=shell)
    saved = rescue.read_bytes()
    original, proof = saved[-1024:-512], saved[-512:]
    if p1_kernel is not None:
        dos_setup_fixture(work, disk, nasm, p1_kernel, shell=shell)
        store(disk, SAVED + 2, p1_record(disk, original, proof))
    if archived:
        legacy = (build / 'osr2-stage2.bin').read_bytes()
        old = old_volume((build / 'osr2-install.img').read_bytes(), legacy)
        dual = new_volume(old, legacy, (build / 'dual-menu-stage2.bin').read_bytes(),
                          original, proof, sector(disk, SAVED + 2))
        for lba, block in dual.items():
            store(disk, lba, block)
    menu95 = sector(disk, 0)
    setup = bytearray(original)
    setup[462], setup[466], setup[478], setup[482] = 0, 0x1b, 0x80, 0x0b
    store(disk, 0, setup)
    for lba, block in formatted_fat32(P3, DISK_ID).items():
        store(disk, lba, block)
    # Exercise native setup's independent FAT32 size/serial on P3.
    vbr = bytearray(sector(disk, P3.start))
    struct.pack_into('<I', vbr, 32, P3.length - 8)
    store(disk, P3.start, vbr)
    for lba, block in populated_p3(work, disk, nasm, kernel, shell=shell).items():
        store(disk, lba, block)
    p3 = p3_record(disk, original, setup, proof, kernel)
    for lba, block in changes(disk, (build / 'three-menu-stage2.bin').read_bytes(), setup, p3, archived).items():
        store(disk, lba, block)
    dos = bytearray(menu95)
    dos[446], dos[450], dos[462], dos[466] = 0x80, 6, 0, 0x1b
    return disk, (dos, menu95, menu95[:440] + setup[440:]), original


def campaign(work, qemu, bios, shipped, controls):
    nasm, _, kernel, _ = kernel_parts(work, ROOT / 'build/freedos-2046')
    disk, views, native95 = fixture(work, controls['de'][0], nasm, kernel)
    menu = menu_messages('de') | three_messages('de')
    prompts = [menu[k] for k in ('HM_LAST_D', 'HM_LAST_W', 'TM_LAST')]

    def check(lang, primary, arg, code, expected, *, override=None, marker=None):
        diskette = shipped / LANGUAGES[lang] / FLOPPY
        # Preselect the same entry that Enter will boot. Any guest write to
        # either medium, including a redundant view switch, fails this test.
        store(disk, 0, views[primary - 1] if override is None else override)
        keys = [] if override is not None else [(prompts[primary - 1], 'ret')]
        name = f'{lang} P{primary} argument {arg}'
        boot(qemu, bios, work, name, disk, diskette, ['RB VIEW TEST END'],
             keys=[*keys, ('RB VIEW TEST SHELL', arg)], serial=TARGET_SERIALS[0], readonly=False, boot_order='c')
        screen = [s.rstrip() for s in screen_rows((work / 'vga.bin').read_bytes())]
        transcript = (work / 'debug.log').read_text(encoding='cp437').splitlines()
        handoff = f'RB HDD MENU P{primary} HANDOFF' if override is None else 'RB NATIVE MBR PASS'
        if handoff not in transcript or f'RB VIEW EXIT {code}' not in transcript:
            raise ValueError(f'{name}: unexpected boot path or DOS exit status\n' + '\n'.join(screen))
        # A completed CR/LF leaves a row below the end marker even after scrolling.
        if 'RB VIEW TEST END' not in screen[:-1]:
            raise ValueError(f'{name}: incomplete DOS screen at test end\n' + '\n'.join(screen))
        verdicts = [s for s in screen if s.startswith('RB DRIVE ')]
        if verdicts != ([marker] if marker else []) or any(line not in screen for line in expected):
            raise ValueError(f'{name}: unexpected DOS screen\n' + '\n'.join(screen))

    for lang in LANGUAGES:
        messages = catalog(lang)
        for number, key in enumerate(('d', 'w', '8'), start=1):
            label = f"P{number} (FAT{16 if number == 1 else 32})"
            check(lang, number, key, 0, [messages['expected'] + label, messages['boot'] + 'C:', 'C: ' + label],
                  marker=f'RB DRIVE P{number} PASS')
    check('de', 2, 'd', 1, ['C: P2 (FAT32)'], marker='RB DRIVE FAIL')
    check('en', 1, 'x', 2, [catalog('en')['usage']])
    check('de', 1, 'l', 0, ['C: P1 (FAT16)'], marker='RB DRIVE P1 PASS')
    check('en', 2, 'r', 0, ['D: ' + catalog('en')['optical']], marker='RB DRIVE P2 PASS')
    check('de', 1, 'u', 2, ['D: ' + catalog('de')['error'] + '0x0001'], marker='RB DRIVE UNVERIFIED')
    # Let DOS enumerate a genuinely exposed second primary without the menu
    # repairing the deliberately altered view. This must report a mismatch.
    exposed = bytearray(native95)
    exposed[450] = 6
    check('en', 2, 'w', 1, ['C: P2 (FAT32)', 'D: P1 (FAT16)'], override=exposed, marker='RB DRIVE FAIL')


def run(qemu, bios):
    OUT.mkdir(parents=True, exist_ok=True)
    controls = builds('three-menu-install')
    freedos(ROOT / 'build/freedos-2046')
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        work = Path(tmp)
        kit, shipped = package(work)
        campaign(work, qemu, bios, shipped, controls)
        kit.replace(OUT / KIT)
    print(f'{KIT} {sha256(OUT / KIT)}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    args = parser.parse_args()
    run(shutil.which(args.qemu) or args.qemu, args.bios)
