"""Boot the packaged Stage 2 file recovery and observe exact sector writes."""
import struct
import subprocess
import zlib

from build_hdd import ROOT, SECTOR
from install_reference import TARGET_SERIALS
from osr2_loader import dual_messages, shared_menu_messages
from shared_recovery_test import active_rows, boot_recovery
from test_dual_hdd import DATA, FAT1, FAT2, ROOT_LBA, SPC
from test_fat_format_plan import LANGUAGES
from test_install_media import boot
from test_install_target import sector_change
from test_installed_mbr import exchange
from test_osr2_hdd import sector, store, writes
from test_t16 import read_fault


def qualify(qemu, bios, work, disk, views, floppy, rescue, ui, lang, nasm):
    passed, intact = (['RB STAGE REPAIR ' + result, 'RB STAGE REPAIR END'] for result in ('PASS', 'INTACT'))
    blocked = ['RB STAGE REPAIR BLOCKED']
    yes = 'j' if lang == 'de' else 'y'
    root = sector(disk, ROOT_LBA)
    if root[64:75] != b'RBSTG2  BIN':
        raise ValueError('Missing installed Stage 2')
    cluster, size = struct.unpack_from('<HI', root, 64 + 26)
    first = DATA + (cluster - 2) * SPC
    sectors = (size + SECTOR - 1) // SECTOR
    last = first + sectors - 1
    original = sector(disk, first, sectors)
    allocation = ((sectors + SPC - 1) // SPC) * SPC
    prompts = [ui[k] for k in ('HM_LAST_D', 'HM_LAST_W', 'TM_LAST')]

    def run(name, markers, *, answer=None, slot=3, count=0, medium=rescue, **opts):
        rows = [*active_rows(ui, slot), ui['SM_STAGE_SOURCE'],
                ui['SM_STAGE_RANGE'] + f'0x{first:08X} - 0x{last:08X}', ui['SM_STAGE_COUNT'] + str(count)]
        if answer:
            # Derive the full plan from file contents, even when a fault stops the writer early.
            current = sector(disk, first, sectors)[:size]
            targets = []
            for i in [*range(1, sectors), 0]:
                span = slice(i * SECTOR, min(size, (i + 1) * SECTOR))
                if current[span] != original[span]:
                    targets.append(f'0x{first + i:08X}')
            if len(targets) != count:
                raise ValueError(f'{name}: unexpected number of damaged sectors')
            rows.append(ui['SM_STAGE_TARGETS'])
            rows.extend(' '.join(targets[i:i + 7]) for i in range(0, count, 7))
        boot_recovery(qemu, bios, work, disk, floppy, medium, ui, 'Stage file ' + name, markers,
                      answer=answer, rows=rows, **opts)

    def cold(marker):
        boot(qemu, bios, work, 'Stage file HDD cold boot', disk, None, [marker],
             boot_order='c', serial=TARGET_SERIALS[0])
        writes(work, [])

    def flip(offset):
        return bytes([original[offset] ^ 0xff])

    for slot, (offset, problem) in enumerate(((2, 'RB HEADER ERROR'), (size // 2, 'RB CRC ERROR'),
                                              (size - 1, 'RB CRC ERROR')), 1):
        store(disk, 0, views[slot - 1])
        with sector_change(disk, first, offset, flip(offset)) as inject:
            inject()
            cold(problem)
            run(f'P{slot} cancel', ['RB STAGE REPAIR END'], answer='esc', slot=slot, count=1)
            run(f'P{slot} approved', passed, answer=yes, slot=slot, count=1, addresses=[first + offset // SECTOR])
            if sector(disk, first, sectors) != original or sector(disk, 0) != views[slot - 1]:
                raise ValueError('Restored file or current partition table differs')
            run(f'P{slot} intact retry', intact)
            cold(prompts[slot - 1])

    # Distinct slack in the last sector and in the rest of the cluster stays private to that allocation.
    extent = sector(disk, first, allocation)
    tail = bytes((i % 251) + 1 for i in range(len(extent) - size))
    expected = original[:size] + tail
    with sector_change(disk, first, 0, bytes(b ^ 0xff for b in original[:size]) + tail) as inject:
        inject()
        run('restore every file sector', passed, answer=yes, count=sectors,
            addresses=[*range(first + 1, last + 1), first])
        if sector(disk, first, allocation) != expected:
            raise ValueError('Complete repair changed bytes beyond EOF')
        run('intact file with nonzero slack', intact)

    # A real read failure after the first flushed write interrupts a three-sector repair.
    # A fresh boot must finish the remaining body sector and publish the header last.
    offsets = (2, SECTOR + 13, 3 * SECTOR + 24)
    damaged = bytearray(original)
    for offset in offsets:
        damaged[offset] ^= 0xff
    store(disk, first, damaged)
    fault = work / 'after-first-write.conf'
    fault.write_text('[set-state]\nevent = "write_aio"\nstate = "1"\nnew_state = "2"\n'
                     f'[inject-error]\nevent = "read_aio"\nstate = "2"\nsector = "{first + 3}"\nerrno = "5"\n')
    run('failure after first write', blocked, answer=yes, count=3, addresses=[first + 1], read_faults=fault)
    partial = bytearray(original)
    for offset in (offsets[0], offsets[2]):
        partial[offset] ^= 0xff
    if sector(disk, first, sectors) != partial:
        raise ValueError('Unexpected file contents at interruption')
    cold('RB HEADER ERROR')
    run('retry interrupted file', passed, answer=yes, count=2, addresses=[first + 3, first])

    # A complete, self-consistent different program is outside the repair contract.
    alternative = bytearray(original[:size])
    alternative[SECTOR + 1] ^= 3
    struct.pack_into('<I', alternative, 12, zlib.crc32(alternative[32:]))
    with sector_change(disk, first, 0, alternative) as inject:
        inject()
        run('valid alternative file', [ui['SM_STAGE_FOREIGN'], *blocked])

    with sector_change(disk, first, SECTOR, flip(SECTOR)) as inject:
        inject()
        run('unrelated rescue', blocked, medium=floppy)
        run('foreign ATA identity', blocked, serial=TARGET_SERIALS[1])
        run('exchanged rescue after review', blocked, answer=yes, count=1,
            at_confirm=lambda q: exchange(q, floppy, False))
        run('permanent read error', blocked, read_faults=read_fault(work / 'unreadable.conf', last))
        for name, lba, pos, data, after_review in (
                ('changed damaged sector', first + 1, 1, flip(SECTOR + 1), True),
                ('changed healthy sector', first + 2, 0, flip(2 * SECTOR), True),
                ('already restored after review', first + 1, 0, original[SECTOR:SECTOR + 1], True),
                ('FAT 1 chain damage', FAT1, 2 * cluster, b'\xf7\xff', False),
                ('FAT 2 changed after review', FAT2, 2 * cluster, b'\xf7\xff', True),
                ('wrong directory size', ROOT_LBA, 64 + 28, struct.pack('<I', size - 1), False),
                ('other current primary after review', 0, 0, views[0], True),
                ('primary GPT', 1, 0, b'EFI PART', False),
                ('backup GPT', disk.stat().st_size // SECTOR - 1, 0, b'EFI PART', False)):
            with sector_change(disk, lba, pos, data) as change:
                if after_review:
                    run(name, blocked, answer=yes, count=1, at_confirm=lambda q: change())
                else:
                    change()
                    run(name, blocked)

    other = 'en' if lang == 'de' else 'de'
    other_image = floppy.parent.parent / LANGUAGES[other] / floppy.name
    other_ui = dual_messages(other) | shared_menu_messages(other)
    boot_recovery(qemu, bios, work, disk, other_image, rescue, other_ui, 'Stage file different installed release',
                  [other_ui['SM_LAYOUT'], *blocked])

    # Fail before requesting the enrolled diskette when the cache cannot be trusted.
    damaged_floppy = work / 'damaged-release.img'
    data = bytearray(floppy.read_bytes())
    data[-1] ^= 1
    damaged_floppy.write_bytes(data)
    boot(qemu, bios, work, 'Stage file damaged release', disk, damaged_floppy, blocked, serial=TARGET_SERIALS[0])
    writes(work, [])
    needed = 192 + (sectors + 1) // 2
    for kib in (needed - 1, needed):
        rom = work / f'memory-{kib}.rom'
        subprocess.run([nasm, '-Werror', '-f', 'bin', f'-DRB_MEMORY_KIB={kib}', ROOT / 'tests/bios/conventional_memory.asm',
                        '-o', rom], check=True)
        data = bytearray(rom.read_bytes())
        data[-1] = -sum(data) & 255
        rom.write_bytes(data)
        if kib < needed:
            boot(qemu, bios, work, 'Stage file insufficient memory', disk, floppy, blocked,
                 serial=TARGET_SERIALS[0], rom=rom)
            writes(work, [])
        else:
            run('minimum conventional memory', intact, rom=rom)
