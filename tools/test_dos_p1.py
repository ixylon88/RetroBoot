"""Prepare P1 through the distributed floppies and cold-boot both native DOS fixtures."""
import argparse
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import zipfile

from build_dos_guest import boot_floppy, freedos, kernel_parts
from build_hdd import ROOT, SECTOR, directory_entry, write_fixture
from install_reference import DISK_ID, TARGET_SERIALS
from osr2_loader import dual_messages
from rescue_text import load_catalog
from setup_toolchain import sha256
from test_fat_format_plan import LANGUAGES, builds
from test_fat_format_write import FAT16, FAT32, formatted_fat16
from test_install_media import boot, write_kit
from test_install_plan import TABLES
from test_install_target import CONTROL, DISK, DOS, handoff_media, prepare, sector_change
from test_installed_boot import expected_record, fixture, io_sector
from test_installed_mbr import DOS as P2, FLOPPY as RESCUE_MEMBER, HANDOFF, NATIVE, exchange
from test_osr2_hdd import sector, store, writes

KIT, FLOPPY = 'RetroBoot-DOS-P1.zip', 'dos-p1.img'
END, BLOCKED, P1 = 'RB DOS P1 END', 'RB DOS P1 BLOCKED', 'RB P1 DOS PASS'
FAT1, MARKER, FAT2, VBR = FAT16.order
PROJECT_MARKER = b'RB occupied sector'.ljust(SECTOR, b'\0')
P1_DATA = FAT16.first_unowned
P1_SERIAL = DISK_ID ^ VBR
TEST_DOS_SERIAL = 0x62201001
SCAN_TIMEOUT = 360  # Full 1.6 GB BIOS scan under software emulation.


def build_shell(work, nasm, serial, *, floppy=False):
    out = work / 'p1-shell.com'
    flags = ['-DRB_FLOPPY_SHELL=1'] if floppy else []
    subprocess.run([nasm, '-Werror', '-f', 'bin', '-DRB_DOS_P1=1', f'-DRB_TARGET_SERIAL={serial}',
                    *flags, ROOT / 'tests/format/installed_guest.asm', '-o', out], check=True)
    return out.read_bytes()


def dos_setup_fixture(work, disk, nasm, kernel, *, shell=None):
    """Install an independently bootable FAT16 fixture on P1 only."""
    loader_bin = work / 'p1-loader.bin'
    subprocess.run([nasm, '-DISFAT16', '-f', 'bin', 'boot.asm', '-o', loader_bin], cwd=work, check=True)
    loader = bytearray(loader_bin.read_bytes())
    if loader[0x1f1:0x1fc] != b'KERNEL  SYS' or loader[510:] != b'\x55\xaa':
        raise ValueError('Unexpected FAT16 loader')
    loader[0x1f1:0x1fc] = b'IO      SYS'
    loader[3:62] = sector(disk, VBR)[3:62]
    struct.pack_into('<I', loader, 39, TEST_DOS_SERIAL)  # Original DOS setup may choose a new serial.
    root, fat = bytearray(SECTOR), bytearray(sector(disk, FAT1))
    cluster_bytes = 64 * SECTOR
    cluster = 2
    if shell is None:
        shell = build_shell(work, nasm, TEST_DOS_SERIAL)
    files = [(b'IO      SYS', kernel), (b'MSDOS   SYS', b'DOS system fixture\r\n'),
             (b'FDCONFIGSYS', b'SHELL=C:\\COMMAND.COM\r\n'),
             (b'COMMAND COM', shell)]
    for index, (name, data) in enumerate(files):
        count = (len(data) + cluster_bytes - 1) // cluster_bytes
        root[index * 32:(index + 1) * 32] = directory_entry(name, cluster, len(data))
        for i in range(count):
            n = cluster + i
            struct.pack_into('<H', fat, 2 * n, 0xffff if i + 1 == count else n + 1)
            store(disk, P1_DATA + (n - 2) * 64, data[cluster_bytes * i:cluster_bytes * (i + 1)])
        cluster += count
    for lba, data in ((FAT1, fat), (FAT2, fat), (FAT16.root, root), (VBR, loader)):
        store(disk, lba, data)


