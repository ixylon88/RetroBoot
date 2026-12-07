"""Check recovery of the three-sector RBBOOT.SYS on the bilingual T15 media."""
import struct

from build_hdd import SECTOR
from install_reference import TARGET_SERIALS
from shared_menu_loader import NEW_CLUSTER
from shared_recovery_test import boot_recovery
from test_dual_hdd import DATA, FAT2, FIRST, ROOT_LBA, SPC
from test_install_media import boot
from test_install_target import sector_change
from test_installed_mbr import exchange
from test_menu import screen_rows
from test_osr2_hdd import sector, store, writes
from test_shared_switch_repair import check_disk
from test_t15_vbr import flipped, verified_vbr
from test_t16 import read_fault


def word_sum(data):
    return sum(struct.unpack(f'<{len(data) // 2}H', data)) & 0xffff


def bootstrap_extent(disk):
    vbr = verified_vbr(disk)
    first, count = struct.unpack_from('<IH', vbr, 66)
    file = sector(disk, first, count)
    if (count != 3 or file[2:6] != b'RBB1' or struct.unpack_from('<H', file, 6)[0] != len(file)
            or word_sum(file)):
        raise ValueError('Expected the installed, sealed three-sector bootstrap')
    return first, file


def boot_rows(ui, slot, first, indices):
    return [ui['SM_REPAIR_TARGET'] + f'{TARGET_SERIALS[0]:<20} P{slot}', ui['SM_BOOT_SCOPE'],
            *(ui['SM_BOOT_TARGET'] + f'0x{first + i:08X}' for i in indices)]


