"""Install and restore the packaged HDD boot chain on disposable OSR2-layout disks."""
import argparse
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import zipfile

from build_hdd import ROOT, SECTOR, layout, write_fixture
from install_reference import TARGET_SERIALS
from osr2_loader import hdd_messages
from rescue_text import load_catalog
from setup_toolchain import LOCK, TOOLCHAIN, sha256
from test_fat_format_plan import LANGUAGES, builds
from test_install_media import boot, write_kit
from test_install_plan import TABLES
from test_install_target import sector_change
from test_installed_boot import ROOT_LBA, expected_record, fixture
from test_installed_mbr import DOS, FLOPPY as RESCUE_MEMBER, NATIVE, exchange

KIT, FLOPPY = 'RetroBoot-OSR2-Festplattenstart.zip', 'hdd-einbau.img'
END, BLOCKED = 'RB HDD INSTALL END', 'RB HDD INSTALL BLOCKED'
HANDOFF = 'RB HDD P2 HANDOFF'


def sector(path, lba, count=1):
    with path.open('rb') as image:
        image.seek(lba * SECTOR)
        return image.read(count * SECTOR)


def store(path, lba, data):
    with path.open('r+b', buffering=0) as image:
        image.seek(lba * SECTOR)
        image.write(data)


def writes(work, wanted):
    trace = (work / 'block.trace').read_text()
    actual = [(int(pos), int(size)) for pos, size in re.findall(
        r'blk_co_pwritev[^\n]*offset[ =]+(\d+)[, ]+bytes[ =]+(\d+)', trace)]
    if len(actual) != trace.count('blk_co_pwritev') or actual != [(lba * SECTOR, SECTOR) for lba in wanted]:
        raise ValueError(f'Physical write order differs: {actual}')