def p1_metadata():
    metadata = formatted_fat16(FAT16)
    vbr = bytearray(metadata[VBR])
    struct.pack_into('<I', vbr, 39, P1_SERIAL)
    metadata[VBR] = bytes(vbr)
    return metadata


def dos_view(original):
    active = bytearray(original)
    active[446], active[450], active[462], active[466] = 0x80, 6, 0, 0x1b
    return bytes(active)


def dos_guest(work):
    cache = ROOT / 'build/freedos-2046'
    freedos(cache)
    nasm, floppy_boot, kernel, _ = kernel_parts(work, cache)
    probe = work / 'test-drive.img'
    probe.write_bytes(boot_floppy(floppy_boot, {b'KERNEL  SYS': kernel, b'FDCONFIGSYS': b'SHELL=A:\\PROBE.COM\r\n',
                                              b'PROBE   COM': build_shell(work, nasm, P1_SERIAL, floppy=True)}))
    return nasm, kernel, probe


def after_dos(disk, active, original, ui, check, chs, handoff):
    """Release P2 for setup, then return to the original DOS boot sector."""
    choose = (ui['DU_ENROLLED'], 'w')
    release = [choose, (ui['DU_P2_CONFIRM'], '2')]
    undo = [choose, (ui['DU_P2_UNDO'], '1')]
    ready = [ui['DU_P2_READY'], END]
    restored = [ui['DU_READY'], END]
    check('cancel P2 release', [ui['DU_P2_SCOPE'], END], [choose, (release[-1][0], 'esc')])
    for name, lba, pos, value, reason in (
            ('foreign bootstrap after DOS', 0, 100, bytes([active[100] ^ 1]), 'DU_FIRST_DISK'),
            ('foreign EBR after DOS', TABLES[-1], 40, b'x', 'DU_FIRST_DISK'),
            ('missing DOS shell', FAT16.root, 96, b'\xe5', 'DU_FILES'),
            ('mismatched DOS FATs', FAT2, 4, bytes(2), 'DU_FILES')):
        with sector_change(disk, lba, pos, value) as change:
            change()
            check(name, [ui[reason], BLOCKED], [choose])
    for name, lba, pos, value, reason in (
            ('kernel', P1_DATA, 500, bytes([sector(disk, P1_DATA)[500] ^ 1]), 'IP_CHANGED'),
            ('MBR', 0, 0, original, 'IP_CHANGED'),
            ('P2 backup VBR', FAT32.start + 6, 67, b'!', 'IT_FOREIGN')):
        with sector_change(disk, lba, pos, value) as change:
            check(name + ' changed before release', [ui[reason], BLOCKED], release, change=change)

    check('release P2', ready, release, wanted=[0], rom=chs)
    if sector(disk, 0) != original:
        raise ValueError('Released P2 differs from the original setup MBR')
    handoff()
    with sector_change(disk, FAT32.root, 0, b'FILE') as change:
        change()
        check('stop after P2 setup has begun', [ui['IT_FOREIGN'], BLOCKED], [choose])
    check('cancel return to P1', [ui['DU_P2_SCOPE'], END], [choose, (undo[-1][0], 'esc')])
    check('restore P1', restored, undo, wanted=[0], rom=chs)
    if sector(disk, 0) != active:
        raise ValueError('Return to DOS changed the P1 MBR')

    # A torn write can only finish in its original direction.
    store(disk, 0, original[:451] + active[451:])
    check('reject reversal to P1', [END], [choose, (release[-1][0], '1')])
    check('finish interrupted P2 release', ready, release, wanted=[0], rom=chs)
    if sector(disk, 0) != original:
        raise ValueError('Interrupted P2 release was not completed')
    store(disk, 0, active[:128] + original[128:])
    check('reject reversal to P2', [END], [choose, (undo[-1][0], '2')])
    check('finish interrupted return', restored, undo, wanted=[0], rom=chs)
    if sector(disk, 0) != active:
        raise ValueError('Interrupted return to DOS was not completed')


