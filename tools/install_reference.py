"""Describe the owned installer layout and its allowed visibility changes."""
import json
import struct
import zlib

try:
    from .build_hdd import ROOT, SECTOR, layout
    from .config_records import layout_crc
    from .state_records import encode as state_record
except ImportError:
    from build_hdd import ROOT, SECTOR, layout
    from config_records import layout_crc
    from state_records import encode as state_record

DISK_ID = 0x52424931
DISK_UUID = '52429901-d413-4b6c-a399-000011111111'
VIEW_SERIALS = ('VB52421001-11111111', 'VB52421002-22222222')
TARGET_SERIALS = ('VB52421201-11111111', 'VB52421202-22222222')
MEDIA_VOLUME_SECTORS = 2878  # Last two physical sectors are outside FAT12.


def control_bpb(oem, sectors):
    return oem + struct.pack('<HBHBHHBHHHII', 512, 1, 1, 2, 224, sectors, 0xf0, 9, 18, 2, 0, 0)


MEDIA_BPB = control_bpb(b'RBMEDI01', MEDIA_VOLUME_SECTORS)
INSTALLED_BPB = control_bpb(b'RBSTART1', MEDIA_VOLUME_SECTORS)
MBR_RESCUE_BPB = control_bpb(b'RBMBRS01', 2877)


# The first private sector stays immutable. The second starts identical.
# The launcher may fill its status byte and boot fingerprint after confirmation.
def installed_seed():
    body = bytearray(508)
    body[:8] = b'RBP2REF1'
    body[8:28] = TARGET_SERIALS[0].encode('ascii').ljust(20, b' ')
    struct.pack_into('<I', body, 28, DISK_ID)
    return bytes(body) + struct.pack('<I', zlib.crc32(body))


def mbr_rescue_label():
    body = bytearray(installed_seed()[:508])
    body[:8] = b'RBP2MBR1'
    return bytes(body) + struct.pack('<I', zlib.crc32(body))


def control_template(name):
    if name == 'installed-mbr':
        label = mbr_rescue_label()
        return MBR_RESCUE_BPB, (label, bytes(512), label)
    if name == 'installed-boot':
        return INSTALLED_BPB, (installed_seed(),) * 2
    if name in ('install-media', 'install-target'):
        return MEDIA_BPB, (media_states(formatted=name == 'install-target')[0],) * 2
    return None


def media_states(*, formatted=False):
    _, admin, spans = layout(True)
    start, length = struct.unpack_from('<II', spans[0], 470)
    binding = dict(disk_id=DISK_ID, layout=layout_crc(spans), admin_start=admin['start_lba'],
                   admin_sectors=admin['sectors'], media_id=b'RBMEDIA1RBVIEW1' + bytes([2 if formatted else 1]))
    entry = dict(install_id=0x5242493100000002, slot=2, type=0x0b, start=start, sectors=length)
    return tuple(state_record(**binding, generation=n, installations=[dict(entry, phase=n + 1)]) for n in (1, 2))


def reference_header(plan=None):
    if plan is None:
        plan = json.loads((ROOT / 'profiles/rb-8g-chs255.json').read_bytes())
    size, _, extents = layout(True, plan=plan)
    roles = {'system': 'SYSTEM', 'extended': 'KEEP', 'retroboot': 'ADMIN', 'shared': 'SHARED'}
    tables = [(0, [roles[p['role']] for p in plan['primary']])]
    tables.extend((p['ebr_lba'], [roles[p['role']], 'KEEP', 'KEEP', 'KEEP']) for p in plan['logical'])
    end = max(p['start_lba'] + p['sectors'] for p in plan['primary'])
    rows = []
    for lba, group in tables:
        entries = extents[lba * SECTOR][446:510]
        rows.append('    {' + f'{lba}UL, ' + '{' + ', '.join(group) + '}, {' +
                    ','.join(f'0x{b:02x}' for b in entries) + '}}')
    return (f'#define INSTALL_DISK_ID 0x{DISK_ID:08X}UL\n'
            f'#define INSTALL_CAPACITY {size // SECTOR}UL\n#define INSTALL_END {end}UL\n'
            f'#define INSTALL_HEADS {plan["geometry"]["heads"]}U\n'
            f'#define INSTALL_SPT {plan["geometry"]["sectors_per_track"]}U\n'
            'static const install_table reference[] = {\n' + ',\n'.join(rows) + '\n};\n')


