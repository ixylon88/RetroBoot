"""Boot the packaged OSR2/P2 launcher on independent, disposable FAT32 targets."""
import argparse
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import zipfile
import zlib

from build_dos_guest import SOURCE, freedos, kernel_parts
from build_hdd import ROOT, SECTOR, directory_entry, layout, write_fixture
from install_reference import DISK_ID, TARGET_SERIALS, installed_seed
from rescue_text import load_catalog
from setup_toolchain import sha256
from test_fat_format_plan import LANGUAGES, builds
from test_fat_format_write import FAT32, formatted_fat32
from test_install_media import boot, write_kit
from test_install_plan import TABLES
from test_install_target import sector_change
from test_install_view import CHANGES

KIT = 'RetroBoot-OSR2-Start.zip'
FLOPPY = 'p2-start.img'
START, ROOT_LBA = FAT32.start, FAT32.root
FAT1, FAT2 = FAT32.order[4:6]
CLUSTER = 8 * SECTOR
EOC = 0x0fffffff


def fixture(work, *, freedos_loader=False, shell=None):
    cache = ROOT / 'build/freedos-2046'
    freedos(cache)
    nasm, _, kernel, _ = kernel_parts(work, cache)
    size, _, spans = layout(True)
    tables = {lba: bytearray(spans[lba * SECTOR]) for lba in TABLES}
    mbr = tables[0]
    mbr[:440] = bytes(440)  # Model Setup replacing the old MBR bootstrap and its marker.
    mbr[0:3] = b'\xf4\xeb\xfd'  # A jump through this test MBR cannot pass.
    mbr[446], mbr[466], mbr[482] = 0x80, 0x1b, 0x1b
    for _, lba, offset, old, new in CHANGES:
        if tables[lba][offset] != old:
            raise ValueError('Wrong source partition map')
        tables[lba][offset] = new
    # Zero is a valid post-setup signature on this ATA/volume-bound launcher.
    # The direct I/O writers still require the original signature.
    struct.pack_into('<I', mbr, 440, 0 if freedos_loader else DISK_ID)
    spans.update({lba * SECTOR: bytes(table) for lba, table in tables.items()})
    metadata = formatted_fat32(FAT32, DISK_ID)
    if freedos_loader:
        with zipfile.ZipFile(cache / SOURCE) as archive:
            (work / 'boot32.asm').write_bytes(archive.read('SOURCE/ke2046/boot/boot32.asm'))
        subprocess.run([nasm, '-f', 'bin', 'boot32.asm', '-o', 'loader.bin'], cwd=work, check=True)
        loader = bytearray((work / 'loader.bin').read_bytes())
        # FreeDOS SYS uses this patchable loader field to choose a kernel name.
        if loader[0x1f1:0x1fc] != b'KERNEL  SYS':
            raise ValueError('Unexpected FreeDOS loader')
        loader[0x1f1:0x1fc] = b'IO      SYS'
    else:
        entry = ','.join(map(str, mbr[462:478]))
        (work / 'handoff_fixture.inc').write_text(f'%define RB_TEST_ENTRY_BYTES {entry}\n', encoding='ascii')
        subprocess.run([nasm, '-DRB_TEST_FAT32', '-I', str(ROOT) + '/', '-f', 'bin',
                        ROOT / 'tests/handoff/vbr.asm', '-o', 'loader.bin'], cwd=work, check=True)
        loader = bytearray((work / 'loader.bin').read_bytes())
    if len(loader) != SECTOR or loader[510:] != b'\x55\xaa':
        raise ValueError('Invalid FAT32 boot code')
    loader[3:90] = metadata[START][3:90]
    metadata[START] = metadata[START + 6] = bytes(loader)
    if shell is None:
        subprocess.run([nasm, f'-DRB_TARGET_SERIAL={DISK_ID ^ START}', '-f', 'bin', ROOT / 'tests/format/installed_guest.asm',
                        '-o', 'shell.com'], cwd=work, check=True)
        shell = (work / 'shell.com').read_bytes()
    files = [(b'IO      SYS', kernel), (b'MSDOS   SYS', b'[Options]\r\nBootGUI=1\r\n'),
             (b'FDCONFIGSYS', b'SHELL=C:\\COMMAND.COM\r\n'), (b'COMMAND COM', shell)]
    root = bytearray(CLUSTER * 2)
    # COMMAND.COM lies in a noncontiguous second root cluster. Fill unused
    # directory slots before it with deleted entries, not end-of-directory.
    root[::32] = b'\xe5' * (len(root) // 32)
    links = bytearray(metadata[FAT1] + bytes(SECTOR))

    def link(n, value):
        struct.pack_into('<I', links, n * 4, value)

    link(2, 4)
    link(4, EOC)
    cluster = 6
    for (name, data), pos in zip(files, (0, 32, 64, CLUSTER), strict=True):
        count = (len(data) + CLUSTER - 1) // CLUSTER
        if name == b'IO      SYS':
            # The second cluster starts in a different FAT sector, as on a
            # fragmented disk. The real FreeDOS loader must follow the chain.
            chain = [5, *range(130, 130 + count - 1)]
        else:
            chain = list(range(cluster, cluster + count))
            cluster += count
        root[pos:pos + 32] = directory_entry(name, chain[0], len(data))
        if name.endswith(b'SYS') and name != b'FDCONFIGSYS':
            root[pos + 11] = 7
        for i, n in enumerate(chain):
            spans[(ROOT_LBA + (n - 2) * 8) * SECTOR] = data[i * CLUSTER:(i + 1) * CLUSTER]
            link(n, EOC if i + 1 == len(chain) else chain[i + 1])
    root[CLUSTER + 32] = 0
    metadata[FAT1] = metadata[FAT2] = bytes(links)
    spans[ROOT_LBA * SECTOR] = root[:CLUSTER]
    spans[(ROOT_LBA + 16) * SECTOR] = root[CLUSTER:]
    spans.update({lba * SECTOR: sec for lba, sec in metadata.items()})
    raw = work / ('freedos.raw' if freedos_loader else 'target.raw')
    write_fixture(raw, size, spans)
    return raw


def io_sector(index):
    # Physical sector expected for a logical IO.SYS sector in this fixture.
    if index < 8:
        return ROOT_LBA + (5 - 2) * 8 + index
    return ROOT_LBA + (130 - 2) * 8 + index - 8


def expected_record(path):
    # Independent encoding of the on-floppy record, using complete sectors and
    # zlib rather than the guest's CRC implementation.
    hashes = [0, 0]
    with path.open('rb') as disk:
        disk.seek(ROOT_LBA * SECTOR + 28)
        io_length, = struct.unpack('<I', disk.read(4))
        io_count = (io_length + SECTOR - 1) // SECTOR
        for lba in [*TABLES, *(START + i for i in (0, 1, 2, 6, 7, 8)), *(io_sector(i) for i in range(io_count))]:
            disk.seek(lba * SECTOR)
            sec = bytearray(disk.read(SECTOR))
            if lba in (START + 1, START + 7):
                sec[488:496] = bytes(8)
            if lba == io_sector(io_count - 1) and io_length % SECTOR:
                sec[io_length % SECTOR:] = bytes(SECTOR - io_length % SECTOR)
            hashes = [zlib.crc32(struct.pack('<III', previous, lba, zlib.crc32(chunk)))
                      for previous, chunk in zip(hashes, (sec[:508], sec[508:]), strict=True)]
    result = bytearray(installed_seed())
    result[32] = 1
    struct.pack_into('<III', result, 36, *hashes, io_length)
    struct.pack_into('<I', result, 508, zlib.crc32(result[:508]))
    return bytes(result)


def campaign(work, qemu, bios, shipped, disk, lang, *, dos=False):
    ui = load_catalog(lang)
    original = (shipped / LANGUAGES[lang] / FLOPPY).read_bytes()
    control = work / 'working.img'
    control.write_bytes(original)
    if original[-2 * SECTOR:] != installed_seed() * 2:
        raise ValueError('Packaged floppy already enrolled')
    save, start = (ui['IB_SAVE'], '2'), (ui['IB_START'], 'ret')
    end = ['RB P2 END']
    target_messages = ['RB P2 DOS PASS'] if dos else ['RB HANDOFF PASS', 'Test VBR reached. Reboot to return.']

    def run(label, lines, **opts):
        boot(qemu, bios, work, f'{lang} {label}', disk, control, lines,
             serial=opts.pop('serial', TARGET_SERIALS[0]), **opts)
        transcript = (work / 'debug.log').read_text(encoding='cp437').splitlines()
        if ('RB P2 HANDOFF' in transcript) != (lines == target_messages):
            raise ValueError(f'{label}: unexpected handoff state {transcript}')
        if lines == target_messages and transcript.index('RB P2 HANDOFF') >= transcript.index(lines[0]):
            raise ValueError('Target marker preceded the handoff')

    def blocked(label, reason, **opts):
        run(label, [ui[reason], 'RB P2 BLOCKED'], **opts)

    def at(prompt, change):
        def before(q, actual):
            if actual == prompt:
                q.call('stop')
                change()
                q.call('cont')
        return before

    if not dos:
        run('cancel enrollment', end, keys=[(save[0], 'esc')], readonly=False)
        blocked('read-only enrollment', 'IB_WRITE', keys=[save])
        blocked('wrong ATA identity', 'FR_SOURCE_BAD', serial=TARGET_SERIALS[1])
        blocked('two HDDs', 'IM_ISOLATE', extra=work / 'extra.raw')
        with sector_change(disk, START, 90, b'\xcd\x18\xeb\xfe') as change:
            change()
            blocked('formatter stub', 'IB_VOLUME')
        with sector_change(disk, START + 2, 125, b'x') as change:
            blocked('boot record changed before enrollment', 'IB_CHANGED', keys=[save],
                    readonly=False, before_key=at(save[0], change))
        if control.read_bytes() != original:
            raise ValueError('Floppy modified on an unsuccessful enrollment')
    if dos:
        run('enroll and boot in one session', target_messages, keys=[save, start], readonly=False, phase_write=True)
    else:
        run('enroll', [ui['IB_SAVED'], 'RB P2 END'], keys=[save, (start[0], 'esc')],
            readonly=False, phase_write=True)
    saved = original[:-SECTOR] + expected_record(disk)
    if control.read_bytes() != saved:
        raise ValueError('Unexpected bytes after enrollment')
    run('cold start from bound floppy', target_messages, keys=[start])
    if dos:
        return
    if lang == 'de':
        def check_fault(label, lba, offset, data, reason):
            with sector_change(disk, lba, offset, data) as change:
                change()
                blocked(label, reason)
        for args in [
                ('wrong disk signature', 0, 440, b'xxxx', 'IP_DISK'),
                ('unhidden logical volume', TABLES[1], 450, b'\x06', 'IM_VIEW'),
                ('new MBR bootstrap', 0, 307, b'x', 'IB_CHANGED'),
                ('new EBR bootstrap', TABLES[-1], 43, b'x', 'IB_CHANGED'),
                ('changed primary VBR', START, 480, b'w', 'IB_CHANGED'),
                ('changed backup VBR', START + 6, 480, b'w', 'IB_CHANGED'),
                ('changed continuation sector', START + 8, 50, b'w', 'IB_CHANGED'),
                ('FSInfo signature damaged', START + 7, 0, b'x', 'IB_VOLUME'),
                ('wrong volume serial', START, 67, b'x', 'IB_VOLUME'),
                ('missing COMMAND.COM', ROOT_LBA + 16, 0, b'\xe5', 'IB_FILES'),
                ('volume label IO.SYS', ROOT_LBA, 11, b'\x08', 'IB_FILES'),
                ('duplicate COMMAND.COM', ROOT_LBA, 64, b'COMMAND COM', 'IB_FILES'),
                ('unallocated kernel cluster', FAT1, 5 * 4, bytes(4), 'IB_FILES'),
                ('different mirror', FAT2, 5 * 4, struct.pack('<I', EOC), 'IB_FILES'),
                ('root points to self', FAT1, 2 * 4, struct.pack('<I', 2), 'IB_FILES')]:
            check_fault(*args)
        with sector_change(disk, FAT1, 16, struct.pack('<I', 2)) as a, \
                sector_change(disk, FAT2, 16, struct.pack('<I', 2)) as b:
            a()
            b()
            blocked('cycle through both directory clusters', 'IB_FILES')
        with disk.open('rb') as image:
            image.seek(ROOT_LBA * SECTOR)
            entries = image.read(3 * 32)
            io_size, = struct.unpack_from('<I', entries, 28)
            sector, offset = divmod(io_size - 1, SECTOR)
            io_last = io_sector(sector) * SECTOR + offset
            image.seek(io_last)
            flipped = bytes([image.read(1)[0] ^ 255])
        with sector_change(disk, *divmod(io_last, SECTOR), flipped) as change:
            blocked('last IO.SYS byte changed after menu', 'IB_CHANGED', keys=[start], before_key=at(start[0], change))
        with sector_change(disk, *divmod(io_last + 1, SECTOR), b'x') as change:
            change()
            run('IO.SYS final cluster slack is outside the file', target_messages, keys=[start])
        # MSDOS.SYS and COMMAND.COM occupy one cluster apiece. Make them
        # share an allocated tail while retaining normal file lengths.
        check_fault('cross-linked system files', ROOT_LBA + 16, 26, entries[32 + 26:32 + 28], 'IB_FILES')
        with sector_change(disk, FAT1, 20, struct.pack('<I', 0x0ffffff7)) as a, \
                sector_change(disk, FAT2, 20, struct.pack('<I', 0x0ffffff7)) as b:
            a()
            b()
            blocked('bad cluster in both FATs', 'IB_FILES')
        with sector_change(disk, START + 1, 488, b'\xff' * 8) as change:
            change()
            run('mutable FSInfo hints', target_messages, keys=[start], secondary_readback=[0x7f] * 8)
        with sector_change(disk, START + 2, 80, b'w') as change:
            blocked('VBR extension changed after menu', 'IB_CHANGED', keys=[start], before_key=at(start[0], change))
        with sector_change(disk, ROOT_LBA + 16, 0, b'\xe5') as change:
            blocked('system file removed after menu', 'IB_FILES', keys=[start], before_key=at(start[0], change))
        fresh = work / 'fresh.img'
        fresh.write_bytes(original)
        blocked('floppy swapped at Enter', 'IB_FLOPPY', keys=[start], swap_at=(start[0], fresh))
        with sector_change(control, 2879, 45, b'x') as change:
            change()
            blocked('damaged stored reference', 'IB_FLOPPY')
    if control.read_bytes() != saved:
        raise ValueError('Bound floppy changed on cold boot')


def run(qemu, bios):
    output = ROOT / 'build/installed-boot'
    output.mkdir(exist_ok=True)
    controls = builds('installed-boot')
    with tempfile.TemporaryDirectory(dir=output) as directory:
        work = Path(directory)
        members = {f'{folder}/{FLOPPY}': (controls[lang][0] / 'installed-boot.img').read_bytes()
                   for lang, folder in LANGUAGES.items()}
        members['README.md'] = (ROOT / 'docs/InstalledBoot.md').read_bytes()
        kit, shipped = write_kit(work, KIT, members)
        raw = fixture(work)
        write_fixture(work / 'extra.raw', raw.stat().st_size, {})
        for lang in LANGUAGES:
            campaign(work, qemu, bios, shipped, raw, lang)
        campaign(work, qemu, bios, shipped, fixture(work, freedos_loader=True), 'en', dos=True)
        kit.replace(output / KIT)
    print(f'{KIT} {sha256(output / KIT)}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    args = parser.parse_args()
    run(shutil.which(args.qemu) or args.qemu, args.bios)
