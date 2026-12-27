"""Build the single-entry OSR2 HDD stage and its sector-limited install floppy."""
import json
import struct
import zlib

try:
    from .installer_hdd import build_setup_hdd
    from .build_hdd import SECTOR, directory_entry, layout, patch_mbr, seal_stage2, seal_sum
    from .three_hdd_loader import build_three_hdd
    from .dual_hdd_loader import build_dual_hdd
    from .install_reference import TARGET_SERIALS, control_bpb
    from .ui_text import ROOT, LANGUAGES, c_literal, unique_keys
    from .volume_fixtures import reference_p3_header
except ImportError:
    from installer_hdd import build_setup_hdd
    from build_hdd import SECTOR, directory_entry, layout, patch_mbr, seal_stage2, seal_sum
    from three_hdd_loader import build_three_hdd
    from dual_hdd_loader import build_dual_hdd
    from install_reference import TARGET_SERIALS, control_bpb
    from ui_text import ROOT, LANGUAGES, c_literal, unique_keys
    from volume_fixtures import reference_p3_header


def messages_for(language, directory, prefix, keys):
    if language not in LANGUAGES:
        raise ValueError('Unsupported HDD menu language')
    path = ROOT / 'ui' / directory / (language + '.json')
    strings = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_keys)
    if set(strings) != {prefix + key for key in keys}:
        raise ValueError('Unexpected HDD text keys')
    for key, value in strings.items():
        if not isinstance(value, str) or not 1 <= len(value.encode('cp437')) <= 74 or not value.isprintable():
            raise ValueError('Invalid HDD text: ' + key)
    return strings


def hdd_messages(language):
    return messages_for(language, 'osr2', 'HD_', (
        'TITLE', 'REQUEST', 'RETURN', 'CONFIRM', 'SCAN', 'WRITING', 'DONE', 'ROLLBACK', 'UNDO',
        'UNDONE', 'OCCUPIED', 'SOURCE', 'BACKUP', 'FOREIGN', 'MENU', 'START', 'INTERRUPTED'))


def dual_messages(language):
    return messages_for(language, 'dual', 'DU_', (
        'TITLE', 'REQUEST', 'DOS', 'CONFIRM', 'RESELECT', 'SCAN', 'SETUP', 'READY', 'WINDOWS',
        'UNDO', 'RESTORED', 'PARTIAL', 'OCCUPIED', 'VOLUME', 'FILES', 'BACKUP', 'NATIVE',
        'FIRST', 'ENROLLED', 'FIRST_CHECK', 'FIRST_DISK', 'FIRST_SCOPE', 'FIRST_CONFIRM', 'FIRST_READY',
        'AFTER_DOS', 'P2_SCOPE', 'P2_CONFIRM', 'P2_UNDO', 'P2_READY'))


def menu_messages(language):
    return messages_for(language, 'hdd_menu', 'HM_', (
        'TITLE', 'OPTIONS', 'LAST_D', 'LAST_W', 'INSTALLER', 'REQUEST', 'INSTALL', 'CONFIRM',
        'SCAN', 'DONE', 'REMOVE', 'UNDO', 'RESTORED', 'SOURCE', 'VOLUME', 'DOS_CHANGED', 'FOREIGN'))


def three_messages(language):
    return messages_for(language, 'three_menu', 'TM_', (
        'TITLE', 'OPTION', 'LAST', 'INSTALL', 'CONFIRM', 'READY', 'REMOVE', 'UNDO',
        'NATIVE', 'CHANGED', 'VIEW', 'FILES', 'VOLUME'))


def shared_messages(language):
    return messages_for(language, 'shared_data', 'SD_', (
        'TITLE', 'FORMAT', 'CONFIRM', 'SCAN_L1', 'SCAN_L3', 'OCCUPIED', 'READY', 'REBOOT'))


