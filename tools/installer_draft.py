"""Preallocated configuration and installation state on the installer test pair."""
import struct

try:
    from .build_hdd import SECTOR, directory_entry, layout
    from .config_records import encode, layout_crc
    from .install_reference import DISK_ID, initial_mbr
    from .installer_layout import DEFAULT_LAYOUT
    from .retroboot_layout import validate_plan
    from .state_records import encode as encode_state
except ImportError:
    from build_hdd import SECTOR, directory_entry, layout
    from config_records import encode, layout_crc
    from install_reference import DISK_ID, initial_mbr
    from installer_layout import DEFAULT_LAYOUT
    from retroboot_layout import validate_plan
    from state_records import encode as encode_state

MEDIA_ID = b'RB-SETUP-PLAN-01'
UUIDS, SERIALS = DEFAULT_LAYOUT.uuids, DEFAULT_LAYOUT.serials
NAMES = (b'RBCFG   A  ', b'RBCFG   B  ', b'RBSTATE A  ', b'RBSTATE B  ')


def fixture(disk=DEFAULT_LAYOUT):
    size, admin, extents = layout(True, plan=disk.plan())
    extents[0] = initial_mbr(extents[0])
    start, length = admin['start_lba'], admin['sectors']
    spc, spf = admin['fat']['sectors_per_cluster'], admin['fat']['sectors_per_fat']
    root = start + 1 + 2 * spf
    files = tuple(root + 32 + i * spc for i in range(len(NAMES)))
    if admin['fat']['bits'] != 16 or files[-1] + spc > start + length:
        raise ValueError('Expected a FAT16 management volume with four available clusters')
    binding = dict(disk_id=DISK_ID, layout=layout_crc(extents), admin_start=start,
                   admin_sectors=length, media_id=MEDIA_ID)
    blank, empty_state = encode(**binding), encode_state(**binding)

    # This staging volume has no HDD loader. Only clusters 2 through 5 are owned.
    boot = bytearray(SECTOR)
    struct.pack_into('<3s8sHBHBHHBHHHII', boot, 0, b'\xeb\x3c\x90', b'RETROBT1',
                     SECTOR, spc, 1, 2, 512, 0, 0xf8, spf, 63, 255, start, length)
    struct.pack_into('<BBBI11s8s', boot, 36, 0x80, 0, 0x29, DISK_ID ^ start,
                     b'NO NAME    ', b'FAT16   ')
    boot[62:66], boot[510:] = b'\xcd\x18\xeb\xfe', b'\x55\xaa'
    extents[start * SECTOR] = bytes(boot)
    for lba in (start + 1, start + 1 + spf):
        extents[lba * SECTOR] = (b'\xf8\xff\xff\xff' + b'\xff\xff' * len(files)).ljust(SECTOR, b'\0')
    entries = bytearray()
    for i, name in enumerate(NAMES):
        entry = len(entries)
        entries.extend(directory_entry(name, 2 + i, SECTOR))
        for field in (16, 18, 24):
            struct.pack_into('<H', entries, entry + field, 0x21)  # 1980-01-01
    extents[root * SECTOR] = entries.ljust(SECTOR, b'\0')
    for lba, record in zip(files, (blank, blank, empty_state, empty_state), strict=True):
        extents[lba * SECTOR] = record
    return size, extents, binding, files


def _choice_fields(mbr, binding, profiles, *, legacy):
    for index in range(3):
        kind, first, count = struct.unpack_from('<B3xII', mbr, 450 + 16 * index)
        for os, profile in enumerate(profiles):
            if not profile.accepts(kind, count):
                continue
            # The state codec needs a nonzero placeholder. Drop it before
            # generating any native table. Only old fixture vectors use a key.
            iid = ((index + 1) << 16) | profile.code if legacy else 1
            entry = dict(slot=index + 1, type=kind & ~0x10, start=first, sectors=count, install_id=iid)
            record = encode(**binding, profiles=[dict(entry, id=index + 1, name=profile.record_title)])
            state = encode_state(**binding, generation=2, installations=[dict(entry, phase=1)])
            if legacy:
                yield index, os, record[64:112], state[64:84]
            else:
                yield index, os, record[64:108], state[72:84]


def draft_choices(mbr, binding, profiles):
    """Frozen v2/v1 vectors for reading drafts from earlier CDs."""
    return _choice_fields(mbr, binding, profiles, legacy=True)


def follow_lbas(files):
    """Only the slack of RBSTATE.A belongs to second-system progress."""
    if files[3] - files[2] != 4:
        raise ValueError('Unexpected state cluster size')
    return list(range(files[2] + 1, files[3]))


def third_lbas(files):
    """Three receipts in RBCFG.B slack and three more in RBCFG.A slack."""
    if files[2] - files[1] != 4 or files[1] - files[0] != 4:
        raise ValueError('Unexpected configuration cluster size')
    return [files[i] + offset for i in (1, 0) for offset in range(1, 4)]