def initial_mbr(sector):
    """Start with P1 active and visible and the other two system slots hidden."""
    mbr = bytearray(sector)
    struct.pack_into('<I', mbr, 440, DISK_ID)
    mbr[446] = 0x80
    # Keep the layout's FAT type when hiding the other system partitions.
    for offset in (466, 482):
        mbr[offset] |= 0x10
    return bytes(mbr)


def visibility_tables():
    plan = json.loads((ROOT / 'profiles/rb-8g-chs255.json').read_bytes())
    _, _, raw = layout(True)
    tables = {}
    for index, lba in enumerate([0, *(v['ebr_lba'] for v in plan['logical'])]):
        table = bytearray(initial_mbr(raw[0]) if index == 0 else raw[lba * SECTOR])
        if index == 0:
            table[:4] = b'\xcd\x18\xeb\xfe'  # No installed OS; ask BIOS for another boot device.
        table[400:408] = b'RBVIEW1' + bytes([48 + index])
        tables[lba] = bytes(table)
    return tables


def write_visibility_reference(output):
    plan = json.loads((ROOT / 'profiles/rb-8g-chs255.json').read_bytes())
    tables = visibility_tables()
    # Hide the shared volumes before activating the new primary system slot.
    order = [p['ebr_lba'] for p in plan['logical'] if p['role'] == 'shared'] + [0]
    indices = [list(tables).index(lba) for lba in order]
    rows = [','.join(str(b) for b in sector) for sector in tables.values()]
    (output / 'install_approval.h').write_text(
        'static const rb_install_tables approved = {\n{' + '},\n{'.join(rows) + '}\n};\n', encoding='ascii')
    (output / 'install_write_order.h').write_text(
        'static const rb_u16 write_order[] = {' + ','.join(map(str, indices)) + '};\n', encoding='ascii')
    (output / 'install_view_lbas.inc').write_text(
        'dd ' + ','.join(map(str, order)) + '\n', encoding='ascii')
    # A control floppy for the formatted target has a different media ID, even
    # though both kits use the same reference partition map and phase numbers.
    def media_header(formatted):
        prepared, handoff = media_states(formatted=formatted)
        serials = TARGET_SERIALS if formatted else VIEW_SERIALS
        records = {'prepared': prepared, 'handoff': handoff}
        return (f'#define MEDIA_SERIAL "{serials[0]}"\n' +
                ''.join('static const rb_u8 ' + key + '[] = {' + ','.join(map(str, data)) + '};\n'
                        for key, data in records.items()))

    (output / 'installed_reference.h').write_text(
        'static const rb_u8 seed[512] = {' + ','.join(map(str, installed_seed())) + '};\n'
        + 'static const rb_u8 installed_bpb[] = {'
        + ','.join(map(str, INSTALLED_BPB)) + '};\n', encoding='ascii')
    (output / 'mbr_rescue_reference.h').write_text(
        'static const rb_u8 rescue_label[512] = {' + ','.join(map(str, mbr_rescue_label())) + '};\n'
        + 'static const rb_u8 rescue_bpb[] = {' + ','.join(map(str, MBR_RESCUE_BPB)) + '};\n', encoding='ascii')
    (output / 'install_media.h').write_text(
        f'#define MEDIA_STATE_A {MEDIA_VOLUME_SECTORS}UL\n'
        'static const rb_u8 control_bpb[] = {' + ','.join(map(str, MEDIA_BPB)) + '};\n'
        '#ifdef RB_INSTALL_FORMATTED\n' + media_header(True) + '#else\n' + media_header(False) + '#endif\n',
        encoding='ascii')
