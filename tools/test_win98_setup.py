"""Boot the shipped P3 selector, DOS drive check and restored dual menu."""
import argparse
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

from build_dos_guest import freedos, kernel_parts
from build_hdd import ROOT, SECTOR, directory_entry, write_fixture
from install_reference import DISK_ID, TARGET_SERIALS
from osr2_loader import dual_messages, menu_messages, win98_setup_messages
from rescue_text import load_catalog
from setup_toolchain import sha256
from test_dos_p1 import P1, P2
from test_dual_hdd import DOS_HANDOFF, SAVED, WIN_HANDOFF
from test_fat_format_plan import LANGUAGES, builds
from test_fat_format_write import FAT32, formatted_fat32
from test_install_media import boot, probe_floppy, write_kit
from test_install_plan import TABLES
from test_install_target import sector_change
from test_installed_boot import io_sector
from test_installed_mbr import NATIVE, exchange
from test_osr2_hdd import sector, store, writes
from test_win98_p3 import P3, dual_disk

KIT, CONTROL, PROBE = 'RetroBoot-Win98-Setup.zip', 'win98-setup.img', 'laufwerkstest.img'
READY, RESTORED = 'RB WIN98 SETUP P3 READY', 'RB WIN98 SETUP MENU RESTORED'
END, BLOCKED = 'RB WIN98 SETUP END', 'RB WIN98 SETUP BLOCKED'
DRIVE_PASS, DRIVE_BLOCKED = 'RB WIN98 P3 DRIVE PASS', 'RB WIN98 P3 DRIVE BLOCKED'
SELECT = (('WS_OFFER', 's'), ('WS_CONFIRM', '3'))


def populated_p3(work, disk, nasm, kernel, *, shell=None):
    """Model Setup installing a bootable FAT32 OS, with its own VBR and volume serial."""
    installed_serial = 0x98020003
    vbr = bytearray(sector(disk, FAT32.start))
    vbr[3:90] = sector(disk, P3.start)[3:90]
    struct.pack_into('<I', vbr, 67, installed_serial)
    if shell is None:
        output = work / 'p3-shell.com'
        subprocess.run([nasm, '-Werror', '-DRB_DOS_P3=1', f'-DRB_TARGET_SERIAL={installed_serial}',
                        '-f', 'bin', ROOT / 'tests/format/installed_guest.asm', '-o', output], check=True)
        shell = output.read_bytes()
    files = [(b'IO      SYS', kernel), (b'FDCONFIGSYS', b'SHELL=C:\\COMMAND.COM\r\n'),
             (b'COMMAND COM', shell), (b'MSDOS   SYS', b'[Options]\r\nBootGUI=1\r\n')]
    fat = bytearray(sector(disk, P3.order[4]))
    root = bytearray(SECTOR)
    sectors = {P3.start: vbr, P3.start + 6: vbr, P3.root: root}
    spc = vbr[13]
    cluster_bytes = spc * SECTOR
    first = 3
    for i, (name, data) in enumerate(files):
        count = (len(data) + cluster_bytes - 1) // cluster_bytes
        root[32 * i:32 * (i + 1)] = directory_entry(name, first, len(data))
        sectors[P3.root + (first - 2) * spc] = data
        for cluster in range(first, first + count):
            struct.pack_into('<I', fat, 4 * cluster, 0x0fffffff if cluster + 1 == first + count else cluster + 1)
        first += count
    sectors[P3.order[4]] = sectors[P3.order[5]] = fat
    return sectors


