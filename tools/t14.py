"""Measure the three installed FAT partitions before and after each controlled write."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import struct
import subprocess
import sys
import tempfile

try:
    from .virtualbox_host import VBoxDisk, vboxmanage, vm_attachment
except ImportError:
    from virtualbox_host import VBoxDisk, vboxmanage, vm_attachment

PROFILE = Path(__file__).resolve().parents[1] / 'profiles/rb-8g-chs255.json'
SECTOR = 512
SYSTEMS = (('D', 'MS-DOS 6.22'), ('W', 'Windows 95 OSR2'), ('8', 'Windows 98 SE'))
FILES = ('00-baseline.json', '01-dos.json', '02-win95.json', '03-win98.json')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def entries(sector):
    require(len(sector) == SECTOR and sector[510:] == b'\x55\xaa', 'Invalid MBR/EBR sector')
    return [struct.unpack_from('<B3xB3xII', sector, 446 + i * 16) for i in range(4)]


def partition_tables(disk, plan):
    mbr = disk.read(0, SECTOR)
    slots = entries(mbr)
    active = [i for i, (flag, *_) in enumerate(slots[:3]) if flag == 0x80]
    require(len(active) == 1, 'Expected one active primary')
    selected = active[0]
    for i, volume in enumerate(plan['primary']):
        kind = volume['type']
        if i < 3 and i != selected:
            kind |= 0x10
        expected = (0x80 if i == selected else 0, kind, volume['start_lba'], volume['sectors'])
        require(slots[i] == expected, f'Unexpected {volume["id"]} extent, visibility or active flag')

    tables = {'MBR': mbr}
    extended = plan['primary'][3]
    logical = plan['logical']
    for index, vol in enumerate(logical):
        lba = vol['ebr_lba']
        ebr = disk.read(lba * SECTOR, SECTOR)
        expected = [(0, vol['type'], vol['start_lba'] - lba, vol['sectors'])]
        if index + 1 < len(logical):
            relative = logical[index + 1]['ebr_lba'] - extended['start_lba']
            expected.append((0, extended['type'], relative, extended['sectors'] - relative))
        expected += [(0, 0, 0, 0)] * (4 - len(expected))
        require(entries(ebr) == expected, f'Unexpected EBR for {vol["id"]}. T13 shared menu required')
        tables[f'EBR {lba}'] = ebr
    return selected + 1, tables


def witness_file(disk, vol, name):
    """Return the 8.3 root file's size and an iterator over its FAT data, or None."""
    start, sectors = vol['start_lba'], vol['sectors']

    def read(relative, count):
        require(relative >= 0 and relative * SECTOR + count <= sectors * SECTOR, 'FAT read outside partition')
        return disk.read((start + relative) * SECTOR, count)

    bpb = read(0, SECTOR)
    bps, spc, reserved, fats, roots, total16 = struct.unpack_from('<HBHBHH', bpb, 11)
    total32, fat32 = struct.unpack_from('<II', bpb, 32)
    fat16 = struct.unpack_from('<H', bpb, 22)[0]
    total = total16 or total32
    is16 = vol['fat']['bits'] == 16
    spf = fat16 if is16 else fat32
    require(bpb[510:] == b'\x55\xaa' and bps == SECTOR and 0 < spc <= 128 and not spc & (spc - 1)
            and reserved and fats in (1, 2) and spf and 0 < total <= sectors
            and (bool(roots) and bool(fat16) if is16 else roots == fat16 == 0), 'Invalid FAT boot sector')
    root_sector = reserved + fats * spf
    root_sectors = (roots * 32 + SECTOR - 1) // SECTOR
    data = root_sector + root_sectors
    clusters = (total - data) // spc
    require(0 < clusters and (clusters + 2) * (2 if is16 else 4) <= spf * SECTOR, 'Invalid FAT size')

    flags = 0 if is16 else struct.unpack_from('<H', bpb, 40)[0]
    fat = flags & 15 if flags & 0x80 else 0
    require(fat < fats, 'Invalid active FAT')
    width, mask, eoc = (2, 0xffff, 0xfff8) if is16 else (4, 0x0fffffff, 0x0ffffff8)

    def cluster_sectors(cluster):
        seen = set()
        while True:
            require(2 <= cluster < clusters + 2, 'FAT cluster outside data area')
            require(cluster not in seen, 'Loop in FAT cluster chain')
            seen.add(cluster)
            yield data + (cluster - 2) * spc
            sector, offset = divmod(cluster * width, SECTOR)
            block = read(reserved + fat * spf + sector, SECTOR)
            cluster = int.from_bytes(block[offset:offset + width], 'little') & mask
            if cluster >= eoc:
                return

    def root_blocks():
        if is16:
            yield read(root_sector, roots * 32)
        else:
            first, = struct.unpack_from('<I', bpb, 44)
            for sector in cluster_sectors(first):
                yield read(sector, spc * SECTOR)

    def file_blocks(first, size):
        if size:
            for sector in cluster_sectors(first):
                length = min(size, spc * SECTOR)
                yield read(sector, length)
                size -= length
                if not size:
                    return
            raise ValueError('T14 file ends before its directory size')

    raw_name = (name + 'T14').encode('ascii')
    for block in root_blocks():
        for pos in range(0, len(block), 32):
            entry = block[pos:pos + 32]
            if entry[0] == 0:
                return None
            if entry[0] == 0xe5 or entry[11] == 0x0f or entry[:11] != raw_name:
                continue
            require(not entry[11] & 0x18, 'Test filename belongs to a directory or volume label')
            cluster, size = struct.unpack_from('<HI', entry, 26)
            if not is16:
                cluster |= (struct.unpack_from('<H', entry, 20)[0] & 0x0fff) << 16
            return size, file_blocks(cluster, size)
    return None


