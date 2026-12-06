"""Drive an external recovery floppy and check its confirmation and physical writes."""
from install_reference import TARGET_SERIALS
from test_install_media import boot
from test_installed_mbr import exchange
from test_menu import screen_rows
from test_osr2_hdd import writes


def recovery_screen(q, path):
    q.call('pmemsave', {'val': 0xb8000, 'size': 4000, 'filename': str(path)})
    return [line.rstrip() for line in screen_rows(path.read_bytes())]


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
        for line in (*rows, ui['SM_REPAIR_CONFIRM']):
            if line not in observed:
                raise ValueError(f'{name}: missing review line {line!r}')
        if at_confirm:
            at_confirm(q)

    boot(qemu, bios, work, name, disk, image, markers, keys=keys, serial=serial,
         before_key=at_prompt, hdd_sectors=len(addresses), **opts)
    writes(work, list(addresses))
