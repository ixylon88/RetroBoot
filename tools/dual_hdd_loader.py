"""The two-system FAT16 L2 release, including upgrades from the original P2 menu."""
import struct
import zlib

try:
    from .build_hdd import SECTOR, seal_stage2
    from .install_reference import control_bpb
except ImportError:
    from build_hdd import SECTOR, seal_stage2
    from install_reference import control_bpb


# Sealed P2 stages distributed with the previous HDD installer. Fingerprints
# cover every byte of clusters 7..31, including the unused tail of the region.
ARCHIVES = {
    'empty': (0, 0xb3efa696, 0xbd2513eb),
    'en': (25014, 0x5bf7de20, 0x0688a4b3),
    'de': (25166, 0xc6ba7565, 0x02abba83),
}
STAGE_CLUSTER = 32
ZERO, ORIGINAL_MBR, P2_PROOF, DOS_PROOF = 255, 254, 253, 252


def archive_digest(data, lba, sectors):
    if len(data) > sectors * SECTOR:
        raise ValueError('Archived stage exceeds its reserved clusters')
    region = data.ljust(sectors * SECTOR, b'\0')
    hashes = [0, 0]
    for i in range(sectors):
        sec = region[i * SECTOR:(i + 1) * SECTOR]
        hashes = [zlib.crc32(struct.pack('<III', h, lba + i, zlib.crc32(part)))
                  for h, part in zip(hashes, (sec[:508], sec[508:]), strict=True)]
    return tuple(hashes)