class WitnessError(ValueError):
    """The active FAT volume could be read, but the controlled write is unconfirmed."""


def check_witness(disk, volume, name, stage, active_changed, unchanged):
    marker = f'RBT14-P{stage}-OK'.encode('ascii')
    path = f'C:\\{name}.T14'
    active_status = 'changed' if active_changed else 'unchanged'
    hashes = f'P{stage} SHA-256 {active_status}. {", ".join(unchanged)} unchanged.'
    witness = witness_file(disk, volume, name)
    if witness is None:
        raise WitnessError(f'{path} missing in P{stage} root. {hashes}')

    size, blocks = witness
    # Each ECHO appends a DOS line. A correct retry can follow an earlier typo.
    # Collapse horizontal spacing and retain enough bytes for a line across clusters.
    pattern = re.compile(rb'\n ?' + marker + rb' ?\r\n', re.IGNORECASE)
    tail = b'\n'
    preview = b''
    for block in blocks:
        preview += block[:32 - len(preview)]
        text = re.sub(rb'[ \t]+', b' ', tail + block)
        if pattern.search(text):
            if not active_changed:
                raise WitnessError(f'{path} contains the marker. {hashes}')
            return marker.decode('ascii')
        tail = text[-(len(marker) + 5):]

    first = preview.hex(' ').upper() or '(empty)'
    raise WitnessError(f'{path} found ({size} bytes). Expected DOS line {marker.decode("ascii")}. '
                       f'First file bytes: {first}. {hashes}')


def capture(disk, plan, name, stage, previous=None, *, progress=print):
    active, tables = partition_tables(disk, plan)
    require(not stage or active == stage, f'Expected P{stage}, found P{active}. Check the HDD menu selection')
    hashes = {}
    for vol in plan['primary'][:3]:
        progress(f'SHA-256  {vol["id"]}  ({vol["sectors"] * SECTOR:,} bytes)')
        digest = hashlib.sha256()
        disk.transfer(vol['start_lba'] * SECTOR, vol['sectors'] * SECTOR, digest.update)
        hashes[vol['id']] = digest.hexdigest()

    sample = {'stage': stage, 'active': f'P{active}', 'sha256': hashes,
              'table_sector_bytes': {k: v.hex(' ').upper() for k, v in tables.items()}}
    if stage == 0:
        for vol in plan['primary'][:3]:
            require(witness_file(disk, vol, name) is None, 'Test filename already exists. Repeat the baseline')
        sample['result'] = 'BASELINE'
    else:
        target = f'P{stage}'
        changed = [key for key in hashes if key != target and hashes[key] != previous['sha256'][key]]
        sample['changed_foreign'] = changed
        sample['active_changed'] = hashes[target] != previous['sha256'][target]
        if changed:
            sample['result'] = 'FAIL'
        else:
            sample['witness'] = check_witness(disk, plan['primary'][stage - 1], name, stage,
                                              sample['active_changed'], [v for v in hashes if v != target])
            sample['result'] = 'PASS'
    return sample


def save_new(path, record):
    """Publish only a complete new checkpoint. Concurrent runs cannot replace an earlier one."""
    tmp = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    pending = Path(tmp.name)
    try:
        with tmp:
            tmp.write((json.dumps(record, indent=2, ensure_ascii=True) + '\n').encode('ascii'))
            tmp.flush()
            os.fsync(tmp.fileno())
        if os.name == 'nt':
            os.rename(pending, path)   # Windows refuses to replace an existing destination.
        else:
            os.link(pending, path)
    finally:
        pending.unlink(missing_ok=True)