def shared_menu_messages(language):
    return messages_for(language, 'shared_menu', 'SM_', (
        'TITLE', 'OPTIONS', 'CONFIRM', 'READY', 'HIDDEN', 'ACTIVE', 'FORMAT', 'LAYOUT',
        'REPAIR_TITLE', 'REPAIR_TARGET', 'REPAIR_BACKUP', 'REPAIR_ACTIVE',
        'REPAIR_SCOPE', 'REPAIR_TAIL', 'REPAIR_CONFIRM',
        'REPAIR_INTACT', 'REPAIR_DONE', 'REPAIR_GPT', 'REPAIR_POINTER', 'REPAIR_POINTER_SCOPE',
        'REPAIR_VBR_SCOPE', 'REPAIR_VBR_POINTER', 'REPAIR_VBR_OLD_COUNT', 'REPAIR_VBR_NEW_COUNT',
        'REPAIR_VBR_FOREIGN', 'REPAIR_BOTH', 'BOOT_SCOPE', 'BOOT_TARGET', 'BOOT_FOREIGN', 'BOOT_COMBINED', 'BOOT_PARTIAL',
        'FAT_TITLE', 'FAT_SOURCE', 'FAT_DEST',
        'FAT_SCOPE', 'FAT_INTACT', 'FAT_DONE', 'FAT_GPT', 'FAT_UNSAFE',
        'STAGE_TITLE', 'STAGE_SOURCE', 'STAGE_COUNT', 'STAGE_TARGETS', 'STAGE_RANGE', 'STAGE_FOREIGN',
        'STAGE_INTACT', 'STAGE_DONE', 'STAGE_GPT', 'SWITCH_TITLE', 'SWITCH_INTACT',
        'SWITCH_FINISH', 'SWITCH_ROLLBACK', 'SWITCH_SCOPE', 'SWITCH_EFFECT', 'SWITCH_UNKNOWN', 'SWITCH_AMBIGUOUS',
        'SWITCH_PROTECTED', 'SWITCH_GPT', 'SWITCH_CHS', 'SWITCH_DONE', 'SWITCH_HIDDEN',
        'SWITCH_CHOOSE', 'SWITCH_SELECTED', 'SWITCH_RESUME'))


def p3_messages(language):
    return messages_for(language, 'win98_p3', 'P3_', (
        'TITLE', 'MENU', 'FORMAT', 'RESTORE', 'SCAN', 'OCCUPIED', 'READY', 'ORIGINAL', 'REBOOT'))


def win98_setup_messages(language):
    return messages_for(language, 'win98_setup', 'WS_', (
        'TITLE', 'OFFER', 'CONFIRM', 'CHECK', 'VOLUME', 'MEDIA', 'ACTIVE', 'PARTIAL',
        'RETURN', 'DEFAULT', 'REBOOT', 'DOS_TITLE', 'DOS_OK', 'DOS_BAD'))


def p3_layout(dest, profile):
    """Limit the floppy writer to the eight nonzero FAT32 sectors of P3."""
    p3 = profile['primary'][2]
    start, count = p3['start_lba'], p3['sectors']
    fat1 = start + 32
    fat2 = fat1 + p3['fat']['sectors_per_fat']
    steps = [start + offset for offset in (1, 2, 7, 8)] + [fat1, fat2, start + 6, start]
    if (p3['id'], p3['type'], p3['fat']['bits']) != ('P3', 0x0b, 32) or not start + 8 < fat1 < fat2 < start + count:
        raise ValueError('Unsupported P3 FAT32 reference layout')
    lbas = ', '.join(map(str, steps))
    (dest / 'win98_p3_lbas.inc').write_text('dd ' + lbas + '\n', encoding='ascii')
    (dest / 'win98_disk_layout.h').write_text(
        f'#define P3_FIRST {start}UL\n#define P3_COUNT {count}UL\n'
        f'#define P3_FAT1 {fat1}UL\n#define P3_FAT2 {fat2}UL\n', encoding='ascii')
    (dest / 'win98_p3_layout.h').write_text(
        '#include "win98_disk_layout.h"\n'
        + 'static const rb_u32 steps[] = {' + lbas + '};\n'
        + byte_array('by_lba', sorted(range(len(steps)), key=steps.__getitem__))
        + byte_array('reference_vbr', reference_p3_header(profile)), encoding='ascii')


def byte_array(name, data):
    return 'static const rb_u8 ' + name + '[] = {' + ','.join(map(str, data)) + '};\n'


def release_sectors(admin, vbr, bootstrap, stage, *, stage_cluster=7, saved_sectors=2, archive_bytes=0):
    """Nonzero release sectors of a FAT16 volume. Cluster 6 holds the private references."""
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
    files = [
            (b'RBBOOT  SYS', 2, len(bootstrap), bootstrap),
            (b'RBP2SAVEBIN', 6, saved_sectors * SECTOR, None),
            (b'RBSTG2  BIN', stage_cluster, len(stage), stage)]
    if archive_bytes:
        files.append((b'RBP2ONLYBIN', 7, archive_bytes, None))
    for i, (name, first, length, payload) in enumerate(files):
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


