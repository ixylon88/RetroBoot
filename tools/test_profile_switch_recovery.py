"""Boot the independent rescue floppy against the first switch from the normal HDD menu."""
import argparse
from functools import partial
from pathlib import Path
import shutil
import struct
import tempfile

from backup_container import Chunk, Identity, encode
from build_hdd import ROOT, SECTOR, write_fixture
from handoff_fixtures import IMAGE_BYTES
from journal_records import EMPTY, PREPARED, encode as journal_record
from package_journal_recovery import IDS, PRIMARY, SECONDARY, WRITE_FLUSH, run_boot
from package_mbr_restore import capture_and_publish, checked_build
from prepare_mbr_target import WITNESS_START, prepare_pair
from test_backup_disk import CAPACITY
from test_dos_countdown import boot
from test_mbr_target import MODEL
from test_profile_menu import make_fixture, put
from test_profile_scope import configure_profiles
from test_profile_switch import change, cold, review, verify_raw
from ui_text import load_catalog


def profile_backup(disk, original, approved):
    """External container with the complete reserved area of every enrolled volume."""
    b = disk.binding
    capacity = IMAGE_BYTES // SECTOR
    admin, count = b['admin_start'], b['admin_sectors']
    identity = Identity(1, b['disk_id'], b['layout'], admin, count, capacity, b['media_id'])
    ebr = int.from_bytes(approved[502:506], 'little')
    chunks = [Chunk(1, 0, 0, original), Chunk(2, 0, 0, approved), Chunk(3, 0, ebr, disk.extents[ebr * SECTOR])]
    volumes = [(p['start'], p['sectors']) for p in disk.profiles] + [(admin, count)]
    for index, (start, sectors) in enumerate(volumes):
        reserved = struct.unpack_from('<H', disk.extents[start * SECTOR], 14)[0]
        area = b''.join(disk.extents.get((start + i) * SECTOR, bytes(SECTOR)) for i in range(reserved))
        chunks.append(Chunk(4, index, start, area, start, sectors))
    for kind, offset in enumerate(disk.config_at + disk.state_at, 5):
        chunks.append(Chunk(kind, 0, offset // SECTOR, disk.extents[offset], admin, count))
    return encode(identity, chunks)


def enroll(exe, bios, src, work, disk, approved):
    carrier, floppy = work / 'backup.raw', work / 'rescue.img'
    witness, _, _ = capture_and_publish(exe, bios, src, work, work / 'enroll.raw', carrier,
            IMAGE_BYTES, disk.extents, approved, primary=PRIMARY[2], secondary=SECONDARY[2], ids=IDS,
            backup_file=partial(profile_backup, disk))
    base, _ = prepare_pair((src / 'journal-recovery.img').read_bytes(), MODEL, PRIMARY[2],
                           IMAGE_BYTES // SECTOR, *IDS, recovery=(MODEL, SECONDARY[2], CAPACITY))
    floppy.write_bytes(base[:WITNESS_START] + witness)
    return carrier, floppy


def reject_visible_third(exe, bios, src, work, disk):
    """A valid approval changes only P1 but would leave an unregistered P3 visible."""
    mbr = bytearray(disk.extents[0])
    mbr[482] &= ~0x10  # P3 stays visible and inactive in both snapshots.
    approved = bytes(mbr)
    mbr[446], mbr[450] = 0, 0x16
    old = bytes(mbr)
    carrier, floppy = enroll(exe, bios, src, work, disk, approved)
    fields = dict(**disk.binding, before=old, capacity=IMAGE_BYTES // SECTOR)
    pending = {**disk.extents, 0: old,
               disk.journal_at[0]: journal_record(**fields, after=old, phase=EMPTY, sequence=1),
               disk.journal_at[1]: journal_record(**fields, after=approved, phase=PREPARED, sequence=2)}
    expected = work / 'visible-third.raw'
    write_fixture(disk.raw, IMAGE_BYTES, pending)
    write_fixture(expected, IMAGE_BYTES, pending)
    run_boot(exe, bios, work, 'en', floppy, disk.raw, carrier, 'visible-third', 'RESTORE_TARGET', None)
    verify_raw(disk.raw, expected)


def run(exe, bios, *, mixed=False, enrolled=None):
    src = ROOT / 'build/rescue'
    checked_build(src, 'journal-recovery')
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        (work / 'events.txt').write_text('ide_sector_read\nide_sector_write\nide_bus_exec_cmd\nblk_co_pwritev\n')
        disk = make_fixture(work, ROOT / 'build/hdd', 'en', 1, 3 if mixed else 2, mixed=mixed)
        if enrolled is not None:
            configure_profiles(disk, 'en', count=enrolled)
        step = change(disk, disk.extents, 3 if enrolled is not None else 2, 2, 1)
        carrier, floppy = enroll(exe, bios, src, work, disk, step.after[0])
        expected = work / 'settled.img'
        write_fixture(expected, IMAGE_BYTES, step.after)
        if enrolled is not None:
            # A complete, externally witnessed old approval names the now unlisted P3.
            # Its prepared transaction and physical disk match, but it cannot be completed.
            write_fixture(disk.raw, IMAGE_BYTES, disk.extents)
            put(disk.raw, dict(step.rows[:2]))
            write_fixture(expected, IMAGE_BYTES, disk.extents)
            put(expected, dict(step.rows[:2]))
            run_boot(exe, bios, work, 'en', floppy, disk.raw, carrier, 'unlisted-first', 'RESTORE_TARGET', None)
            verify_raw(disk.raw, expected)
            if enrolled == 1:
                reject_visible_third(exe, bios, src, work, disk)
            return
        ui = load_catalog('en')
        lbas = [at // SECTOR for at, _ in step.rows]
        delta = [(at, old, new) for at, (old, new) in enumerate(zip(step.before[0], step.after[0])) if old != new]
        # Each interrupted run uses the actual shipped HDD firmware. The floppy
        # and its previously published external witness supply the separate authority.
        for index in range(1, len(lbas)):
            write_fixture(disk.raw, IMAGE_BYTES, disk.extents)
            fault = f'[inject-error]\nevent = "write_aio"\niotype = "write"\nsector = "{lbas[index]}"\nerrno = "5"\n'
            with boot(str(exe), bios, work, disk.raw, f'source-cut-{index}', lbas[:index + 1], fault) as menu:
                review(menu, disk, step, ui)
                menu.key('ret', 18)
                menu.expect(ui['SWITCH_IO'])
            remaining = lbas[index:]
            run_boot(exe, bios, work, 'en', floppy, disk.raw, carrier, f'external-repair-{index}', 'JR_DONE',
                     lbas[-1], key='y', slot='A', source=(IMAGE_BYTES, step.after[0]),
                     writes=WRITE_FLUSH * len(remaining), stored=len(remaining) * SECTOR,
                     prepare_lba=lbas[1] if index == 1 else None, prepare_checked=index == 1,
                     mbr_changes=delta if index <= 2 else (), mbr_checked=index <= 2,
                     snapshot_lba=lbas[-2] if index <= 3 else None, snapshot_checked=index <= 3)
            verify_raw(disk.raw, expected)
            cold(str(exe), bios, work, disk.raw, disk, step, f'external-p2-cold-{index}')
        print('Independent rescue restored the first HDD switch at every intermediate publication boundary.', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    args = parser.parse_args()
    exe = Path(shutil.which(args.qemu) or args.qemu).resolve(strict=True)
    run(exe, args.bios)
    run(exe, args.bios, mixed=True)
    for enrolled in (1, 2):
        run(exe, args.bios, mixed=True, enrolled=enrolled)