def campaign(work, qemu, bios, setup, rescue_template, language, build):
    ui = load_catalog(language) | hdd_messages(language)
    disk = fixture(work, freedos_loader=True)
    nasm = TOOLCHAIN / ('nasm-' + json.loads(LOCK.read_bytes())['nasm']['version']) / 'nasm'
    native = work / 'native.bin'
    subprocess.run([nasm, '-Werror', '-f', 'bin', ROOT / 'tests/format/native_mbr.asm', '-o', native], check=True)
    if native.stat().st_size != 440:
        raise ValueError('Wrong native boot-code width')
    store(disk, 0, native.read_bytes())
    original, proof = sector(disk, 0), expected_record(disk)
    rescue = work / 'used-rescue.img'
    bound = rescue_template[:-2 * SECTOR] + original + proof
    rescue.write_bytes(bound)
    small = work / 'extra.raw'
    write_fixture(small, disk.stat().st_size, {})
    _, admin, _ = layout(True)
    first, length = admin['start_lba'], admin['sectors']
    spf, spc = (admin['fat'][k] for k in ('sectors_per_fat', 'sectors_per_cluster'))
    root = first + 1 + 2 * spf
    data = root + 32
    saved_lba = data + 4 * spc
    setup_bytes = setup.read_bytes()
    source = struct.unpack_from('<H', setup_bytes, 19)[0]
    vbr = setup_bytes[-SECTOR:]
    stage = (build / 'osr2-stage2.bin').read_bytes()
    boot_count = struct.unpack_from('<H', vbr, 70)[0]
    stage_sectors = [i // SECTOR for i in range(0, len(stage), SECTOR) if any(stage[i:i + SECTOR])]
    static = [first + 1, first + 1 + spf, root, *range(data, data + boot_count),
              *(data + 5 * spc + i for i in stage_sectors), first]
    if len(static) != 2880 - source:
        raise ValueError('Unexpected private release size')
    lbas = [saved_lba, saved_lba + 1, *static]
    expected = [original, proof, *(sector(setup, source + i) for i in range(len(static)))]
    code = (build / 'restore-stage1.bin').read_bytes()[:436] + struct.pack('<I', first)
    active = code + original[440:]
    request, insert, confirm = (ui['HD_REQUEST'], 'ret'), (ui['HD_RETURN'], 'i'), (ui['HD_CONFIRM'], '2')
    rollback, undo = (ui['HD_ROLLBACK'], 'r'), (ui['HD_UNDO'], '2')
    start = (ui['HD_START'], 'ret')

    def case(name, result, keys=(), *, medium=setup, backup=rescue, install_disk=setup,
             wanted=(), at=None, mutate=None, **kwargs):
        def swap(q, prompt):
            if prompt == request[0]:
                exchange(q, backup, False)
            if prompt == insert[0]:
                exchange(q, install_disk, False)
            if prompt == at:
                q.call('stop')
                mutate(q)
                q.call('cont')
        boot(qemu, bios, work, f'{language} {name}', disk, medium, result, keys=keys, before_key=swap,
             serial=kwargs.pop('serial', TARGET_SERIALS[0]), hdd_sectors=len(wanted), timeout=90, **kwargs)
        writes(work, wanted)
        return (work / 'debug.log').read_text(encoding='cp437').splitlines()

    def blocked(name, reason, keys, **kwargs):
        case(name, [ui[reason], BLOCKED], keys, **kwargs)

    def os_boot(name, floppy, keys, path, **kwargs):
        log = case(name, [DOS], keys, medium=floppy, **kwargs)
        markers = ('RB HDD PASS', HANDOFF, 'RB SAVED MBR HANDOFF', NATIVE, DOS)
        if [line for line in log if line in markers] != [*path, DOS]:
            raise ValueError(f'{name}: wrong loader or disk route')

    os_boot('native baseline', None, (), [NATIVE])
    if language == 'de':
        case('cancel before rescue', [END], [(request[0], 'esc')])
        case('cancel installation', [END], [request, insert, (confirm[0], 'esc')])
        fresh = work / 'fresh.img'
        fresh.write_bytes(rescue_template)
        blocked('unused rescue', 'HD_BACKUP', [request], backup=fresh)
        blocked('wrong ATA serial', 'FR_SOURCE_BAD', [request], serial=TARGET_SERIALS[1])
        blocked('second HDD', 'IM_ISOLATE', [request], extra=small)
        blocked('rescue still inserted', 'HD_SOURCE', [request, insert], install_disk=rescue)
        with sector_change(disk, 0, 440, b'x') as change:
            change()
            blocked('foreign disk signature', 'IP_DISK', [request])
        for name, lba, offset, replacement, why in (
                ('foreign bootstrap', 0, 280, b'x', 'HD_FOREIGN'),
                ('changed EBR', TABLES[-1], 43, b'x', 'IB_CHANGED'),
                ('missing system file', ROOT_LBA + 16, 0, b'\xe5', 'IB_FILES')):
            with sector_change(disk, lba, offset, replacement) as change:
                change()
                blocked(name, why, [request])
        for name, lba, value in (('foreign data in last L2 sector', first + length - 1, b'\x01'),
                                 ('foreign FAT', first + 1, b'x'), ('out-of-order VBR', first, vbr),
                                 ('partial saved MBR', saved_lba, original[:32])):
            with sector_change(disk, lba, 0, value) as change:
                change()
                blocked(name, 'HD_OCCUPIED', [request, insert, confirm])
        corrupt = work / 'corrupt.img'
        corrupt.write_bytes(setup_bytes)
        with sector_change(corrupt, source + 3, 100, bytes([sector(corrupt, source + 3)[100] ^ 1])) as change:
            change()
            blocked('changed release sector', 'HD_SOURCE', [request, insert, confirm], install_disk=corrupt)
        with sector_change(disk, 0, 280, b'x') as change:
            blocked('MBR changed at final key', 'HD_FOREIGN', [request, insert, confirm],
                    at=confirm[0], mutate=lambda q: change())
    # A repeatably bootable independent OS validates the complete BIOS handoff.
    rom = build / 'int13-no-edd.rom' if language == 'en' else None
    case('install', [ui['HD_DONE'], END], [request, insert, confirm], wanted=[*lbas, 0], rom=rom)
    if sector(disk, 0) != active or any(sector(disk, lba) != value for lba, value in zip(lbas, expected, strict=True)):
        raise ValueError('Unexpected installed MBR or volume')
    if sector(disk, data + 5 * spc, (len(stage) + 511) // 512)[:len(stage)] != stage:
        raise ValueError('Different installed stage 2')
    os_boot('cold HDD boot', None, [start], ['RB HDD PASS', HANDOFF], rom=rom)
    os_boot('external rescue after activation', rescue, [(ui['MR_START'], 'ret')], ['RB SAVED MBR HANDOFF', NATIVE])
    if language == 'de':
        case('cancel menu', ['RB HDD P2 END'], [(start[0], 'esc')], medium=None)
        case('cancel rollback', [END], [request, rollback, (undo[0], 'esc')])
        with sector_change(disk, saved_lba + 1, 0, b'x') as change:
            change()
            case('damaged internal reference', [ui['MR_MEDIUM'], 'RB HDD P2 BLOCKED'], medium=None)
        with sector_change(disk, TABLES[-1], 43, b'x') as change:
            case('disk changes at HDD menu', [ui['IB_CHANGED'], 'RB HDD P2 BLOCKED'], [start],
                 medium=None, at=start[0], mutate=lambda q: change())
        blocked('wrong floppy at rollback', 'HD_BACKUP', [request, rollback, undo],
                at=undo[0], mutate=lambda q: exchange(q, setup, False))
    # External restore is independent of the on-disk copy, including its boot sector.
    with sector_change(disk, first, 0, b'\0') as change:
        change()
        case('rollback with damaged L2', [ui['HD_UNDONE'], END], [request, rollback, undo], wanted=[0])
    if sector(disk, 0) != original:
        raise ValueError('Restoration differs from the original 512 bytes')
    os_boot('native cold boot after restore', None, (), [NATIVE])
    if language == 'de':
        for name, leading, trailing in (('activation', active, original), ('rollback', original, active)):
            store(disk, 0, leading[:213] + trailing[213:])
            case('interrupted MBR ' + name, [ui['HD_INTERRUPTED'], ui['HD_UNDONE'], END],
                 [request, rollback, undo], wanted=[0])
            if sector(disk, 0) != original:
                raise ValueError('Interrupted MBR rollback differs from original')
        case('reactivate existing volume', [ui['HD_DONE'], END], [request, insert, confirm], wanted=[0])
        case('restore again', [ui['HD_UNDONE'], END], [request, rollback, undo], wanted=[0])
        prefix = len(lbas) // 2
        for lba in lbas[prefix:]:
            store(disk, lba, bytes(SECTOR))
        case('resume staged prefix', [ui['HD_DONE'], END], [request, insert, confirm], wanted=[*lbas[prefix:], 0])
        os_boot('resumed HDD boot', None, [start], ['RB HDD PASS', HANDOFF])
    if rescue.read_bytes() != bound or setup.read_bytes() != setup_bytes:
        raise ValueError('Installer or rescue medium was modified')


def run(qemu, bios, rescue_kit=None):
    out = ROOT / 'build/osr2-hdd'
    out.mkdir(exist_ok=True)
    controls = builds('osr2-install')
    with tempfile.TemporaryDirectory(dir=out) as temporary:
        work = Path(temporary)
        members = {f'{folder}/{FLOPPY}': (controls[lang][0] / 'osr2-install.img').read_bytes()
                   for lang, folder in LANGUAGES.items()}
        members['README.md'] = (ROOT / 'docs/InstalledHdd.md').read_bytes()
        kit, shipped = write_kit(work, KIT, members)
        for lang, folder in LANGUAGES.items():
            build = controls[lang][0]
            if rescue_kit:
                with zipfile.ZipFile(rescue_kit) as archive:
                    template = archive.read(f'{folder}/{RESCUE_MEMBER}')
            else:
                template = (build / 'installed-mbr.img').read_bytes()
            isolated = work / lang
            isolated.mkdir()
            campaign(isolated, qemu, bios, shipped / folder / FLOPPY, template, lang, build)
        kit.replace(out / KIT)
    print(f'{KIT} {sha256(out / KIT)}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    parser.add_argument('--rescue-kit', type=Path, help='use the previously released rescue floppy')
    args = parser.parse_args()
    run(shutil.which(args.qemu) or args.qemu, args.bios, args.rescue_kit)
