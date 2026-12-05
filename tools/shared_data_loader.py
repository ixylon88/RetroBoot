"""Build the formatter for the two hidden shared volumes of the reference disk."""
import zlib

try:
    from .retroboot_layout import validate_plan
except ImportError:
    from retroboot_layout import validate_plan


def write_layout(dest, profile):
    logical = [v for v in validate_plan(profile)['volumes'] if v['kind'] == 'logical']
    if [(v['id'], v['role'], v['type_hex']) for v in logical] != [
            ('L1', 'shared', '06'), ('L2', 'retroboot', '16'), ('L3', 'shared', '0B')]:
        raise ValueError('Unexpected shared or management volume')

    steps, volumes = [], []
    for v in (logical[0], logical[2]):
        first, length, fat = v['start_lba'], v['sectors'], v['fat']
        bits, reserved, spf = fat['bits'], fat['reserved_sectors'], fat['sectors_per_fat']
        fat1 = first + reserved
        fat2 = fat1 + spf
        root = fat2 + spf
        data = root + fat['root_directory_sectors']
        plan = (bits, fat['sectors_per_cluster'], reserved, spf, fat['data_clusters'], fat1, fat2, root, data)
        # Only nonzero metadata. Publish each primary VBR after its FAT copies.
        order = ([fat1, fat2, first] if bits == 16 else
                 [first + n for n in (1, 2, 7, 8)] + [fat1, fat2, first + 6, first])
        if len(set(order)) != len(order) or not first <= min(order) <= max(order) < first + length:
            raise ValueError('An address leaves the shared volume')
        steps.extend(order)
        volumes.append(f'    {{{first}UL, {length}UL, {len(steps)}, {{' + ', '.join(map(str, plan)) + '}}')
    lbas = ', '.join(map(str, steps))
    order = sorted(range(len(steps)), key=steps.__getitem__)
    (dest / 'shared_data_layout.h').write_text(
        'static const struct shared_volume volumes[] = {\n' + ',\n'.join(volumes) + '\n};\n', encoding='ascii')
    (dest / 'shared_data_steps.h').write_text(
        'static const rb_u32 steps[] = {' + lbas + '};\n'
        + 'static const rb_u8 by_lba[] = {' + ', '.join(map(str, order)) + '};\n', encoding='ascii')
    (dest / 'shared_data_lbas.inc').write_text('dd ' + lbas + '\n', encoding='ascii')


def build_shared_data(dest, profile, common, assemble, compile_c, link, seal_payload, make_image):
    write_layout(dest, profile)
    assemble('shared-start', 'core/rescue_start.asm', '-DRB_RESCUE_SHARED_DATA=1')
    assemble('shared-writer', 'bios/ata.asm', '-I', str(dest) + '/', '-DRB_SHARED_DATA=1',
             '-DRB_INSTALL_VIEW=1', '-DRB_FORMAT_COPY=1')
    compile_c('shared-view', 'core/dual_view.c', '-dRB_WIN98_SETUP=1', '-dRB_SHARED_DATA=1')
    compile_c('shared-format', 'core/shared_data.c')
    objects = ['shared-view' if obj == 'three-view' else obj for obj in common]
    program = link('shared-data', ['shared-start', 'runtime', 'shared-format', 'win98-disk', *objects,
                   'fat-image', 'shared-writer'], seal_payload)
    boot = assemble('shared-data-boot', 'boot/rescue.asm', '-DRB_SHARED_DATA=1',
                    f'-DRB_RESCUE_BYTES={len(program)}', f'-DRB_RESCUE_CRC={zlib.crc32(program)}', fmt='bin')
    image = dest / 'shared-data.img'
    image.write_bytes(make_image(boot.read_bytes(), program))
    return [image, boot, dest / 'shared-data.bin']