def qualify(qemu, bios, work, disk, views, floppy, rescue, ui, lang, reference):
    first, good = bootstrap_extent(reference)
    end, blocked = 'RB T15 END', 'RB T15 BLOCKED'
    passed, intact = ['RB T15 PASS', end], ['RB T15 INTACT', end]
    yes = 'j' if lang == 'de' else 'y'

    def run(name, markers, *, image=floppy, medium=rescue, slot=3, indices=(), **opts):
        rows = boot_rows(ui, slot, first, indices) if indices else ()
        boot_recovery(qemu, bios, work, disk, image, medium, ui, 'T15 bootstrap ' + name, markers, rows=rows, **opts)
        if rows:
            visible = screen_rows((work / 'recovery-review.vga').read_bytes())
            if [s.rstrip() for s in visible if s.startswith(ui['SM_BOOT_TARGET'])] != rows[2:]:
                raise ValueError('Extra or missing RBBOOT.SYS target on the confirmation screen')

    def cold(label, marker):
        boot(qemu, bios, work, 'T15 bootstrap ' + label, disk, None, [marker], boot_order='c', serial=TARGET_SERIALS[0])
        writes(work, [])

    def restore(label, indices, slot=3):
        order = [first + i for i in (1, 2, 0) if i in indices]
        run(label, passed, slot=slot, indices=indices, answer=yes, addresses=order)
        if sector(disk, first, 3) != good:
            raise ValueError('Did not restore the full sealed bootstrap')

    distribution = floppy.read_bytes()
    if not distribution.endswith(good):
        raise ValueError('Packaged reference sectors differ from the installed RBBOOT.SYS')
    damaged_floppy = work / 't15-bad-bootstrap-source.img'
    damaged_floppy.write_bytes(flipped(distribution, len(distribution) - len(good) + 32))
    boot(qemu, bios, work, 'T15 bootstrap damaged source', disk, damaged_floppy, [ui['HM_SOURCE'], blocked],
         serial=TARGET_SERIALS[0])
    writes(work, [])

    for slot, (damaged, indices, prompt) in enumerate((
            (flipped(good, 2), (0,), 'HM_LAST_D'),
            (good[:SECTOR] + bytes(SECTOR) + good[2 * SECTOR:], (1,), 'HM_LAST_W'),
            (bytes(len(good)), (0, 1, 2), 'TM_LAST')), 1):
        store(disk, 0, views[slot - 1])
        store(disk, first, damaged)
        cold(f'P{slot} failure', 'RB VBR ERROR')
        run(f'P{slot} cancel', [end], slot=slot, indices=indices, answer='esc')
        if sector(disk, first, 3) != damaged:
            raise ValueError('Cancellation altered the file')
        restore(f'P{slot} repair', indices, slot)
        check_disk(disk, reference, views[slot - 1])
        run(f'P{slot} healthy retry', intact)
        cold(f'P{slot} repaired menu', ui[prompt])

    for bits in (1, 4, 3, 5, 6):
        indices = [i for i in range(3) if bits & (1 << i)]
        for i in indices:
            store(disk, first + i, bytes(SECTOR))
        restore('erased sectors ' + str(indices), indices)

    # A complete file write proceeds in the order 1, 2, 0. Reboot from an
    # on-disk partial sector at each position in this sequence.
    for position, i in enumerate((1, 2, 0)):
        for cut in (1, 8, 129):
            damaged = bytearray(len(good))
            for prior in (1, 2, 0)[:position]:
                damaged[prior * SECTOR:(prior + 1) * SECTOR] = good[prior * SECTOR:(prior + 1) * SECTOR]
            start = i * SECTOR
            damaged[start:start + cut] = good[start:start + cut]
            store(disk, first, damaged)
            restore(f'partial sector {i}, byte {cut}', sorted((1, 2, 0)[position:]))

    # Keep the RBB1 header and length. Opposite low-byte deltas cancel in the
    # VBR word sum, making a different executable appear valid.
    def delta(block, i, amount):
        offset = next(j for j in range(i * SECTOR + 32, (i + 1) * SECTOR, 2) if 0 < block[j] < 255)
        block[offset] += amount
    foreign = bytearray(good)
    delta(foreign, 0, 1)
    delta(foreign, 2, -1)
    store(disk, first, foreign)
    run('different checksummed bootstrap', [ui['SM_BOOT_FOREIGN'], blocked])
    delta(foreign, 1, 1)
    store(disk, first, foreign)
    run('partial repair would pass the VBR checksum', [ui['SM_BOOT_PARTIAL'], blocked])
    # Stop just before the last nonzero byte of the second sector. A byte
    # of equal weight in the third sector then cancels it in the VBR sum.
    middle = good[SECTOR:2 * SECTOR]
    last = max(i for i, byte in enumerate(middle) if byte)
    compensator = next(i for i in range(2 * SECTOR + (last & 1), len(good), 2) if good[i] == 0)
    interior = bytearray(good)
    interior[SECTOR:2 * SECTOR] = bytes(SECTOR)
    interior[compensator] = middle[last]
    cut = good[:SECTOR + last] + interior[SECTOR + last:]
    if not word_sum(interior) or word_sum(cut) or not word_sum(good[:2 * SECTOR] + interior[2 * SECTOR:]):
        raise ValueError('Expected a VBR checksum collision inside the write')
    store(disk, first, interior)
    run('checksum collision inside a sector write', [ui['SM_BOOT_PARTIAL'], blocked])
    unknown = flipped(flipped(good, 75), 111)
    store(disk, first, unknown)
    run('unknown executable bytes', [ui['SM_BOOT_FOREIGN'], blocked])

    damaged = flipped(good, SECTOR + 64)
    store(disk, first, damaged)
    run('Enter at review', [end], indices=[1], answer='ret')
    run('wrong identity', [blocked], serial=TARGET_SERIALS[1])
    run('wrong enrolled floppy', [blocked], medium=floppy)
    run('changed enrolled floppy', [blocked], answer=yes, indices=[1], at_confirm=lambda q: exchange(q, floppy, False))
    run('file read error', [blocked], read_faults=read_fault(work / 'bootstrap-read.conf', first + 2))
    for name, lba, pos in (('MBR', 0, 436), ('VBR', FIRST, 100)):
        with sector_change(disk, lba, pos, bytes([sector(disk, lba)[pos] ^ 1])) as change:
            change()
            run('damage also in ' + name, [ui['SM_BOOT_COMBINED'], blocked])
    for name, lba, pos in (('MBR', 0, 436), ('VBR', FIRST, 100), ('FAT', FAT2, 4), ('directory', ROOT_LBA, 28),
                           ('Stage 2', DATA + (NEW_CLUSTER - 2) * SPC, 62),
                           ('healthy file sector', first + 2, 24), ('reviewed file sector', first + 1, 64)):
        with sector_change(disk, lba, pos, bytes([sector(disk, lba)[pos] ^ 1])) as change:
            run(name + ' exchanged at review', [blocked], indices=[1], answer=yes, at_confirm=lambda q: change())
    if sector(disk, first, 3) != damaged:
        raise ValueError('Refusal changed the bootstrap')

    # Each completed sector can be safely skipped after a failed readback.
    for position, index in enumerate((1, 2, 0)):
        store(disk, first, bytes(len(good)))
        fault = work / 'bootstrap-readback.conf'
        fault.write_text('[set-state]\nevent = "write_aio"\nstate = "1"\nnew_state = "2"\n'
                         f'[inject-error]\nevent = "read_aio"\nstate = "2"\nsector = "{first + index}"\nerrno = "5"\n')
        # A later sector first fails when the writer checks its old bytes.
        completed = (1,) if position < 2 else (1, 2)
        run('IO failure at sector ' + str(index), [blocked], answer=yes, indices=[0, 1, 2],
            addresses=[first + i for i in completed], read_faults=fault)
        remainder = sorted(set(range(3)) - set(completed))
        restore('retry IO failure at sector ' + str(index), remainder)
    store(disk, first, flipped(good, 21))
    run('header readback failure', [blocked], indices=[0], answer=yes, addresses=[first],
        read_faults=fault)
    run('fresh intact check after failed header readback', intact)
    check_disk(disk, reference, views[2])