def write_reference(destination, profiles, disk=DEFAULT_LAYOUT):
    _, extents, binding, files = fixture(disk)
    start = binding['admin_start']
    end = start + binding['admin_sectors']
    tables = sorted(offset for offset in extents if not start <= offset // SECTOR < end)
    if len(tables) != 4:
        raise ValueError('Expected the MBR and three EBRs')
    header = [
        f'#define DRAFT_START {start}UL',
        'static const rb_u32 file_lbas[] = {' + ','.join(f'{n}UL' for n in files) + '};',
    ]

    def array(data):
        return '{' + ','.join(str(x) for x in data) + '}'

    # Reconstruct the four complete original sectors independently of the live view.
    header.append('static const rb_u8 initial_tail[4][72] = {')
    for offset in tables:
        if any(extents[offset][:440]):
            raise ValueError('Installer fixture contains foreign bootstrap code')
        header.append('    ' + array(extents[offset][440:]) + ',')
    header.append('};')

    # Unlisted metadata sectors must be entirely zero on both drives.
    header.append('static const struct { rb_u32 lba; rb_u8 bytes[128]; rb_u8 signature[2]; } metadata[] = {')
    for offset, data in sorted(extents.items()):
        if start <= offset // SECTOR < files[0]:
            if any(data[128:510]):
                raise ValueError('Unexpected management data outside the compact template')
            header.append('    {' + str(offset // SECTOR) + 'UL,' + array(data[:128].rstrip(b'\0'))
                          + ',' + array(data[510:]) + '},')
    header.append('};')
    header.append('static const rb_u8 blank[512] = ' + array(encode(**binding)) + ';')
    header.append('static const rb_u8 empty_state[512] = ' + array(encode_state(**binding)) + ';')
    # Factor the two record formats by target and catalog key. Identity is
    # allocated on the target disk. No ID bytes enter these lookup tables.
    choices = list(_choice_fields(extents[0], binding, profiles, legacy=False))
    if not choices:
        raise ValueError('No profile is compatible with this layout')
    slots = [(bytes(18), bytes(12))] * 3
    names = [bytes(28)] * len(profiles)
    for index, os, record, state in choices:
        slots[index] = record[:18], state
        names[os] = record[18:44] + struct.pack('<H', profiles[os].code)
    header.append('static const struct { rb_u8 prefix[18], planned[12]; } slot_data[] = {')
    header.extend('    {' + array(prefix) + ',' + array(planned) + '},' for prefix, planned in slots)
    header.append('};')
    header.append('static const rb_u8 name_code[][28] = {')
    header.extend('    ' + array(name) + ',' for name in names)
    header.append('};')
    header.append('static const struct { rb_u8 slot, os; } choices[] = {')
    for index, os, record, state in choices:
        prefix, planned = slots[index]
        if record != prefix + names[os][:26] or state != planned:
            raise ValueError('Cannot factor installer choice without loss')
        header.append(f'    {{{index},{os}}},')
    header.append('};')
    (destination / 'installer_draft_data.h').write_text('\n'.join(header) + '\n', encoding='ascii')
    # Only listed primary-master LBAs are addressable. There is no arbitrary
    # sector argument at the assembly boundary, even during interrupted setup.
    report = validate_plan(disk.plan())
    lbas = [files[0], files[1], files[3], files[2]]
    rows = []
    for volume in report['volumes']:
        if volume['role'] != 'system':
            continue
        fat, first = volume['fat'], volume['start_lba']
        fat32 = fat['bits'] == 32
        fat1 = first + (32 if fat32 else 1)
        # Both FATs precede publication of the backup VBR, then the primary VBR.
        order = [first + i for i in (1, 2, 7, 8)] if fat32 else []
        order += [fat1, fat1 + fat['sectors_per_fat']]
        if fat32:
            order.append(first + 6)
        order.append(first)
        if volume['slot'] != len(rows) + 1 or any(a >= first + volume['sectors'] for a in order):
            raise ValueError('Invalid installer slot or FAT addresses')
        rows.append((len(lbas), len(order)))
        lbas.extend(order)
    if len(rows) != 3:
        raise ValueError('Three installer targets required')
    # F4 reuses the same FAT order. Its writer has no table, approval or
    # switch address. The two markers occupy the rest of RBSTATE.B's cluster.
    def emit(header_name, table_name, addresses, shift, define):
        if len(set(addresses)) != len(addresses):
            raise ValueError('Overlapping installer writes')
        header = [define, 'static const struct { rb_u16 index, count; } formats[] = {',
                  *(f'    {{{index - shift},{count}}},' for index, count in rows), '};']
        header.append('static const rb_u32 write_lbas[] = {' + ','.join(f'{n}UL' for n in addresses) + '};')
        (destination / header_name).write_text('\n'.join(header) + '\n', encoding='ascii')
        (destination / table_name).write_text('dd ' + ', '.join(map(str, addresses)) + '\n', encoding='ascii')

    second = [files[3] + 2, *lbas[4:], files[3] + 3]
    view = [offset // SECTOR for offset in (tables[1], tables[3], tables[0])]
    protected = {offset // SECTOR for offset in tables} | {*files, files[3] + 1}
    follow = follow_lbas(files)
    if set(follow) & (protected | set(second)):
        raise ValueError('Second progress overlaps a protected sector')
    (destination / 'setup_follow_lbas.inc').write_text('dd ' + ', '.join(map(str, follow)) + '\n', encoding='ascii')
    if set(second) & protected:
        raise ValueError('Second target overlaps a protected sector')
    emit('installer_second_data.h', 'setup_target_lbas.inc', second, 3, f'#define MEDIA_INDEX {len(second) - 1}')
    third = third_lbas(files)
    if set(third) & (protected | set(second) | set(follow)):
        raise ValueError('Third target overlaps an earlier step')
    fat3 = [third[1], *lbas[4:], third[2]]
    emit('installer_fat3_data.h', 'setup_fat3_lbas.inc', fat3, 3, f'#define MEDIA_INDEX {len(fat3) - 1}')
    (destination / 'setup_run3_lbas.inc').write_text('dd ' + ', '.join(map(str, third[3:])) + '\n', encoding='ascii')
    emit('installer_prepare_data.h', 'installer_draft_lbas.inc', lbas + view, 0, f'#define VIEW_INDEX {len(lbas)}')
