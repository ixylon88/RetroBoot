"""Build the single-entry OSR2 HDD stage and its sector-limited install floppy."""
import json
import struct
import zlib

try:
    from .build_hdd import SECTOR, directory_entry, layout, patch_mbr, seal_stage2, seal_sum
    from .install_reference import control_bpb
    from .ui_text import ROOT, LANGUAGES, c_literal, unique_keys
except ImportError:
    from build_hdd import SECTOR, directory_entry, layout, patch_mbr, seal_stage2, seal_sum
    from install_reference import control_bpb
    from ui_text import ROOT, LANGUAGES, c_literal, unique_keys


def hdd_messages(language):
    if language not in LANGUAGES:
        raise ValueError('Unsupported HDD menu language')
    path = ROOT / 'ui/osr2' / (language + '.json')
    strings = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_keys)
    keys = ('TITLE', 'REQUEST', 'RETURN', 'CONFIRM', 'SCAN', 'WRITING', 'DONE', 'ROLLBACK', 'UNDO',
            'UNDONE', 'OCCUPIED', 'SOURCE', 'BACKUP', 'FOREIGN', 'MENU', 'START', 'INTERRUPTED')
    if set(strings) != {'HD_' + key for key in keys}:
        raise ValueError('Unexpected HDD text keys')
    for key, value in strings.items():
        if not isinstance(value, str) or not 1 <= len(value.encode('cp437')) <= 74 or not value.isprintable():
            raise ValueError('Invalid HDD text: ' + key)
    return strings


def byte_array(name, data):
    return 'static const rb_u8 ' + name + '[] = {' + ','.join(map(str, data)) + '};\n'


