"""Preallocated configuration and installation state on the installer test pair."""
import struct
import zlib

try:
    from .build_hdd import SECTOR, directory_entry, layout
    from .config_records import encode, layout_crc
    from .install_reference import DISK_ID, initial_mbr
    from .state_records import encode as encode_state
except ImportError:
    from build_hdd import SECTOR, directory_entry, layout
    from config_records import encode, layout_crc
    from install_reference import DISK_ID, initial_mbr
    from state_records import encode as encode_state

MEDIA_ID = b'RB-SETUP-PLAN-01'
SYSTEMS = ('MS-DOS 6.22', 'Windows 95 OSR2', 'Windows 98 SE')
UUIDS = ('52425105-d413-4b6c-a351-000055555555', '52425106-d413-4b6c-a351-000066666666')
SERIALS = ('VB52425105-55555555', 'VB52425106-66666666')
NAMES = (b'RBCFG   A  ', b'RBCFG   B  ', b'RBSTATE A  ', b'RBSTATE B  ')


def fixture():
    size, admin, extents = layout(True)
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


def write_reference(destination):
    _, extents, binding, files = fixture()
    start = binding['admin_start']
    end = start + binding['admin_sectors']
    tables = sorted(offset for offset in extents if not start <= offset // SECTOR < end)
    if len(tables) != 4:
        raise ValueError('Expected the MBR and three EBRs')
    table_crc = [zlib.crc32(extents[offset]) for offset in tables]
    header = [
        f'#define DRAFT_START {start}UL',
        'static const rb_u32 file_lbas[] = {' + ','.join(f'{n}UL' for n in files) + '};',
        'static const rb_u32 table_crc[] = {' + ','.join(f'0x{x:08X}UL' for x in table_crc) + '};',
    ]

    def array(data):
        return '{' + ','.join(str(x) for x in data) + '}'

    # Unlisted metadata sectors must be entirely zero on both drives.
    header.append('static const struct { rb_u32 lba; rb_u8 bytes[512]; } metadata[] = {')
    for offset, data in sorted(extents.items()):
        if start <= offset // SECTOR < files[0]:
            header.append('    {' + str(offset // SECTOR) + 'UL,' + array(data.rstrip(b'\0')) + '},')
    header.append('};')
    header.append('static const rb_u8 blank[512] = ' + array(encode(**binding)) + ';')
    header.append('static const rb_u8 empty_state[512] = ' + array(encode_state(**binding)) + ';')
    # The low half of each synthetic ID identifies the slot and OS. The guest
    # fills the high half with the saved draft generation in BOTH formats.
    header.append('static const struct { rb_u16 slot, os; rb_u8 bytes[48], planned[20]; } choices[] = {')
    for index in range(3):
        kind, first, count = struct.unpack_from('<B3xII', extents[0], 450 + 16 * index)
        for os, name in enumerate(SYSTEMS):
            if not os and index:
                continue
            entry = dict(slot=index + 1, type=kind & ~0x10, start=first, sectors=count,
                         install_id=((index + 1) << 16) | (os + 1))
            record = encode(**binding, profiles=[dict(entry, id=index + 1, name=name)])
            state = encode_state(**binding, generation=2, installations=[dict(entry, phase=1)])
            header.append('    {' + f'{index},{os},' + array(record[64:112]) + ',' + array(state[64:84]) + '},')
    header.append('};')
    (destination / 'installer_draft_data.h').write_text('\n'.join(header) + '\n', encoding='ascii')
    # The initial transition can replace only RBSTATE.B. A remains the
    # untouched generation-1 record, outside the ATA writer's address table.
    (destination / 'installer_draft_lbas.inc').write_text(
        f'dd {files[0]}, {files[1]}, {files[3]}\n', encoding='ascii')
