"""Boot both installed systems through the packaged persistent HDD menu."""
import argparse
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import zipfile
import zlib

from build_dos_guest import kernel_parts
from build_hdd import ROOT, SECTOR, directory_entry, layout, write_fixture
from install_reference import TARGET_SERIALS
from osr2_loader import dual_messages, hdd_messages, menu_messages
from rescue_text import load_catalog
from setup_toolchain import sha256
from test_dos_p1 import P1, P2, P1_DATA, dos_setup_fixture
from test_fat_format_plan import LANGUAGES, builds
from test_fat_format_write import FAT16, formatted_fat16
from test_install_media import boot, write_kit
from test_install_plan import TABLES
from test_install_target import sector_change
from test_installed_boot import expected_record, fixture, io_sector
from test_installed_mbr import FLOPPY as RESCUE_MEMBER, HANDOFF as RESCUE_HANDOFF, NATIVE, exchange
from test_osr2_hdd import FLOPPY as LEGACY_MEMBER, sector, store, writes

KIT, FLOPPY = 'RetroBoot-Festplattenmenue.zip', 'festplattenmenue.img'
END, BLOCKED = 'RB MENU INSTALL END', 'RB MENU INSTALL BLOCKED'
MENU_BLOCKED = 'RB HDD MENU BLOCKED'
DOS_HANDOFF, WIN_HANDOFF = 'RB HDD MENU P1 HANDOFF', 'RB HDD MENU P2 HANDOFF'
_, ADMIN, _ = layout(True)
FIRST, SIZE = ADMIN['start_lba'], ADMIN['sectors']
SPC, SPF = (ADMIN['fat'][key] for key in ('sectors_per_cluster', 'sectors_per_fat'))
FAT1, FAT2, ROOT_LBA = FIRST + 1, FIRST + 1 + SPF, FIRST + 1 + 2 * SPF
DATA = ROOT_LBA + 32
SAVED, ARCHIVE, MENU = [DATA + (c - 2) * SPC for c in (6, 7, 32)]


def p1_record(disk, original, proof):
    """Encode evidence independently from the real-mode reader."""
    vbr = sector(disk, FAT16.start)
    root = sector(disk, FAT16.root)
    fat = sector(disk, FAT16.order[0])
    hashes = [0, 0]

    def observe(lba, data):
        for i, part in enumerate((data[:508], data[508:])):
            hashes[i] = zlib.crc32(struct.pack('<III', hashes[i], lba, zlib.crc32(part)))

    observe(FAT16.start, vbr)
    for name in (b'IO      SYS', b'MSDOS   SYS', b'COMMAND COM'):
        ent = next(root[n:n + 32] for n in range(0, SECTOR, 32) if root[n:n + 11] == name)
        cluster, remaining = struct.unpack_from('<HI', ent, 26)
        if name == b'IO      SYS':
            length = remaining
        while remaining:
            for i in range(vbr[13]):
                lba = P1_DATA + (cluster - 2) * vbr[13] + i
                take = min(SECTOR, remaining)
                observe(lba, sector(disk, lba)[:take].ljust(SECTOR, b'\0'))
                remaining -= take
                if not remaining:
                    break
            cluster, = struct.unpack_from('<H', fat, cluster * 2)
        if cluster < 0xfff8:
            raise ValueError('Invalid DOS fixture chain')
    record = bytearray(SECTOR)
    record[:8], record[8:12] = b'RBDOS001', proof[508:]
    struct.pack_into('<III', record, 12, *hashes, length)
    hashes[:] = [0, 0]
    for lba in TABLES:
        observe(lba, sector(disk, lba) if lba else original)
    struct.pack_into('<II', record, 24, *hashes)
    struct.pack_into('<I', record, 508, zlib.crc32(record[:508]))
    return bytes(record)


def chunks(blob):
    return {n // SECTOR: blob[n:n + SECTOR].ljust(SECTOR, b'\0')
            for n in range(0, len(blob), SECTOR) if any(blob[n:n + SECTOR])}


