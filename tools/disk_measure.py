"""Read reference partition maps and FAT roots, hash system volumes and save offline measurements."""
import hashlib
import json
import os
from pathlib import Path
import struct
import tempfile

PROFILE = Path(__file__).resolve().parents[1] / 'profiles/rb-8g-chs255.json'
SECTOR = 512
# Fixed menu labels on the installed three-system reference disk.
REFERENCE_SYSTEMS = (('D', 'MS-DOS 6.22'), ('W', 'Windows 95 OSR2'), ('8', 'Windows 98 SE'))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def entries(sector):
    require(len(sector) == SECTOR and sector[510:] == b'\x55\xaa', 'Invalid MBR/EBR sector')
    return [struct.unpack_from('<B3xB3xII', sector, 446 + i * 16) for i in range(4)]


def partition_tables(disk, plan, *, shared=True):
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
        kind = vol['type'] if shared else vol['type'] | 0x10
        expected = [(0, kind, vol['start_lba'] - lba, vol['sectors'])]
        if index + 1 < len(logical):
            relative = logical[index + 1]['ebr_lba'] - extended['start_lba']
            expected.append((0, extended['type'], relative, extended['sectors'] - relative))
        expected += [(0, 0, 0, 0)] * (4 - len(expected))
        layout = 'T13 shared menu required' if shared else 'T12 requires hidden logical volumes'
        require(entries(ebr) == expected, f'Unexpected EBR for {vol["id"]}. {layout}')
        tables[f'EBR {lba}'] = ebr
    return selected + 1, tables


def root_file(disk, vol, raw_name):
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
            raise ValueError('FAT file ends before its directory size')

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


def primary_hashes(disk, plan, progress=print):
    hashes = {}
    for vol in plan['primary'][:3]:
        progress(f'SHA-256  {vol["id"]}  ({vol["sectors"] * SECTOR:,} bytes)')
        digest = hashlib.sha256()
        disk.transfer(vol['start_lba'] * SECTOR, vol['sectors'] * SECTOR, digest.update)
        hashes[vol['id']] = digest.hexdigest()
    return hashes


class RawDisk:
    def __init__(self, stream):
        self.stream = stream

    def read(self, offset, count):
        self.stream.seek(offset)
        data = self.stream.read(count)
        if len(data) != count:
            raise ValueError('Short raw image read')
        return data

    def transfer(self, offset, count, consume):
        while count:
            data = self.read(offset, min(1024 * 1024, count))
            consume(data)
            offset += len(data)
            count -= len(data)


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