def next_step(stage, name):
    key, system = SYSTEMS[stage - 1]
    print(f'\nIm Festplattenmenü / HDD menu: {key}  {system}')
    print('Im Gast eingeben / Type in the guest:')
    print(f'ECHO RBT14-P{stage}-OK>>C:\\{name}.T14\nTYPE C:\\{name}.T14')
    print(f'Erst nach der TYPE-Ausgabe / After TYPE shows: RBT14-P{stage}-OK')
    print('SMARTDRV /C' if stage == 1 else 'Windows herunterfahren / Shut down Windows')
    print('VM ausschalten, dann T14 erneut starten. / Power off the VM and run T14 again.')


def run(args):
    folder = args.report_dir
    folder.mkdir(parents=True, exist_ok=True)
    stages = [i for i, file in enumerate(FILES) if (folder / file).exists()]
    require(stages == list(range(len(stages))), 'Missing earlier T14 checkpoint')
    stage = len(stages)
    prev = None
    if stage:
        for i in stages:
            item = json.loads((folder / FILES[i]).read_bytes())
            require(item['stage'] == i and item['format'] == 1, 'Invalid checkpoint')
            if prev is not None:
                require(prev['result'] == ('BASELINE' if i == 1 else 'PASS') and
                        all(item[k] == prev[k] for k in ('vm_uuid', 'disk_uuid', 'test_name')),
                        'Mixed T14 checkpoints')
            prev = item
        name = prev['test_name']
        require(re.fullmatch(r'RB[0-9A-F]{6}', name), 'Invalid test filename in checkpoint')
        if prev['result'] == 'FAIL':
            print('RB T14 FAIL  ' + ', '.join(prev['changed_foreign']))
            return 1
        require(prev['result'] == ('BASELINE' if stage == 1 else 'PASS'), 'Incomplete checkpoint')
        if stage == len(FILES):
            print('RB T14 PASS')
            return 0
        selector = args.vm or prev['vm_uuid']
    else:
        name = 'RB' + secrets.token_hex(3).upper()
        selector = args.vm or input('VirtualBox VM [RetroBoot-Test]: ').strip() or 'RetroBoot-Test'

    exe = vboxmanage()
    machine = vm_attachment(exe, selector)
    if prev:
        require(all(prev[key] == machine[key] for key in ('vm_uuid', 'disk_uuid')),
                'VM or attached disk changed. Use the original VM and current medium from the baseline')
        if machine['powered_off_since'] == prev['powered_off_since']:
            print('Warte auf den nächsten Gaststart. / Waiting for the next guest boot.')
            next_step(stage, name)
            return 0
    version = subprocess.check_output([exe, '--version']).decode(errors='replace').strip()
    plan = json.loads(PROFILE.read_bytes())
    witness_error = None
    try:
        sample = capture(VBoxDisk(exe, machine['disk_uuid']), plan, name, stage, prev)
    except OSError as exc:
        raise OSError(f'{exc} [VBoxManage {version}]') from exc
    except WitnessError as exc:
        witness_error = str(exc)
    require(vm_attachment(exe, machine['vm_uuid']) == machine, 'VM state changed during measurement. Retry powered off')
    if witness_error is not None:
        print(f'RB T14 BLOCKED  {witness_error}', flush=True)
        next_step(stage, name)
        return 1
    sample.update(machine, format=1, profile=plan['name'], geometry=plan['geometry'], virtualbox=version,
                  test_name=name, utc=datetime.now(timezone.utc).isoformat(),
                  extents={v['id']: [v['start_lba'], v['sectors']] for v in plan['primary'][:3]})
    save_new(folder / FILES[stage], sample)
    if sample['result'] == 'FAIL':
        print('RB T14 FAIL  ' + ', '.join(sample['changed_foreign']))
        return 1
    print(f'RB T14 P{stage} PASS' if stage else 'RB T14 BASELINE')
    if stage == 3:
        print('RB T14 PASS')
    else:
        next_step(stage + 1, name)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vm', help='VirtualBox VM name or UUID (prompted on first run)')
    parser.add_argument('--report-dir', type=Path, default=Path('T14-Protokoll'))
    try:
        return run(parser.parse_args())
    except (OSError, ValueError, KeyError, EOFError, subprocess.CalledProcessError) as exc:
        print(f'RB T14 BLOCKED  {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