def old_volume(installer, stage):
    source, = struct.unpack_from('<H', installer, 19)
    vbr = installer[-SECTOR:]
    count, = struct.unpack_from('<H', vbr, 70)
    addresses = [FAT1, FAT2, ROOT_LBA, *range(DATA, DATA + count),
                 *(ARCHIVE + n for n in chunks(stage)), FIRST]
    if source + len(addresses) != 2880:
        raise ValueError('Unexpected prior HDD release sectors')
    return {lba: installer[(source + i) * SECTOR:(source + i + 1) * SECTOR] for i, lba in enumerate(addresses)}


def new_volume(old, archived, stage, original, proof, dos):
    # Model the disk format independently from the release builder. Read the
    # actual prior installer for its shared bootstrap and geometry.
    final = {lba: data for lba, data in old.items() if lba == FIRST or DATA <= lba < SAVED}
    fat, root = bytearray(SECTOR), bytearray(SECTOR)
    fat[:4] = b'\xf8\xff\xff\xff'
    old_root = old[ROOT_LBA]
    boot_size, = struct.unpack_from('<I', old_root, 28)
    files = [(b'RBBOOT  SYS', 2, boot_size), (b'RBP2SAVEBIN', 6, 3 * SECTOR),
             (b'RBSTG2  BIN', 32, len(stage))]
    if archived:
        files.append((b'RBP2ONLYBIN', 7, len(archived)))
    for pos, (name, first, size) in enumerate(files):
        entry = directory_entry(name, first, size)
        root[32 * pos:32 * (pos + 1)] = entry
        count = (size + SPC * SECTOR - 1) // (SPC * SECTOR)
        for i in range(count):
            struct.pack_into('<H', fat, 2 * (first + i), 0xffff if i + 1 == count else first + i + 1)
    final.update({FAT1: bytes(fat), FAT2: bytes(fat), ROOT_LBA: bytes(root),
                  SAVED: original, SAVED + 1: proof, SAVED + 2: dos})
    final.update({MENU + n: sec for n, sec in chunks(stage).items()})
    return final


def installed_pair(w, *, disk_id=0, shell=None):
    """Create the two bootable FreeDOS volumes and their native P2 reference."""
    disk = fixture(w, freedos_loader=True, shell=shell)
    nasm, _, kernel, _ = kernel_parts(w, ROOT / 'build/freedos-2046')
    native = w / 'native.bin'
    subprocess.run([nasm, '-DRB_DUAL_PRIMARY=1', '-f', 'bin', ROOT / 'tests/format/native_mbr.asm',
                    '-o', native], check=True)
    store(disk, 0, native.read_bytes() + struct.pack('<I', disk_id))
    original, proof = sector(disk, 0), expected_record(disk)
    for lba, data in formatted_fat16(FAT16).items():
        store(disk, lba, data)
    dos_setup_fixture(w, disk, nasm, kernel, shell=shell)
    return disk, original, proof