def build_osr2(dest, nasm, wcc, wlink, run, seal_payload, make_image, language, installer_disk):
    messages = hdd_messages(language)
    (dest / 'osr2_text.h').write_text(''.join(
        '#define RB_RS_' + key + ' ' + c_literal(value) + '\n' for key, value in messages.items()), encoding='ascii')
    _, admin, tables = layout(True)
    start, count = admin['start_lba'], admin['sectors']
    spc, spf = (admin['fat'][k] for k in ('sectors_per_cluster', 'sectors_per_fat'))
    saved = start + 1 + 2 * spf + 32 + (6 - 2) * spc
    code = patch_mbr(tables[0], (dest / 'restore-stage1.bin').read_bytes(), start)[:440]
    (dest / 'osr2_saved.h').write_text(f'#define HD_SAVED_LBA {saved}UL\n', encoding='ascii')
    (dest / 'osr2_layout.h').write_text('#include "osr2_saved.h"\n' + byte_array('hdd_code', code))

    def assemble(name, source, *flags, fmt='obj'):
        path = dest / (name + ('.bin' if fmt == 'bin' else '.obj'))
        run(nasm, '-Werror', '-f', fmt, '-I', './', *flags, source, '-o', path)
        return path

    def compile_c(name, source, *flags):
        run(wcc, '-q', '-3', '-ms', '-ecc', '-s', '-zl', '-zld', '-w4', '-wx',
            '-i=include', '-i=' + str(dest), *flags, '-fo=' + str(dest / (name + '.obj')), source)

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
    bootstrap = seal_sum(bootstrap, 8)
    static = release_sectors(admin, vbr, bootstrap, stage)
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
    (dest / 'dual_text.h').write_text(''.join(
        '#define RB_RS_' + key + ' ' + c_literal(value) + '\n'
        for key, value in dual_messages(language).items()), encoding='ascii')
    profile = json.loads((ROOT / 'profiles/rb-8g-chs255.json').read_text())
    p1 = profile['primary'][0]
    first, length = p1['start_lba'], p1['sectors']
    mirror = first + 1 + p1['fat']['sectors_per_fat']
    if p1['id'] != 'P1' or p1['type'] != 6 or p1['fat']['bits'] != 16 or not first + 9 < mirror < first + length:
        raise ValueError('Unsupported DOS primary')
    dos_mbr = assemble('dos-p1-mbr', 'boot/mbr.asm', f'-DRB_DOS_P1_LBA={first}', fmt='bin')
    if dos_mbr.stat().st_size != 440:
        raise ValueError('P1 bootstrap overlaps the disk signature or partition table')
    (dest / 'dos_first.h').write_text(byte_array('dos_code', dos_mbr.read_bytes()), encoding='ascii')
    allowlist = [first + 1, first + 9, mirror, first, 0]
    (dest / 'dual_layout.h').write_text(
        f'#define DU_P1_START {first}UL\n#define DU_P1_COUNT {length}UL\n'
        + f'#define DU_SERIAL "{TARGET_SERIALS[0]}"\n'
        + 'static const rb_u32 dual_lbas[] = {' + ', '.join(map(str, allowlist)) + '};\n')
    (dest / 'dual_lbas.inc').write_text('dd ' + ','.join(map(str, allowlist)) + '\n')
    assemble('dual-writer', 'bios/ata.asm', '-I', str(dest) + '/',
             '-DRB_DOS_P1_SETUP=1', '-DRB_INSTALL_VIEW=1', '-DRB_FORMAT_COPY=1')
    assemble('dual-start', 'core/rescue_start.asm', '-DRB_RESCUE_DOS_P1=1')
    compile_c('dual-layout', 'core/install_layout.c', '-dRB_DUAL_TABLES=1', '-dRB_REFERENCE_MENU=1')
    compile_c('dual-proof', 'core/installed_proof.c', '-dRB_DUAL_TABLES=1')
    compile_c('dual-fat16', 'core/installed_fat.c', '-dRB_INSTALLED_FAT16=1')
    compile_c('dual-view', 'core/dual_view.c', '-dRB_DOS_FIRST=1')
    compile_c('dual-setup', 'core/dual_setup.c', '-dRB_DOS_FIRST=1')
    observers = {'install-layout': 'dual-layout', 'installed-proof': 'dual-proof'}
    dual_common = [observers.get(obj, obj) for obj in common]
    program = link('dos-p1', ['dual-start', 'runtime', 'dual-setup', 'dual-view', 'dual-fat16',
                              *dual_common, 'fat-image', 'install-fat32',
                              'osr2-zero', 'dual-writer'], seal_payload)
    dual_boot = assemble('dos-p1-boot', 'boot/rescue.asm', '-DRB_DOS_P1_SETUP=1',
                         f'-DRB_RESCUE_BYTES={len(program)}', f'-DRB_RESCUE_CRC={zlib.crc32(program)}', fmt='bin')
    dual_image = dest / 'dos-p1.img'
    dual_image.write_bytes(make_image(dual_boot.read_bytes(), program))
    (dest / 'menu_text.h').write_text(''.join(
        '#define RB_RS_' + key + ' ' + c_literal(value) + '\n'
        for key, value in menu_messages(language).items()), encoding='ascii')

    def volume(program, **options):
        return dict(release_sectors(admin, vbr, bootstrap, program, **options))

    menu_release = build_dual_hdd(dest, admin, p1, saved, stage, volume, dual_common,
                                  assemble, compile_c, link, seal_payload, make_image)
    p3_layout(dest, profile)
    (dest / 'win98_p3_text.h').write_text(''.join(
        '#define RB_RS_' + key + ' ' + c_literal(value) + '\n'
        for key, value in p3_messages(language).items()), encoding='ascii')
    assemble('p3-start', 'core/rescue_start.asm', '-DRB_RESCUE_WIN98_P3=1')
    assemble('p3-writer', 'bios/ata.asm', '-I', str(dest) + '/', '-DRB_WIN98_P3=1',
             '-DRB_INSTALL_VIEW=1', '-DRB_FORMAT_COPY=1')
    compile_c('p3-view', 'core/dual_view.c', '-dRB_WIN98_P3=1')
    compile_c('win98-disk', 'core/win98_disk.c')
    compile_c('win98-p3-ui', 'core/win98_p3.c')
    p3_common = ['win98-disk', 'menu-system', 'dual-fat16', *dual_common, 'fat-image', 'osr2-zero']
    program = link('win98-p3', ['p3-start', 'runtime', 'win98-p3-ui', 'p3-view', *p3_common, 'p3-writer'], seal_payload)
    p3_boot = assemble('win98-p3-boot', 'boot/rescue.asm', '-DRB_WIN98_P3=1',
                       f'-DRB_RESCUE_BYTES={len(program)}', f'-DRB_RESCUE_CRC={zlib.crc32(program)}', fmt='bin')
    p3_image = dest / 'win98-p3.img'
    p3_image.write_bytes(make_image(p3_boot.read_bytes(), program))
    (dest / 'win98_setup_text.h').write_text(''.join(
        '#define RB_RS_' + key + ' ' + c_literal(value) + '\n'
        for key, value in win98_setup_messages(language).items()), encoding='ascii')
    assemble('win98-setup-start', 'core/rescue_start.asm', '-DRB_RESCUE_WIN98_SETUP=1')
    compile_c('win98-setup-view', 'core/dual_view.c', '-dRB_WIN98_SETUP=1')
    compile_c('win98-view', 'core/win98_view.c')
    compile_c('win98-setup-ui', 'core/win98_setup.c')
    program = link('win98-setup', ['win98-setup-start', 'runtime', 'win98-setup-ui', 'win98-setup-view',
                   'win98-view', *p3_common, 'install-fat32', 'menu-mbr-io'], seal_payload)
    setup_boot = assemble('win98-setup-boot', 'boot/rescue.asm', '-DRB_WIN98_SETUP=1',
                          f'-DRB_RESCUE_BYTES={len(program)}', f'-DRB_RESCUE_CRC={zlib.crc32(program)}', fmt='bin')
    setup_image = dest / 'win98-setup.img'
    setup_image.write_bytes(make_image(setup_boot.read_bytes(), program))
    (dest / 'three_text.h').write_text(''.join(
        '#define RB_RS_' + key + ' ' + c_literal(value) + '\n'
        for key, value in three_messages(language).items()), encoding='ascii')
    (dest / 'shared_data_text.h').write_text(''.join(
        '#define RB_RS_' + key + ' ' + c_literal(value) + '\n'
        for key, value in shared_messages(language).items()), encoding='ascii')
    (dest / 'shared_menu_text.h').write_text(''.join(
        '#define RB_RS_' + key + ' ' + c_literal(value) + '\n'
        for key, value in shared_menu_messages(language).items()), encoding='ascii')
    triple = build_three_hdd(dest, admin, volume, dual_common, assemble, compile_c, link, seal_payload, make_image,
                             profile)
    setup = build_setup_hdd(dest, admin, vbr, bootstrap, assemble, compile_c, link, seal_payload, installer_disk)
    return [*setup, image, boot, dest / 'osr2-install.bin', dest / 'osr2-stage2.bin',
            dual_image, dual_boot, dos_mbr, dest / 'dos-p1.bin', *menu_release, p3_image, p3_boot, dest / 'win98-p3.bin',
            setup_image, setup_boot, dest / 'win98-setup.bin', *triple]
