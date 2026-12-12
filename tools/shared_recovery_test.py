"""Drive an external recovery floppy and check its confirmation and physical writes."""
import struct

from build_hdd import SECTOR
from install_reference import TARGET_SERIALS
from test_dual_hdd import FIRST, SIZE
from test_install_media import boot
from test_installed_mbr import exchange
from test_menu import screen_rows
from test_osr2_hdd import sector, writes


def recovery_screen(q, path):
    q.call('pmemsave', {'val': 0xb8000, 'size': 4000, 'filename': str(path)})
    return [line.rstrip() for line in screen_rows(path.read_bytes())]


def active_rows(ui, slot):
    return [f'L2 (LBA) 0x{FIRST:08X} - 0x{FIRST + SIZE - 1:08X}', ui['SM_REPAIR_ACTIVE'] + str(slot)]


def boot_recovery(qemu, bios, work, disk, image, medium, ui, name, markers, *,
                  answer=None, rows=(), addresses=(), at_confirm=None, menu_keys=(), at_menu=None,
                  serial=TARGET_SERIALS[0], **opts):
    request = ui['DU_REQUEST']
    keys = [(request, 'ret'), *menu_keys]
    if answer:
        keys.append((ui['SM_REPAIR_CONFIRM'], answer))

    def at_prompt(q, prompt):
        if prompt == request:
            exchange(q, medium, False)
            return
        if prompt != ui['SM_REPAIR_CONFIRM']:
            if at_menu:
                at_menu(q)
            return
        observed = recovery_screen(q, work / 'recovery-review.vga')
        disk_id, = struct.unpack_from('<I', sector(disk, 0), 440)
        expected = [ui['SM_REPAIR_TARGET'] + serial, f"BIOS 0x80    {ui['DISK_ID']} 0x{disk_id:08X}",
                    f"{ui['CAPACITY']} {disk.stat().st_size // SECTOR}", ui['SM_REPAIR_BACKUP'],
                    *rows, ui['SM_REPAIR_CONFIRM']]
        # The entire review must fit on one VGA page, including the longest file list.
        start = observed.index(expected[0]) if expected[0] in observed else len(observed)
        if observed[start:start + len(expected)] != expected:
            raise ValueError(f'{name}: expected contiguous review {expected!r}, saw {observed!r}')
        if any(dev['stats']['wr_bytes'] for dev in q.call('query-blockstats') if dev.get('device') == 'target'):
            raise ValueError(f'{name}: HDD write before confirmation')
        if at_confirm:
            at_confirm(q)

    if answer and answer != ui['A_YES'].lower():
        markers = [ui['RESTORE_CANCEL'], *markers]
    boot(qemu, bios, work, name, disk, image, markers, keys=keys, serial=serial,
         before_key=at_prompt, hdd_sectors=len(addresses), **opts)
    writes(work, list(addresses))