def campaign(w, qemu, bios, selector, rescue_template, old_disk, legacy_stage, build, lang, mode):
    ui = load_catalog(lang) | dual_messages(lang) | menu_messages(lang)
    disk, original, proof = installed_pair(w)
    dos_view = bytearray(original)
    dos_view[446], dos_view[450], dos_view[462], dos_view[466] = 0x80, 6, 0, 0x1b
    dos_view = bytes(dos_view)
    loader = (build / 'restore-stage1.bin').read_bytes()[:436] + struct.pack('<I', FIRST)
    dos_menu, win_menu = loader + dos_view[440:], loader + original[440:]
    stage = (build / 'dual-menu-stage2.bin').read_bytes()
    bound = rescue_template[:-2 * SECTOR] + original + proof
    rescue = w / 'bound.img'
    rescue.write_bytes(bound)
    selector_data = selector.read_bytes()
    old = old_volume(old_disk, legacy_stage)
    previous = {}
    if mode != 'blank':
        previous = old | {SAVED: original, SAVED + 1: proof}
        for lba, data in previous.items():
            store(disk, lba, data)
    archived = legacy_stage if mode != 'blank' else b''
    final = new_volume(old, archived, stage, original, proof, p1_record(disk, original, proof))
    last = [FAT1, FAT2, FIRST, ROOT_LBA, SAVED + 2]
    order = sorted(set(final).difference(last)) + last
    changed = [n for n in order if sector(disk, n) != final[n]]
    archive_bytes = sector(disk, ARCHIVE, MENU - ARCHIVE)
    guards = {n: sector(disk, n) for n in [*TABLES[1:], FAT16.start, FAT16.root,
                                            P1_DATA, io_sector(0), FIRST + SIZE - 1]}
    request = (ui['HM_REQUEST'], 'ret')
    install = [request, (ui['HM_INSTALL'], 'i'), (ui['HM_CONFIRM'], '2')]
    undo = [request, (ui['HM_REMOVE'], 'r'), (ui['HM_UNDO'], '2')]
    chs = build / 'int13-no-edd.rom' if mode == 'blank' else None

    def case(name, expected, keys=(), *, medium=selector, backup=rescue, wanted=(), at=None, change=None, **opts):
        def swap(q, prompt):
            if prompt == request[0]:
                exchange(q, backup, False)
            if at == prompt:
                q.call('stop')
                change(q)
                q.call('cont')
        boot(qemu, bios, w, f'{lang} {mode} {name}', disk, medium, expected, keys=keys, before_key=swap,
             serial=opts.pop('serial', TARGET_SERIALS[0]), hdd_sectors=len(wanted), timeout=opts.pop('timeout', 42), **opts)
        writes(w, wanted)
        return (w / 'debug.log').read_text(encoding='cp437').splitlines()

    def system(name, dest, keys=(), *, chain=(), **opts):
        log = case(name, [dest], keys, medium=opts.pop('medium', None), **opts)
        relevant = ('RB HDD PASS', NATIVE, DOS_HANDOFF, WIN_HANDOFF, RESCUE_HANDOFF, 'RB HDD P2 HANDOFF', P1, P2)
        if [s for s in log if s in relevant] != [*chain, dest]:
            raise ValueError(f'{name}: incorrect native boot path')

    def pick(name, current, key, dest, *, switch=False, **opts):
        marker = DOS_HANDOFF if dest == P1 else WIN_HANDOFF
        system(name, dest, [(ui['HM_LAST_' + current], key)], chain=('RB HDD PASS', marker),
               wanted=[0] if switch else [], **opts)
        if sector(disk, 0) != (dos_menu if dest == P1 else win_menu):
            raise ValueError(f'{name}: the menu loader or partition table changed unexpectedly')

    if mode == 'dormant':
        store(disk, 0, dos_view)  # The last operation of the released floppy round trip.
        system('native DOS before installation', P1, chain=[NATIVE])
        case('cancel before rescue', [END], [(request[0], 'esc')])
        case('cancel installation', [END], install[:-1] + [(ui['HM_CONFIRM'], 'esc')])
        unused = w / 'unused.img'
        unused.write_bytes(rescue_template)
        case('blank rescue refused', [ui['DU_BACKUP'], BLOCKED], [request], backup=unused)
        case('serial mismatch', [ui['FR_SOURCE_BAD'], BLOCKED], [request], serial=TARGET_SERIALS[1])
        second = w / 'extra.raw'
        write_fixture(second, disk.stat().st_size, {})
        case('extra HDD', [ui['IM_ISOLATE'], BLOCKED], [request], extra=second)
        case('rescue replaced at confirmation', [ui['DU_BACKUP'], BLOCKED], install,
             at=install[-1][0], change=lambda q: exchange(q, selector, False))
        for name, lba, pos, value, reason, keys in [
                ('foreign partition bytes', 0, 444, b'x', 'MR_TAIL', [request]),
                ('different EBR', TABLES[-1], 42, b'x', 'IB_CHANGED', [request]),
                ('changed P2 kernel', io_sector(0), 0, b'x', 'IB_CHANGED', [request]),
                ('missing DOS file', FAT16.root, 96, b'\xe5', 'DU_FILES', install[:2]),
                ('foreign last L2 sector', FIRST + SIZE - 1, 499, b'x', 'HM_VOLUME', install),
                ('different archived P2 stage', ARCHIVE, 200, b'x', 'HM_VOLUME', install),
                ('unrecognized staged data', MENU + 4, 405, b'x', 'HM_VOLUME', install),
                ('out-of-order completed sector', MENU + 3, 0, final[MENU + 3], 'HM_VOLUME', install)]:
            with sector_change(disk, lba, pos, value) as change:
                change()
                case(name, [ui[reason], BLOCKED], keys)
        corrupt = w / 'bad-source.img'
        src = struct.unpack_from('<H', selector_data, 19)[0]*SECTOR
        broken = bytearray(selector_data)
        broken[src + 8] ^= 1
        corrupt.write_bytes(broken)
        case('damaged distribution', [ui['HM_SOURCE'], BLOCKED], install[:2], medium=corrupt)
    elif mode == 'active':
        store(disk, 0, win_menu)
        old_ui = hdd_messages('en' if lang == 'de' else 'de')
        system('previous HDD menu', P2, [(old_ui['HD_START'], 'ret')], chain=['RB HDD PASS', 'RB HDD P2 HANDOFF'])
    else:
        # Resume a prefix with a CHS-only BIOS and a native Windows MBR.
        prefix = len(changed) // 3
        for lba in changed[:prefix]:
            store(disk, lba, final[lba])
        changed = changed[prefix:]
    wanted = ([0] if mode == 'active' else []) + changed + [0]
    case('install menu', [ui['HM_DONE'], END], install, wanted=wanted, rom=chs)
    if any(sector(disk, n) != data for n, data in final.items()) or sector(disk, ARCHIVE, MENU-ARCHIVE) != archive_bytes:
        raise ValueError('L2 contents differ from the intended release')
    first_dos = mode == 'dormant'
    if sector(disk, 0) != (dos_menu if first_dos else win_menu):
        raise ValueError('Activation altered the previous partition view')
    pick('Enter keeps previous system', 'D' if first_dos else 'W', 'ret', P1 if first_dos else P2, rom=chs)
    pick('start Windows', 'D' if first_dos else 'W', 'w', P2, switch=first_dos, rom=chs)
    pick('switch to DOS', 'W', 'd', P1, switch=True, rom=chs)
    pick('DOS remains C: after cold restart', 'D', 'ret', P1)
    pick('switch back to Windows', 'D', 'w', P2, switch=True)
    if mode == 'dormant':
        case('menu visible on VGA and cancel', [ui['HM_TITLE'], ui['HM_OPTIONS'], ui['HM_LAST_W'], 'RB HDD MENU END'],
             [(ui['HM_LAST_W'], 'esc')], medium=None)
        case('install same release again', [ui['HM_DONE'], END], install)
        system('older rescue while Windows is selected', P2, [(ui['MR_START'], 'ret')], medium=rescue,
               chain=[RESCUE_HANDOFF, NATIVE])
        with sector_change(disk, P1_DATA, 500, bytes([sector(disk, P1_DATA)[500] ^ 1])) as change:
            case('DOS changes at menu', [ui['HM_DOS_CHANGED'], MENU_BLOCKED], [(ui['HM_LAST_W'], 'd')],
                 medium=None, at=ui['HM_LAST_W'], change=lambda q: change())
            pick('Windows boots with damaged DOS', 'W', 'w', P2)
        with sector_change(disk, io_sector(0), 0, b'x') as damage:
            damage()
            case('changed Windows blocks its own entry', [ui['IB_CHANGED'], MENU_BLOCKED],
                 [(ui['HM_LAST_W'], 'w')], medium=None)
            pick('DOS boots with damaged Windows', 'W', 'd', P1, switch=True)
        pick('return after repairing the Windows fixture', 'D', 'w', P2, switch=True)
        with sector_change(disk, SAVED + 2, 100, b'x') as change:
            change()
            case('corrupt stored DOS enrollment', [ui['HM_DOS_CHANGED'], MENU_BLOCKED],
                 [(ui['HM_LAST_W'], 'd')], medium=None)
        with sector_change(disk, TABLES[-1], 62, b'x') as change:
            case('table changes before selection', [ui['IP_CHANGED'], MENU_BLOCKED],
                 [(ui['HM_LAST_W'], 'd')], medium=None, at=ui['HM_LAST_W'], change=lambda q: change())
        with sector_change(disk, 0, 446, b'\x80') as change:
            change()
            case('incomplete switch blocks HDD handoff', [ui['HM_FOREIGN'], MENU_BLOCKED], medium=None)
        pick('DOS before external removal', 'W', 'd', P1, switch=True)
        with sector_change(disk, FIRST, 0, b'x') as bad_l2, sector_change(disk, FAT16.start, 0, b'x') as bad_p1:
            bad_l2()
            bad_p1()
            case('external removal with broken P1, L2 and distribution payload', [ui['HM_RESTORED'], END],
                 undo, wanted=[0], medium=corrupt)
        partial = bytearray(win_menu)
        partial[446] = 0x80
        store(disk, 0, partial)
        case('recover incomplete map', [ui['HM_RESTORED'], END], undo, wanted=[0])
        store(disk, 0, win_menu[:213] + original[213:])
        case('recover interrupted MBR installation', [ui['HM_RESTORED'], END], undo, wanted=[0])
    else:
        case('external removal', [ui['HM_RESTORED'], END], undo, wanted=[0])
    if sector(disk, 0) != original or any(sector(disk, n) != data for n, data in guards.items()):
        raise ValueError('Removal did not preserve the original disk or operating-system volumes')
    system('native Windows after removal', P2, chain=[NATIVE], rom=chs)
    if mode == 'dormant':
        case('reactivate dormant two-system menu', [ui['HM_DONE'], END], install, wanted=[0])
        pick('reactivated DOS entry', 'W', 'd', P1, switch=True)
    if rescue.read_bytes() != bound or selector.read_bytes() != selector_data:
        raise ValueError('The selector or enrolled rescue floppy was changed')