def build_dual_hdd(dest, admin, p1, saved, legacy, volume, common,
                   assemble, compile_c, link, seal_payload, make_image):
    first, size = admin['start_lba'], admin['sectors']
    spc, spf = (admin['fat'][k] for k in ('sectors_per_cluster', 'sectors_per_fat'))
    fat1, fat2, root = first + 1, first + 1 + spf, first + 1 + 2 * spf
    data = root + 32
    archive = data + 5 * spc
    span = (STAGE_CLUSTER - 7) * spc
    archives = list(ARCHIVES.values())
    prior_build = (len(legacy), *archive_digest(legacy, archive, span))
    if prior_build not in archives:
        archives.append(prior_build)
    (dest / 'menu_layout.h').write_text(f"#define MENU_P1_START {p1['start_lba']}UL\n"
        f"#define MENU_P1_COUNT {p1['sectors']}UL\n#define MENU_ARCH_FIRST {archive}UL\n"
        f'#define MENU_ARCH_COUNT {span}U\n', encoding='ascii')
    compile_c('menu-system', 'core/menu_system.c')
    compile_c('dual-hdd', 'core/dual_hdd.c')
    compile_c('menu-view', 'core/dual_view.c', '-dRB_HDD_MENU=1')
    assemble('menu-screen', 'bios/menu_support.asm')
    assemble('menu-mbr-io', 'bios/ata.asm', '-DRB_MENU_MBR_ONLY=1', '-DRB_INSTALL_VIEW=1', '-DRB_FORMAT_COPY=1')
    shared = ['menu-system', 'menu-view', 'dual-fat16', *common, 'osr2-zero']
    stage = link('dual-menu-stage2', ['osr2-start', 'osr2-stage', 'dual-hdd', *shared,
                                      'menu-screen', 'menu-mbr-io'], seal_stage2)

    # The old stage always stays in place. A directory entry preserves its
    # chain on an upgraded volume. A blank volume has no archived file.
    variants = []
    for length, _, _ in archives:
        before = volume(bytes(length)) if length else {}
        after = volume(stage, stage_cluster=STAGE_CLUSTER, saved_sectors=3, archive_bytes=length)
        if length:
            before.update({saved: ORIGINAL_MBR, saved + 1: P2_PROOF})
        after.update({saved: ORIGINAL_MBR, saved + 1: P2_PROOF, saved + 2: DOS_PROOF})
        variants.append((before, after))
    addresses = set().union(*(sectors.keys() for pair in variants for sectors in pair))
    last = [fat1, fat2, first, root, saved + 2]
    steps = sorted(addresses.difference(last)) + last
    archived = set(range(archive, archive + span))
    if addresses & archived or set(steps) != addresses or min(steps) != first or max(steps) >= first + size:
        raise ValueError('Invalid dual-menu stage destinations')
    pool = []

    def token(value):
        if isinstance(value, int):
            return value
        if len(value) != SECTOR:
            raise ValueError('Invalid release sector length')
        if value not in pool:
            pool.append(value)
        return pool.index(value)

    rows = []
    for lba in steps:
        before, after = ([token(pair[i].get(lba, ZERO)) for pair in variants] for i in range(2))
        rows.append('    {%dUL, {%s}, {%s}},\n' % (lba, ','.join(map(str, before)), ','.join(map(str, after))))
    if not 0 < len(pool) <= 128:
        raise ValueError('Floppy sector cache exceeds its conventional-memory segment')
    total = 2880 - len(pool)
    bpb = control_bpb(b'RB2MENU1', total)
    gaps = []
    pos = first
    for lba in sorted(addresses | archived) + [first + size]:
        if pos < lba:
            gaps.append((pos, lba - pos))
        pos = lba + 1
    header = (f'#define MENU_SOURCE {total}U\n#define MENU_STEPS {len(steps)}U\n'
              f'#define MENU_POOL {len(pool)}U\n#define MENU_ZERO {ZERO}U\n'
              f'#define MENU_ORIGINAL {ORIGINAL_MBR}U\n#define MENU_P2 {P2_PROOF}U\n#define MENU_DOS {DOS_PROOF}U\n')
    header += 'static const rb_u8 menu_bpb[] = {' + ','.join(map(str, bpb)) + '};\n'
    header += 'static const rb_u32 menu_crc[] = {' + ','.join(f'{zlib.crc32(x)}UL' for x in pool) + '};\n'
    header += 'static const rb_u32 archive_hash[][2] = {' + ','.join(
        '{%dUL,%dUL}' % (a, b) for _, a, b in archives) + '};\n'
    header += ('static const struct {rb_u32 lba; rb_u8 before[%d], after[%d];} steps[] = {\n'
               % (len(variants), len(variants)) + ''.join(rows) + '};\n')
    header += 'static const struct {rb_u32 first, count;} gaps[] = {\n' + ''.join(
        f'    {{{a}UL, {b}UL}},\n' for a, b in gaps) + '};\n'
    (dest / 'menu_release.h').write_text(header, encoding='ascii')
    (dest / 'menu_lbas.inc').write_text('dd ' + ','.join(map(str, [*steps, 0])) + '\n', encoding='ascii')
    assemble('menu-cache', 'bios/menu_support.asm', '-DRB_MENU_SOURCE=1')
    assemble('menu-install-io', 'bios/ata.asm', '-I', str(dest) + '/',
             '-DRB_MENU_INSTALL=1', '-DRB_INSTALL_VIEW=1', '-DRB_FORMAT_COPY=1')
    assemble('menu-install-start', 'core/rescue_start.asm', '-DRB_RESCUE_DUAL_MENU=1')
    compile_c('menu-install-ui', 'core/menu_install.c')
    program = link('menu-install', ['menu-install-start', 'runtime', 'menu-install-ui', *shared,
                                    'menu-cache', 'menu-install-io'], seal_payload)
    boot = assemble('menu-install-boot', 'boot/rescue.asm', '-DRB_MENU_INSTALL=1',
                    f'-DRB_RESCUE_BYTES={len(program)}', f'-DRB_RESCUE_CRC={zlib.crc32(program)}',
                    f'-DRB_HDD_INSTALL_SECTORS={total}', fmt='bin')
    image = dest / 'menu-install.img'
    image.write_bytes(make_image(boot.read_bytes(), program, control=(bpb, pool)))
    return [image, boot, dest / 'menu-install.bin', dest / 'dual-menu-stage2.bin']
