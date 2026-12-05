"""Exercise the packaged P3 formatter on the installed two-system reference disk."""
import argparse
import hashlib
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

from build_hdd import ROOT, SECTOR, write_fixture
from install_reference import DISK_ID, TARGET_SERIALS
from osr2_loader import dual_messages, menu_messages, p3_messages
from rescue_text import load_catalog
from retroboot_layout import load_plan
from setup_toolchain import sha256
from test_dos_p1 import P1, P2
from test_dual_hdd import FIRST, SAVED, installed_pair, new_volume, old_volume, p1_record
from test_fat_format_plan import LANGUAGES, builds
from test_fat_format_write import Reference, formatted_fat32
from test_install_media import boot, write_kit
from test_install_plan import TABLES
from test_install_target import sector_change
from test_installed_boot import io_sector
from test_installed_mbr import exchange
from test_osr2_hdd import sector, store, writes
from volume_fixtures import reference_p3_header

KIT, FLOPPY = 'RetroBoot-Win98-P3.zip', 'win98-p3.img'
READY, RESTORED = 'RB WIN98 P3 FAT32 READY', 'RB WIN98 P3 RESTORED'
END, BLOCKED = 'RB WIN98 P3 END', 'RB WIN98 P3 BLOCKED'
FORMAT = (('P3_MENU', 'f'), ('P3_FORMAT', '3'))
RESTORE = (('P3_MENU', 'r'), ('P3_RESTORE', '3'))
P3 = Reference(32, 3, 6297480, 4176900, 6305670, 6305678,
               (6297481, 6297482, 6297487, 6297488, 6297512, 6301591, 6297486, 6297480), (), ())


def dual_disk(work, build, *, disk_id=0, menu_stage=None, shell=None):
    disk, original, proof = installed_pair(work, disk_id=disk_id, shell=shell)
    old = old_volume((build / 'osr2-install.img').read_bytes(), (build / 'osr2-stage2.bin').read_bytes())
    if menu_stage is None:
        menu_stage = (build / 'dual-menu-stage2.bin').read_bytes()
    installed = new_volume(old, b'', menu_stage,
                           original, proof, p1_record(disk, original, proof))
    for lba, data in installed.items():
        store(disk, lba, data)
    loader = (build / 'restore-stage1.bin').read_bytes()[:436] + struct.pack('<I', FIRST)
    store(disk, 0, loader + original[440:])
    header = reference_p3_header(load_plan(ROOT / 'profiles/rb-8g-chs255.json'))
    if hashlib.sha256(header).hexdigest() != '48f88471eb2aa83ac2daad139f857f235fdcf06689b1040bf81235a617cbfecf':
        raise ValueError('The original distributed P3 sector changed')
    store(disk, P3.start, header)
    backup = work / 'used-rescue.img'
    backup.write_bytes((build / 'installed-mbr.img').read_bytes()[:-2 * SECTOR] + original + proof)
    return disk, backup, header