def first_install(work, qemu, bios, selector, target, language, build, guest):
    """Use a fresh copy of the released setup disk, before any P2 enrolment."""
    nasm, kernel, probe = guest
    ui = load_catalog(language) | dual_messages(language)
    disk = work / 'first.raw'
    subprocess.run(['qemu-img', 'convert', '-f', 'vdi', '-O', 'raw', target, disk], check=True)
    original = sector(disk, 0)
    active = (build / 'dos-p1-mbr.bin').read_bytes() + dos_view(original)[440:]
    chs = build / 'int13-no-edd.rom' if language == 'en' else None
    choose = (ui['DU_ENROLLED'], 'd')
    confirm = (ui['DU_FIRST_CONFIRM'], '1')
    metadata = p1_metadata()

    def check(name, expected, keys=(choose,), *, wanted=(), change=None, **options):
        def before_key(q, prompt):
            if change and prompt == keys[-1][0]:
                q.call('stop')
                change()
                q.call('cont')

        boot(qemu, bios, work, f'{language} DOS first {name}', disk, selector, expected,
             serial=options.pop('serial', TARGET_SERIALS[0]), keys=keys, hdd_sectors=len(wanted),
             before_key=before_key, timeout=SCAN_TIMEOUT if wanted else 35, **options)
        writes(work, wanted)

    check('cancel', [ui['DU_FIRST_SCOPE'], END], [choose, (confirm[0], 'esc')])
    if language == 'de':
        check('wrong identity', [ui['FR_SOURCE_BAD'], BLOCKED], serial=TARGET_SERIALS[1])
        check('second disk', [ui['IM_ISOLATE'], BLOCKED], extra=target)
        for name, lba, pos, value, reason in (
                ('foreign bootstrap', 0, 100, b'x', 'DU_FIRST_DISK'),
                ('foreign EBR', TABLES[1], 40, b'x', 'DU_FIRST_DISK'),
                ('changed P2 root', FAT32.root, 0, b'FILE', 'IT_FOREIGN'),
                ('existing P1 VBR', VBR, 0, b'x', 'DU_OCCUPIED'),
                ('early bootstrap', 0, 0, active[:128], 'DU_OCCUPIED'),
                ('early MBR switch', 0, 0, active[:451], 'DU_OCCUPIED'),
                ('out-of-order MBR', 0, 0, active[:446] + original[446:466] + active[466:], 'DU_FIRST_DISK')):
            with sector_change(disk, lba, pos, value) as change:
                change()
                check(name, [ui[reason], BLOCKED])
        with sector_change(disk, FAT32.root, 0, b'FILE') as change:
            check('changed after review', [ui['IT_FOREIGN'], BLOCKED], [choose, confirm], change=change)
    else:
        # Resume after the first two sector writes, on the CHS-only route.
        store(disk, FAT1, metadata[FAT1])
        store(disk, MARKER, metadata[MARKER])

    pending = FAT16.order if language == 'de' else FAT16.order[2:]
    check('prepare P1', [ui['DU_FIRST_READY'], END], [choose, confirm], wanted=[*pending, 0], rom=chs)
    if sector(disk, 0) != active or any(sector(disk, lba) != data for lba, data in metadata.items()):
        raise ValueError('DOS-first MBR or FAT16 image differs from the reference')
    boot(qemu, bios, work, language + ' DOS first drive check', disk, probe, [P1],
         serial=TARGET_SERIALS[0])
    if language == 'de':
        with sector_change(disk, VBR, 0, bytes(SECTOR)) as change:
            check('late loss of VBR', [ui['DU_OCCUPIED'], BLOCKED], [choose, confirm], change=change)
        store(disk, 0, active[:451] + original[451:])
        check('resume interrupted MBR', [ui['DU_FIRST_READY'], END], [choose, confirm], wanted=[0])
        if sector(disk, 0) != active:
            raise ValueError('Interrupted DOS-first MBR was not completed')
    with sector_change(disk, FAT16.root, 0, b'USER    TXT') as change:
        change()
        check('protect files on retry', [ui['DU_OCCUPIED'], BLOCKED], [choose, confirm])

    # Real MS-DOS 6.22 Setup can leave the bootstrap in place. No replacement
    # MBR, boot floppy or L2 menu is available for this first cold boot.
    def cold_boot(name, expected):
        boot(qemu, bios, work, f'{language} DOS first {name}', disk, None, [expected],
             serial=TARGET_SERIALS[0], rom=chs)

    cold_boot('pending setup', 'RB P1 ERR')
    check('P2 requires installed DOS', [ui['DU_VOLUME'], BLOCKED], [(ui['DU_ENROLLED'], 'w')])
    dos_setup_fixture(work, disk, nasm, kernel)
    cold_boot('installed P1 from hard disk', P1)
    check('protect installed DOS', [ui['DU_OCCUPIED'], BLOCKED])
    if language == 'de':
        for name, lba, offset, data in (
                ('inactive P1', 0, 446, b'\x00'),
                ('wrong P1 location', 0, 454, b'\x40'),
                ('visible P2', 0, 466, b'\x0b'),
                ('visible P3', 0, 482, b'\x0b'),
                ('mismatched hidden sectors', VBR, 28, bytes(4)),
                ('missing boot signature', VBR, 510, bytes(2))):
            with sector_change(disk, lba, offset, data) as change:
                change()
                cold_boot(name, 'RB P1 ERR')

    def handoff():
        boot(qemu, bios, work, language + ' P2 drive check', disk, selector.parent / DOS,
             [ui['IT_DOS_OK'], 'RB SETUP TARGET PASS'], serial=TARGET_SERIALS[0])
        control = work / CONTROL
        shutil.copyfile(selector.parent / CONTROL, control)
        boot(qemu, bios, work, language + ' P2 handoff', disk, control,
             [ui['IT_READY'], 'RB MEDIA HANDOFF ARMED', 'RB MEDIA END'],
             serial=TARGET_SERIALS[0], keys=[(ui['IM_OFFER'], 'h'), (ui['IM_CONFIRM'], '2')],
             readonly=False, phase_write=True, secondary_readback=[0x7f] * 8, timeout=120)

    after_dos(disk, active, original, ui, check, chs, handoff)
    cold_boot('DOS after P2 release and return', P1)


