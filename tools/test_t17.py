"""Cold-boot the published normal rescue IMG and ISO with no usable HDD bootstrap."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from build_hdd import ROOT, SECTOR
from build_inputs import check_build_inputs
from build_rescue_iso import inspect_iso
from rescue_file_fixtures import specifications
from rescue_text import LANGUAGES, load_catalog, metadata, output_name
from setup_toolchain import sha256
from test_menu import Qmp, expected_partitions, wait_marker
from test_rescue import check_file_screen, check_screen, trace_reads


def published_media(lang):
    floppy_dir = ROOT / 'build' / output_name('rescue', lang)
    cd_dir = ROOT / 'build' / ('rescue-iso-de' if lang == 'de' else 'rescue-iso')
    floppy = floppy_dir / 'retroboot-rescue.img'
    cd = cd_dir / 'retroboot-rescue.iso'
    catalog = inspect_iso(cd.read_bytes(), floppy.read_bytes())
    result = {}
    for kind, path in [('floppy', floppy), ('cdrom', cd)]:
        manifest = json.loads((path.parent / 'manifest.json').read_bytes())
        check_build_inputs(manifest, ROOT)
        digest = sha256(path)
        entry = manifest['artifacts'][path.name]
        if manifest['ui'] != metadata(lang) or entry['sha256'] != digest or entry['bytes'] != path.stat().st_size:
            raise ValueError(f'{lang}: rescue media differs from its manifest: {path.name}')
        if kind == 'cdrom' and any(entry[key] != value for key, value in catalog.items()):
            raise ValueError(f'{lang}: El Torito catalog differs from its manifest')
        result[kind] = path, digest
    return result


def boot(qemu, bios, work, lang, kind, medium, disk, mbr, capacity, spec, reads, *, select=None):
    strings = load_catalog(lang)
    trace, debug, vga = (work / name for name in ('block.trace', 'debug.log', 'vga.bin'))
    for path in (trace, debug):
        path.unlink(missing_ok=True)
    order = 'a' if kind == 'floppy' else 'd'
    args = [qemu, '-L', str(bios.parent), '-bios', str(bios), '-machine', 'pc-i440fx-8.2,accel=tcg',
            '-cpu', '486', '-m', '16', '-nodefaults', '-vga', 'std', '-display', 'none',
            '-boot', f'order={order},strict=on', '-serial', 'none', '-monitor', 'none', '-nic', 'none',
            '-no-reboot', '-qmp', 'stdio', '-global', 'isa-debugcon.iobase=0xe9', '-debugcon', f'file:{debug}',
            '-trace', f'events={work / "events.txt"},file={trace}']
    drive = f'file={str(medium).replace(",", ",,")},id=external,format=raw,readonly=on'
    if kind == 'floppy':
        args += ['-drive', drive + ',if=floppy']
    else:
        args += ['-drive', drive + ',if=none,media=cdrom', '-device', 'ide-cd,drive=external,bus=ide.1,unit=0']
    if disk:
        # Pin both geometries to prevent the emulator from reading LBA 0 to guess them.
        cyls = max(1, min(16383, capacity // (16 * 63)))
        fmt = 'vdi' if disk.suffix == '.vdi' else 'raw'
        args += ['-drive', f'file={str(disk).replace(",", ",,")},format={fmt},if=none,id=target',
                 '-device', f'ide-hd,drive=target,bus=ide.0,unit=0,cyls={cyls},heads=16,secs=63,'
                            f'lcyls={cyls},lheads=16,lsecs=63']

    with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1) as proc:
        try:
            q = Qmp(proc)
            # A selector can also verify an intentional loader stop. Keep the
            # same device, read-order and zero-write checks for those boots.
            if select is None:
                wait_marker(proc, debug, 'RB RESCUE READY', encoding='cp437')
                started = True
            else:
                started = select(q, proc, debug, vga)
            devices = {d['device']: d['inserted'] for d in q.call('query-block') if 'inserted' in d}
            expected = {'external', 'target'} if disk else {'external'}
            if set(devices) != expected or not devices['external']['ro'] or (disk and devices['target']['ro']):
                raise ValueError(f'Unexpected boot media or write protection: {devices.keys()}')
            # F4 must still be able to read the normal external image after boot.
            # Esc returns to the main page before Enter starts the first HDD probe.
            actions = [(None, 0), ('f4', 2), ('esc', 0), ('ret', 1)]
            boot_reads = 0
            for serial, (key, view) in enumerate(actions if started else []):
                if key:
                    q.call('send-key', {'keys': [{'type': 'qcode', 'data': key}], 'hold-time': 30})
                    wait_marker(proc, debug, f'RB RESCUE KEY {serial:04X} view={view:04X}', encoding='cp437')
                q.call('stop')
                q.call('pmemsave', {'val': 0xB8000, 'size': 4000, 'filename': str(vga)})
                # The floppy controller bypasses QEMU's per-device byte counters.
                # Only the external medium can contribute reads before Enter.
                if key is None:
                    boot_reads = trace.read_text().count('blk_co_preadv')
                    if not boot_reads:
                        raise ValueError('No block reads during external boot')
                if view == 2:
                    check_file_screen(vga.read_bytes(), strings, specifications()['file-missing'])
                    if trace.read_text().count('blk_co_preadv') <= boot_reads:
                        raise ValueError('F4 did not read the external medium')
                else:
                    check_screen(vga.read_bytes(), strings, view, spec, 'EDD', capacity, (0, 0), mbr)
                stats = {d['device']: d['stats'] for d in q.call('query-blockstats') if d.get('device')}
                expected_reads = reads if view == 1 else []
                hdd_bytes = stats['target']['rd_bytes'] if disk else 0
                if hdd_bytes != len(expected_reads) * SECTOR or any(s['wr_operations'] for s in stats.values()):
                    raise ValueError(f'Unexpected block I/O on view {view}, HDD bytes read {hdd_bytes}')
                q.call('cont')
            q.call('quit')
            if proc.wait(timeout=5):
                raise ValueError('QEMU failed to exit normally')
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
    events = trace.read_text()
    if trace_reads(events) != reads or 'ide_sector_write' in events or 'blk_co_pwritev' in events:
        raise ValueError('Unexpected HDD sector reads or guest writes in block trace')


def run(qemu, bios, vdi=None):
    out = ROOT / 'build' / 't17'
    out.mkdir(exist_ok=True)
    report = out / ('installed-vdi.json' if vdi else 'reference.json')
    report.unlink(missing_ok=True)
    media = {lang: published_media(lang) for lang in LANGUAGES}
    source = vdi or ROOT / 'build/rescue/disk-metadata-only.img'
    fmt = 'vdi' if vdi else 'raw'
    digest = sha256(source)
    if not vdi:
        manifest = json.loads((source.parent / 'manifest.json').read_bytes())
        if digest != manifest['artifacts'][source.name]['sha256']:
            raise ValueError('Reference HDD differs from its rescue manifest')
    results = []
    with tempfile.TemporaryDirectory(prefix='retroboot-t17-') as folder:
        work = Path(folder).resolve()
        disk = work / 'disposable.raw'
        subprocess.run(['qemu-img', 'convert', '-f', fmt, '-O', 'raw', source, disk], check=True)
        with disk.open('rb') as f:
            original = f.read(SECTOR)
        if original[432:436] != b'RBM1' or original[510:] != b'\x55\xaa':
            raise ValueError('A reference disk with a valid RetroBoot MBR is required')
        partitions = expected_partitions(disk)
        ebrs = [p['table'] for p in partitions if p['kind'] == 'L']
        capacity = disk.stat().st_size // SECTOR
        (work / 'events.txt').write_text('ide_sector_read\nide_sector_write\nblk_co_preadv\nblk_co_pwritev\n')
        cases = [
            ('no-hdd', None, dict(status=1), []),
            ('erased-mbr', bytes(SECTOR), dict(layout=2, signature=0), [0, 0]),
            ('bad-signature', original[:510] + bytes(2), dict(layout=2, signature=0, marker=1), [0, 0]),
            ('erased-boot-code', bytes(440) + original[440:],
             dict(entries=len(partitions), ebrs=len(ebrs)), [0, *ebrs, 0]),
        ]
        for name, sector, spec, reads in cases:
            if sector is not None:
                with disk.open('r+b') as f:
                    f.write(sector)
            for lang, images in media.items():
                for kind, (medium, checksum) in images.items():
                    boot(qemu, bios, work, lang, kind, medium, disk if sector is not None else None,
                         sector or bytes(SECTOR), capacity, spec, reads)
                    results.append(dict(language=lang, medium=kind, case=name, media_sha256=checksum,
                                        probe=spec.get('status', 0), layout=spec.get('layout', 0),
                                        hdd_reads_before_probe=0, probe_read_lbas=reads, guest_writes=0))
                    print(f'{lang} {kind} {name} | READY, F4, Esc, Enter | '
                          f'probe={spec.get("status", 0)} layout={spec.get("layout", 0)} | zero writes', flush=True)
        with disk.open('r+b') as f:
            f.write(original)
        subprocess.run(['qemu-img', 'compare', '-q', '-f', 'raw', '-F', fmt, disk, source], check=True)
    if sha256(source) != digest or any(sha256(p) != h for images in media.values() for p, h in images.values()):
        raise ValueError('Source disk or rescue medium changed during T17')
    report.write_text(json.dumps(dict(disk_bytes=capacity * SECTOR, source_verified=True,
                                      qemu=subprocess.check_output([qemu, '--version'], text=True).splitlines()[0],
                                      bios_sha256=sha256(bios), cases=results), indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, help='SeaBIOS binary (defaults to the QEMU installation)')
    parser.add_argument('--vdi', type=Path, help='Use a powered-off installed reference VDI as the read-only source')
    args = parser.parse_args()
    qemu = shutil.which(args.qemu)
    if not qemu:
        parser.error('QEMU not found')
    bios = args.bios or Path(qemu).resolve().parents[1] / 'share/seabios/bios-256k.bin'
    run(qemu, bios, args.vdi)
