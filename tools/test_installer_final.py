"""Exercise the third FAT, media handoff and Setup using the shared F4/F3 oracles."""
import argparse
from pathlib import Path
import struct
import tempfile
from zlib import crc32

from build_hdd import ROOT, SECTOR
from config_records import seal
from install_reference import DISK_ID
from setup_toolchain import sha256
from test_fat_format_plan import builds
from test_fat_format_write import formatted_fat16, formatted_fat32
from test_install_plan import END, START
from test_installer import package
from test_installer_follow import campaign as restart, overlay
from test_installer_restart import REFS
from test_installer_second import campaign as prepare
from test_installer_third import THIRD, approved, campaign as switch

FAT = ('guards', 'fat16', 'fat32', 'resume', 'handoff', 'write', 'flush', 'cold')
RUN = ('guards', 'adopt', 'duplicates', 'win98', 'resume', 'faults')
CASES = tuple('fat-' + n for n in FAT) + tuple('run-' + n for n in RUN)


def fixture(work, slot, last):
    size, base, after, intent, _, _, _, _ = approved(work, slot == 1, last)
    ref = REFS[slot]
    body = struct.pack('<III', crc32(intent[:508]), ref.start, ref.length)
    fat = (formatted_fat16 if slot == 1 else formatted_fat32)(ref, DISK_ID)
    steps = [(THIRD + 1, seal((b'RBFMT301' + body).ljust(SECTOR, b'\0'))),
             *((lba, data) for lba, data in fat.items() if any(data)),
             (THIRD + 2, seal((b'RBMED301' + body).ljust(SECTOR, b'\0')))]
    return size, {**base, 0: after, THIRD * SECTOR: intent}, steps, base[0], slot


def campaign(exe, bios, work, shipped, name, freedos):
    phase, scope = name.split('-')
    slot = 1 if scope in ('fat16', 'adopt') or (phase == 'fat' and scope != 'fat32') else 2
    last = 3 if scope in ('win98', 'duplicates') else 2
    data = fixture(work, slot, last)
    raw = None
    if phase == 'fat':
        if scope == 'fat32':
            # Keep the actual F1 disk for the entire F9 and F10 path.
            raw = work / 'complete.raw'
            switch(exe, bios, work, shipped, 'normal', raw=raw)
        prepare(exe, bios, work, shipped, scope, freedos, final=data, raw=raw)
        if not raw:
            return
        scope = 'freedos' if freedos else 'fat32'
    size, base, steps, _, _ = data
    order = [(2, 2), (3, 2), (1, 1)] if slot == 1 else [(3, 3), (1, 1), (2, last)]
    for lba, sector in (steps[0], steps[-1]):
        base[lba * SECTOR] = sector
    overlay(work, base, slot, order[-1][1], 0x93456781 if scope == 'adopt' else None, scope == 'freedos')
    if raw:
        # Stand in for the external installer. Never rewrite the MBR,
        # previous primaries or L2 between the actual CD boots.
        with raw.open('r+b') as disk:
            for offset, extent in base.items():
                if START[slot] * SECTOR <= offset < (END[slot] + 1) * SECTOR:
                    assert offset + len(extent) <= (END[slot] + 1) * SECTOR
                    disk.seek(offset)
                    disk.write(extent)
    restart(exe, bios, work, shipped, scope, final=(size, base, order), raw=raw)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    parser.add_argument('--case', default='all', choices=('all', 'fat', 'run', 'run-freedos', *CASES))
    parser.add_argument('--freedos', action='store_true', help='Check C: externally and boot FreeDOS on P2')
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=ROOT / 'build') as tmp:
        folder = Path(tmp)
        kit, shipped, _, _ = package(folder, builds('installer'))
        original = {p: sha256(p) for p in shipped.rglob('*') if p.is_file()}
        for name in CASES + ('run-freedos',):
            if options.case in ('all', name.split('-')[0], name) and (
                    name != 'run-freedos' or options.case == name):
                campaign(options.qemu, options.bios, folder, shipped, name, options.freedos)
        if any(sha256(p) != h for p, h in original.items()):
            raise ValueError('A shipped file changed')
        print(f'{kit.name} {sha256(kit)} F9/F10 {options.case} passed', flush=True)
