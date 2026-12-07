"""Side-by-side extension of a released DOS/95 menu on the reference L2."""
import struct
import zlib

try:
    from .build_hdd import SECTOR, directory_entry, seal_stage2
    from .dual_hdd_loader import ARCHIVES, STAGE_CLUSTER
    from .install_reference import control_bpb
    from .shared_data_loader import build_shared_data
    from .shared_menu_loader import build_shared_menu
except ImportError:
    from build_hdd import SECTOR, directory_entry, seal_stage2
    from dual_hdd_loader import ARCHIVES, STAGE_CLUSTER
    from install_reference import control_bpb
    from shared_data_loader import build_shared_data
    from shared_menu_loader import build_shared_menu

BACKUP_CLUSTER, MENU_CLUSTER = 63, 64
# Exact stage lengths in the published English and German dual-menu directories.
DUAL_SIZES = (30172, 30384)


def three_metadata(old, root, fat1, size, archive, stage_size, cluster_bytes):
    directory, fat = bytearray(old[root]), bytearray(old[fat1])
    pos = 128 if archive else 96
    directory[pos:pos + 32] = directory_entry(b'RBDUAL  BIN', STAGE_CLUSTER, size)
    directory[pos + 32:pos + 64] = directory_entry(b'RB98SAVEBIN', BACKUP_CLUSTER, 2 * SECTOR)
    directory[64:96] = directory_entry(b'RBSTG2  BIN', MENU_CLUSTER, stage_size)
    struct.pack_into('<H', fat, BACKUP_CLUSTER * 2, 0xffff)
    count = (stage_size + cluster_bytes - 1) // cluster_bytes
    for n in range(MENU_CLUSTER, MENU_CLUSTER + count):
        struct.pack_into('<H', fat, n * 2, 0xffff if n + 1 == MENU_CLUSTER + count else n + 1)
    return bytes(directory), bytes(fat)


