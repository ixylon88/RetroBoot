"""Exercise T15 against a damaged L2 boot sector on the installed shared menu."""
import struct

from build_hdd import SECTOR, seal_sum
from install_reference import TARGET_SERIALS
from shared_menu_loader import NEW_CLUSTER
from shared_recovery_test import boot_recovery
from test_dual_hdd import DATA, FAT2, FIRST, ROOT_LBA, SPC
from test_install_media import boot
from test_install_plan import TABLES
from test_install_target import sector_change
from test_installed_mbr import exchange
from test_osr2_hdd import sector, store, writes
from test_shared_switch_repair import check_disk
from test_t15_repair import with_pointer
from test_t16 import read_fault


def verified_vbr(reference):
    """Obtain the expected sector and bootstrap extent from the installed fixture."""
    vbr = sector(reference, FIRST)
    ebr = sector(reference, TABLES[2])
    root = sector(reference, ROOT_LBA)
    entry = next(root[i:i + 32] for i in range(0, SECTOR, 32) if root[i:i + 11] == b'RBBOOT  SYS')
    cluster, size = struct.unpack_from('<HI', entry, 26)
    expected = (DATA + (cluster - 2) * SPC, (size + SECTOR - 1) // SECTOR)
    if (TABLES[2] + struct.unpack_from('<I', ebr, 454)[0] != FIRST
            or vbr[62:66] != b'RBV1' or vbr[510:] != b'\x55\xaa' or seal_sum(vbr, 72) != vbr
            or struct.unpack_from('<IH', vbr, 66) != expected):
        raise ValueError('L2 VBR disagrees with the EBR, boot signature, checksum or RBBOOT.SYS extent')
    return vbr


def flipped(block, offset):
    b = bytearray(block)
    b[offset] ^= 1
    return bytes(b)


def vbr_rows(ui, slot, observed, expected):
    old_lba, old_count = struct.unpack_from('<IH', observed, 66)
    new_lba, new_count = struct.unpack_from('<IH', expected, 66)
    return [ui['SM_REPAIR_TARGET'] + f'{TARGET_SERIALS[0]:<20} P{slot}',
            ui['SM_REPAIR_VBR_SCOPE'] + f'0x{FIRST:08X}',
            ui['SM_REPAIR_VBR_POINTER'] + f'0x{old_lba:08X} -> 0x{new_lba:08X}',
            ui['SM_REPAIR_VBR_OLD_COUNT'] + str(old_count), ui['SM_REPAIR_VBR_NEW_COUNT'] + str(new_count)]


def qualify(qemu, bios, work, disk, views, floppy, rescue, ui, lang, reference):
    good = verified_vbr(reference)
    end, blocked = 'RB T15 END', 'RB T15 BLOCKED'
    passed, intact = ['RB T15 PASS', end], ['RB T15 INTACT', end]
    yes = 'j' if lang == 'de' else 'y'

    def run(name, markers, answer=None, addresses=(), *, medium=rescue, **opts):
        boot_recovery(qemu, bios, work, disk, floppy, medium, ui, 'T15 VBR ' + name, markers,
                      answer=answer, addresses=addresses, **opts)

    def cold(name, marker):
        boot(qemu, bios, work, 'T15 VBR ' + name, disk, None, [marker], boot_order='c', serial=TARGET_SERIALS[0])
        writes(work, [])

    def restore(slot, damaged, label):
        run(label, passed, yes, [FIRST], rows=vbr_rows(ui, slot, damaged, good))
        if sector(disk, FIRST) != good or sector(disk, 0) != views[slot - 1]:
            raise ValueError('VBR repair changed the MBR or failed to restore the exact boot sector')

    bad_address = seal_sum(good[:66] + bytes([0xff]) * 4 + good[70:], 72)
    for slot, (damaged, error, prompt) in enumerate(((bytes(SECTOR), 'RB MBR ERROR', 'HM_LAST_D'),
            (bad_address, 'RB VBR ERROR', 'HM_LAST_W'), (flipped(good, 100), 'RB MBR ERROR', 'TM_LAST')), 1):
        store(disk, 0, views[slot - 1])
        store(disk, FIRST, damaged)
        cold(f'P{slot} HDD failure', error)
        run(f'P{slot} cancel', [end], 'esc', rows=vbr_rows(ui, slot, damaged, good))
        restore(slot, damaged, f'P{slot} restore')
        check_disk(disk, reference, views[slot - 1])
        run(f'P{slot} intact', intact)
        cold(f'P{slot} restored HDD menu', ui[prompt])

    bad_count = seal_sum(good[:70] + bytes(2) + good[72:], 72)
    store(disk, FIRST, bad_count)
    cold('invalid bootstrap count', 'RB VBR ERROR')
    restore(3, bad_count, 'restore bootstrap count')
    for name, offset in (('jump', 0), ('marker', 62), ('checksum', 72), ('boot signature', 511)):
        damaged = flipped(good, offset)
        store(disk, FIRST, damaged)
        restore(3, damaged, 'restore ' + name)
    for cut in (1, 62, 68, 73, 201, 510, 511):
        damaged = good[:cut] + bytes(SECTOR - cut)
        store(disk, FIRST, damaged)
        restore(3, damaged, f'resume erased sector at byte {cut}')

    for name, foreign in (('changed volume identity', flipped(good, 39)),
                          ('different boot code with valid checksum', seal_sum(flipped(flipped(good, 110), 120), 72))):
        store(disk, FIRST, foreign)
        run(name, [ui['SM_REPAIR_VBR_FOREIGN'], blocked])
        if sector(disk, FIRST) != foreign:
            raise ValueError('Refusal changed the unidentified L2 boot sector')

    store(disk, FIRST, bad_address)
    rows = vbr_rows(ui, 3, bad_address, good)
    run('Enter at review', [end], 'ret', rows=rows)
    run('unrelated rescue medium', [blocked], medium=floppy)
    run('wrong ATA serial', [blocked], serial=TARGET_SERIALS[1])
    run('rescue exchanged at review', [blocked], yes, rows=rows, at_confirm=lambda q: exchange(q, floppy, False))
    run('target read error', [blocked], read_faults=read_fault(work / 't15-vbr-read.conf', FIRST))
    for name, lba, offset in (('EBR', TABLES[2], 454), ('bootstrap', DATA, 40), ('FAT', FAT2, 100),
                              ('stage', DATA + (NEW_CLUSTER - 2) * SPC, 90)):
        before = sector(disk, lba)
        with sector_change(disk, lba, offset, bytes([before[offset] ^ 1])) as change:
            run('changed ' + name + ' at review', [blocked], yes, rows=rows, at_confirm=lambda q: change())

    for name, new_sector in (('another repairable VBR', bad_count), ('intact VBR', good)):
        run(name + ' at review', [blocked], yes, rows=rows, at_confirm=lambda q: store(disk, FIRST, new_sector))
        if sector(disk, FIRST) != new_sector:
            raise ValueError('Refusal overwrote an exchanged boot sector')
        store(disk, FIRST, bad_address)
    store(disk, 0, with_pointer(views[2], 0))
    run('two damaged boot sectors', [ui['SM_REPAIR_BOTH'], blocked])
    if sector(disk, 0) != with_pointer(views[2], 0) or sector(disk, FIRST) != bad_address:
        raise ValueError('Combined damage changed during review')
    store(disk, 0, views[2])

    fault = work / 't15-vbr-readback.conf'
    fault.write_text('[set-state]\nevent = "write_aio"\nstate = "1"\nnew_state = "2"\n'
                     f'[inject-error]\nevent = "read_aio"\nstate = "2"\nsector = "{FIRST}"\nerrno = "5"\n')
    run('readback error', [blocked], yes, [FIRST], rows=rows, read_faults=fault)
    run('fresh retry after readback error', intact)
    check_disk(disk, reference, views[2])
