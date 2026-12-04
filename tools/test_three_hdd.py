"""Boot the shipped three-system HDD menu on all three populated primaries."""
import argparse
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import zipfile
import zlib

from build_dos_guest import freedos, kernel_parts
from build_hdd import ROOT, SECTOR, directory_entry, inspect_stage2, write_fixture
from install_reference import DISK_ID, TARGET_SERIALS
from osr2_loader import dual_messages, menu_messages, three_messages
from rescue_text import load_catalog
from setup_toolchain import sha256
from test_dos_p1 import P1, P2
from test_dual_hdd import DATA, DOS_HANDOFF, FAT1, FAT2, MENU_BLOCKED, ROOT_LBA, SAVED, SPC, WIN_HANDOFF
from test_dual_hdd import new_volume, old_volume
from test_fat_format_plan import LANGUAGES, builds
from test_fat_format_write import formatted_fat32
from test_install_media import boot, write_kit
from test_install_plan import TABLES
from test_install_target import sector_change
from test_installed_boot import io_sector
from test_installed_mbr import NATIVE, exchange
from test_osr2_hdd import sector, store, writes
from test_win98_p3 import P3, dual_disk
from test_win98_setup import populated_p3

KIT, FLOPPY = 'RetroBoot-Dreiermenue.zip', 'dreiermenue.img'
END, BLOCKED, READY = 'RB THREE MENU END', 'RB THREE MENU BLOCKED', 'RB THREE MENU READY'
RESTORED, HANDOFF98, DOS98 = 'RB THREE MENU NATIVE', 'RB HDD MENU P3 HANDOFF', 'RB P3 DOS PASS'
INSTALL, RESTORE = (('TM_INSTALL', 'i'), ('TM_CONFIRM', '3')), (('TM_REMOVE', 'r'), ('TM_UNDO', '3'))
BACKUP, STAGE = DATA + 61 * SPC, DATA + 62 * SPC