def release_sectors(admin, vbr, bootstrap, stage):
    """Nonzero sectors of a FAT16 volume. Cluster 6 holds the two private sectors."""
    start, count = admin['start_lba'], admin['sectors']
    spc, spf = (admin['fat'][k] for k in ('sectors_per_cluster', 'sectors_per_fat'))
    root = start + 1 + 2 * spf
    data = root + 32
    cluster_bytes = spc * SECTOR
    if not 0 < len(bootstrap) <= 16 * SECTOR or len(bootstrap) % SECTOR or spc != 4:
        raise ValueError('Unsupported OSR2 bootstrap layout')
    fat = bytearray(spf * SECTOR)
    struct.pack_into('<HH', fat, 0, 0xfff8, 0xffff)
    directory = bytearray(SECTOR)
    static = {}
    for i, (name, first, length, payload) in enumerate((
            (b'RBBOOT  SYS', 2, len(bootstrap), bootstrap),
            (b'RBP2SAVEBIN', 6, 2 * SECTOR, None),
            (b'RBSTG2  BIN', 7, len(stage), stage))):
        clusters = (length + cluster_bytes - 1) // cluster_bytes
        for n in range(first, first + clusters):
            struct.pack_into('<H', fat, n * 2, 0xffff if n == first + clusters - 1 else n + 1)
        directory[i * 32:(i + 1) * 32] = directory_entry(name, first, length)
        if payload:
            for offset in range(0, length, SECTOR):
                sector = payload[offset:offset + SECTOR].ljust(SECTOR, b'\0')
                if any(sector):
                    static[data + (first - 2) * spc + offset // SECTOR] = sector
    for offset in range(0, len(fat), SECTOR):
        sector = bytes(fat[offset:offset + SECTOR])
        if any(sector):
            for base in (start + 1, start + 1 + spf):
                static[base + offset // SECTOR] = sector
    static[root] = bytes(directory)
    vbr = bytearray(vbr)
    vbr[13] = spc
    struct.pack_into('<H', vbr, 22, spf)
    struct.pack_into('<II', vbr, 28, start, count)
    struct.pack_into('<IH', vbr, 66, data, len(bootstrap) // SECTOR)
    return [*sorted(static.items()), (start, seal_sum(vbr, 72))]


def build_osr2(dest, nasm, wcc, wlink, run, seal_payload, make_image, language):
    messages = hdd_messages(language)
    (dest / 'osr2_text.h').write_text(''.join(
        '#define RB_RS_' + key + ' ' + c_literal(value) + '\n' for key, value in messages.items()), encoding='ascii')
    _, admin, tables = layout(True)
    start, count = admin['start_lba'], admin['sectors']
    spc, spf = (admin['fat'][k] for k in ('sectors_per_cluster', 'sectors_per_fat'))
    saved = start + 1 + 2 * spf + 32 + (6 - 2) * spc
    code = patch_mbr(tables[0], (dest / 'restore-stage1.bin').read_bytes(), start)[:440]
    (dest / 'osr2_layout.h').write_text(f'#define HD_SAVED_LBA {saved}UL\n' + byte_array('hdd_code', code))

    def assemble(name, source, *flags, fmt='obj'):
        path = dest / (name + ('.bin' if fmt == 'bin' else '.obj'))
        run(nasm, '-Werror', '-f', fmt, '-I', './', *flags, source, '-o', path)
        return path

    def compile_c(name, source):
        run(wcc, '-q', '-3', '-ms', '-ecc', '-s', '-zl', '-zld', '-w4', '-wx',
            '-i=include', '-i=' + str(dest), '-fo=' + str(dest / (name + '.obj')), source)

    common = ['installed-proof', 'installed-saved', 'installed-fat', 'install-layout', 'install-device',
              'fat-plan-core', 'geometry', 'fat-copy-identity', 'media-devices', 'saved-volume',
              'fingerprint', 'vbr-handoff', 'partitions', 'config', 'floppy', 'ui', 'disk', 'probe', 'abi', 'arith']

    def link(name, objects, seal):
        binary = dest / (name + '.bin')
        mapfile = dest / (name + '.map')
        run(wlink, '@core/stage2.wlink', 'name', binary, 'option', 'map=' + str(mapfile), 'file',
            ','.join(str(dest / (item + '.obj')) for item in [*objects, 'end']))
        data = seal(binary.read_bytes())
        binary.write_bytes(data)
        return data

    assemble('osr2-start', 'core/start.asm')
    compile_c('osr2-stage', 'core/stage2.c')
    compile_c('osr2-hdd', 'core/osr2_hdd.c')
    stage = link('osr2-stage2', ['osr2-start', 'osr2-stage', 'osr2-hdd', *common, 'fat-copy-io'], seal_stage2)
    vbr = assemble('osr2-vbr', 'boot/vbr.asm', fmt='bin').read_bytes()
    bootstrap = bytearray(assemble('osr2-bootstrap', 'boot/bootstrap.asm', fmt='bin').read_bytes())
    struct.pack_into('<H', bootstrap, 6, len(bootstrap))
    static = release_sectors(admin, vbr, seal_sum(bootstrap, 8), stage)
    steps = [(saved, 0), (saved + 1, 0), *((lba, zlib.crc32(data)) for lba, data in static)]
    lbas = [lba for lba, _ in steps]
    if len(lbas) != len(set(lbas)) or min(lbas) != start or max(lbas) >= start + count:
        raise ValueError('Invalid OSR2 L2 write set')
    gaps = []
    first = start
    for lba in sorted(lbas) + [start + count]:
        if first < lba:
            gaps.append((first, lba - first))
        first = lba + 1
    total = 2880 - len(static)
    bpb = control_bpb(b'RBHDDI01', total)
    header = byte_array('install_bpb', bpb) + f'#define HD_SOURCE_LBA {total}\n#define HD_STEPS {len(steps)}\n'
    for name, fields, pairs in (('steps', 'lba, crc', steps), ('gaps', 'first, count', gaps)):
        header += 'static const struct { rb_u32 ' + fields + '; } ' + name + '[] = {\n'
        header += ''.join(f'    {{{a}UL, {b}UL}},\n' for a, b in pairs) + '};\n'
    (dest / 'osr2_release.h').write_text(header)
    # Keep the installer's narrow ATA allowlist separate from the partition-view builder.
    (dest / 'osr2_lbas.inc').write_text('dd ' + ','.join(map(str, [*lbas, 0])) + '\n')
    assemble('osr2-writer', 'bios/ata.asm', '-I', str(dest) + '/',
             '-DRB_OSR2_INSTALL=1', '-DRB_INSTALL_VIEW=1', '-DRB_FORMAT_COPY=1')
    assemble('osr2-zero', 'bios/zero_span.asm')
    assemble('osr2-install-start', 'core/rescue_start.asm', '-DRB_RESCUE_HDD_INSTALL=1')
    compile_c('osr2-install-ui', 'core/osr2_install.c')
    installer = link('osr2-install', ['osr2-install-start', 'runtime', 'osr2-install-ui',
                                     *common, 'osr2-zero', 'osr2-writer'], seal_payload)
    boot = assemble('osr2-install-boot', 'boot/rescue.asm', f'-DRB_RESCUE_BYTES={len(installer)}',
                    f'-DRB_RESCUE_CRC={zlib.crc32(installer)}', f'-DRB_HDD_INSTALL_SECTORS={total}', fmt='bin')
    image = dest / 'osr2-install.img'
    image.write_bytes(make_image(boot.read_bytes(), installer, control=(bpb, [data for _, data in static])))
    return [image, boot, dest / 'osr2-install.bin', dest / 'osr2-stage2.bin']
