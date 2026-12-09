"""Measure installation isolation on a powered-off RB-8G-CHS255 test disk."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

try:
    from .disk_measure import PROFILE, RawDisk, partition_tables, primary_hashes, require, root_file, save_new
    from .virtualbox_host import VBoxDisk, vboxmanage, vm_attachment
except ImportError:
    from disk_measure import PROFILE, RawDisk, partition_tables, primary_hashes, require, root_file, save_new
    from virtualbox_host import VBoxDisk, vboxmanage, vm_attachment

SYSTEM_FILES = {b'IO      SYS': 'IO.SYS', b'MSDOS   SYS': 'MSDOS.SYS', b'COMMAND COM': 'COMMAND.COM'}
SLOTS = ('P1', 'P2', 'P3')


@contextmanager
def offline_disk(args, plan):
    if args.raw:
        path = args.raw.resolve(strict=True)
        with path.open('rb') as stream:
            initial = os.fstat(stream.fileno())
            require(stat.S_ISREG(initial.st_mode) and initial.st_size == plan['disk_bytes'],
                    'Expected a regular raw image with the reference disk size')
            identity = {'raw': str(path), 'device': initial.st_dev, 'inode': initial.st_ino}
            yield RawDisk(stream), identity, {}
            # Reopen the path to detect replacements. Compare two handle queries
            # so differences between stat(path) and fstat on Windows do not count.
            with path.open('rb') as current:
                final = os.fstat(current.fileno())
            require(os.path.samestat(initial, final), 'Raw image was replaced during measurement')
            require((final.st_size, final.st_mtime_ns, final.st_ctime_ns) ==
                    (initial.st_size, initial.st_mtime_ns, initial.st_ctime_ns),
                    'Raw image size or timestamp changed during measurement')
    else:
        executable = vboxmanage()
        machine = vm_attachment(executable, args.vm)
        version = subprocess.check_output([executable, '--version']).decode().strip()
        identity = {k: machine[k] for k in ('vm_uuid', 'disk_uuid')}
        yield VBoxDisk(executable, machine['disk_uuid']), identity, dict(machine, virtualbox=version)
        require(vm_attachment(executable, machine['vm_uuid']) == machine, 'VM changed during measurement')


def stable_tables(tables):
    # Setup may replace the native bootstrap and disk signature. Slot switches
    # may alter the three flags and type bytes, which partition_tables validates.
    table = bytearray(tables['MBR'][446:])
    for entry in range(3):
        table[16 * entry] = 0
        table[16 * entry + 4] &= 0xef
    return {'MBR layout': table.hex(), **{k: v.hex() for k, v in tables.items() if k != 'MBR'}}


def measure(disk, plan, slot, phase, previous, progress=print):
    active, tables = partition_tables(disk, plan, shared=False)
    require(f'P{active}' == slot, f'Expected {slot} as the isolated setup target, found P{active}')
    hashes = primary_hashes(disk, plan, progress)
    sample = {'slot': slot, 'phase': phase, 'sha256': hashes,
              'extents_lba_sectors': {v['id']: [v['start_lba'], v['sectors']] for v in plan['primary'][:3]},
              'table_sector_bytes': {k: v.hex(' ').upper() for k, v in tables.items()}}
    if previous:
        old_tables = {k: bytes.fromhex(v) for k, v in previous['table_sector_bytes'].items()}
        sample['changed_foreign'] = [v for v in SLOTS if v != slot and hashes[v] != previous['sha256'][v]]
        sample['layout_changed'] = stable_tables(tables) != stable_tables(old_tables)
        if sample['changed_foreign'] or sample['layout_changed']:
            return dict(sample, result='FAIL')
    volume = plan['primary'][active - 1]
    installed = {}
    for name, label in SYSTEM_FILES.items():
        found = root_file(disk, volume, name)
        if found is not None:
            size, blocks = found
            require(size and sum(len(block) for block in blocks) == size, f'Incomplete {slot} root file {label}')
            installed[label] = size
    sample['system_file_bytes'] = installed
    if phase == 'before':
        require(not installed, f'{slot} already contains DOS/Windows system files')
        return dict(sample, result='BEFORE')
    require(set(installed) == set(SYSTEM_FILES.values()), f'Missing installed system files on {slot}')
    require(hashes[slot] != previous['sha256'][slot], f'{slot} did not change during setup')
    return dict(sample, result='PASS')


def history(folder):
    records = []
    parent = None
    for step, path in enumerate(sorted(folder.glob('??-*.json')), 1):
        data = path.read_bytes()
        item = json.loads(data)
        phase = 'before' if step % 2 else 'after'
        slot = item['slot']
        require(step <= 6 and slot in SLOTS and path.name == f'{step:02}-{phase}.json'
                and item['phase'] == phase and item['format'] == 1 and item['previous'] == parent,
                'Incomplete or mixed T12 reports')
        require(item['result'] == ('BEFORE' if phase == 'before' else 'PASS'),
                f'Previous measurement {path.name} recorded {item["result"]}')
        if records:
            require(records[0]['source'] == item['source'], 'Disk identity differs between reports')
        if phase == 'before':
            require(slot not in [r['slot'] for r in records], 'Duplicate installation in reports')
        else:
            require(records[-1]['slot'] == slot, 'Setup reports refer to different slots')
        records.append(item)
        parent = hashlib.sha256(data).hexdigest()
    return records, parent


def run(args):
    plan = json.loads(PROFILE.read_bytes())
    folder = args.report_dir
    folder.mkdir(parents=True, exist_ok=True)
    records, parent = history(folder)
    previous = records[-1] if records else None
    require(len(records) < 6, 'This T12 run is complete')
    expected = 'after' if len(records) % 2 else 'before'
    require(args.phase == expected, f'Expected the {expected} measurement')
    if args.phase == 'after':
        require(args.slot == previous['slot'], f'Expected the result for {previous["slot"]}')
        require(args.media and args.media.strip() and args.boot and args.boot.strip(),
                'Record the original media edition and the observed native boot with --media and --boot')
    else:
        require(args.slot not in [r['slot'] for r in records], 'This installation already has reports')
    with offline_disk(args, plan) as (disk, source, machine):
        if previous:
            require(source == previous['source'], 'VM, snapshot leaf or raw disk changed')
        if args.phase == 'after' and 'powered_off_since' in machine:
            require(machine['powered_off_since'] != previous['machine']['powered_off_since'],
                    'The VM has not booted since the before measurement')
        sample = measure(disk, plan, args.slot, args.phase, previous)
    sample.update(format=1, profile=plan['name'], source=source, machine=machine, previous=parent,
                  utc=datetime.now(timezone.utc).isoformat())
    if args.phase == 'after':
        sample.update(media=args.media, observed_boot=args.boot)
    # Even two concurrent choices of different slots contend for the same ordinal.
    path = folder / f'{len(records)+1:02}-{args.phase}.json'
    save_new(path, sample)
    print(f'RB T12 {args.slot} {sample["result"]}  {path}')
    if sample['result'] == 'FAIL':
        print('Changed foreign volumes:', ', '.join(sample['changed_foreign']) or 'none',
              '| partition layout or EBR changed:', sample['layout_changed'])
        return 1
    if len(records) == 5:
        print('RB T12 PASS')
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('before', 'after'))
    parser.add_argument('slot', choices=SLOTS)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--vm', help='powered-off VirtualBox VM name or UUID')
    source.add_argument('--raw', type=Path, help='offline raw image of the reference disk')
    parser.add_argument('--report-dir', type=Path, default=Path('T12-Protokoll'))
    parser.add_argument('--media', help='edition and identifying label of the original setup media')
    parser.add_argument('--boot', help='observed native HDD boot, including VER or the desktop version')
    args = parser.parse_args()
    try:
        return run(args)
    except (KeyError, ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f'RB T12 BLOCKED  {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
