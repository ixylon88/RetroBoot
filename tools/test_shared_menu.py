"""Boot the shipped migration in both directions and exchange files through DOS."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import zipfile

from build_dos_guest import boot_floppy, freedos, kernel_parts
from build_drive_view import FLOPPY as PROBE, package as drive_kit
from build_hdd import ROOT, SECTOR, directory_entry
from install_reference import TARGET_SERIALS
from osr2_loader import dual_messages, menu_messages, shared_menu_messages, three_messages
from setup_toolchain import download, sha256
from test_drive_view import fixture
from test_dual_hdd import DATA, FAT1, FAT2, ROOT_LBA, SPC
from test_fat_format_plan import LANGUAGES, builds
from test_install_media import boot, write_kit
from test_install_plan import TABLES
from test_install_target import sector_change
from test_installed_mbr import exchange
from test_menu import screen_rows
from test_osr2_hdd import sector, store, writes
from test_shared_data import L1, L1_LENGTH, L3, expected_sectors
from test_shared_fat_repair import qualify as qualify_fat_repair
from test_shared_stage_repair import qualify as qualify_stage_repair
from test_shared_switch_repair import qualify as qualify_switch_repair, qualify_recovered_files
from test_three_hdd import STAGE
from test_t15_bootstrap import qualify as qualify_t15_bootstrap
from test_t15_repair import qualify as qualify_t15
from test_t15_vbr import qualify as qualify_t15_vbr
from t14 import PROFILE, capture

KIT, FLOPPY = 'RetroBoot-Datenfreigabe.zip', 'datenfreigabe.img'
READY, RESTORED, END, BLOCKED = ('RB SHARED MENU ' + s for s in ('READY', 'RESTORED', 'END', 'BLOCKED'))
FIRST = DATA + (96 - 2) * SPC


def migration(disk, stage):
    """Independently construct every expected sector from the original disk."""
    count = (len(stage) + SPC * SECTOR - 1) // (SPC * SECTOR)
    padded = stage.ljust(count * SPC * SECTOR, b'\0')
    new = {FIRST + i // SECTOR: padded[i:i + SECTOR] for i in range(0, len(padded), SECTOR)}
    fat = bytearray(sector(disk, FAT1))
    for i in range(count):
        struct.pack_into('<H', fat, 2 * (96 + i), 0xffff if i + 1 == count else 97 + i)
    new[FAT1] = new[FAT2] = bytes(fat)
    root = bytearray(sector(disk, ROOT_LBA))
    slot = next(n for n in range(96, SECTOR, 32) if root[n] == 0)
    root[slot:slot + 32] = b'RBTHREE BIN' + root[75:96]
    root[64:96] = directory_entry(b'RBSTG2  BIN', 96, len(stage))
    new[ROOT_LBA] = bytes(root)
    for lba, kind in ((TABLES[1], 6), (TABLES[3], 11)):
        block = bytearray(sector(disk, lba))
        block[450] = kind
        new[lba] = bytes(block)
    return {lba: b for lba, b in new.items() if b != sector(disk, lba)}


def campaign(work, qemu, bios, shipped, builds_by_lang, lang, p1_kernel, repair_floppy, fat_floppy, stage_floppy,
             switch_floppy):
    prev = 'en' if lang == 'de' else 'de'
    build = builds_by_lang[lang][0]
    nasm, _, kernel, _ = kernel_parts(work, ROOT / 'build/freedos-2046')
    disk, views, _ = fixture(work, builds_by_lang[prev][0], nasm, kernel, p1_kernel=p1_kernel, archived=lang == 'de')
    rescue = work / 'used-rescue.img'
    original_rescue = rescue.read_bytes()
    for lba, data in expected_sectors().items():
        store(disk, lba, data)
    store(disk, 0, views[2])
    original = work / 'original.raw'
    subprocess.run(['qemu-img', 'convert', '-f', 'raw', '-O', 'raw', disk, original], check=True)
    new = migration(disk, (build / 'shared-menu-stage2.bin').read_bytes())
    reversed_lbas = list(reversed(new))
    image, probe = [shipped / LANGUAGES[lang] / f for f in (FLOPPY, PROBE)]
    ui = shared_menu_messages(lang) | dual_messages(lang) | three_messages(lang) | menu_messages(lang)
    prompts = [ui[k] for k in ('HM_LAST_D', 'HM_LAST_W', 'TM_LAST')]

    def control(name, result, key=None, addresses=(), *, confirm='ret', medium=rescue, **opts):
        keys = [(ui['DU_REQUEST'], 'ret')]
        if key:
            keys += [(ui['SM_OPTIONS'], key), (ui['SM_CONFIRM'], confirm)]
        boot(qemu, bios, work, name, disk, image, result, keys=keys,
             before_key=lambda q, prompt: exchange(q, medium, False) if prompt == ui['DU_REQUEST'] else None,
             serial=opts.pop('serial', TARGET_SERIALS[0]), hdd_sectors=len(addresses), **opts)
        writes(work, list(addresses))

    def compare(other):
        subprocess.run(['qemu-img', 'compare', '-q', '-f', 'raw', '-F', 'raw', disk, other], check=True)

    control('cancel at confirmation', [END], 'a', confirm='esc')
    control('different rescue', [BLOCKED], medium=build / 'installed-mbr.img')
    control('wrong ATA serial', [BLOCKED], serial=TARGET_SERIALS[1])
    for name, lba, offset, byte, key in (
            ('changed original stage', STAGE + 1, 30, b'!', None),
            ('unrecognized EBR code', TABLES[1], 12, b'!', None),
            ('management volume visible', TABLES[2], 450, b'\x06', None),
            ('foreign new-stage sector', FIRST + 4, 400, b'!', None),
            ('unprepared L3', L3.start, 67, b'!', 'a'),
            ('unrecognized visible-layout prefix', TABLES[3], 450, b'\x0b', None)):
        with sector_change(disk, lba, offset, byte) as inject:
            inject()
            control(name, [BLOCKED], key)
    compare(original)
    control('enable shared HDD menu', [READY, END], 'a', new)
    expected = work / 'enabled.raw'
    subprocess.run(['qemu-img', 'convert', '-f', 'raw', '-O', 'raw', original, expected], check=True)
    for lba, data in new.items():
        store(expected, lba, data)
    compare(expected)
    control('enable again', [READY, END], 'a')
    control('restore earlier release', [RESTORED, END], 'r', reversed_lbas)
    compare(original)
    # Simulate loss of power with the new stage selected and only L1 exposed.
    for lba, data in new.items():
        if lba != TABLES[3]:
            store(disk, lba, data)
    boot(qemu, bios, work, 'mixed EBR state cannot hand off', disk, None, ['RB HDD MENU BLOCKED'],
         serial=TARGET_SERIALS[0])
    if lang == 'de':
        control('finish interrupted activation on CHS', [READY, END], 'a', [TABLES[3]],
                rom=build / 'int13-no-edd.rom')
    else:
        control('reverse interrupted activation', [RESTORED, END], 'r', reversed_lbas[1:])
        compare(original)
        control('enable for file tests', [READY, END], 'a', new)
    compare(expected)

    qualify_t15(qemu, bios, work, disk, views, repair_floppy, rescue, ui, lang)
    compare(expected)
    qualify_t15_vbr(qemu, bios, work, disk, views, repair_floppy, rescue, ui, lang, expected)
    compare(expected)
    qualify_t15_bootstrap(qemu, bios, work, disk, views, repair_floppy, rescue, ui, lang, expected)
    compare(expected)
    qualify_fat_repair(qemu, bios, work, disk, views, fat_floppy, rescue, ui, lang)
    compare(expected)
    qualify_stage_repair(qemu, bios, work, disk, views, stage_floppy, rescue, ui, lang, nasm)
    compare(expected)
    qualify_switch_repair(qemu, bios, work, disk, views, switch_floppy, rescue, ui, lang, build, expected)
    compare(expected)

    def guest(name, previous, selected, argument, code, screen_lines, *, ranges=(), floppy=probe, menu_key=None):
        keys = [(prompts[previous - 1], menu_key or ('d', 'w', '8')[selected - 1]), ('RB VIEW TEST SHELL', argument)]
        boot(qemu, bios, work, name, disk, floppy, ['RB VIEW TEST END'], keys=keys, boot_order='c',
             serial=TARGET_SERIALS[0], hdd_sectors=int(previous != selected), guest_write_ranges=ranges)
        log = (work / 'debug.log').read_text(encoding='cp437').splitlines()
        screen = [s.rstrip() for s in screen_rows((work / 'vga.bin').read_bytes())]
        if (f'RB HDD MENU P{selected} HANDOFF' not in log or f'RB VIEW EXIT {code}' not in log
                or any(s not in screen for s in screen_lines)):
            raise ValueError(f'{name}: unexpected boot or DOS result\n' + '\n'.join(screen))
        if previous != selected:
            writes(work, [0])
        if sector(disk, 0) != views[selected - 1]:
            raise ValueError('Wrong primary MBR following selection')

    def shared_rows(selected):
        rows = [f'C: P{selected} (FAT{16 if selected == 1 else 32})', 'D: L1 (FAT16)',
                f'RB DRIVE SHARED P{selected} PASS']
        if selected != 1:
            rows.append('E: L3 (FAT32)')
        return rows

    for previous, selected in ((3, 1), (1, 2), (2, 3)):
        guest('shared view', previous, selected, str(selected + 3), 0, shared_rows(selected))
        guest('strict hidden view rejects exposed shares', selected, selected, ('d', 'w', '8')[selected - 1],
              1, ['RB DRIVE FAIL'])
    guest('missing DOS witness', 3, 3, '3', 1, ['RB SHARE FILE FAIL'])
    guest('switch to P1', 3, 1, '4', 0, ['RB DRIVE SHARED P1 PASS'])
    guest('wrong OS cannot write', 1, 1, '2', 1, ['RB DRIVE FAIL'])
    guest('DOS creates FAT16 witness', 1, 1, '1', 0, ['RB SHARE FILE P1 PASS'], ranges=((L1, L1 + L1_LENGTH),))
    guest('DOS repeat only reads', 1, 1, '1', 0, ['RB SHARE FILE P1 PASS'])
    guest('switch to P2', 1, 2, '5', 0, ['RB DRIVE SHARED P2 PASS'])
    guest('95 reads FAT16 and creates FAT32 witness', 2, 2, '2', 0, ['RB SHARE FILE P2 PASS'],
          ranges=((L3.start, L3.start + L3.length),))
    guest('95 repeat only reads', 2, 2, '2', 0, ['RB SHARE FILE P2 PASS'])
    guest('98 reads both after cold boot', 2, 3, '3', 0, ['RB SHARE FILE P3 PASS'])

    for old, slot, relative in ((3, 1, 'g'), (1, 2, 'h'), (2, 3, 'i')):
        guest('EBR-relative mounted volumes', old, slot, relative, 0,
              shared_rows(slot) + [f'RB SHARE FILE P{slot} PASS'])
    for old, fault in ((3, 'j'), (1, 'k')):
        guest('EBR-relative volume with unverified serial', old, 1, fault, 2, ['RB DRIVE UNVERIFIED'])
    guest('return to P3 before recovery', 1, 3, '6', 0, shared_rows(3))

    def read_recovered_files(slot):
        guest(f'Enter boots repaired P{slot}', slot, slot, str(slot), 0,
              shared_rows(slot) + [f'RB SHARE FILE P{slot} PASS'], menu_key='ret')

    qualify_recovered_files(qemu, bios, work, disk, views, switch_floppy, rescue, ui, lang, read_recovered_files)
    with sector_change(disk, L1 + 1 + 2 * 255 + 32, 0, b'!') as inject:
        inject()
        guest('existing different file is preserved', 3, 1, '1', 1, ['RB SHARE FILE FAIL'])
        guest('switch back to P3', 1, 3, '6', 0, ['RB DRIVE SHARED P3 PASS'])
    control('restore after real guest writes', [RESTORED, END], 'r', reversed_lbas)
    control('restore again', [RESTORED, END], 'r')
    boot(qemu, bios, work, 'previous HDD stage boots again', disk, probe, ['RB VIEW TEST END'],
         boot_order='c', keys=[(three_messages(prev)['TM_LAST'], 'ret'), ('RB VIEW TEST SHELL', '8')],
         serial=TARGET_SERIALS[0])
    screen = [s.rstrip() for s in screen_rows((work / 'vga.bin').read_bytes())]
    if 'RB DRIVE P3 PASS' not in screen or rescue.read_bytes() != original_rescue:
        raise ValueError('Hidden HDD view or external rescue changed')
    control('re-enable with user files', [READY, END], 'a', new)
    guest('witnesses survived hiding and re-enabling', 3, 3, '3', 0, ['RB SHARE FILE P3 PASS'])

    if lang == 'de':
        # Each read pass uses a fresh handle after QEMU has closed the target.
        plan = json.loads(PROFILE.read_bytes())
        command = work / 't14-write.com'
        subprocess.run([nasm, '-Werror', '-f', 'bin', ROOT / 'tests/format/t14_write.asm', '-o', command], check=True)
        floppy = work / 't14-write.img'
        floppy.write_bytes(boot_floppy(probe.read_bytes()[:SECTOR], {b'RBVIEW  COM': command.read_bytes()}))

        def measure(stage, previous=None):
            with disk.open('rb') as stream:
                return capture(RawDisk(stream), plan, 'RB01ABCD', stage, previous)

        prior = measure(0)
        for slot, volume in enumerate(plan['primary'][:3], 1):
            guest('select T14 primary', 3 if slot == 1 else slot - 1, slot, str(slot + 3), 0,
                  [f'RB DRIVE SHARED P{slot} PASS'])
            start = volume['start_lba']
            guest('write T14 file through DOS', slot, slot, ('d', 'w', '8')[slot - 1], 0, [],
                  ranges=((start, start + volume['sectors']),), floppy=floppy)
            current = measure(slot, prior)
            if current['result'] != 'PASS':
                raise ValueError(f'T14 P{slot}: {current}')
            print(f'FreeDOS QEMU: RB T14 P{slot} PASS', flush=True)
            prior = current


class RawDisk:
    def __init__(self, stream):
        self.stream = stream

    def read(self, offset, count):
        self.stream.seek(offset)
        data = self.stream.read(count)
        if len(data) != count:
            raise ValueError('Short raw image read')
        return data

    def transfer(self, offset, count, consume):
        while count:
            data = self.read(offset, min(1024 * 1024, count))
            consume(data)
            offset += len(data)
            count -= len(data)


def run(qemu, bios):
    out, cache = ROOT / 'build/shared-menu', ROOT / 'build/freedos-2046'
    out.mkdir(exist_ok=True)
    controls = builds('shared-menu')
    freedos(cache)
    name = 'ke2046_386f16.zip'
    download(dict(url='https://github.com/FDOS/kernel/releases/download/ke2046/' + name,
                  sha256='1e672ddd67fbd6158e37cf9d2682fbb224f744feaf4d9a382fca228ab81d46aa'), cache / name)
    with zipfile.ZipFile(cache / name) as archive:
        kernel = archive.read('bin/kernel.sys')
    with tempfile.TemporaryDirectory(dir=out) as temp:
        work = Path(temp)
        probe_dir = work / 'probe'
        probe_dir.mkdir()
        _, probes = drive_kit(probe_dir)
        members = {'README.md': (ROOT / 'docs/SharedMenu.md').read_bytes()}
        for lang, folder in LANGUAGES.items():
            members[folder + '/' + FLOPPY] = (controls[lang][0] / 'shared-menu.img').read_bytes()
            members[folder + '/' + PROBE] = (probes / folder / PROBE).read_bytes()
        kit, shipped = write_kit(work, KIT, members)

        def recovery_kit(stem, name, guide):
            directory = work / stem
            directory.mkdir()
            controls = builds(stem)
            members = {f'{folder}/{stem}.img': (controls[lang][0] / (stem + '.img')).read_bytes()
                       for lang, folder in LANGUAGES.items()}
            members['README.md'] = (ROOT / 'docs' / guide).read_bytes()
            return write_kit(directory, name, members)

        repair_kit, repairs = recovery_kit('t15', 'RetroBoot-T15.zip', 'T15.md')
        fat_kit, fat = recovery_kit('fat-repair', 'RetroBoot-FAT-Recovery.zip', 'FATRecovery.md')
        stage_kit, stages = recovery_kit('stage-repair', 'RetroBoot-Stage2-Recovery.zip', 'Stage2Recovery.md')
        switch_kit, switches = recovery_kit('switch-repair', 'RetroBoot-Switch-Recovery.zip', 'SwitchRecovery.md')
        for lang, folder in LANGUAGES.items():
            with tempfile.TemporaryDirectory(dir=work) as run_dir:
                campaign(Path(run_dir), qemu, bios, shipped, controls, lang, kernel,
                         repairs / folder / 't15.img', fat / folder / 'fat-repair.img', stages / folder / 'stage-repair.img',
                         switches / folder / 'switch-repair.img')
        for archive in (kit, repair_kit, fat_kit, stage_kit, switch_kit):
            archive.replace(out / archive.name)
            print(f'{archive.name} {sha256(out / archive.name)}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    args = parser.parse_args()
    run(shutil.which(args.qemu) or args.qemu, args.bios)