def run(qemu, bios, rescue_kit=None, previous_kit=None):
    out = ROOT / 'build/dual-hdd-menu'
    out.mkdir(exist_ok=True)
    controls = builds('menu-install')

    def external(kit, member, default):
        if kit is None:
            return default.read_bytes()
        with zipfile.ZipFile(kit) as z:
            return z.read(member)

    with tempfile.TemporaryDirectory(dir=out) as temp:
        work = Path(temp)
        members = {folder + '/' + FLOPPY: (controls[lang][0] / 'menu-install.img').read_bytes()
                   for lang, folder in LANGUAGES.items()}
        members['README.md'] = (ROOT / 'docs/DualHddMenu.md').read_bytes()
        kit, shipped = write_kit(work, KIT, members)
        for lang, mode in [('de', 'dormant'), ('en', 'blank'), ('en', 'active')]:
            other = 'en' if lang == 'de' else 'de'
            build, old_build = controls[lang][0], controls[other][0]
            rescue = external(rescue_kit, LANGUAGES[lang] + '/' + RESCUE_MEMBER, build / 'installed-mbr.img')
            legacy = external(previous_kit, LANGUAGES[other] + '/' + LEGACY_MEMBER, old_build / 'osr2-install.img')
            if legacy != (old_build / 'osr2-install.img').read_bytes():
                raise ValueError('The existing HDD installer changed')
            w = work / (lang + '-' + mode)
            w.mkdir()
            campaign(w, qemu, bios, shipped / LANGUAGES[lang] / FLOPPY, rescue, legacy,
                     (old_build / 'osr2-stage2.bin').read_bytes(), build, lang, mode)
        kit.replace(out / KIT)
    print(f'{KIT} {sha256(out / KIT)}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    parser.add_argument('--rescue-kit', type=Path)
    parser.add_argument('--previous-kit', type=Path)
    args = parser.parse_args()
    run(shutil.which(args.qemu) or args.qemu, args.bios, args.rescue_kit, args.previous_kit)
