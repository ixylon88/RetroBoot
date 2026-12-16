"""The two preallocated draft files of the installer test pair."""
import struct
import zlib

try:
    from .build_hdd import SECTOR, directory_entry, layout
    from .config_records import encode, layout_crc
    from .install_reference import DISK_ID, initial_mbr
except ImportError:
    from build_hdd import SECTOR, directory_entry, layout
    from config_records import encode, layout_crc
    from install_reference import DISK_ID, initial_mbr

MEDIA_ID = b'RB-SETUP-DRAFT01'
SYSTEMS = ('MS-DOS 6.22', 'Windows 95 OSR2', 'Windows 98 SE')
UUIDS = ('52425103-d413-4b6c-a351-000033333333', '52425104-d413-4b6c-a351-000044444444')
SERIALS = ('VB52425103-33333333', 'VB52425104-44444444')


def fixture():
    size, admin, extents = layout(True)
    extents[0] = initial_mbr(extents[0])
    start, length = admin['start_lba'], admin['sectors']
    spc, spf = admin['fat']['sectors_per_cluster'], admin['fat']['sectors_per_fat']
    root = start + 1 + 2 * spf
    files = (root + 32, root + 32 + spc)
    if admin['fat']['bits'] != 16 or files[-1] + spc > start + length:
        raise ValueError('Expected a FAT16 management volume with two available clusters')
    binding = dict(disk_id=DISK_ID, layout=layout_crc(extents), admin_start=start,
                   admin_sectors=length, media_id=MEDIA_ID)
    blank = encode(**binding)

    # This staging volume has no HDD loader. Only clusters 2 and 3 are owned.
    boot = bytearray(SECTOR)
    struct.pack_into('<3s8sHBHBHHBHHHII', boot, 0, b'\xeb\x3c\x90', b'RETROBT1',
                     SECTOR, spc, 1, 2, 512, 0, 0xf8, spf, 63, 255, start, length)
    struct.pack_into('<BBBI11s8s', boot, 36, 0x80, 0, 0x29, DISK_ID ^ start,
                     b'NO NAME    ', b'FAT16   ')
    boot[62:66], boot[510:] = b'\xcd\x18\xeb\xfe', b'\x55\xaa'
    extents[start * SECTOR] = bytes(boot)
    for lba in (start + 1, start + 1 + spf):
        extents[lba * SECTOR] = struct.pack('<4H', 0xfff8, 0xffff, 0xffff, 0xffff).ljust(SECTOR, b'\0')
    entries = bytearray(directory_entry(b'RBCFG   A  ', 2, SECTOR) +
                        directory_entry(b'RBCFG   B  ', 3, SECTOR))
    for entry in (0, 32):
        for field in (16, 18, 24):
            struct.pack_into('<H', entries, entry + field, 0x21)  # 1980-01-01
    extents[root * SECTOR] = entries.ljust(SECTOR, b'\0')
    for lba in files:
        extents[lba * SECTOR] = blank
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
    # Generate the seven supported, unapproved v2 profile encodings from
    # the shared codec. The guest only orders them and seals the generation.
    header.append('static const struct { rb_u16 slot, os; rb_u8 bytes[52]; } choices[] = {')
    for index in range(3):
        kind, first, count = struct.unpack_from('<B3xII', extents[0], 450 + 16 * index)
        for os, name in enumerate(SYSTEMS):
            if not os and index:
                continue
            profile = dict(id=index + 1, slot=index + 1, type=kind & ~0x10,
                           start=first, sectors=count, name=name)
            record = encode(**binding, profiles=[profile])
            header.append('    {' + f'{index},{os},' + array(record[64:116]) + '},')
    header.append('};')
    (destination / 'installer_draft_data.h').write_text('\n'.join(header) + '\n', encoding='ascii')
    (destination / 'installer_draft_lbas.inc').write_text(
        f'dd {files[0]}, {files[1]}\n', encoding='ascii')
