"""Build a reversible, side-by-side upgrade of the installed three-system stage."""
import struct
import zlib

try:
    from .build_hdd import SECTOR, directory_entry, seal_stage2
    from .dual_hdd_loader import archive_digest
    from .install_reference import control_bpb
except ImportError:
    from build_hdd import SECTOR, directory_entry, seal_stage2
    from dual_hdd_loader import archive_digest
    from install_reference import control_bpb


# The two stages actually shipped in the three-menu kit, including cluster padding.
# Fields are file length and the two address-bound CRC chains of the allocated extent.
RELEASES = ((33294, 3476621404, 2595442673), (33558, 2568982919, 3637141578))
OLD_CLUSTER, NEW_CLUSTER = 64, 96


def build_shared_menu(dest, profile, original, directories, fixed, release, common,
                      assemble, compile_c, link, seal_payload, make_image):
    l1, admin, l3 = profile['logical']
    spc, spf = (admin['fat'][k] for k in ('sectors_per_cluster', 'sectors_per_fat'))
    cluster_bytes = spc * SECTOR
    fat1 = admin['start_lba'] + 1
    fat2, root = fat1 + spf, fat1 + 2 * spf
    data = root + 32
    old_lba, new_lba = [data + (c - 2) * spc for c in (OLD_CLUSTER, NEW_CLUSTER)]

    def sectors(length):
        return ((length + cluster_bytes - 1) // cluster_bytes) * spc

    compile_c('shared-menu-view', 'core/dual_view.c', '-dRB_HDD_MENU=1', '-dRB_WIN98_SETUP=1',
              '-dRB_SHARED_MENU=1')
    compile_c('shared-menu-tables', 'core/shared_tables.c')
    compile_c('shared-menu-ui', 'core/dual_hdd.c', '-dRB_THREE_MENU=1', '-dRB_SHARED_MENU=1')
    objects = ['shared-menu-view' if n == 'three-view' else n for n in common] + ['shared-menu-tables']
    stage = link('shared-menu-stage2', ['osr2-start', 'osr2-stage', 'shared-menu-ui', *objects,
                                       'menu-screen', 'menu-mbr-io'], seal_stage2)
    nsectors = sectors(len(stage))
    file_sectors = (len(stage) + SECTOR - 1) // SECTOR
    versions = sorted(set((*RELEASES, (len(original), *archive_digest(original, old_lba, sectors(len(original)))))))
    if (spc != 4 or any(old_lba + sectors(size) > new_lba for size, _, _ in versions)
            or NEW_CLUSTER + nsectors // spc > 256 or new_lba + nsectors > admin['start_lba'] + admin['sectors']):
        raise ValueError('Shared stage exceeds its reserved FAT16 allocation')
    pool, variants = [], []

    def token(block):
        block = bytes(block)
        if len(block) != SECTOR:
            raise ValueError('Invalid shared-menu cache sector')
        if block not in pool:
            pool.append(block)
        return pool.index(block)

    for index, (length, _, _) in enumerate(versions):
        for old_root, old_fat in directories(length):
            directory, fat = bytearray(old_root), bytearray(old_fat)
            pos = next(i for i in range(96, SECTOR, 32) if directory[i] == 0)
            directory[pos:pos + 32] = directory_entry(b'RBTHREE BIN', OLD_CLUSTER, length)
            directory[64:96] = directory_entry(b'RBSTG2  BIN', NEW_CLUSTER, len(stage))
            end = NEW_CLUSTER + nsectors // spc
            for cluster in range(NEW_CLUSTER, end):
                struct.pack_into('<H', fat, 2 * cluster, cluster + 1 if cluster + 1 < end else 0xffff)
            variants.append((index, *map(token, (old_root, directory, old_fat, fat))))
    padded = stage.ljust(nsectors * SECTOR, b'\0')
    chunks = [token(padded[i:i + SECTOR]) for i in range(0, len(padded), SECTOR)]
    lbas = [*range(new_lba, new_lba + nsectors), fat1, fat2, root, l1['ebr_lba'], l3['ebr_lba']]
    if len(set(lbas)) != len(lbas) or len(pool) > 128:
        raise ValueError('Shared-menu ATA range or floppy cache limit')
    source = 2880 - len(pool)
    bpb = control_bpb(b'RBSMENU1', source)

    def array(name, ctype, values):
        return f'static const {ctype} {name}[] = {{' + ', '.join(map(str, values)) + '};\n'

    def rows(ctype, name, values):
        return f'static const struct {{ {ctype}; }} {name}[] = {{\n' + ''.join(
            '    {' + ', '.join(map(str, row)) + '},\n' for row in values) + '};\n'

    def cache_header(blocks, bpb):
        return (f'#define MENU_POOL {len(blocks)}U\n#define MENU_SOURCE {2880 - len(blocks)}U\n'
                + array('menu_bpb', 'rb_u8', bpb)
                + array('menu_crc', 'rb_u32', (f'{zlib.crc32(b)}UL' for b in blocks)))

    header = '#ifdef RB_T15\n#include "t15_cache.h"\n#else\n' + cache_header(pool, bpb) + '#endif\n'
    header += f'#define OLD_LBA {old_lba}UL\n'
    header += f'#define STAGE_FAT_START {2 * NEW_CLUSTER}U\n#define STAGE_FAT_END {2 * (NEW_CLUSTER + nsectors // spc)}U\n'
    header += f'#define STAGE_FILE_BYTES {len(stage)}U\n#define STAGE_FILE_SECTORS {file_sectors}U\n'
    header += array('chunks', 'rb_u8', chunks) + array('lbas', 'rb_u32', (f'{n}UL' for n in lbas))
    header += rows('rb_u8 version, root, new_root, fat, new_fat', 'variants', variants)
    header += rows('rb_u16 count; rb_u32 low, high', 'versions',
                   [(sectors(n), f'{a}UL', f'{b}UL') for n, a, b in versions])
    header += rows('rb_u32 lba, crc', 'fixed', [(f'{lba}UL', f'{crc}UL') for lba, crc in fixed])
    header += rows('rb_u32 lba; rb_u16 count', 'blank',
                   [(f'{lba}UL', n) for lba, n in ((fat1 + 1, spf - 1), (fat2 + 1, spf - 1), (root + 1, 31))])
    (dest / 'shared_menu_release.h').write_text(header, encoding='ascii')
    (dest / 'shared_menu_lbas.inc').write_text('dd ' + ', '.join(map(str, lbas)) + '\n', encoding='ascii')
    (dest / 'shared_fat_lbas.inc').write_text(f'dd {fat1}, {fat2}\n', encoding='ascii')
    (dest / 'shared_stage_lbas.inc').write_text('dd ' + ', '.join(map(str, lbas[:file_sectors])) + '\n', encoding='ascii')
    assemble('shared-menu-start', 'core/rescue_start.asm', '-DRB_RESCUE_SHARED_MENU=1')
    assemble('shared-menu-writer', 'bios/ata.asm', '-I', str(dest) + '/', '-DRB_SHARED_MENU_INSTALL=1',
             '-DRB_INSTALL_VIEW=1', '-DRB_FORMAT_COPY=1')
    compile_c('shared-menu-install-ui', 'core/shared_menu_install.c')
    program = link('shared-menu', ['shared-menu-start', 'runtime', 'shared-menu-install-ui', *objects,
                                   'fat-image', 'menu-cache', 'shared-menu-writer'], seal_payload)
    boot = assemble('shared-menu-boot', 'boot/rescue.asm', '-DRB_SHARED_MENU_INSTALL=1',
                    f'-DRB_RESCUE_BYTES={len(program)}', f'-DRB_RESCUE_CRC={zlib.crc32(program)}',
                    f'-DRB_HDD_INSTALL_SECTORS={source}', fmt='bin')
    image = dest / 'shared-menu.img'
    image.write_bytes(make_image(boot.read_bytes(), program, control=(bpb, pool)))

    # Bind the writer's extent to both the sealed VBR and the installed directory entry.
    l2_lba = admin['start_lba']
    l2_vbr, boot_entry = release[l2_lba], release[root][:32]
    first, boot_count = struct.unpack_from('<IH', l2_vbr, 66)
    cluster, boot_bytes = struct.unpack_from('<HI', boot_entry, 26)
    if (len(l2_vbr) != SECTOR or (l2_lba, zlib.crc32(l2_vbr)) not in fixed
            or first != data or boot_entry[:11] != b'RBBOOT  SYS' or cluster != 2
            or not 1 <= boot_count <= 16 or boot_bytes != boot_count * SECTOR):
        raise ValueError('Unrecognized T15 bootstrap extent')
    boot_lbas = list(range(first, first + boot_count))
    boot_blocks = [release.get(lba, bytes(SECTOR)) for lba in boot_lbas]
    bootstrap = b''.join(boot_blocks)
    if (bootstrap[2:6] != b'RBB1' or struct.unpack_from('<H', bootstrap, 6)[0] != boot_bytes
            or sum(struct.unpack(f'<{boot_bytes // 2}H', bootstrap)) & 0xffff):
        raise ValueError('Invalid released RBBOOT.SYS')
    # Only T15 carries the bootstrap sectors. The following free cache slots hold
    # their byte-exact snapshots and the reviewed L2 VBR across confirmation.
    t15_pool = pool + boot_blocks
    if len(t15_pool) + boot_count + 1 > 128:
        raise ValueError('T15 bootstrap and review exceed the floppy cache')
    t15_source = 2880 - len(t15_pool)
    t15_bpb = control_bpb(b'RBSMENU1', t15_source)
    (dest / 't15_cache.h').write_text(cache_header(t15_pool, t15_bpb), encoding='ascii')
    (dest / 't15_vbr.h').write_text(f'#define T15_L2_LBA {l2_lba}UL\n#define BOOT_FIRST {first}UL\n'
                                    f'#define BOOT_SECTORS {boot_count}U\n#define BOOT_SLOT {len(pool)}U\n'
                                    + array('t15_vbr', 'rb_u8', l2_vbr), encoding='ascii')
    (dest / 't15_lbas.inc').write_text('dd ' + ', '.join(map(str, [0, l2_lba, *boot_lbas])) + '\n', encoding='ascii')
    assemble('t15-start', 'core/rescue_start.asm', '-DRB_RESCUE_T15=1')
    assemble('t15-writer', 'bios/ata.asm', '-I', str(dest) + '/', '-DRB_T15=1',
             '-DRB_INSTALL_VIEW=1', '-DRB_FORMAT_COPY=1')
    compile_c('t15-view', 'core/win98_view.c', '-dRB_T15=1')
    compile_c('t15-repair', 'core/t15_repair.c', '-dRB_T15=1')
    repair_objects = ['t15-view' if n == 'win98-view' else n for n in objects]
    repair = link('t15', ['t15-start', 'runtime', 't15-repair', *repair_objects,
                          'fat-image', 'menu-cache', 't15-writer'], seal_payload)
    assemble('shared-fat-start', 'core/rescue_start.asm', '-DRB_SHARED_FAT_REPAIR=1')
    assemble('shared-fat-writer', 'bios/ata.asm', '-I', str(dest) + '/', '-DRB_SHARED_FAT_REPAIR=1',
             '-DRB_INSTALL_VIEW=1', '-DRB_FORMAT_COPY=1')
    compile_c('shared-fat-repair', 'core/shared_menu_install.c', '-dRB_SHARED_FAT_REPAIR=1')
    fat_repair = link('fat-repair', ['shared-fat-start', 'runtime', 'shared-fat-repair', *objects,
                                     'fat-image', 'menu-cache', 'shared-fat-writer'], seal_payload)

    assemble('stage-repair-start', 'core/rescue_start.asm', '-DRB_SHARED_STAGE_REPAIR=1')
    assemble('stage-repair-cache', 'bios/menu_support.asm', '-DRB_MENU_SOURCE=1', f'-DRB_REVIEW_SECTORS={file_sectors}')
    assemble('stage-repair-writer', 'bios/ata.asm', '-I', str(dest) + '/', '-DRB_SHARED_STAGE_REPAIR=1',
             '-DRB_INSTALL_VIEW=1', '-DRB_FORMAT_COPY=1')
    compile_c('stage-repair-ui', 'core/shared_stage_repair.c', '-dRB_SHARED_STAGE_REPAIR=1')
    stage_repair = link('stage-repair', ['stage-repair-start', 'runtime', 'stage-repair-ui', *objects,
                                        'fat-image', 'backup-format', 'stage-repair-cache', 'stage-repair-writer'],
                        seal_payload)
    assemble('switch-repair-start', 'core/rescue_start.asm', '-DRB_SHARED_SWITCH_REPAIR=1')
    compile_c('switch-repair-ui', 'core/shared_switch_repair.c', '-dRB_SHARED_SWITCH_REPAIR=1')
    switch_repair = link('switch-repair', ['switch-repair-start', 'runtime', 'switch-repair-ui', *objects,
                                           'fat-image', 'menu-cache', 'menu-mbr-io'], seal_payload)
    products = [image, boot, dest / 'shared-menu.bin', dest / 'shared-menu-stage2.bin']
    for name, payload in (('t15', repair), ('fat-repair', fat_repair), ('stage-repair', stage_repair),
                          ('switch-repair', switch_repair)):
        media_bpb, blocks = (t15_bpb, t15_pool) if name == 't15' else (bpb, pool)
        recovery_boot = assemble(name + '-boot', 'boot/rescue.asm', '-DRB_SHARED_MENU_INSTALL=1',
                                 f'-DRB_RESCUE_BYTES={len(payload)}', f'-DRB_RESCUE_CRC={zlib.crc32(payload)}',
                                 f'-DRB_HDD_INSTALL_SECTORS={2880 - len(blocks)}', fmt='bin')
        recovery_image = dest / (name + '.img')
        recovery_image.write_bytes(make_image(recovery_boot.read_bytes(), payload, control=(media_bpb, blocks)))
        products.extend((recovery_image, recovery_boot, dest / (name + '.bin')))
    return products
