"""Build the external media kit and cold-boot the shipped controls and FreeDOS probes."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile

from build_dos_guest import boot_floppy, freedos, kernel_parts
from build_hdd import ROOT, SECTOR
from build_rescue_iso import package as bootable_cd
from install_reference import media_states
from osr2_loader import win98_setup_messages
from rescue_text import load_catalog
from setup_toolchain import sha256
from test_dos_countdown import compare
from test_fat_format_plan import GEOMETRY, LANGUAGES, builds
from test_fat_format_review import MODEL
from test_install_plan import START, TABLES
from test_install_view import BACKUP, FLOPPY as VIEW, SERIALS, SYSTEM, package as view_kit
from test_menu import Qmp, screen_rows, wait_marker

KIT = 'RetroBoot-Startmedium.zip'
CONTROL, DOS, CD = 'install-media.img', 'medientest.img', 'medientest.iso'


def probe_floppy(work, nasm, boot, kernel, lang, *, volume_serial=None, p3=False, installer_slot=None):
    if p3 and volume_serial is None:
        raise ValueError('The P3 drive check requires its volume serial')
    ui = win98_setup_messages(lang) if p3 else load_catalog(lang)
    prefix = 'WS' if p3 else ('IM' if volume_serial is None else 'IT')
    if installer_slot is not None:
        if installer_slot not in START or p3 or volume_serial is None:
            raise ValueError('The installer probe requires one slot and its volume serial')
        prefix = 'WZ'
    lines = {name: ui[prefix + suffix] for name, suffix in
             (('title', '_DOS_TITLE'), ('observed', '_DOS_OK'), ('unexpected', '_DOS_BAD'))}
    (work / 'media_guest_text.inc').write_text(
        ''.join(label + ' db ' + ','.join(map(str, value.encode('cp437'))) + ',13,10,0\n'
                for label, value in lines.items()), encoding='ascii')
    probe = work / 'RBMEDIA.COM'
    flags = [] if volume_serial is None else [f'-DRB_TARGET_SERIAL={volume_serial}']
    if installer_slot:
        flags.append('-DRB_INSTALLER_PROBE=1')
    if installer_slot == 1:
        flags.append('-DRB_TARGET_P1=1')
    if p3 or installer_slot == 3:
        flags.append('-DRB_TARGET_P3=1')
    subprocess.run([nasm, *flags, '-Werror', '-f', 'bin', ROOT / 'tests/format/media_guest.asm',
                    '-o', probe], cwd=work, check=True)
    files = {b'KERNEL  SYS': kernel, b'FDCONFIGSYS': b'SHELL=A:\\RBMEDIA.COM\r\n',
             b'RBMEDIA COM': probe.read_bytes()}
    return boot_floppy(boot, files)


def write_kit(work, filename, members):
    kit, shipped = work / filename, work / 'delivered'
    with zipfile.ZipFile(kit, 'x') as archive:
        for name, data in members.items():
            archive.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(kit) as archive:
        archive.extractall(shipped)
    if any((shipped / name).read_bytes() != data for name, data in members.items()):
        raise ValueError('Kit member differs')
    return kit, shipped


def package(work):
    view = work / 'view'
    view.mkdir()
    _, earlier, raw, _ = view_kit(view, builds('install-view'))
    cache = ROOT / 'build/freedos-2046'
    freedos(cache)
    nasm, boot, kernel, members = kernel_parts(work, cache)
    controls = builds('install-media')
    members.update({name: (earlier / name).read_bytes() for name in (SYSTEM, BACKUP)})
    for lang, folder in LANGUAGES.items():
        medium = probe_floppy(work, nasm, boot, kernel, lang)
        members[f'{folder}/{CONTROL}'] = (controls[lang][0] / CONTROL).read_bytes()
        members[f'{folder}/{VIEW}'] = (earlier / folder / VIEW).read_bytes()
        members[f'{folder}/{DOS}'] = medium
        members[f'{folder}/{CD}'] = bootable_cd(
            medium, volume_id='RB_MEDIA_TEST', application='RETROBOOT FREEDOS MEDIA TEST',
            image_path='/MEDIA.IMG;1', readme_text=b'RetroBoot external media test. See README.md in the kit.\r\n')
    members['README.md'] = (ROOT / 'docs/InstallationMedia.md').read_bytes()
    kit, shipped = write_kit(work, KIT, members)
    return kit, shipped, raw


def boot(qemu, bios, work, name, disk, floppy, expected, *, cd=None, extra=None, extra_pos=(1, 0),
         serial=SERIALS[0], keys=(), readonly=True, phase_write=False, hdd_sectors=0,
         swap_at=None, before_key=None, secondary_readback=None, extra_serial=SERIALS[1], timeout=30,
         floppy_writes=None, rom=None, progress=(), boot_order=None, guest_write_ranges=(),
         read_faults=None):
    log, vga, trace = work / 'debug.log', work / 'vga.bin', work / 'block.trace'
    log.unlink(missing_ok=True)
    trace.unlink(missing_ok=True)
    cyls, heads, spt = GEOMETRY
    args = [qemu, '-L', str(bios.parent), '-bios', bios, '-machine', 'pc-i440fx-8.2,accel=tcg',
            '-cpu', '486', '-m', '16', '-nodefaults', '-display', 'none', '-vga', 'std',
            '-monitor', 'none', '-nic', 'none', '-serial', 'none', '-qmp', 'stdio',
            '-global', 'isa-debugcon.iobase=0xe9', '-debugcon', 'file:' + str(log),
            '-trace', f'enable=blk_co_pwritev,file={trace}',
            '-boot', boot_order or ('a' if floppy else ('d' if cd else 'c')), '-no-reboot']
    if rom:
        args += ['-option-rom', str(rom)]
    for device, path, ident, pos in [('target', disk, serial, (0, 0)), ('backup', extra, extra_serial, extra_pos)]:
        if path:
            fmt = 'vdi' if path.suffix == '.vdi' else 'raw'
            source = f'blkdebug:{read_faults}:{path}' if read_faults and device == 'target' else path
            args += ['-drive', f'file={source},if=none,format={fmt},id={device},cache=writethrough',
                     '-device', f'ide-hd,drive={device},bus=ide.{pos[0]},unit={pos[1]},model={MODEL},serial={ident},'
                                f'lcyls={cyls},lheads={heads},lsecs={spt}']
    if floppy:
        args += ['-drive', f'file={floppy},if=floppy,id=floppy,format=raw,readonly={"on" if readonly else "off"}']
    if cd:
        args += ['-drive', f'file={cd},if=none,format=raw,media=cdrom,id=cd,readonly=on',
                 '-device', 'ide-cd,drive=cd,bus=ide.1,unit=0']
    if secondary_readback is not None:
        if cd or (extra and extra_pos[0] == 1):
            raise ValueError('Constant readback requires an unoccupied secondary channel')
        # The shipped floppy executes its ordinary IN/OUT instructions. These ISA ports
        # supply VirtualBox's static empty-bus response (or one conflicting register).
        for port, value in zip((*range(0x171, 0x178), 0x376), secondary_readback, strict=True):
            args += ['-chardev', f'null,id=port{port}', '-device',
                     f'isa-debugcon,iobase={port},chardev=port{port},readback={value}']
    with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=1, text=True) as proc:
        try:
            q = Qmp(proc)
            for prompt, key in keys:
                wait_marker(proc, log, prompt + '\n', timeout=timeout, encoding='cp437')
                if before_key:
                    before_key(q, prompt)
                if swap_at and prompt == swap_at[0]:
                    q.call('blockdev-change-medium', {'device': 'floppy', 'filename': str(swap_at[1]),
                           'format': 'raw', 'read-only-mode': 'read-write'})
                q.call('send-key', {'keys': [{'type': 'qcode', 'data': key}], 'hold-time': 30})
            for item in progress:
                marker, occurrence = item if isinstance(item, tuple) else (item, 1)
                wait_marker(proc, log, marker + '\n', timeout=timeout, encoding='cp437', occurrence=occurrence)
            wait_marker(proc, log, expected[-1] + '\n', timeout=timeout, encoding='cp437')
            q.call('stop')
            q.call('pmemsave', {'val': 0xb8000, 'size': 4000, 'filename': str(vga)})
            screen = '\n'.join(screen_rows(vga.read_bytes()))
            transcript = log.read_text(encoding='cp437').splitlines()
            if any(line not in screen or line not in transcript for line in expected):
                raise ValueError(f'{name}: expected {expected} in {screen}')
            writes = {dev['device']: dev['stats']['wr_bytes'] for dev in q.call('query-blockstats')
                      if dev.get('device')}
            if guest_write_ranges:
                target_ok = not hdd_sectors and writes.get('target', 0) > 0
            else:
                target_ok = writes.get('target') == hdd_sectors * SECTOR
            if not target_ok or writes.get('backup', 0) or writes.get('cd', 0):
                raise ValueError(f'{name}: unexpected disk writes {writes}')
            q.call('quit')
            if proc.wait(timeout=5):
                raise ValueError(f'{name}: QEMU exit error')
        except Exception as error:
            debug = log.read_text(encoding='cp437') if log.exists() else ''
            raise ValueError(f'{name}: {error}\n{debug}') from error
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
    # The floppy controller does not report completed writes in blockstats on
    # every QEMU version. Observe exact writes at the block layer instead.
    if not hdd_sectors:
        bus = trace.read_text()
        writes = [(int(pos), int(size)) for pos, size in re.findall(
            r'blk_co_pwritev[^\n]*offset[ =]+(\d+)[, ]+bytes[ =]+(\d+)', bus)]
        if guest_write_ranges:
            if (not writes or bus.count('blk_co_pwritev') != len(writes)
                    or any(pos % SECTOR or size <= 0 or size % SECTOR or not any(
                        first * SECTOR <= pos and pos + size <= end * SECTOR for first, end in guest_write_ranges)
                           for pos, size in writes)):
                raise ValueError(f'{name}: guest writes outside the expected data volume: {writes}')
            print(f'{name}: {", ".join(expected)}, {len(writes)} guest writes', flush=True)
            return
        if floppy_writes is None:
            floppy_writes = (2879,) if phase_write else ()
        if bus.count('blk_co_pwritev') != len(writes) or writes != [(lba * SECTOR, SECTOR) for lba in floppy_writes]:
            raise ValueError(f'{name}: unexpected physical writes {writes}')
    print(f'{name}: {", ".join(expected)}', flush=True)


def campaign(qemu, bios, work, shipped, raw, lang):
    folder = shipped / LANGUAGES[lang]
    ui = load_catalog(lang)
    target, backup, control = work / 'target.vdi', shipped / BACKUP, work / CONTROL
    original = (folder / CONTROL).read_bytes()
    control.write_bytes(original)
    shutil.copyfile(shipped / SYSTEM, target)
    keys = [(ui['IM_OFFER'], 'h'), (ui['IM_CONFIRM'], '2')]
    prepared, handoff = media_states()
    if original[-1024:] != prepared * 2:
        raise ValueError('Wrong initial phase records')

    def case(name, disk, floppy, lines, **options):
        boot(qemu, bios, work, lang + ' ' + name, disk, floppy, lines, **options)

    def refused(name, reason, **options):
        case(name, options.pop('disk', target), control, [ui[reason], 'RB MEDIA BLOCKED'], **options)

    def view(action):
        apply = action == 'APPLY'
        case(action, target, folder / VIEW, ['RB INSTALL VIEW ' + action + ' PASS', 'RB INSTALL VIEW END'],
             keys=[(ui['IV_' + action], 'a' if apply else 'r'), (ui['FW_CONFIRM'], '2')],
             extra=backup, hdd_sectors=3)

    refused('unapplied tables', 'IM_VIEW')
    view('APPLY')
    for pos in ((1, 0), (0, 1), (1, 1)):
        case(f'second disk {pos}', target, control, [ui['IM_BIOS_COUNT'] + ' 2', 'RB MEDIA BLOCKED'],
             extra=backup, extra_pos=pos)
    floating = [0x7f] * 8
    if lang == 'de':
        for index in range(6):  # Error through Drive/Head; Status still reads 0x7F.
            mixed = floating.copy()
            mixed[index] = 0
            case(f'mixed readback at {0x171 + index:#x}', target, control,
                 [ui['IM_SECONDARY_MASTER'] + ' 0x7F', 'RB MEDIA BLOCKED'], secondary_readback=mixed,
                 readonly=False)
        if control.read_bytes() != original:
            raise ValueError('An ambiguous IDE response modified the control floppy')
    empty_control = work / 'empty-channel.img'
    empty_control.write_bytes(original)
    case('VirtualBox empty secondary channel', target, empty_control, [ui['IM_ACTIVE'], 'RB MEDIA HANDOFF ARMED'],
         secondary_readback=floating, keys=keys, readonly=False, phase_write=True)
    if empty_control.read_bytes() != original[:-SECTOR] + handoff:
        raise ValueError('Empty-bus handoff did not produce the canonical phase record')
    case('cold return with empty secondary channel', target, empty_control,
         ['RB MEDIA HANDOFF PENDING', ui['IM_ACTIVE'], 'RB MEDIA END'], secondary_readback=floating)
    refused('wrong target', 'FR_SOURCE_BAD', serial=SERIALS[1])
    case('cancel', target, control, ['RB MEDIA END'], keys=[keys[0], (ui['IM_CONFIRM'], 'esc')], readonly=False)
    refused('write protected', 'IM_WRITE', keys=keys)
    foreign = work / 'foreign.img'
    shutil.copyfile(folder / DOS, foreign)
    refused('early floppy swap', 'IM_STATE', keys=keys, readonly=False, swap_at=(ui['IM_CONFIRM'], foreign))
    if sha256(foreign) != sha256(folder / DOS) or control.read_bytes() != original:
        raise ValueError('Refused or cancelled handoff changed a floppy')

    if lang == 'de':
        altered = work / 'altered.raw'
        subprocess.run(['qemu-img', 'convert', '-O', 'raw', target, altered], check=True)
        for lba, offset, reason in ((TABLES[2], 60, 'IM_VIEW'), (TABLES[3], 450, 'IM_VIEW'),
                                    (START[2] + 6, 50, 'IP_OCCUPIED')):
            with altered.open('r+b', buffering=0) as f:
                f.seek(lba * SECTOR + offset)
                old = f.read(1)
                f.seek(-1, 1)
                f.write(bytes([old[0] ^ (0x10 if offset == 450 else 1)]))
            refused(f'alteration at {lba}', reason, disk=altered)
            with altered.open('r+b') as f:
                f.seek(lba * SECTOR + offset)
                f.write(old)
        def change_before_confirmation(q, prompt):
            if prompt == ui['IM_CONFIRM']:
                q.call('stop')
                with altered.open('r+b', buffering=0) as f:
                    f.seek(TABLES[2] * SECTOR + 60)
                    f.write(b'X')
                q.call('cont')

        refused('table changed at confirmation', 'IM_VIEW', disk=altered, keys=keys,
                readonly=False, before_key=change_before_confirmation)
    case('arm with optical drive present', target, control, ['RB MEDIA HANDOFF ARMED', 'RB MEDIA END'],
         cd=folder / CD, keys=keys, readonly=False, phase_write=True)
    if control.read_bytes() != original[:-SECTOR] + handoff:
        raise ValueError('Expected exactly the canonical phase transition in sector B')
    for label, drive, optical in [('floppy', folder / DOS, None), ('CD', None, folder / CD)]:
        case('external FreeDOS ' + label, target, drive, [ui['IM_DOS_OK'], 'RB EXTERNAL DOS PASS'], cd=optical)
    case('cold return', target, control, ['RB MEDIA HANDOFF PENDING', ui['IM_ACTIVE'], 'RB MEDIA END'], readonly=False)
    with control.open('r+b') as f:
        f.seek(-3, 2)
        f.write(b'bad')
    refused('torn saved phase', 'IM_STATE')
    view('RESTORE')
    compare(target, raw)
    compare(backup, raw)
    case('DOS probe rejects restored P1', target, folder / DOS, [ui['IM_DOS_BAD'], 'RB EXTERNAL DOS BLOCKED'])


def run(qemu, bios):
    out = ROOT / 'build/install-media'
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as folder:
        work = Path(folder)
        kit, shipped, raw = package(work)
        hashes = {p: sha256(p) for p in shipped.rglob('*') if p.is_file()}
        for lang in LANGUAGES:
            campaign(qemu, bios, work, shipped, raw, lang)
        if any(sha256(p) != value for p, value in hashes.items()):
            raise ValueError('A distributed kit member changed')
        kit.replace(out / KIT)
    print(f'{KIT} {sha256(out / KIT)}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    args = parser.parse_args()
    run(shutil.which(args.qemu) or args.qemu, args.bios)