def campaign(work, qemu, bios, selector, template, language, build, guest):
    nasm, kernel, probe = guest
    ui = load_catalog(language) | dual_messages(language)
    disk = fixture(work, freedos_loader=True)
    native = work / 'native.bin'
    subprocess.run([nasm, '-Werror', '-DRB_DUAL_PRIMARY=1', '-f', 'bin',
                    ROOT / 'tests/format/native_mbr.asm', '-o', native], check=True)
    if native.stat().st_size != 440:
        raise ValueError('Wrong native bootstrap size')
    store(disk, 0, native.read_bytes())
    store(disk, MARKER, PROJECT_MARKER)
    original = sector(disk, 0)
    active = dos_view(original)
    rescue = work / 'rescue.img'
    bound = template[:-2 * SECTOR] + original + expected_record(disk)
    rescue.write_bytes(bound)
    selector_data = selector.read_bytes()
    request, choose = (ui['DU_ENROLLED'], 'ret'), (ui['DU_DOS'], 'd')
    prepare = [request, choose, (ui['DU_CONFIRM'], '1')]
    select = [request, choose, (ui['DU_RESELECT'], '1')]
    undo = [request, (ui['DU_WINDOWS'], 'w'), (ui['DU_UNDO'], '2')]
    chs = build / 'int13-no-edd.rom' if language == 'en' else None

    def case(name, expected, keys=(), *, wanted=(), medium=selector, backup=rescue,
             at=None, change=None, **opts):
        def swap(q, prompt):
            if prompt == request[0]:
                exchange(q, backup, False)
            if prompt == at:
                q.call('stop')
                change(q)
                q.call('cont')
        boot(qemu, bios, work, f'{language} {name}', disk, medium, expected,
             serial=opts.pop('serial', TARGET_SERIALS[0]), keys=keys, before_key=swap,
             hdd_sectors=len(wanted), timeout=opts.pop('timeout', 35), **opts)
        writes(work, wanted)
        return (work / 'debug.log').read_text(encoding='cp437').splitlines()

    def blocked(name, reason, keys, **opts):
        case(name, [ui[reason], BLOCKED], keys, **opts)

    def native_boot(name, os, *, medium=None, keys=(), chain=(NATIVE,), **opts):
        log = case(name, [os], keys, medium=medium, **opts)
        if [s for s in log if s in (NATIVE, HANDOFF, P1, P2)] != [*chain, os]:
            raise ValueError(f'{name}: unexpected boot chain')

    metadata = p1_metadata()
    # An existing L2 installation from the previous milestone must be preserved.
    l2_sentinel = 11518668
    store(disk, l2_sentinel, b'RetroBoot existing L2'.ljust(SECTOR, b'\0'))
    guards = {lba: sector(disk, lba) for lba in [*TABLES[1:], io_sector(0), l2_sentinel]}

    native_boot('native P2 baseline', P2)
    if language == 'de':
        case('cancel before rescue', [END], [(request[0], 'esc')])
        case('cancel before preparation', [END], [request, choose, (ui['DU_CONFIRM'], 'esc')])
        unused = work / 'unused.img'
        unused.write_bytes(template)
        blocked('unused rescue', 'DU_BACKUP', [request], backup=unused)
        blocked('selector still inserted', 'DU_BACKUP', [request], backup=selector)
        blocked('rescue removed at confirmation', 'DU_BACKUP', prepare,
                at=prepare[-1][0], change=lambda q: exchange(q, selector, False))
        blocked('foreign ATA identity', 'FR_SOURCE_BAD', [request], serial=TARGET_SERIALS[1])
        second = work / 'extra.raw'
        write_fixture(second, disk.stat().st_size, {})
        blocked('second disk', 'IM_ISOLATE', [request], extra=second)
        for name, lba, pos, value, why, keys in (
                ('unknown MBR in Windows view', 0, 330, b'x', 'DU_NATIVE', [request]),
                ('broken MBR tail', 0, 444, b'x', 'MR_TAIL', [request]),
                ('foreign EBR', TABLES[-1], 42, b'x', 'IB_CHANGED', [request]),
                ('changed P2 kernel', io_sector(0), 0, b'x', 'IB_CHANGED', [request]),
                ('foreign marker', MARKER, 200, b'x', 'DU_OCCUPIED', prepare),
                ('out-of-order FAT mirror', FAT2, 0, metadata[FAT2], 'DU_OCCUPIED', prepare),
                ('foreign P1 VBR', VBR, 0, b'x', 'DU_VOLUME', [request, choose]),
                ('data near end of P1', VBR + FAT16.length - 1, 499, b'x', 'DU_OCCUPIED', prepare)):
            with sector_change(disk, lba, pos, value) as change:
                change()
                blocked(name, why, keys, timeout=SCAN_TIMEOUT if lba == VBR + FAT16.length - 1 else 35)

    if language == 'en':
        # Resume a prefix on a CHS-only BIOS; the first mirrored header is already durable.
        store(disk, FAT1, metadata[FAT1])
    order = [*FAT16.order, 0] if language == 'de' else [MARKER, FAT2, VBR, 0]
    case('prepare isolated C:', [ui['DU_SETUP'], END], prepare, wanted=order, rom=chs, timeout=SCAN_TIMEOUT)
    if sector(disk, 0) != active or any(sector(disk, lba) != data for lba, data in metadata.items()):
        raise ValueError('Prepared MBR/FAT16 differ from independent expectations')
    native_boot('setup floppy sees prepared P1 as C:', P1, medium=probe, chain=())
    if language == 'de':
        with sector_change(disk, VBR, 0, b'x') as damage:
            damage()
            case('return after incomplete setup', [ui['DU_RESTORED'], END], undo, wanted=[0])
        native_boot('Windows after incomplete setup', P2)
        store(disk, 0, active)  # Recreate the durable prepared-P1 state for the DOS install fixture.

    dos_setup_fixture(work, disk, nasm, kernel)
    native_boot('cold native DOS boot from P1', P1, rom=chs)
    store(disk, 0, active[:377] + b'x' + active[378:])  # Setup can replace native bootstrap bytes.
    case('restore saved Windows MBR', [ui['DU_RESTORED'], END], undo, wanted=[0])
    if sector(disk, 0) != original:
        raise ValueError('Restored MBR differs from all 512 saved bytes')
    native_boot('cold native P2 after rollback', P2, rom=chs)
    native_boot('older external MBR rescue after rollback', P2, medium=rescue,
                keys=[(ui['MR_START'], 'ret')], chain=(HANDOFF, NATIVE))
    if language == 'de':
        for name, lba, offset, value in (
                ('missing command interpreter', FAT16.root, 96, b'\xe5'),
                ('mismatched FAT mirrors', FAT2, 4, b'\x00\x00'),
                ('cross-linked system files', FAT16.root, 96 + 26, sector(disk, FAT16.root)[32+26:32+28])):
            with sector_change(disk, lba, offset, value) as change:
                change()
                blocked(name, 'DU_FILES', [request, choose])
        with sector_change(disk, P1_DATA, 500, bytes([sector(disk, P1_DATA)[500] ^ 1])) as change:
            blocked('DOS kernel changed at confirmation', 'IP_CHANGED', select, at=select[-1][0], change=lambda q: change())
        partial = bytearray(original)
        partial[446] = 0x80
        store(disk, 0, partial)
        case('interrupted active/type switch', [ui['DU_PARTIAL'], ui['DU_RESTORED'], END], undo, wanted=[0])
        if sector(disk, 0) != original:
            raise ValueError('Interrupted MBR switch was not restored')
    case('reselect installed DOS without formatting', [ui['DU_READY'], END], select, wanted=[0])
    native_boot('selected DOS from HDD', P1)
    case('return to native Windows again', [ui['DU_RESTORED'], END], undo, wanted=[0])
    if sector(disk, 0) != original or any(sector(disk, lba) != v for lba, v in guards.items()):
        raise ValueError('Unexpected final MBR, EBR, Windows or L2 changes')
    if rescue.read_bytes() != bound or selector.read_bytes() != selector_data:
        raise ValueError('The control floppies were modified')


