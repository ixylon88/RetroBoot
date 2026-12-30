"""Build the separate single-system and two-system HDD releases and CD installers."""
import struct
from zlib import crc32

try:
    from .build_hdd import SECTOR, directory_entry, seal_stage2, seal_sum
    from .installer_draft import fixture, follow_lbas, third_lbas
    from .installer_layout import DEFAULT_LAYOUT
except ImportError:
    from build_hdd import SECTOR, directory_entry, seal_stage2, seal_sum
    from installer_draft import fixture, follow_lbas, third_lbas
    from installer_layout import DEFAULT_LAYOUT

# Fixed starts on the same emulated FAT12 floppy. The CD builder checks both extents.
SOURCE = 768
PAIR_SOURCE = 896
THIRD_SOURCE = 1024
FAT3_SOURCE = 1152
RUN3_SOURCE = 1280
MODEL = 'VBOX HARDDISK'


def release(admin, template, bootstrap, stage, disk=DEFAULT_LAYOUT):
    """Grow the existing four-file management FAT16, retaining clusters 2..5."""
    _, original, binding, records = fixture(disk)
    start, count = admin['start_lba'], admin['sectors']
    spf, spc = (admin['fat'][k] for k in ('sectors_per_fat', 'sectors_per_cluster'))
    root = start + 1 + 2 * spf
    data = root + 32
    if (start != binding['admin_start'] or count != binding['admin_sectors'] or spc != 4
            or records != tuple(range(data, data + 16, 4))
            or not 0 < len(bootstrap) <= 16 * SECTOR or len(bootstrap) % SECTOR):
        raise ValueError('Unexpected setup volume or bootstrap')
    saved = data + 4 * spc
    fat, directory, vbr = (bytearray(original[lba * SECTOR]) for lba in (start + 1, root, start))
    allocated = set(range(6))
    sectors = {}
    files = [(b'RBSTART BIN', 6, bytes(2 * SECTOR)),
             (b'RBBOOT  SYS', 7, bootstrap), (b'RBSTG2  BIN', 11, stage)]
    for index, (name, first, payload) in enumerate(files, 4):
        clusters = (len(payload) + spc * SECTOR - 1) // (spc * SECTOR)
        for cluster in range(first, first + clusters):
            if cluster in allocated or cluster >= SECTOR // 2:
                raise ValueError('Setup files overlap or exceed the first FAT sector')
            allocated.add(cluster)
            struct.pack_into('<H', fat, 2 * cluster, 0xffff if cluster == first + clusters - 1 else cluster + 1)
        directory[32 * index:32 * (index + 1)] = directory_entry(name, first, len(payload))
        for pos in range(0, len(payload), SECTOR):
            part = payload[pos:pos + SECTOR].ljust(SECTOR, b'\0')
            if any(part):
                sectors[data + (first - 2) * spc + pos // SECTOR] = part
    vbr[:3], vbr[62:] = template[:3], template[62:]
    struct.pack_into('<IH', vbr, 66, saved + spc, len(bootstrap) // SECTOR)
    meta = [(start + 1, bytes(fat)), (start + 1 + spf, bytes(fat)),
            (root, bytes(directory)), (start, seal_sum(vbr, 72))]
    return saved, sorted(sectors.items()), meta


def build_setup_hdd(dest, admin, vbr, bootstrap, assemble, compile_c, link, seal_payload, disk):
    hdd_flags = ['-os', '-oe=0', '-dRB_SETUP_RESTART=1', '-dRB_SETUP_HDD=1']
    compile_c('setup-hdd-draft', 'core/installer_draft.c', *hdd_flags)

    def checks(layout, scan, draft, readers='restart', *, fat='fat-image'):
        return ['partitions', 'installer-config', 'ui', 'disk', 'probe', 'abi', 'arith', 'installer-plan',
                layout, 'fat-plan-core', fat, 'setup-geometry', scan, 'installer-zero',
                'media-devices', 'fat-copy-identity', draft, readers + '-fat16', readers + '-fat32',
                'saved-volume', 'fingerprint']

    compile_c('setup-hdd-layout', 'core/install_layout.c', *hdd_flags, '-dRB_INSTALLER_DRAFT=1')
    compile_c('setup-hdd-check', 'core/installer_check.c', *hdd_flags)
    compile_c('setup-mbr', 'core/installer_mbr.c', *hdd_flags)
    end = admin['start_lba'] + admin['sectors']
    # The only nonzero slack permitted by F2 is the six validated receipts.
    files = fixture(disk)[3]

    def unused(excluded):
        first = files[0]
        for lba in [*sorted((*files, *excluded)), end]:
            if first < lba:
                yield first, lba - first
            first = lba + 1

    native = assemble('setup-native', 'tests/format/native_mbr.asm', '-DRB_DUAL_PRIMARY=1', fmt='bin').read_bytes()
    if len(native) != 440:
        raise ValueError('Unexpected test MBR code size')
    native_header = 'static const rb_u8 native_code[440] = {' + ','.join(map(str, native)) + '};\n'

    # F7 reserves the first slack sector in RBSTATE.B's four-sector
    # cluster. F6 already requires it to be blank before deployment.
    journal = files[3] + 1
    reserved = [journal, journal + 1, journal + 2]
    # F3 can only append the three second-system restart records in
    # RBSTATE.A cluster slack. No FAT, MBR or state file destination.
    follow = follow_lbas(files)
    # Each program admits only its own records and the proofs it verifies.
    position3 = third_lbas(files)
    third = position3[0]

    def deployment(pair):
        name = 'setup-pair' if pair else 'setup'
        source = PAIR_SOURCE if pair else SOURCE
        program = name if pair else 'setup-hdd'
        flags = hdd_flags.copy()
        if pair:
            flags.extend(['-dRB_SETUP_SWITCH=1', '-dRB_SETUP_SECOND=1', '-dRB_SETUP_FOLLOW=1', '-dRB_SETUP_PAIR=1'])
            compile_c('pair-draft', 'core/installer_draft.c', *flags)
            common = checks('switch-layout', 'setup-hdd-check', 'pair-draft', 'target')
            assemble('pair-mbr', 'bios/ata.asm', '-DRB_MENU_MBR_ONLY=1', '-DRB_INSTALL_VIEW=1', '-DRB_FORMAT_COPY=1')
        else:
            common = checks('installer-layout', 'restart-check', 'setup-hdd-draft')
        # The directory contains the linked file length. Relink once with its
        # actual metadata checksums and fail the build if the length changes.
        stage = bytes(1)
        for _ in range(2):
            saved, _, meta = release(admin, vbr, bootstrap, stage, disk)
            header = (f'#define SETUP_SAVED {saved}UL\n'
                      f'#define SETUP_MODEL "{MODEL:<40}"\n#define SETUP_SERIAL "{disk.serials[0]:<20}"\n')
            if pair:
                header += f'#define PAIR_INTENT {journal}UL\n#define PAIR_RUN {follow[0]}UL\n'
            header += 'static const struct { rb_u32 lba, crc; } deployed[] = {\n'
            header += ''.join(f'    {{{lba}UL, {crc32(data)}UL}},\n' for lba, data in meta) + '};\n'
            (dest / ('pair_hdd.h' if pair else 'setup_hdd.h')).write_text(header, encoding='ascii')
            compile_c(name + '-stage-ui', 'core/installer_hdd.c', *flags, '-dRB_HDD_STAGE=1')
            stage = link(name + '-stage2', ['osr2-start', 'osr2-stage', name + '-stage-ui', *common,
                                         'vbr-handoff', 'pair-mbr' if pair else 'fat-copy-io'],
                         seal_stage2)
        saved, chunks, final = release(admin, vbr, bootstrap, stage, disk)
        stage_map = (dest / (name + '-stage2.map')).read_text()
        if final != meta or ('rb_ata_install_write' in stage_map) != pair or 'rb_dos_write_' in stage_map:
            raise ValueError('HDD stage size or permitted writer set changed')

        steps = [*chunks, *meta]
        lbas = [saved, saved + 1, *(lba for lba, data in steps)]
        if (len(set(lbas)) != len(lbas) or max(lbas) >= end
                or any(lba <= saved + 1 for lba, data in chunks)):
            raise ValueError('Invalid setup HDD write set')
        if (admin['fat']['sectors_per_cluster'] != 4 or reserved[-1] >= saved
                or set(reserved + follow).intersection([*files, *lbas])):
            raise ValueError('Installer journals overlap HDD deployment')
        gaps = unused(lbas[:-len(meta)] + (reserved + follow if pair else []))
        header = (native_header +
                  f'#define HDD_SOURCE {source}\n#define HDD_COUNT {len(lbas)}\n#define HDD_META {2 + len(chunks)}\n')
        for table, members, rows in (('steps', 'lba, crc', [(saved, 0), (saved + 1, 0),
                                                          *((lba, crc32(data)) for lba, data in steps)]),
                                    ('gaps', 'first, count', gaps)):
            header += 'static const struct { rb_u32 ' + members + '; } ' + table + '[] = {\n'
            header += ''.join(f'    {{{a}UL, {b}UL}},\n' for a, b in rows) + '};\n'
        (dest / ('pair_release.h' if pair else 'setup_release.h')).write_text(header, encoding='ascii')
        table = dest / ('setup_pair_lbas.inc' if pair else 'setup_hdd_lbas.inc')
        table.write_text('dd ' + ','.join(map(str, [*lbas, 0])) + '\n', encoding='ascii')
        bundle = dest / (name + '-release.bin')
        bundle.write_bytes(b''.join(data for _, data in steps))
        assemble(name + '-writer', 'bios/ata.asm', '-I', str(dest) + '/',
                 '-DRB_SETUP_PAIR=1' if pair else '-DRB_SETUP_HDD=1', '-DRB_INSTALL_VIEW=1', '-DRB_FORMAT_COPY=1')
        compile_c(program + '-ui', 'core/installer_hdd.c', *flags)
        if not pair:
            common = checks('setup-hdd-layout', 'setup-hdd-check', 'setup-hdd-draft')
        link(program, ['setup-restart', 'runtime', program + '-ui', 'setup-mbr', *common,
                       'vbr-handoff', 'installer-ide', 'floppy', name + '-writer'], seal_payload)
        return [bundle, dest / (name + '-stage2.bin'), dest / (program + '.bin')]

    for program, allowed in (('switch', [journal]), ('target', reserved), ('follow', reserved + follow),
                             ('third', reserved + follow + [third]),
                             ('fat3', reserved + follow + position3[:3]),
                             ('run3', reserved + follow + position3)):
        ranges = ''.join(f'    {{{a}UL, {b}UL}},\n' for a, b in unused(allowed))
        header = (native_header +
                  f'#define SWITCH_LBA {journal}UL\n'
                  'static const struct { rb_u32 first, count; } gaps[] = {\n' + ranges + '};\n')
        if program in ('follow', 'third', 'fat3', 'run3'):
            header += f'#define FOLLOW_LBA {follow[0]}UL\n'
        if program in ('third', 'fat3', 'run3'):
            header += f'#define THIRD_LBA {third}UL\n'
        if program == 'run3':
            header += f'#define RUN3_LBA {position3[3]}UL\n'
        (dest / f'setup_{program}.h').write_text(header, encoding='ascii')
    (dest / 'setup_switch_lbas.inc').write_text(f'dd {journal},0\n', encoding='ascii')
    assemble('switch-writer', 'bios/ata.asm', '-I', str(dest) + '/', '-DRB_SETUP_SWITCH=1',
             '-DRB_INSTALL_VIEW=1', '-DRB_FORMAT_COPY=1')
    flags = ['-os', '-oe=0', '-dRB_SETUP_RESTART=1', '-dRB_SETUP_SWITCH=1']
    compile_c('switch-draft', 'core/installer_draft.c', *flags)
    compile_c('switch-layout', 'core/install_layout.c', *flags, '-dRB_INSTALLER_DRAFT=1')
    compile_c('switch-ui', 'core/installer_switch.c', *flags)
    common = checks('switch-layout', 'restart-preview', 'switch-draft')
    link('setup-switch', ['setup-restart', 'runtime', 'switch-ui', 'setup-mbr', *common,
                          'installer-ide', 'floppy', 'switch-writer'], seal_payload)
    assemble('target-writer', 'bios/ata.asm', '-I', str(dest) + '/', '-DRB_SETUP_SECOND=1',
             '-DRB_INSTALL_VIEW=1', '-DRB_FORMAT_COPY=1')
    flags.append('-dRB_SETUP_SECOND=1')
    compile_c('target-draft', 'core/installer_draft.c', *flags)
    compile_c('target-ui', 'core/installer_second.c', *flags)
    compile_c('target-fat16', 'core/installed_fat.c', *flags, '-dRB_INSTALLED_FAT16=1')
    compile_c('target-fat32', 'core/installed_fat.c', *flags)
    common = checks('setup-hdd-layout', 'restart-preview', 'target-draft', 'target')
    link('setup-target', ['setup-restart', 'runtime', 'target-ui', 'setup-mbr', *common,
                          'installer-ide', 'floppy', 'target-writer'], seal_payload)
    assemble('follow-writer', 'bios/ata.asm', '-I', str(dest) + '/', '-DRB_SETUP_FOLLOW=1',
             '-DRB_INSTALL_VIEW=1', '-DRB_FORMAT_COPY=1')
    flags.append('-dRB_SETUP_FOLLOW=1')
    compile_c('follow-ui', 'core/installer_follow.c', *flags)
    compile_c('follow-draft', 'core/installer_draft.c', *flags)
    # F3 needs the metadata bounds, but never renders a sector for formatting.
    # Leave room for the nine-profile catalog and per-slot aliases.
    compile_c('follow-bounds', 'core/fat_image.c', '-os', '-dRB_FAT_METADATA_ONLY=1')
    common = checks('setup-hdd-layout', 'restart-preview', 'follow-draft', 'target', fat='follow-bounds')
    link('setup-follow', ['setup-restart', 'runtime', 'follow-ui', 'setup-mbr', *common,
                          'installer-ide', 'floppy', 'follow-writer', 'end-cd', 'vbr-handoff'], seal_payload)
    symbols = (dest / 'setup-follow.map').read_text()
    if ('_rb_handoff' not in symbols or '_rb_trial_check_next' not in symbols
            or any(s in symbols for s in ('_rb_trial_stage', '_rb_trial_advance', '_rb_fat_empty_sector'))):
        raise ValueError('Invalid F3 handoff, preview or writer set')
    (dest / 'setup_third_lbas.inc').write_text(f'dd {third},0\n', encoding='ascii')
    assemble('third-writer', 'bios/ata.asm', '-I', str(dest) + '/', '-DRB_SETUP_THIRD=1',
             '-DRB_INSTALL_VIEW=1', '-DRB_FORMAT_COPY=1')
    compile_c('third-ui', 'core/installer_switch.c', *flags, '-dRB_SETUP_THIRD=1')
    common = checks('switch-layout', 'restart-preview', 'follow-draft', 'target', fat='follow-bounds')
    link('setup-third', ['setup-restart', 'runtime', 'third-ui', 'setup-mbr', *common,
                         'installer-ide', 'floppy', 'third-writer'], seal_payload)
    symbols = (dest / 'setup-third.map').read_text()
    if '_rb_trial_check_next' not in symbols or '_rb_fat_empty_sector' in symbols:
        raise ValueError('Invalid F1 approval checks or FAT writer')
    for tag, source in [('fat3', 'second'), ('run3', 'follow')]:
        spec = f'RB_SETUP_{tag.upper()}=1'
        assemble(tag + '-writer', 'bios/ata.asm', '-I', str(dest) + '/', '-D' + spec,
                 '-DRB_INSTALL_VIEW=1', '-DRB_FORMAT_COPY=1')
        options = [*flags, '-dRB_SETUP_THIRD=1', '-d' + spec]
        compile_c(tag + '-ui', f'core/installer_{source}.c', *options)
        compile_c(tag + '-draft', 'core/installer_draft.c', *options)
        run = tag == 'run3'
        common = checks('setup-hdd-layout', 'setup-hdd-check' if run else 'restart-preview',
                        tag + '-draft', 'target', fat='follow-bounds' if run else 'fat-image')
        handoff = ['end-cd', 'vbr-handoff'] if run else []
        link('setup-' + tag, ['setup-restart', 'runtime', tag + '-ui', 'setup-mbr', *common,
                             'installer-ide', 'floppy', tag + '-writer', *handoff], seal_payload)
        symbols = (dest / f'setup-{tag}.map').read_text()
        if (('_rb_handoff' in symbols) != run or ('_rb_fat_empty_sector' in symbols) == run
                or ('_rb_trial_check_next' in symbols) == run
                or any(s in symbols for s in ('_rb_trial_stage', '_rb_trial_advance'))):
            raise ValueError(f'Invalid {tag} transfer or writer set')
    for program in ('setup-switch', 'setup-target', 'setup-third'):
        symbols = (dest / f'{program}.map').read_text()
        if any(symbol in symbols for symbol in ('_rb_handoff', '_rb_trial_stage', '_rb_trial_advance')):
            raise ValueError(f'{program} contains a boot transfer or first-approval writer')
    return [*deployment(False), dest / 'setup-switch.bin', dest / 'setup-target.bin',
            dest / 'setup-follow.bin', *deployment(True), dest / 'setup-third.bin',
            dest / 'setup-fat3.bin', dest / 'setup-run3.bin']