def campaign(work, qemu, bios, shipped, build, nasm, kernel, *, menu_language, disk_id, full):
    disk, backup, _ = dual_disk(work, build, disk_id=disk_id)
    rescue_bytes = backup.read_bytes()
    win = sector(disk, 0)
    dos = bytearray(win)
    dos[446], dos[450], dos[462], dos[466] = 0x80, 0x06, 0, 0x1b
    setup = bytearray(rescue_bytes[-2 * SECTOR:-SECTOR])
    setup[462], setup[466], setup[478], setup[482] = 0, 0x1b, 0x80, 0x0b
    ui = {lang: load_catalog(lang) | dual_messages(lang) | menu_messages(lang) | win98_setup_messages(lang)
          for lang in LANGUAGES}
    expected = work / 'expected.raw'
    chs = build / 'int13-no-edd.rom'

    def compare(mbr):
        store(expected, 0, mbr)
        subprocess.run(['qemu-img', 'compare', '-q', '-f', 'raw', '-F', 'raw', disk, expected], check=True)

    def control(name, lang, lines, keys=(), *, changed=False, rescue=backup, during=None, **opts):
        strings = ui[lang]
        request = strings['DU_REQUEST']

        def before(q, prompt):
            if prompt == request:
                exchange(q, rescue, False)
            if during and prompt == strings[during[0]]:
                q.call('stop')
                during[1](q)
                q.call('cont')

        boot(qemu, bios, work, name, disk, shipped / LANGUAGES[lang] / CONTROL,
             [strings.get(line, line) for line in lines],
             keys=[(request, 'ret'), *((strings[k], v) for k, v in keys)], before_key=before,
             serial=opts.pop('serial', TARGET_SERIALS[0]), timeout=90, hdd_sectors=int(changed), **opts)
        writes(work, [0] if changed else [])

    def release(lang, **opts):
        control('activate P3', lang, [READY, END], SELECT, changed=True, **opts)
        compare(setup)

    def restore(lang, default, **opts):
        control('return to ' + default, lang, [RESTORED, END],
                [('WS_RETURN', 'r'), ('WS_DEFAULT', default)], changed=True, **opts)
        compare(dos if default == 'd' else win)

    def probe(lang, ok):
        strings = ui[lang]
        boot(qemu, bios, work, 'DOS drive check', disk, shipped / LANGUAGES[lang] / PROBE,
             [strings['WS_DOS_OK' if ok else 'WS_DOS_BAD'], DRIVE_PASS if ok else DRIVE_BLOCKED],
             serial=TARGET_SERIALS[0])

    def menu(default, key, *, switch=False):
        dos_target = (default.lower() if key == 'ret' else key) == 'd'
        boot(qemu, bios, work, 'installed DOS/95 menu', disk, None,
             [DOS_HANDOFF if dos_target else WIN_HANDOFF, P1 if dos_target else P2],
             keys=[(ui[menu_language]['HM_LAST_' + default], key)], serial=TARGET_SERIALS[0], hdd_sectors=int(switch))
        writes(work, [0] if switch else [])
        compare(dos if dos_target else win)

    control('unprepared P3', 'en', ['WS_VOLUME', BLOCKED], SELECT)
    for lba, data in formatted_fat32(P3, DISK_ID).items():
        store(disk, lba, data)
    subprocess.run(['qemu-img', 'convert', '-f', 'raw', '-O', 'raw', disk, expected], check=True)
    if not full:
        cd = work / 'optical.iso'
        cd.write_bytes(bytes(32 * 2048))
        release('de', cd=cd)
        probe('de', True)
        restore('de', 'w', cd=cd)
        menu('W', 'ret')
        if backup.read_bytes() != rescue_bytes:
            raise ValueError('The independent MBR rescue changed')
        return
    probe('de', False)
    control('escape at confirmation', 'de', [END], [('WS_OFFER', 's'), ('WS_CONFIRM', 'esc')])
    control('blank rescue', 'en', ['DU_BACKUP', BLOCKED], rescue=build / 'installed-mbr.img')
    control('wrong disk', 'de', ['FR_SOURCE_BAD', BLOCKED], serial=TARGET_SERIALS[1])
    extra = work / 'extra.raw'
    write_fixture(extra, disk.stat().st_size, {})
    control('additional fixed disk', 'en', ['IM_ISOLATE', BLOCKED], extra=extra)
    control('rescue changed after review', 'de', ['DU_BACKUP', BLOCKED], SELECT,
            during=('WS_CONFIRM', lambda q: exchange(q, shipped / 'Deutsch' / CONTROL, False)))
    for lba, offset, reason in [(0, 200, 'HM_FOREIGN'), (TABLES[1], 45, 'IB_CHANGED'),
                                (SAVED + 2, 39, 'HM_DOS_CHANGED'), (io_sector(0), 0, 'IB_CHANGED')]:
        with sector_change(disk, lba, offset, b'!') as inject:
            inject()
            control('enrollment mismatch', 'en', [reason, BLOCKED])
    for lba, offset in [(P3.start + 6, 67), (P3.order[5] - 1, 511), (P3.root - 1, 511),
                        (P3.first_unowned - 1, 511)]:
        with sector_change(disk, lba, offset, b'!') as inject:
            control('FAT32 change at confirmation', 'de', ['WS_VOLUME', f'LBA 0x{lba:08X}', BLOCKED],
                    SELECT, during=('WS_CONFIRM', lambda q: inject()))
    compare(win)

    release('de')
    probe('de', True)
    with sector_change(disk, P3.root, 0, b'NEWFILE TXT\x20') as inject:
        inject()
        probe('de', False)
    control('already active', 'en', ['WS_ACTIVE', END], [('WS_RETURN', 'esc')])
    control('cancel recovery', 'de', [END], [('WS_RETURN', 'r'), ('WS_DEFAULT', 'esc')])
    with sector_change(disk, 0, 490, b'!') as inject:
        inject()
        control('changed P3 length', 'en', ['MR_TAIL', BLOCKED])
    with sector_change(disk, 0, 390, b'!') as inject:
        control('MBR changed during return', 'en', ['IP_CHANGED', BLOCKED],
                [('WS_RETURN', 'r'), ('WS_DEFAULT', 'w')], during=('WS_DEFAULT', lambda q: inject()))
    restore('en', 'w')
    menu('W', 'ret')
    menu('W', 'd', switch=True)
    release('en', rom=chs)
    probe('en', True)
    restore('de', 'd', rom=chs)
    menu('D', 'ret')

    # Known cuts through the bootstrap and each changed primary entry.
    for new, old, cut in [(setup, dos, 40), (setup, dos, 450), (setup, win, 479),
                          (win, setup, 466), (dos, setup, 479)]:
        store(disk, 0, new[:cut] + old[cut:])
        control('recognize torn publication', 'en', ['WS_PARTIAL', END], [('WS_RETURN', 'esc')])
        restore('de', 'w')

    release('de')
    # Setup writes its own P3 VBR, FAT and files and replaces bootstrap bytes.
    # Two real cold boots must take the native MBR to the FreeDOS kernel on P3.
    for lba, data in populated_p3(work, disk, nasm, kernel).items():
        store(disk, lba, data)
        store(expected, lba, data)
    replacement = bytearray(setup)
    replacement[380:386] = b'W98 M1'
    replacement[440:446] = bytes(6)
    store(disk, 0, replacement)
    for _ in range(2):
        boot(qemu, bios, work, 'native P3 reboot', disk, None, ['RB P3 DOS PASS'], serial=TARGET_SERIALS[0])
        transcript = (work / 'debug.log').read_text(encoding='cp437').splitlines()
        markers = (NATIVE, DOS_HANDOFF, WIN_HANDOFF, 'RB P3 DOS PASS')
        if [line for line in transcript if line in markers] != [NATIVE, 'RB P3 DOS PASS']:
            raise ValueError('The P3 kernel did not boot through the native MBR')
    compare(replacement)
    # Even a lost bootstrap on the exact P3 map must leave an external route home.
    store(disk, 0, bytes(440) + replacement[440:])
    restore('de', 'w')
    menu('W', 'ret')
    control('a populated P3 cannot be released as empty', 'en', ['WS_VOLUME', BLOCKED], SELECT)
    compare(win)
    if backup.read_bytes() != rescue_bytes:
        raise ValueError('The independent MBR rescue changed')


def run(qemu, bios):
    out = ROOT / 'build/win98-setup'
    out.mkdir(exist_ok=True)
    builds_by_language = builds('win98-setup')
    cache = ROOT / 'build/freedos-2046'
    freedos(cache)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        nasm, loader, kernel, members = kernel_parts(work, cache)
        for lang, folder in LANGUAGES.items():
            members[folder + '/' + CONTROL] = (builds_by_language[lang][0] / CONTROL).read_bytes()
            members[folder + '/' + PROBE] = probe_floppy(work, nasm, loader, kernel, lang,
                                                         volume_serial=DISK_ID ^ P3.start, p3=True)
        members['README.md'] = (ROOT / 'docs/Win98Setup.md').read_bytes()
        kit, shipped = write_kit(work, KIT, members)
        for lang, disk_id in (('de', 0), ('en', DISK_ID)):
            case = work / lang
            case.mkdir()
            campaign(case, qemu, bios, shipped, builds_by_language[lang][0], nasm, kernel,
                     menu_language=lang, disk_id=disk_id, full=lang == 'en')
        kit.replace(out / KIT)
    print(f'{KIT} {sha256(out / KIT)}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    args = parser.parse_args()
    run(shutil.which(args.qemu) or args.qemu, args.bios)
