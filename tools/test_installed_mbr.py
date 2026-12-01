"""Boot the saved native MBR from the packaged rescue floppy on disposable disks."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import zipfile

from build_hdd import ROOT, SECTOR, write_fixture
from install_reference import TARGET_SERIALS, mbr_rescue_label
from rescue_text import load_catalog
from setup_toolchain import LOCK, TOOLCHAIN, sha256
from test_fat_format_plan import LANGUAGES, builds
from test_install_media import boot, write_kit
from test_install_plan import TABLES
from test_install_target import sector_change
from test_installed_boot import FLOPPY as START_FLOPPY, ROOT_LBA, expected_record, fixture, io_sector

KIT = 'RetroBoot-OSR2-MBR-Rettung.zip'
FLOPPY = 'mbr-rettung.img'
END, BLOCKED, HANDOFF = ('RB SAVED MBR ' + suffix for suffix in ('END', 'BLOCKED', 'HANDOFF'))
NATIVE, DOS = 'RB NATIVE MBR PASS', 'RB P2 DOS PASS'


def exchange(q, path, writable):
    q.call('blockdev-change-medium', {'device': 'floppy', 'filename': str(path),
           'format': 'raw', 'read-only-mode': 'read-write' if writable else 'read-only'})


def campaign(work, qemu, bios, disk, shipped, starts, lang):
    ui = load_catalog(lang)
    original = (shipped / LANGUAGES[lang] / FLOPPY).read_bytes()
    label = mbr_rescue_label()
    if original[-3 * SECTOR:] != label + bytes(SECTOR) + label:
        raise ValueError('Rescue floppy was already used')
    with disk.open('rb') as image:
        mbr = image.read(SECTOR)
    proof = expected_record(disk)
    working, prior, blank = (work / name for name in (FLOPPY, START_FLOPPY, 'blank-start.img'))
    working.write_bytes(original)
    prior.write_bytes(starts)
    blank.write_bytes(starts)
    bound = original[:-2 * SECTOR] + mbr + proof
    boot(qemu, bios, work, f'{lang} enroll launcher', disk, prior, [ui['IB_SAVED'], 'RB P2 END'],
         serial=TARGET_SERIALS[0], keys=[(ui['IB_SAVE'], '2'), (ui['IB_START'], 'esc')],
         readonly=False, phase_write=True)
    if prior.read_bytes() != starts[:-SECTOR] + proof:
        raise ValueError('Enrolled source differs from independent reference')

    request, save, start = (ui['MR_REQUEST'], 'ret'), (ui['MR_RETURN'], 's'), (ui['MR_START'], 'ret')

    def case(name, lines, *, source=None, destination=None, writable=True, at=None,
             change=None, differ=False, **opts):
        def before(q, prompt):
            if prompt == request[0]:
                exchange(q, source or prior, False)
            elif prompt == save[0]:
                exchange(q, destination or working, writable)
            if at == prompt:
                q.call('stop')
                change(q)
                q.call('cont')
        boot(qemu, bios, work, f'{lang} {name}', disk, working, lines,
             serial=opts.pop('serial', TARGET_SERIALS[0]), before_key=before, **opts)
        log = (work / 'debug.log').read_text(encoding='cp437').splitlines()
        if [line for line in log if line in (HANDOFF, NATIVE, DOS)] != ([HANDOFF, NATIVE, DOS] if DOS in lines else []):
            raise ValueError(f'{name}: wrong MBR or operating system handoff order')
        if DOS in lines and (ui['MR_DIFFER'] in log) != differ:
            raise ValueError(f'{name}: unexpected live MBR comparison')

    def blocked(name, reason, **opts):
        case(name, [ui[reason], BLOCKED], **opts)

    if lang == 'de':
        case('cancel import', [END], keys=[(request[0], 'esc')])
        case('cancel save', [END], keys=[request, (save[0], 'esc')])
        blocked('unenrolled launcher', 'MR_PROOF', source=blank, keys=[request])
        blocked('rescue medium offered as launcher', 'MR_PROOF', source=working, keys=[request])
        blocked('wrong ATA identity', 'FR_SOURCE_BAD', serial=TARGET_SERIALS[1])
        blocked('second hard disk', 'IM_ISOLATE', extra=work / 'extra.raw')
        blocked('write-protected rescue floppy', 'MR_WRITE', writable=False, keys=[request, save])
        blocked('launcher still in drive at save', 'MR_MEDIUM', destination=prior, keys=[request, save])
        with sector_change(disk, 0, 330, b'x') as change:
            blocked('disk changes before save', 'IB_CHANGED', keys=[request, save],
                    at=save[0], change=lambda q: change())
        with sector_change(disk, 0, 330, b'x') as change:
            change()
            blocked('reference from different startup state', 'IB_CHANGED', keys=[request])
        for name, offset, replacement in [('blank native MBR', 0, bytes(440)),
                                          ('uninstalled MBR', 0, b'\xcd\x18\xeb\xfe'),
                                          ('RetroBoot native code', 432, b'RBM1')]:
            with sector_change(disk, 0, offset, replacement) as change:
                change()
                blocked(name, 'MR_NATIVE')
        with sector_change(working, 2878, 0, mbr[:24]) as change:
            change()
            blocked('torn uncommitted MBR', 'MR_PARTIAL', keys=[request, save])
        with sector_change(working, 2879, 0, b'X') as change:
            change()
            blocked('torn commit', 'MR_MEDIUM')
        if working.read_bytes() != original:
            raise ValueError('Aborted capture modified rescue floppy')

    case('capture and boot', [DOS], keys=[request, save, start], floppy_writes=[2878, 2879])
    if working.read_bytes() != bound:
        raise ValueError('Wrong saved bytes after capture')
    case('cold boot from read-only rescue floppy', [DOS], keys=[start])

    if lang == 'de':
        with sector_change(working, 2879, 508, bytes([proof[508] ^ 1])) as change:
            change()
            blocked('corrupt saved reference', 'MR_MEDIUM')
        with sector_change(working, 2878, 72, bytes([mbr[72] ^ 1])) as change:
            change()
            blocked('corrupt saved MBR', 'IB_CHANGED')
        with sector_change(working, 2877, 0, b'x') as change:
            change()
            blocked('wrong rescue label', 'MR_MEDIUM')
        for name, lba, offset, data, reason in [
            ('protected MBR byte', 0, 444, b'x', 'MR_TAIL'),
            ('different EBR', TABLES[-1], 43, b'x', 'IB_CHANGED'),
            ('missing system file', ROOT_LBA + 16, 0, b'\xe5', 'IB_FILES')]:
            with sector_change(disk, lba, offset, data) as change:
                change()
                blocked(name, reason)
        with disk.open('rb') as image:
            image.seek(ROOT_LBA * SECTOR + 28)
            number, offset = divmod(struct.unpack('<I', image.read(4))[0] - 1, SECTOR)
            last = io_sector(number)
            image.seek(last * SECTOR + offset)
            different = bytes([image.read(1)[0] ^ 1])
        with sector_change(disk, last, offset, different) as change:
            blocked('loader changed at Enter', 'IB_CHANGED', keys=[start],
                    at=start[0], change=lambda q: change())
        blocked('floppy exchanged at Enter', 'MR_MEDIUM', keys=[start],
                at=start[0], change=lambda q: exchange(q, prior, False))
        if working.read_bytes() != bound:
            raise ValueError('Cold boot or refusal rewrote rescue medium')
        working.write_bytes(original[:-2 * SECTOR] + mbr + label)
        case('resume fully written payload', [ui['MR_SAVED'], END],
             keys=[request, save, (start[0], 'esc')], floppy_writes=[2879])

    with sector_change(disk, 0, 0, bytes(440)) as change:
        change()
        opts = {'rom': ROOT / 'build/rescue/int13-no-edd.rom'} if lang == 'en' else {}
        case('rescue with all live boot code erased', [DOS], keys=[start], differ=True, **opts)
        with disk.open('rb') as image:
            if image.read(SECTOR) != bytes(440) + mbr[440:]:
                raise ValueError('Rescue boot changed the hard disk')
    if working.read_bytes() != bound or prior.read_bytes() != starts[:-SECTOR] + proof:
        raise ValueError('Unexpected change to the saved MBR or the enrollment floppy')


def run(qemu, bios, start_kit=None):
    output = ROOT / 'build/installed-mbr'
    output.mkdir(exist_ok=True)
    controls = builds('installed-mbr')
    if start_kit:
        with zipfile.ZipFile(start_kit) as archive:
            starts = {lang: archive.read(f'{folder}/{START_FLOPPY}') for lang, folder in LANGUAGES.items()}
    else:
        starts = {lang: (build[0] / 'installed-boot.img').read_bytes() for lang, build in builds('installed-boot').items()}
    with tempfile.TemporaryDirectory(dir=output) as directory:
        work = Path(directory)
        members = {f'{folder}/{FLOPPY}': (controls[lang][0] / 'installed-mbr.img').read_bytes()
                   for lang, folder in LANGUAGES.items()}
        members['README.md'] = (ROOT / 'docs/InstalledMbrRescue.md').read_bytes()
        kit, shipped = write_kit(work, KIT, members)
        disk = fixture(work, freedos_loader=True)
        nasm = TOOLCHAIN / ('nasm-' + json.loads(LOCK.read_bytes())['nasm']['version']) / 'nasm'
        code = work / 'native.bin'
        subprocess.run([nasm, '-Werror', '-f', 'bin', ROOT / 'tests/format/native_mbr.asm', '-o', code], check=True)
        if code.stat().st_size != 440:
            raise ValueError('Native boot code would overwrite protected MBR data')
        with disk.open('r+b') as image:
            image.write(code.read_bytes())
        write_fixture(work / 'extra.raw', disk.stat().st_size, {})
        boot(qemu, bios, work, 'native hard-disk baseline', disk, None, [DOS], serial=TARGET_SERIALS[0])
        transcript = (work / 'debug.log').read_text(encoding='cp437').splitlines()
        if [line for line in transcript if line in (HANDOFF, NATIVE, DOS)] != [NATIVE, DOS]:
            raise ValueError('Native MBR did not boot the test OS directly')
        for lang in LANGUAGES:
            campaign(work, qemu, bios, disk, shipped, starts[lang], lang)
        kit.replace(output / KIT)
    print(f'{KIT} {sha256(output / KIT)}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    parser.add_argument('--start-kit', type=Path, help='exercise the previous packaged p2-start.img')
    args = parser.parse_args()
    run(shutil.which(args.qemu) or args.qemu, args.bios, args.start_kit)