def package(work, controls, target):
    members = handoff_media(work)
    for lang, folder in LANGUAGES.items():
        members[f'{folder}/{FLOPPY}'] = (controls[lang][0] / FLOPPY).read_bytes()
    members[DISK] = target
    members['README.md'] = (ROOT / 'docs/DosP1Setup.md').read_bytes()
    return write_kit(work, KIT, members)


def run(qemu, bios, rescue_kit, target_kit):
    out = ROOT / 'build/dos-p1'
    out.mkdir(exist_ok=True)
    controls = builds('dos-p1')
    with tempfile.TemporaryDirectory(dir=out) as temporary:
        work = Path(temporary)
        if target_kit:
            with zipfile.ZipFile(target_kit) as archive:
                target = archive.read(DISK)
        else:
            published, _ = prepare(qemu, bios, work)
            target = published.read_bytes()
        kit, shipped = package(work, controls, target)
        for lang, folder in LANGUAGES.items():
            build = controls[lang][0]
            if rescue_kit:
                with zipfile.ZipFile(rescue_kit) as archive:
                    template = archive.read(f'{folder}/{RESCUE_MEMBER}')
            else:
                template = (build / 'installed-mbr.img').read_bytes()
            protected = work / lang
            protected.mkdir()
            guest = dos_guest(protected)
            selector = shipped / folder / FLOPPY
            first_install(protected, qemu, bios, selector, shipped / DISK, lang, build, guest)
            campaign(protected, qemu, bios, selector, template, lang, build, guest)
        kit.replace(out / KIT)
    print(f'{KIT} {sha256(out / KIT)}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    parser.add_argument('--rescue-kit', type=Path, help='compare against the previously released OSR2 rescue medium')
    parser.add_argument('--target-kit', type=Path, help='use the verified OSR2 setup target from this build')
    args = parser.parse_args()
    run(shutil.which(args.qemu) or args.qemu, args.bios, args.rescue_kit, args.target_kit)