def campaign(work, qemu, bios, floppies, build):
    disk, backup, header = dual_disk(work, build)
    original_backup = backup.read_bytes()
    expected = work / 'expected.raw'
    subprocess.run(['qemu-img', 'convert', '-f', 'raw', '-O', 'raw', disk, expected], check=True)
    fat32 = formatted_fat32(P3, DISK_ID)
    ui = {lang: load_catalog(lang) | dual_messages(lang) | menu_messages(lang) | p3_messages(lang)
          for lang in LANGUAGES}

    def check(name, lang, lines, keys=(), *, wanted=(), rescue=backup, change=None, progress=None, **options):
        strings = ui[lang]
        request = strings['DU_REQUEST']
        if progress is None:
            progress = ('25%', '50%', '75%', '100%') if READY in lines or RESTORED in lines else ()

        def before(q, prompt):
            if prompt == request:
                exchange(q, rescue, False)
            if change and prompt == strings[change[0]]:
                q.call('stop')
                change[1](q)
                q.call('cont')

        boot(qemu, bios, work, name, disk, floppies[lang],
             [strings.get(line, line) for line in lines],
             keys=[(request, 'ret'), *((strings[label], key) for label, key in keys)],
             before_key=before, serial=options.pop('serial', TARGET_SERIALS[0]),
             hdd_sectors=len(wanted), timeout=180, progress=progress, **options)
        writes(work, wanted)

    def compare_disk():
        subprocess.run(['qemu-img', 'compare', '-q', '-f', 'raw', '-F', 'raw', disk, expected], check=True)

    def set_prefix(path, count):
        for step, lba in enumerate(P3.order):
            source = header if lba == P3.start else bytes(SECTOR)
            store(path, lba, fat32[lba] if step < count else source)

    check('cancel before confirmation', 'de', [END], (('P3_MENU', 'f'), ('P3_FORMAT', 'esc')))
    check('unbound external backup', 'en', ['DU_BACKUP', BLOCKED], rescue=build / 'installed-mbr.img')
    check('foreign disk', 'de', ['FR_SOURCE_BAD', BLOCKED], serial=TARGET_SERIALS[1])
    extra = work / 'extra.raw'
    write_fixture(extra, disk.stat().st_size, {})
    check('second hard disk', 'en', ['IM_ISOLATE', BLOCKED], extra=extra)
    check('rescue replaced after review', 'de', ['DU_BACKUP', BLOCKED], FORMAT,
          change=('P3_FORMAT', lambda q: exchange(q, floppies['de'], False)))

    for name, lba, offset, value, reason in (
            ('different loader', 0, 200, b'!', 'HM_FOREIGN'),
            ('incomplete system switch', 0, 446, b'\x80', 'HM_FOREIGN'),
            ('foreign EBR', TABLES[1], 55, b'!', 'IB_CHANGED'),
            ('damaged OSR2 kernel', io_sector(0), 0, b'!', 'IB_CHANGED'),
            ('invalid DOS reference', SAVED + 2, 27, b'!', 'HM_DOS_CHANGED'),
            ('different original boot sector', P3.start, 508, b'!', 'P3_OCCUPIED'),
            ('out-of-order FAT32 sector', P3.order[1], 0, fat32[P3.order[1]], 'P3_OCCUPIED')):
        with sector_change(disk, lba, offset, value) as inject:
            inject()
            check(name, 'de', [reason, BLOCKED])

    with sector_change(disk, P3.order[0], 0, fat32[P3.order[0]]) as inject:
        check('target changes during confirmation', 'en', ['IP_CHANGED', BLOCKED], FORMAT,
              change=('P3_FORMAT', lambda q: inject()))
    last = P3.start + P3.length - 1
    with sector_change(disk, last, 511, b'!') as inject:
        inject()
        check('last byte occupied', 'de', ['P3_OCCUPIED', f'LBA 0x{last:08X}', BLOCKED], FORMAT,
              progress=('25%', '50%', '75%'))
    compare_disk()

    check('prepare empty P3', 'de', [READY, END], FORMAT, wanted=P3.order)
    set_prefix(expected, len(P3.order))
    compare_disk()
    check('repeat preparation', 'en', [READY, END], FORMAT)
    with sector_change(disk, P3.root, 0, b'USER    TXT') as inject:
        inject()
        check('used filesystem is protected on rollback', 'de', ['P3_OCCUPIED', BLOCKED], RESTORE)

    # Boot the actual installed menu and FreeDOS kernels after preparing P3.
    for previous, key, handoff, result in [('W', 'd', 'RB HDD MENU P1 HANDOFF', P1),
                                           ('D', 'w', 'RB HDD MENU P2 HANDOFF', P2)]:
        boot(qemu, bios, work, result, disk, None, [handoff, result], serial=TARGET_SERIALS[0],
             keys=[(ui['en']['HM_LAST_' + previous], key)], hdd_sectors=1)
        writes(work, [0])
    compare_disk()
    check('restore the exact original header', 'de', [RESTORED, END], RESTORE, wanted=P3.order[::-1])
    set_prefix(expected, 0)
    compare_disk()

    # Every boundary must be recognized on a cold boot. Complete a partially
    # written format through CHS, then undo a partially restored one from DOS.
    for prefix in range(1, len(P3.order)):
        set_prefix(disk, prefix)
        check(f'recognize prefix {prefix}', 'en', [END], (('P3_MENU', 'esc'),))
    prefix = 4
    set_prefix(disk, prefix)
    check('resume format using CHS', 'en', [READY, END], FORMAT,
          wanted=P3.order[prefix:], rom=build / 'int13-no-edd.rom')
    set_prefix(expected, len(P3.order))
    compare_disk()
    boot(qemu, bios, work, 'select DOS', disk, None, [P1], serial=TARGET_SERIALS[0],
         keys=[(ui['en']['HM_LAST_W'], 'd')], hdd_sectors=1)
    dos_mbr = bytearray(sector(expected, 0))
    dos_mbr[446], dos_mbr[450], dos_mbr[462], dos_mbr[466] = 0x80, 6, 0, 0x1b
    store(expected, 0, dos_mbr)
    set_prefix(disk, prefix)
    check('resume rollback from the DOS menu view', 'en', [RESTORED, END], RESTORE, wanted=P3.order[:prefix][::-1])
    set_prefix(expected, 0)
    compare_disk()
    if backup.read_bytes() != original_backup:
        raise ValueError('External MBR backup changed')


def run(qemu, bios):
    out = ROOT / 'build/win98-p3'
    out.mkdir(exist_ok=True)
    controls = builds('win98-p3')
    with tempfile.TemporaryDirectory(dir=out) as temp:
        work = Path(temp)
        members = {folder + '/' + FLOPPY: (controls[lang][0] / FLOPPY).read_bytes()
                   for lang, folder in LANGUAGES.items()}
        members['README.md'] = (ROOT / 'docs/Win98P3.md').read_bytes()
        kit, shipped = write_kit(work, KIT, members)
        floppies = {lang: shipped / folder / FLOPPY for lang, folder in LANGUAGES.items()}
        campaign(work, qemu, bios, floppies, controls['en'][0])
        kit.replace(out / KIT)
    print(f'{KIT} {sha256(out / KIT)}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    args = parser.parse_args()
    run(shutil.which(args.qemu) or args.qemu, args.bios)
