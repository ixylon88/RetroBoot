"""Prove the one-sector Stage 2 FAT repair and its refusals on a booted disk."""
import struct

from build_hdd import SECTOR
from install_reference import TARGET_SERIALS
from shared_recovery_test import boot_recovery
from test_dual_hdd import DATA, FAT1, FAT2, ROOT_LBA, SPC
from test_install_media import boot
from test_install_target import sector_change
from test_installed_mbr import exchange
from test_osr2_hdd import sector, store, writes


def qualify(qemu, bios, work, disk, views, floppy, rescue, ui, lang):
    end, blocked = 'RB FAT REPAIR END', 'RB FAT REPAIR BLOCKED'
    first = struct.unpack_from('<H', sector(disk, ROOT_LBA), 64 + 26)[0]
    length = struct.unpack_from('<I', sector(disk, ROOT_LBA), 64 + 28)[0]
    last = first + (length - 1) // (SECTOR * SPC)
    good = sector(disk, FAT1)
    source_stage = DATA + (first - 2) * SPC
    yes = 'j' if lang == 'de' else 'y'
    passed, intact = ['RB FAT REPAIR PASS', end], ['RB FAT REPAIR INTACT', end]
    if good != sector(disk, FAT2) or struct.unpack_from('<H', good, 2 * last)[0] != 0xffff:
        raise ValueError('Fixture needs two released FAT mirrors')

    def run(name, markers, *, answer=None, destination=None, slot=3, medium=rescue,
            serial=TARGET_SERIALS[0], at_confirm=None):
        rows = []
        if answer:
            source, dest = (2, 1) if destination == FAT1 else (1, 2)
            rows = [ui['SM_REPAIR_TARGET'] + serial.ljust(20) + f' P{slot}',
                    ui['SM_FAT_SOURCE'] + str(source), ui['SM_FAT_DEST'] + str(dest),
                    f'LBA 0x{destination:08X}', ui['SM_FAT_SCOPE']]
        boot_recovery(qemu, bios, work, disk, floppy, medium, ui, 'L2 FAT ' + name, markers,
                      answer=answer, rows=rows, addresses=[destination] if markers == passed else [],
                      serial=serial, at_confirm=at_confirm)

    def cold(marker):
        boot(qemu, bios, work, 'L2 FAT HDD cold boot', disk, None, [marker],
             boot_order='c', serial=TARGET_SERIALS[0])
        writes(work, [])

    # Exercise both target addresses and all current MBR views, including the
    # last entry of the chain and a valid-looking link back into the same file.
    for slot, (lba, entry, bad) in enumerate(((FAT1, first, 0xfff7), (FAT2, last, first),
                                              (FAT1, first + 1, first)), 1):
        store(disk, 0, views[slot - 1])
        with sector_change(disk, lba, 2 * entry, struct.pack('<H', bad)) as inject:
            inject()
            cold('RB FAT COPIES ERROR')
            run(f'P{slot} cancel', [end], answer='esc', destination=lba, slot=slot)
            if sector(disk, lba) == good:
                raise ValueError('Cancellation repaired the fault')
            run(f'P{slot} approved', passed, answer=yes, destination=lba, slot=slot)
            if sector(disk, FAT1) != good or sector(disk, FAT2) != good or sector(disk, 0) != views[slot - 1]:
                raise ValueError('FAT contents or active MBR differ after repair')
            run(f'P{slot} retry', intact)
            cold(ui[('HM_LAST_D', 'HM_LAST_W', 'TM_LAST')[slot - 1]])

    with sector_change(disk, FAT2, 2 * first, b'\x00\x00') as inject:
        inject()
        run('unrelated rescue diskette', [blocked], medium=floppy)
        run('other ATA serial', [blocked], serial=TARGET_SERIALS[1])
        run('rescue exchanged after review', [blocked], answer=yes, destination=FAT2,
            at_confirm=lambda q: exchange(q, floppy, False))
        for name, lba, pos, data, at_review in (
                ('two identical bad mirrors', FAT1, 2 * first, b'\x00\x00', False),
                ('two different bad mirrors', FAT1, 2 * first, b'\xf7\xff', False),
                ('different damage after review', FAT2, 2 * first, b'\xf7\xff', True),
                ('donor changed after review', FAT1, 2 * first, b'\xff\xff', True),
                ('already repaired after review', FAT2, 2 * first, good[2 * first:2 * first + 2], True),
                ('unrelated chain entry', FAT2, 2 * (last + 1), b'\xf7\xff', False),
                ('unrelated FAT header', FAT2, 0, b'\x00', False),
                ('unrelated non-first FAT sector', FAT2 + 1, 0, b'!', False),
                ('altered directory', ROOT_LBA, 64, b'!', False),
                ('changed stage after review', source_stage, 15, bytes([sector(disk, source_stage)[15] ^ 1]), True),
                ('primary GPT', 1, 0, b'EFI PART', False),
                ('backup GPT', disk.stat().st_size // SECTOR - 1, 0, b'EFI PART', False)):
            with sector_change(disk, lba, pos, data) as change:
                if at_review:
                    run(name, [blocked], answer=yes, destination=FAT2, at_confirm=lambda q: change())
                else:
                    change()
                    run(name, [blocked])