def build_three_hdd(dest, admin, volume, common, assemble, compile_c, link, seal_payload, make_image,
                    profile):
    start = admin['start_lba']
    spc, spf = (admin['fat'][k] for k in ('sectors_per_cluster', 'sectors_per_fat'))
    fat1, fat2 = start + 1, start + 1 + spf
    root = fat2 + spf
    data = root + 32
    saved = data + (BACKUP_CLUSTER - 2) * spc
    menu = data + (MENU_CLUSTER - 2) * spc
    (dest / 'three_layout.h').write_text(f'#define THREE_SAVED {saved}UL\n', encoding='ascii')
    compile_c('three-fat', 'core/installed_fat.c', '-dRB_THREE_MENU=1')
    compile_c('three-view', 'core/dual_view.c', '-dRB_HDD_MENU=1', '-dRB_WIN98_SETUP=1')
    compile_c('three-menu-system', 'core/menu_system.c', '-dRB_THREE_MENU=1')
    compile_c('three-system', 'core/three_system.c')
    compile_c('three-menu', 'core/dual_hdd.c', '-dRB_THREE_MENU=1')
    shared = ['three-view', 'three-system', 'win98-view', 'three-menu-system', 'dual-fat16',
              *('three-fat' if n == 'installed-fat' else n for n in common), 'osr2-zero']
    stage = link('three-menu-stage2', ['osr2-start', 'osr2-stage', 'three-menu', *shared,
                 'menu-screen', 'menu-mbr-io'], seal_stage2)
    cluster_bytes = spc * SECTOR
    clusters = (len(stage) + cluster_bytes - 1) // cluster_bytes
    if spc != 4 or MENU_CLUSTER + clusters > 256 or menu + clusters * spc > start + admin['sectors']:
        raise ValueError('Three-system menu exceeds its reserved L2 extent')
    pool = []

    def token(sector):
        if len(sector) != SECTOR:
            raise ValueError('Release sector size')
        if sector not in pool:
            pool.append(bytes(sector))
        return pool.index(sector)

    sizes = sorted(set((*DUAL_SIZES, (dest / 'dual-menu-stage2.bin').stat().st_size)))
    archives = sorted({a[0] for a in ARCHIVES.values()} | {(dest / 'osr2-stage2.bin').stat().st_size})
    metadata = []
    for size in sizes:
        if STAGE_CLUSTER + (size + cluster_bytes - 1) // cluster_bytes > BACKUP_CLUSTER:
            raise ValueError('Existing dual menu overlaps the P3 record')
        for archive in archives:
            if 7 + (archive + cluster_bytes - 1) // cluster_bytes > STAGE_CLUSTER:
                raise ValueError('Archived P2 stage overlaps the dual menu')
            old = volume(bytes(size), stage_cluster=STAGE_CLUSTER, saved_sectors=3, archive_bytes=archive)
            directory, fat = three_metadata(old, root, fat1, size, archive, len(stage), cluster_bytes)
            metadata.append(tuple(map(token, (old[root], directory, old[fat1], fat))))
    # New extents must be entirely empty or match a prefix of this release,
    # including sector padding in the two newly allocated FAT16 chains.
    span = stage.ljust(clusters * cluster_bytes, b'\0')
    chunks = [token(span[n:n + SECTOR]) for n in range(0, len(span), SECTOR)]
    fixed = [(lba, zlib.crc32(sec)) for lba, sec in old.items() if lba == start or data <= lba < data + 4 * spc]
    steps = [saved, saved + 1, *range(menu, menu + len(chunks)), fat1, fat2, root, 0]
    if len(set(steps)) != len(steps) or len(pool) > 128:
        raise ValueError('Invalid three-system menu release')
    total = 2880 - len(pool)
    bpb = control_bpb(b'RB3MENU1', total)

    def array(name, ctype, values):
        return f'static const {ctype} {name}[] = {{' + ','.join(map(str, values)) + '};\n'

    header = f'#define MENU_POOL {len(pool)}U\n#define MENU_SOURCE {total}U\n#define THREE_CHUNKS {len(chunks)}U\n'
    header += array('menu_bpb', 'rb_u8', bpb) + array('menu_crc', 'rb_u32', (f'{zlib.crc32(s)}UL' for s in pool))
    header += array('chunks', 'rb_u8', chunks) + array('lbas', 'rb_u32', (f'{n}UL' for n in steps))
    header += 'static const struct { rb_u8 root, new_root, fat, new_fat; } variants[] = {\n'
    header += ''.join('    {%d,%d,%d,%d},\n' % v for v in metadata) + '};\n'
    header += 'static const struct { rb_u32 lba, crc; } fixed[] = {\n'
    header += ''.join(f'    {{{lba}UL,{crc}UL}},\n' for lba, crc in fixed) + '};\n'
    header += 'static const struct { rb_u32 first, count; } blank[] = {\n'
    header += ''.join(f'    {{{first}UL,{count}UL}},\n' for first, count in (
        (fat1 + 1, spf - 1), (fat2 + 1, spf - 1), (root + 1, 31), (saved + 2, spc - 2))) + '};\n'
    (dest / 'three_release.h').write_text(header, encoding='ascii')
    (dest / 'three_lbas.inc').write_text('dd ' + ','.join(map(str, steps)) + '\n', encoding='ascii')
    assemble('three-writer', 'bios/ata.asm', '-I', str(dest) + '/', '-DRB_THREE_INSTALL=1',
             '-DRB_INSTALL_VIEW=1', '-DRB_FORMAT_COPY=1')
    assemble('three-start', 'core/rescue_start.asm', '-DRB_RESCUE_THREE_MENU=1')
    compile_c('three-install', 'core/three_install.c')
    program = link('three-menu-install', ['three-start', 'runtime', 'three-install', *shared,
                   'menu-cache', 'three-writer'], seal_payload)
    boot = assemble('three-install-boot', 'boot/rescue.asm', '-DRB_THREE_INSTALL=1',
                    f'-DRB_RESCUE_BYTES={len(program)}', f'-DRB_RESCUE_CRC={zlib.crc32(program)}',
                    f'-DRB_HDD_INSTALL_SECTORS={total}', fmt='bin')
    image = dest / 'three-menu-install.img'
    image.write_bytes(make_image(boot.read_bytes(), program, control=(bpb, pool)))
    preparation = build_shared_data(dest, profile, shared, assemble, compile_c, link, seal_payload, make_image)
    def released_directories(length):
        for size in sizes:
            for archive in archives:
                old = volume(bytes(size), stage_cluster=STAGE_CLUSTER, saved_sectors=3, archive_bytes=archive)
                yield three_metadata(old, root, fat1, size, archive, length, cluster_bytes)

    upgrade = build_shared_menu(dest, profile, stage, released_directories, fixed, old[start], shared,
                                assemble, compile_c, link, seal_payload, make_image)
    return [image, boot, dest / 'three-menu-install.bin', dest / 'three-menu-stage2.bin', *preparation, *upgrade]
