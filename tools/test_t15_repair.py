"""Exercise external Stage 1 recovery on the installed shared-menu fixture."""
import struct

from build_hdd import SECTOR
from install_reference import TARGET_SERIALS
from shared_menu_loader import NEW_CLUSTER
from shared_recovery_test import active_rows, boot_recovery
from test_dual_hdd import DATA, FIRST, SAVED, SPC
from test_install_media import boot
from test_install_plan import TABLES
from test_install_target import sector_change
from test_installed_mbr import exchange
from test_osr2_hdd import sector, store, writes
from test_t16 import read_fault
from test_three_hdd import BACKUP


def with_pointer(view, lba):
    return view[:436] + struct.pack('<I', lba) + view[440:]


def pointer_rows(ui, slot, observed):
    return [*active_rows(ui, slot),
            ui['SM_REPAIR_POINTER_SCOPE'], ui['SM_REPAIR_POINTER'] + f'0x{observed:08X} -> 0x{FIRST:08X}',
            ui['SM_REPAIR_TAIL']]


def qualify(qemu, bios, work, disk, views, floppy, rescue, ui, lang):
    end, blocked = 'RB T15 END', 'RB T15 BLOCKED'
    passed, intact = ['RB T15 PASS', end], ['RB T15 INTACT', end]
    yes = 'j' if lang == 'de' else 'y'

    def run(name, expected, answer=None, addresses=(), *, medium=rescue, slot=3, **opts):
        if answer and 'rows' not in opts:
            opts['rows'] = [*active_rows(ui, slot), ui['SM_REPAIR_SCOPE'], ui['SM_REPAIR_TAIL']]
        boot_recovery(qemu, bios, work, disk, floppy, medium, ui, 'T15 ' + name, expected,
                      answer=answer, addresses=addresses, **opts)

    original_rescue = rescue.read_bytes()
    native_codes = [sector(disk, lba)[:440] for lba in (SAVED, BACKUP)]
    for index, view in enumerate(views, 1):
        for native in native_codes:
            damaged = native + view[440:]
            if damaged == view:
                raise ValueError('Fixture needs a distinct native bootstrap')
            store(disk, 0, damaged)
            run(f'P{index} cancel', [end], 'esc', slot=index)
            if sector(disk, 0) != damaged:
                raise ValueError('Cancellation changed the live MBR')
            run(f'P{index} approved repair', passed, yes, [0], slot=index)
            if sector(disk, 0) != view:
                raise ValueError('Repair changed the disk ID, partition table or signature')
        run(f'P{index} already intact', intact)

    for slot, (bad, prompt) in enumerate(((0, 'HM_LAST_D'), (63, 'HM_LAST_W'), (0xffffffff, 'TM_LAST')), 1):
        view = views[slot - 1]
        if struct.unpack_from('<I', view, 436)[0] != FIRST:
            raise ValueError('Fixture pointer must locate the L2 volume')
        damaged = with_pointer(view, bad)
        store(disk, 0, damaged)
        boot(qemu, bios, work, f'T15 P{slot} bad pointer stops HDD', disk, None, ['RB MBR ERROR'],
             boot_order='c', serial=TARGET_SERIALS[0])
        writes(work, [])
        rows = pointer_rows(ui, slot, bad)
        run(f'P{slot} cancel pointer repair', [end], 'esc', rows=rows)
        run(f'P{slot} restore L2 pointer', passed, yes, [0], rows=rows)
        if sector(disk, 0) != view:
            raise ValueError('Pointer repair changed bytes outside the L2 address')
        run(f'P{slot} intact pointer retry', intact)
        boot(qemu, bios, work, f'T15 P{slot} restored HDD menu', disk, None, [ui[prompt]],
             boot_order='c', serial=TARGET_SERIALS[0])
        writes(work, [])

    # Every sequential power cut in this repair leaves one of five pointer values.
    # Each non-final value must be recoverable with the released MBR code untouched.
    view = views[2]
    damaged = with_pointer(view, 0xffffffff)
    torn = {view[:cut] + damaged[cut:] for cut in range(SECTOR + 1)}
    if len(torn) != 5:
        raise ValueError('Expected a distinct boundary for each of the four address bytes')
    for mixed in sorted(torn - {view, damaged}):
        store(disk, 0, mixed)
        bad, = struct.unpack_from('<I', mixed, 436)
        run('resume partial pointer', passed, yes, [0], rows=pointer_rows(ui, 3, bad))
        if sector(disk, 0) != view:
            raise ValueError('Partial pointer was not restored exactly')

    store(disk, 0, damaged)
    rows = pointer_rows(ui, 3, 0xffffffff)
    run('Enter at pointer review', [end], 'ret', rows=rows)
    if sector(disk, 0) != damaged:
        raise ValueError('Enter changed the damaged pointer')
    for name, lba, offset, after in (
            ('second boot-code fault', 0, 3, False), ('damaged RBM1 marker', 0, 435, False),
            ('new pointer after review', 0, 436, True), ('changed L2 EBR', TABLES[2], 454, False),
            ('changed L2 boot sector', FIRST, 100, False), ('changed bootstrap after review', DATA, 40, True)):
        byte = sector(disk, lba)[offset] ^ 1
        with sector_change(disk, lba, offset, bytes([byte])) as change:
            if after:
                run('pointer with ' + name, [blocked], yes, rows=rows, at_confirm=lambda q: change())
            else:
                change()
                run('pointer with ' + name, [blocked])

    run('unreadable L2 VBR', [blocked], read_faults=read_fault(work / 't15-unreadable-l2.conf', FIRST))
    unused_lba = 1234567
    store(disk, 0, with_pointer(view, unused_lba))
    run('unreadable sector named by damaged pointer', passed, yes, [0], rows=pointer_rows(ui, 3, unused_lba),
        read_faults=read_fault(work / 't15-unreadable-old-pointer.conf', unused_lba))
    if sector(disk, 0) != view:
        raise ValueError('Recovery followed the damaged pointer')

    # An old external P2 MBR must never replace the current P3 partition table.
    expected = views[2]
    damaged = native_codes[0] + expected[440:]
    store(disk, 0, expected[:73] + damaged[73:])
    run('wrong language confirmation', [end], 'y' if lang == 'de' else 'j')
    if sector(disk, 0) != expected[:73] + damaged[73:]:
        raise ValueError('Wrong confirmation key changed the torn MBR')
    run('resume torn boot code', passed, yes, [0])
    if sector(disk, 0) != expected:
        raise ValueError('Incomplete T15 recovery')
    store(disk, 0, damaged)
    run('foreign ATA serial', [blocked], serial=TARGET_SERIALS[1])
    run('unrelated external medium', [blocked], medium=floppy)
    run('rescue exchanged at confirmation', [blocked], yes, at_confirm=lambda q: exchange(q, floppy, False))

    with sector_change(disk, 0, 443, bytes([damaged[443] ^ 1])) as change:
        run('live MBR changed after review', [blocked], yes, at_confirm=lambda q: change())
    stage_sector = DATA + (NEW_CLUSTER - 2) * SPC + 1
    with sector_change(disk, stage_sector, 35, bytes([sector(disk, stage_sector)[35] ^ 1])) as change:
        run('installed stage changed after review', [blocked], yes, at_confirm=lambda q: change())

    for name, lba, pos, data in (
            ('unrecognized bootstrap', 0, 22, bytes([damaged[22] ^ 0xff])),
            ('different protected tail', 0, 445, bytes([damaged[445] ^ 0xff])),
            ('changed active flags', 0, 446, b'\x80'),
            ('changed EBR', TABLES[1], 12, b'!'),
            ('uncommitted shared view', TABLES[3], 450, b'\x1b'),
            ('primary GPT header', 1, 0, b'EFI PART'),
            ('backup GPT header', disk.stat().st_size // SECTOR - 1, 0, b'EFI PART'),
            ('damaged P3 enrollment', BACKUP + 1, 508, bytes([sector(disk, BACKUP + 1)[508] ^ 1]))):
        with sector_change(disk, lba, pos, data) as change:
            change()
            run(name, [blocked])
    if sector(disk, 0) != damaged or rescue.read_bytes() != original_rescue:
        raise ValueError('Refusal changed the MBR or external evidence')
    run('final P3 repair', passed, yes, [0])