def p3_record(disk, original, native, proof, kernel):
    def fold(hashes, lba, block):
        for i, part in enumerate((block[:508], block[508:])):
            hashes[i] = zlib.crc32(struct.pack('<III', hashes[i], lba, zlib.crc32(part)))

    hashes = [0, 0]
    for n in (0, 1, 2, 6, 7, 8):
        block = bytearray(sector(disk, P3.start + n))
        if n in (1, 7):
            block[488:496] = bytes(8)
        elif n in (0, 6):
            block[65] = 0
        fold(hashes, P3.start + n, block)
    first = P3.root + sector(disk, P3.start)[13]  # IO.SYS starts in fixture cluster 3.
    for n in range(0, len(kernel), SECTOR):
        fold(hashes, first + n // SECTOR, kernel[n:n + SECTOR].ljust(SECTOR, b'\0'))
    record = bytearray(SECTOR)
    record[:8], record[8:12] = b'RB98P001', proof[508:]
    struct.pack_into('<III', record, 12, *hashes, len(kernel))
    hashes[:] = [0, 0]
    for lba in TABLES:
        fold(hashes, lba, sector(disk, lba) if lba else original)
    struct.pack_into('<III', record, 24, *hashes, zlib.crc32(native))
    struct.pack_into('<I', record, 508, zlib.crc32(record[:508]))
    return bytes(record)


def changes(disk, stage, native, proof, archived):
    sectors = {BACKUP: native, BACKUP + 1: proof}
    for n in range(0, len(stage), SECTOR):
        sectors[STAGE + n // SECTOR] = stage[n:n + SECTOR].ljust(SECTOR, b'\0')
    fat = bytearray(sector(disk, FAT1))
    count = (len(stage) + SPC * SECTOR - 1) // (SPC * SECTOR)
    struct.pack_into('<H', fat, 2 * 63, 0xffff)
    for n in range(count):
        struct.pack_into('<H', fat, 2 * (64 + n), 0xffff if n + 1 == count else 65 + n)
    sectors[FAT1] = sectors[FAT2] = fat
    root = bytearray(sector(disk, ROOT_LBA))
    slot = 128 if archived else 96
    root[slot:slot + 32] = b'RBDUAL  BIN' + root[75:96]
    root[slot + 32:slot + 64] = directory_entry(b'RB98SAVEBIN', 63, 1024)
    root[64:96] = directory_entry(b'RBSTG2  BIN', 64, len(stage))
    sectors[ROOT_LBA] = root
    return {lba: bytes(data) for lba, data in sectors.items() if sector(disk, lba) != data}


def released_stage(kit, lang, build):
    if kit is None:
        return (build / 'dual-menu-stage2.bin').read_bytes()
    # Both shipped dual installers contain the sealed stage in consecutive
    # cache sectors. Boot the actual bytes from the earlier distribution.
    with zipfile.ZipFile(kit) as archive:
        image = archive.read(LANGUAGES[lang] + '/festplattenmenue.img')
    start, = struct.unpack_from('<H', image, 19)
    offset, = (i for i in range(start * SECTOR, len(image), SECTOR) if image[i:i + 6] == b'\xeb\x1eRBS2')
    length, = struct.unpack_from('<I', image, offset + 8)
    stage = image[offset:offset + length]
    inspect_stage2(stage)
    if zlib.crc32(stage[32:]) != struct.unpack_from('<I', stage, 12)[0]:
        raise ValueError('Invalid stage in the previous dual-menu kit')
    return stage


def campaign(work, qemu, bios, floppies, lang, build, legacy, nasm, kernel, full, previous_stage):
    disk, rescue, _ = dual_disk(work, legacy, disk_id=DISK_ID, menu_stage=previous_stage)
    rescue_bytes = rescue.read_bytes()
    original, p2 = rescue_bytes[-1024:-512], rescue_bytes[-512:]
    menu95 = sector(disk, 0)
    native = bytearray(original)
    native[462], native[466], native[478], native[482] = 0, 0x1b, 0x80, 0x0b
    native[380:386] = b'W98 M1'
    native[440:446] = bytes(6)  # Setup replaced both code and signature.
    menu98 = menu95[:440] + native[440:]
    menu_dos = bytearray(menu95)
    menu_dos[446], menu_dos[450], menu_dos[462], menu_dos[466] = 0x80, 6, 0, 0x1b
    views = {'d': menu_dos, 'w': menu95, '8': menu98}
    prompts = {'d': 'HM_LAST_D', 'w': 'HM_LAST_W', '8': 'TM_LAST'}
    markers = {'d': (DOS_HANDOFF, P1), 'w': (WIN_HANDOFF, P2), '8': (HANDOFF98, DOS98)}
    ui = load_catalog(lang) | dual_messages(lang) | menu_messages(lang) | three_messages(lang)

    def control(name, lines, keys=(), *, wanted=(), backup=rescue, during=None, **opts):
        def swap(q, prompt):
            if prompt == ui['DU_REQUEST']:
                exchange(q, backup, False)
            if during and prompt == ui[during[0]]:
                q.call('stop')
                during[1](q)
                q.call('cont')
        boot(qemu, bios, work, name, disk, floppies[lang], [ui.get(x, x) for x in lines],
             keys=[(ui['DU_REQUEST'], 'ret'), *((ui[k], v) for k, v in keys)], before_key=swap,
             hdd_sectors=len(wanted), serial=opts.pop('serial', TARGET_SERIALS[0]), timeout=45, **opts)
        writes(work, wanted)

    def check_chain(sequence):
        log = (work / 'debug.log').read_text(encoding='cp437').splitlines()
        known = {NATIVE, *(item for pair in markers.values() for item in pair)}
        if [line for line in log if line in known] != list(sequence):
            raise ValueError(f'Unexpected boot path, expected {sequence}')

    def native_boot(name):
        boot(qemu, bios, work, name, disk, None, [DOS98], serial=TARGET_SERIALS[0])
        check_chain((NATIVE, DOS98))

    if full:
        # Upgrade an existing menu with an archived first-generation stage.
        old_stage = (legacy / 'osr2-stage2.bin').read_bytes()
        old = old_volume((legacy / 'osr2-install.img').read_bytes(), old_stage)
        dual = new_volume(old, old_stage, previous_stage, original,
                          p2, sector(disk, SAVED + 2))
        for lba, block in dual.items():
            store(disk, lba, block)
        control('reject two-entry view before Windows 98 enrollment', ['TM_VIEW', BLOCKED])
    store(disk, 0, native)
    for lba, block in formatted_fat32(P3, DISK_ID).items():
        store(disk, lba, block)
    if full:
        control('reject prepared, empty P3', ['TM_VOLUME', BLOCKED], [('TM_INSTALL', 'i')])
        # Independently formatted but in-bounds volume with different clusters
        # and fewer BPB sectors than the partition table extent.
        vbr = bytearray(sector(disk, P3.start))
        vbr[13] *= 2
        struct.pack_into('<I', vbr, 32, P3.length - 8)
        store(disk, P3.start, vbr)
        store(disk, P3.start + 7, bytes(SECTOR))
    for lba, block in populated_p3(work, disk, nasm, kernel).items():
        store(disk, lba, block)
    native_boot('native P3 before install')
    desired = changes(disk, (build / 'three-menu-stage2.bin').read_bytes(), native,
                      p3_record(disk, original, native, p2, kernel), full)
    base = {lba: sector(disk, lba) for lba in desired}
    expected = work / 'expected.raw'
    subprocess.run(['qemu-img', 'convert', '-f', 'raw', '-O', 'raw', disk, expected], check=True)

    def compare(mbr):
        store(expected, 0, mbr)
        subprocess.run(['qemu-img', 'compare', '-q', '-f', 'raw', '-F', 'raw', disk, expected], check=True)

    def pick(current, key, target, *, blocked=None, **opts):
        changed = not blocked and current != target
        expected_lines = [ui.get(blocked, blocked), MENU_BLOCKED] if blocked else [markers[target][1]]
        boot(qemu, bios, work, f'HDD {current} -> {key}', disk, None, expected_lines,
             keys=[(ui[prompts[current]], key)], serial=TARGET_SERIALS[0], hdd_sectors=int(changed), **opts)
        writes(work, [0] if changed else [])
        check_chain(() if blocked else markers[target])
        if sector(disk, 0) != views[current if blocked else target]:
            raise ValueError('Unexpected live partition map after HDD boot')

    if full:
        control('cancel at final consent', [END], [('TM_INSTALL', 'i'), ('TM_CONFIRM', 'esc')])
        control('unused rescue', ['DU_BACKUP', BLOCKED], backup=build / 'installed-mbr.img')
        control('changed rescue', ['DU_BACKUP', BLOCKED], INSTALL,
                during=('TM_CONFIRM', lambda q: exchange(q, floppies[lang], False)))
        control('wrong disk identity', ['FR_SOURCE_BAD', BLOCKED], serial=TARGET_SERIALS[1])
        extra = work / 'other.raw'
        write_fixture(extra, disk.stat().st_size, {})
        control('another fixed disk', ['IM_ISOLATE', BLOCKED], extra=extra)
        with sector_change(disk, STAGE + 2, 12, b'foreign') as inject:
            inject()
            control('occupied new chain', ['HM_VOLUME', BLOCKED], INSTALL)
        with sector_change(disk, STAGE, 0, desired[STAGE]) as inject:
            inject()
            control('nonconsecutive staged sectors', ['HM_VOLUME', BLOCKED], INSTALL)
        with sector_change(disk, FAT2, 2 * 64, b'\xff\xff') as inject:
            inject()
            control('new chain already allocated in FAT mirror', ['HM_VOLUME', BLOCKED], INSTALL)
        with sector_change(disk, P3.root, 0, b'INVALID SYS') as inject:
            inject()
            control('missing IO.SYS', ['TM_FILES', BLOCKED], [('TM_INSTALL', 'i')])
        with sector_change(disk, P3.root + sector(disk, P3.start)[13], 6, b'!') as inject:
            control('P3 changed after consent', ['TM_CHANGED', BLOCKED], INSTALL,
                    during=('TM_CONFIRM', lambda q: inject()))
        compare(native)

    control('install three-system menu', [READY, END], INSTALL, wanted=[*desired, 0])
    for lba, data in desired.items():
        store(expected, lba, data)
    compare(menu98)
    pick('8', 'ret', '8')
    pick('8', 'd', 'd')
    pick('d', 'ret', 'd')
    pick('d', 'w', 'w')
    pick('w', 'ret', 'w')
    pick('w', '8', '8')
    if full:
        control('idempotent install', [READY, END], INSTALL)
        with sector_change(disk, P3.start + 1, 488, b'newhints') as inject:
            inject()
            pick('8', '8', '8')
        with sector_change(disk, P3.start, 65, b'\x01') as inject:
            inject()
            pick('8', '8', '8')
        pick('8', 'w', 'w')
        pick('w', 'd', 'd', rom=build / 'int13-no-edd.rom')
        pick('d', '8', '8', rom=build / 'int13-no-edd.rom')
        boot(qemu, bios, work, 'cancel installed menu', disk, None, ['RB HDD MENU END'],
             keys=[(ui['TM_LAST'], 'esc')], serial=TARGET_SERIALS[0])
        with sector_change(disk, io_sector(0), 2, b'!') as inject:
            inject()
            pick('8', 'w', 'w', blocked='IB_CHANGED')
            pick('8', 'd', 'd')
            pick('d', '8', '8')
        with sector_change(disk, BACKUP + 1, 37, b'!') as inject:
            inject()
            pick('8', '8', '8', blocked='TM_CHANGED')
            pick('8', 'w', 'w')
        with sector_change(disk, P3.root, 1, b'!') as inject:
            inject()
            pick('w', '8', '8', blocked='TM_FILES')
        with sector_change(disk, TABLES[1], 40, b'!') as inject:
            inject()
            pick('w', '8', '8', blocked='IP_CHANGED')
        compare(menu95)
    control('restore exact native P3', [RESTORED, END], RESTORE, wanted=[0])
    compare(native)
    native_boot('restored native P3 boot')
    if full:
        order = list(desired)
        for cut in (1, len(order) // 2, len(order) - 1):
            for i, lba in enumerate(order):
                store(disk, lba, desired[lba] if i < cut else base[lba])
            store(disk, 0, native)
            native_boot('native boot during incomplete staging')
            control('resume interrupted staging', [READY, END], INSTALL, wanted=[*order[cut:], 0])
            compare(menu98)
        store(disk, 0, menu98[:57] + native[57:])
        control('recover torn MBR publication', [RESTORED, END], RESTORE, wanted=[0])
        compare(native)
    if rescue.read_bytes() != rescue_bytes:
        raise ValueError('External rescue changed')


def run(qemu, bios, previous_kit):
    out = ROOT / 'build/three-hdd-menu'
    out.mkdir(exist_ok=True)
    controls = builds('three-menu-install')
    cache = ROOT / 'build/freedos-2046'
    freedos(cache)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        nasm, _, kernel, _ = kernel_parts(work, cache)
        members = {folder + '/' + FLOPPY: (controls[lang][0] / 'three-menu-install.img').read_bytes()
                   for lang, folder in LANGUAGES.items()}
        members['README.md'] = (ROOT / 'docs/ThreeHddMenu.md').read_bytes()
        kit, shipped = write_kit(work, KIT, members)
        floppies = {lang: shipped / folder / FLOPPY for lang, folder in LANGUAGES.items()}
        for lang, older in [('de', 'en'), ('en', 'de')]:
            case = work / lang
            case.mkdir()
            campaign(case, qemu, bios, floppies, lang, controls[lang][0], controls[older][0],
                     nasm, kernel, full=lang == 'de', previous_stage=released_stage(previous_kit, older, controls[older][0]))
        kit.replace(out / KIT)
    print(f'{KIT} {sha256(out / KIT)}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    parser.add_argument('--previous-kit', type=Path, help='Earlier RetroBoot-Festplattenmenue.zip')
    args = parser.parse_args()
    run(shutil.which(args.qemu) or args.qemu, args.bios, args.previous_kit)
