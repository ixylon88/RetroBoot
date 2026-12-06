"""Boot the shipped external diagnostic with damaged FAT mirrors, code and records."""
import argparse
from pathlib import Path
import shutil
import struct
import tempfile

from build_hdd import ROOT, SECTOR, fixture, layout, seal_sum, write_fixture
from config_records import CLUSTERS, seal
from rescue_text import load_catalog
from setup_toolchain import sha256
from test_fat_format_plan import LANGUAGES, builds
from test_install_media import boot, write_kit


def read_fault(path, lba):
    path.write_text(f'[inject-error]\nevent = "read_aio"\nerrno = "5"\nsector = "{lba}"\n')
    return path


def campaign(qemu, bios, work, lang, build, floppy):
    ui = load_catalog(lang)
    disk = work / 'test.raw'
    bootstrap = bytearray((build / 'osr2-bootstrap.bin').read_bytes())
    struct.pack_into('<H', bootstrap, 6, len(bootstrap))
    parts = dict(bootstrap=seal_sum(bootstrap, 8), stage2=(build / 'shared-menu-stage2.bin').read_bytes(),
                 vbr=(build / 'osr2-vbr.bin').read_bytes(), mbr=(build / 'restore-stage1.bin').read_bytes())
    size, extents = fixture(parts, 'retroboot-reference', lang)
    _, admin, _ = layout(True)
    start = admin['start_lba']
    spf, spc = (admin['fat'][k] for k in ('sectors_per_fat', 'sectors_per_cluster'))
    fats = (start + 1, start + 1 + spf)
    root = fats[1] + spf
    data = root + 32

    def cluster_lba(c):
        return data + (c - 2) * spc

    def fat_entry(mirror, cluster, value):
        return fats[mirror] + cluster // 256, (cluster % 256) * 2, struct.pack('<H', value)

    def patch_record(copy, offset, value):
        lba = cluster_lba(CLUSTERS[copy])
        data = bytearray(extents[lba * SECTOR])
        struct.pack_into('<I', data, offset, value)
        return lba, 0, seal(data)

    stage = struct.unpack_from('<H', extents[root * SECTOR], 640 + 26)[0]
    table = extents[fats[0] * SECTOR]
    chain = [stage]
    while (nxt := struct.unpack_from('<H', table, chain[-1] * 2)[0]) < 0xfff8:
        chain.append(nxt)
    bad_crc = cluster_lba(stage), 12, bytes([parts['stage2'][12] ^ 1])
    copy_a, copy_b = [cluster_lba(c) for c in CLUSTERS]
    bad_a = copy_a, 508, bytes([extents[copy_a * SECTOR][508] ^ 1])
    bad_b = copy_b, 508, bytes([extents[copy_b * SECTOR][508] ^ 1])

    def case(name, stage_route, cfg, edits=(), *, lines=(), read_error=None, rom=None, hdd_error=None):
        write_fixture(disk, size, extents)
        with disk.open('r+b') as f:
            for lba, offset, payload in edits:
                f.seek(lba * SECTOR + offset)
                f.write(payload)
        fault = read_fault(work / 'fault.conf', read_error) if read_error is not None else None
        if hdd_error:
            boot(qemu, bios, work, 'HDD ' + name, disk, None, [hdd_error], read_faults=fault)
        markers = (['RB T16 STAGE ' + stage_route, 'RB T16 CFG ' + cfg, 'RB T16 END']
                   if stage_route else ['RB T16 BLOCKED'])
        boot(qemu, bios, work, lang + ' T16 ' + name, disk, floppy, [*lines, *markers],
             read_faults=fault, rom=rom)

    case('matching records', 'BOTH', 'A', lines=[ui['T16_MATCH']])
    case('CHS', 'BOTH', 'A', rom=build/'int13-no-edd.rom')
    case('newest B', 'BOTH', 'B', [patch_record(1, 16, 7)], lines=[ui['T16_GENERATION'] + '7'])
    case('newest A', 'BOTH', 'A', [patch_record(0, 16, 0xffffffff)],
         lines=[ui['T16_GENERATION'] + '4294967295'])
    case('bad configuration A', 'BOTH', 'B', [bad_a], lines=['RBCFG.A: ' + ui['T16_CRC'] + '  [FAT 1 + 2]'])
    case('bad configuration B', 'BOTH', 'A', [bad_b])
    case('both bad', 'BOTH', 'NONE', [bad_a, bad_b])
    case('same generation conflict', 'BOTH', 'CONFLICT', [patch_record(1, 36, 1 << 16)])
    case('foreign configuration', 'BOTH', 'A', [patch_record(1, 20, 0x12345678)],
         lines=['RBCFG.B: ' + ui['T16_ID'] + '  [FAT 1 + 2]'])
    case('unknown configuration version', 'BOTH', 'A', [patch_record(1, 8, (64 << 16) | 3)],
         lines=['RBCFG.B: ' + ui['T16_FORMAT'] + '  [FAT 1 + 2]'])
    case('absent configurations', 'BOTH', 'NONE', [(root + 1, n, b'\xe5') for n in (160, 192)],
         lines=['RBCFG.A: ' + ui['T16_MISSING'] + '  [-]', 'RBCFG.B: ' + ui['T16_MISSING'] + '  [-]'])
    case('duplicate name', 'BOTH', 'B', [(root, 32, extents[root * SECTOR][672:704])],
         lines=['RBCFG.A: ' + ui['T16_DIRECTORY'] + '  [-]'])
    case('shared record cluster', 'BOTH', 'NONE', [(root + 1, 192 + 26, struct.pack('<H', CLUSTERS[0]))])
    case('one bad record allocation', 'BOTH', 'A', [fat_entry(0, CLUSTERS[0], 0xfff7)],
         lines=['RBCFG.A: ' + ui['T16_OK'] + '  [FAT 2]'])
    case('no valid allocation for A', 'BOTH', 'B', [fat_entry(m, CLUSTERS[0], 0) for m in (0, 1)])
    case('bad FAT 1', 'FAT2', 'A', [fat_entry(0, stage, 0xfff7)], lines=[ui['T16_DIFFER'], ui['T16_DIFF_LBA'] + f'0x{fats[0]:08X}'],
         hdd_error='RB FAT COPIES ERROR')
    case('bad FAT 2', 'FAT1', 'A', [fat_entry(1, stage, stage)])
    case('bad FAT header', 'FAT2', 'A', [(fats[0], 0, b'\x00')])
    case('both chains short', 'NONE', 'A', [fat_entry(m, stage, 0xffff) for m in (0, 1)],
         lines=[ui['T16_MATCH']], hdd_error='RB FAT CHAIN ERROR')
    case('overlong chain', 'NONE', 'A', [fat_entry(m, chain[-1], 3500) for m in (0, 1)])
    case('stage points at config', 'FAT2', 'A', [fat_entry(0, stage, CLUSTERS[0])],
         lines=['RBCFG.A: ' + ui['T16_OK'] + '  [FAT 2]'])
    case('cross-link on both mirrors with unreadable code', 'NONE', 'B',
         [fat_entry(m, stage, CLUSTERS[0]) for m in (0, 1)], read_error=cluster_lba(stage),
         lines=['RBCFG.A: ' + ui['T16_SHARED'] + '  [-]'])
    last = extents[cluster_lba(chain[-1]) * SECTOR]
    case('two valid but different chains', 'AMBIGUOUS', 'A',
         [fat_entry(1, chain[-2], 3500), fat_entry(1, 3500, 0xffff), (cluster_lba(3500), 0, last)])
    case('stage CRC, newer B', 'NONE', 'B', [bad_crc, patch_record(1, 16, 17)],
         lines=['RBSTG2.BIN / FAT 1: ' + ui['T16_CRC']], hdd_error='RB CRC ERROR')
    case('stage header', 'NONE', 'A', [(cluster_lba(stage), 28, b'\x00\x00')],
         lines=['RBSTG2.BIN / FAT 2: ' + ui['T16_HEADER']])
    case('missing stage', 'NONE', 'A', [(root + 1, 128, b'\xe5')])
    case('outside stage chain', 'BOTH', 'A', [(fats[1]+spf-1, 511, b'\x01')], lines=[ui['T16_DIFFER']])
    case('stage sector unreadable', 'NONE', 'A', read_error=cluster_lba(stage) + 1,
         lines=['RBSTG2.BIN / FAT 1: ' + ui['T16_IO']], hdd_error='RB READ ERROR')
    case('record A unreadable', 'BOTH', 'B', read_error=copy_a, lines=['RBCFG.A: ' + ui['T16_IO'] + '  [FAT 1 + 2]'])
    case('first FAT unreadable', 'FAT2', 'A', read_error=fats[0], lines=[ui['T16_INCOMPLETE']])
    case('wrong management pointer', None, None, [(0, 436, struct.pack('<I', start + 1))],
         lines=[ui['T16_ADMIN']])
    case('bad BPB', None, None, [(start, 13, b'\x03')], lines=[ui['T16_BPB']])
    case('unreadable root', None, None, read_error=root, lines=[ui['T16_ROOT_IO']])
    case('partition scan failed', None, None, [(0, 510, b'\0')], lines=[ui['T16_LAYOUT']])


def run(qemu, bios):
    controls = builds('t16')
    out = ROOT / 'build' / 't16'
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as folder:
        work = Path(folder)
        members = {f'{name}/t16.img': (controls[lang][0]/'t16.img').read_bytes() for lang, name in LANGUAGES.items()}
        members['README.md'] = (ROOT/'docs/T16.md').read_bytes()
        kit, shipped = write_kit(work, 'RetroBoot-T16.zip', members)
        for lang, name in LANGUAGES.items():
            campaign(qemu, bios, work, lang, controls[lang][0], shipped/name/'t16.img')
        kit.replace(out / kit.name)
    print(f'{kit.name} {sha256(out / kit.name)}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    args = parser.parse_args()
    run(shutil.which(args.qemu) or args.qemu, args.bios)
