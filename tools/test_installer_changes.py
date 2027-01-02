"""Read-only comparison of synthetic installed disks against their approval history."""
import argparse
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

from build_drive_view import nasm_path
from build_hdd import ROOT, SECTOR, write_fixture
from build_rescue import build_programs, check_headroom, inspect_payload, seal_payload
from build_rescue_iso import package as bootable_cd
from config_records import seal
from test_installer import boot
from test_install_plan import END, START, TABLES
from test_installer_follow import LBAS
from test_installer_hdd import SAVED, installation
from test_installer_pair import deployed_pair
from test_installer_restart import REFS
from test_installer_trio import A, B, PREPARED, deployed_trio, three_systems
from test_installer_verify import CONFIG, boot_fields

BUILD = ROOT / 'build' / 'rescue'


def compile_inspector(work, count, *, rescan=False):
    """Use the HDD stage's catalog, layout and readers, without its entry point or disk writers."""
    definitions = ['RB_SETUP_RESTART=1', 'RB_SETUP_HDD=1', 'RB_HDD_STAGE=1', 'RB_HDD_OBSERVER=1']
    if count > 1:
        definitions += ['RB_SETUP_SECOND=1', 'RB_SETUP_FOLLOW=1', 'RB_SETUP_SWITCH=1', f'RB_MULTI_ENTRIES={count}']
    if count > 2:
        definitions.append('RB_SETUP_TRIO=1')
    units = ['core/installer_hdd', 'core/installer_draft']
    if count == 3:
        units.append('tests/installer/changes_vm')
    if rescan:
        definitions.append('RB_RESCAN=1')
        units = []  # The shipping CD already builds this variant with Watcom.
    for unit in units:
        subprocess.run([ROOT / 'build/toolchain/watcom/wcc', '-q', '-3', '-ms', '-os', '-oe=0',
                        '-ecc', '-s', '-zl', '-zld', '-w4', '-wx', '-i=include', f'-i={BUILD}',
                        *(f'-d{flag}' for flag in definitions), '-i=core', f'-fo={work}/{Path(unit).name}.obj', f'{unit}.c'],
                       check=True, cwd=ROOT)
    cc = ['cc', '-std=c89', '-Wall', '-Werror', '-O2', '-Iinclude', '-Icore', f'-I{BUILD}',
          '-include', 'tests/installer/host.h', *(f'-D{flag}' for flag in definitions)]
    binary = work / ('rescan' if rescan else f'observe{count}')
    subprocess.run([*cc, '-DRB_INSTALLED_FAT16=1', '-c', 'core/installed_fat.c', '-o', work / '16.o'],
                   check=True, cwd=ROOT)
    sources = ['installer_hdd', 'installer_draft', 'installer_check', 'installer_plan', 'install_layout',
               'config', 'partitions', 'volume', 'fingerprint', 'installed_fat', 'fat_plan', 'fat_image']
    if count > 2:
        sources.extend(['journal', 'installer_menu'])
    subprocess.run([*cc, '-DRB_FAT_METADATA_ONLY=1', '-DRB_LAYOUT_ONLY=1', '-DRB_INSTALLER_DRAFT=1',
                    '-ffunction-sections', '-fdata-sections', '-Wl,--gc-sections', '-o', binary, work / '16.o',
                    'tests/installer/changes.c', *(f'core/{unit}.c' for unit in sources)], check=True, cwd=ROOT)
    return binary


# Numeric test protocol, independent of the localized failure strings.
DEVICE, LAYOUT, HISTORY, SWITCH, IO, UNSTABLE, CANCELLED, COMPLETE = range(1, 9)
VBR, SERIAL, LENGTHS, CONTENT, UNVERIFIED = 1, 2, 4, 8, 16
UNBOUND, MATCH, CHANGED, INVALID, TYPE, EXTENT, TABLE = range(1, 8)


def edit(image, lba, at, replacement=None):
    data = bytearray(image[lba * SECTOR])
    if replacement is None:
        data[at] ^= 1
    else:
        data[at:at + len(replacement)] = replacement
    return {**image, lba * SECTOR: bytes(data)}


def volume(image, slot, at):
    result = edit(image, START[slot], at)
    if slot != 1:
        result = edit(result, START[slot] + 6, at)
    return result


def data_sector(slot, index=0):
    ref = REFS[slot]
    return (ref.first_unowned + (index + 3) * 64 if slot == 1 else ref.root + (index + 3) * 8)


def expected(image, slot):
    vbr = image[START[slot] * SECTOR]
    serial, = struct.unpack_from('<I', vbr, 39 if slot == 1 else 67)
    return [serial, *boot_fields(image, slot)[2:]]


def review(work, exe, size, original, order, legacy=False, revision=1):
    raw = work / 'scan.raw'
    baseline = work / 'baseline.raw'
    write_fixture(baseline, size, original)

    def check(name, image, flags=None, *, status=COMPLETE, shared=None, bootstrap=0, prior=True, fault='-', arg=0):
        write_fixture(raw, size, image)
        before = raw.stat().st_mtime_ns, baseline.stat().st_mtime_ns
        output = subprocess.check_output([exe, raw, baseline if prior else '-', fault, str(arg)], text=True)
        if before != (raw.stat().st_mtime_ns, baseline.stat().st_mtime_ns):
            raise ValueError(f'{name}: an input disk was modified')
        head, *entries = [[int(v, 0) for v in row.split()] for row in output.splitlines()]
        count = len(order) if status == COMPLETE else 0
        if shared is None:
            shared = (MATCH, MATCH) if count else (0, 0)
        if head[:3] != [status, count, bootstrap] or head[4:] != list(shared) or len(entries) != count:
            raise ValueError(f'{name}: invalid scan {head}, expected {status}, {count}, {bootstrap}, {shared}')
        if status == CANCELLED and head[3] != 0xffffffff:
            raise ValueError(f'{name}: cancellation reported a failing sector')
        for i, row in enumerate(entries):
            slot, os = order[i]
            changes = (flags or {}).get(slot, 0)
            identity = 0x0000000200010001 if legacy else i + 1
            header = [slot, os - 1, identity, revision, START[slot], END[slot] - START[slot] + 1, changes]
            if row[:7] != header or row[7:14] != expected(original, slot):
                raise ValueError(f'{name}: incorrect history or flags for P{slot}: {row}')
            current = expected(image, slot)
            if changes & UNVERIFIED:
                current[2:] = [0] * 5
            if changes & LENGTHS:
                if row[18:] != [10, 11, 11] or row[16:18] == row[9:11]:
                    raise ValueError(f'{name}: stale lengths or content')
            elif row[14:] != current:
                raise ValueError(f'{name}: incorrect live evidence for P{slot}: {row[14:]}')
    return check


def shared_headers(disk):
    disk = disk.copy()
    l1, l3 = TABLES[1] + 63, TABLES[3] + 63
    for slot, start in ((1, l1), (3, l3)):
        header = bytearray(disk[START[slot] * SECTOR])
        length, = struct.unpack_from('<I', disk[TABLES[slot] * SECTOR], 458)
        struct.pack_into('<II', header, 28, start, length)
        disk[start * SECTOR] = bytes(header)
    return disk, l1, l3


def check_vm(work, options, size, changed):
    """Boot a temporary diagnostic in the test CD's F5 position on a writable raw disk."""
    def run(*args):
        subprocess.run(args, cwd=ROOT, check=True)

    for path in BUILD.glob('*.bin'):
        shutil.copyfile(path, work / path.name)
    program, symbols = work / 'setup-restart.bin', work / 'probe.map'
    parts = ['setup-restart', 'runtime', 'partitions', 'installer-config', 'ui', 'disk', 'probe', 'abi', 'arith',
             'installer-plan', 'switch-layout', 'fat-plan-core', 'follow-bounds', 'setup-geometry', 'setup-hdd-check',
             'installer-zero', 'media-devices', 'fat-copy-identity', 'target-fat16', 'target-fat32', 'saved-volume',
             'fingerprint', 'trio-journal', 'trio-observe', 'fat-copy-io', 'end']
    objects = [BUILD / f'{name}.obj' for name in parts]
    objects[2:2] = [work / f'{name}.obj' for name in ('changes_vm', 'installer_hdd', 'installer_draft')]
    run(ROOT / 'build/toolchain/watcom/wlink', '@core/stage2.wlink', 'name', program, 'option',
        f'map={symbols}', 'file', ','.join(map(str, objects)))
    if any(token in symbols.read_text() for token in ('_write', '_rb_handoff', '_rb_menu_run')):
        raise ValueError('Unexpected write or boot path in observer')
    binary = seal_payload(program.read_bytes())
    program.write_bytes(binary)
    header = inspect_payload(binary)
    check_headroom(header)
    _, image = build_programs(work, 'en', nasm_path(), run, installer=True)
    cd, raw = work / 'probe.iso', work / 'changed.raw'
    cd.write_bytes(bootable_cd(image.read_bytes()))
    write_fixture(raw, size, changed)
    build = dict(binary=binary, memory=dict(header=header))
    with boot(options.qemu, options.bios, work, cd, raw, build, 'diagnostic CD, cancel and repeat', None,
              restart=True, minimum_reads=1000) as page:
        page(None, 'OBSERVED')


def campaign(work, options, *, rescan=False):
    if rescan:
        single = pair = trio = compile_inspector(work, 3, rescan=True)
    else:
        single, pair, trio = (compile_inspector(work, count) for count in (1, 2, 3))
    for slot, gen, serial in [(1, 2, 0x5D9B9C0F), (2, 3, None)]:
        size, _, _, _, ready, steps = installation(work, BUILD, slot, gen, serial=serial, legacy=slot == 1)
        disk = {**ready, **{lba * SECTOR: data for lba, data in steps}}
        check = review(work, single, size, disk, [(slot, slot)], legacy=slot == 1, revision=gen - 1)
        check('approved first entry only', disk)
        if rescan:
            check('cancel while checking empty slots', disk, status=CANCELLED, fault='cancel', arg=10)
        check('first system file', edit(disk, data_sector(slot), 0), {slot: CONTENT})
        check('first boot sector', volume(disk, slot, 430), {slot: VBR})
        check('no bootstrap', edit(disk, 0, 0, bytes(440)), bootstrap=1)

    size, _, _, disk, views = deployed_pair(work, BUILD, 2, 3, 2, None, pair_only=True)
    check = review(work, pair, size, disk, [(2, 2), (3, 2)])
    check('same profile, other active slot', {**disk, 0: views[0]})
    check('second copy changed', edit(disk, data_sector(3), 0), {3: CONTENT})
    check('torn pair', {**disk, 0: views[0][:467] + views[1][467:]}, status=SWITCH)
    check('second approval damaged', edit(disk, LBAS[-1], 20), status=HISTORY)
    check('missing pair bootstrap', edit(disk, 0, 0, bytes(440)), bootstrap=1)

    size, _, _, disk, _ = deployed_pair(work, BUILD, 3, 1, 1, 0x93456781)
    check = review(work, pair, size, disk, [(3, 3), (1, 1)])
    check('third slot still planned', disk)
    check('adopted second serial', volume(disk, 1, 39), {1: VBR | SERIAL | UNVERIFIED})

    for slot in (1, 3, 2):
        order = three_systems(slot, slot)
        size, _, _, disk, views, journal = deployed_trio(work, BUILD, order)
        check = review(work, trio, size, disk, order)
        check('no trusted shared history', disk, prior=False, shared=(UNBOUND, UNBOUND))
        for primary, _ in order:
            check('changed primary', volume(disk, primary, 430), {primary: VBR})
            for index in range(3):
                check('same length edit', edit(disk, data_sector(primary, index), 2), {primary: CONTENT})

    # Last order has 98 SE on P3, DOS with an adopted serial on P1 and 95 B on P2.
    p2, root, data = START[2], REFS[2].root, data_sector(2)
    check('access date', edit(disk, root, 18))
    check('different length', edit(disk, root, 28, bytes([10])), {2: LENGTHS | CONTENT})
    check('missing file', edit(disk, root, 0, b'X'), {2: UNVERIFIED})
    check('unrecognized volume', edit(disk, p2, 0, bytes(SECTOR)), {2: VBR | SERIAL | UNVERIFIED})
    check('restored DOS volume', volume(disk, 1, 39), {1: VBR | SERIAL | UNVERIFIED})
    check('cloned header', edit(disk, p2, 0, disk[START[3] * SECTOR]), {2: VBR | SERIAL | UNVERIFIED})
    for delta in (2, 8):
        check('secondary boot code', edit(disk, p2 + delta, 1), {2: CONTENT})
    # Simulate the byte changes of an external upgrade. No OS guess follows from the marker.
    upgrade = edit(volume(disk, 2, 430), data, 0, b'WIN98')
    replaced = edit(upgrade, 0, 0, bytes(440))
    if not rescan:
        check_vm(work, options, size, replaced)
    check('external upgrade and lost bootstrap', replaced, {2: VBR | CONTENT}, bootstrap=1)
    check('independent edits', edit(upgrade, data_sector(1), 0), {1: CONTENT, 2: VBR | CONTENT})
    check('wrong disk', disk, status=DEVICE, fault='device')
    check('wrong disk signature', edit(disk, 0, 440), status=LAYOUT)
    check('wrong primary extent', edit(disk, 0, 458), status=LAYOUT)
    for lba in (CONFIG[1], LBAS[-1], CONFIG[0] + 3, SAVED, SAVED + 1):
        check('damaged approval history', edit(disk, lba, 8), status=HISTORY)
    forged = edit(disk, LBAS[-1], 28)
    forged[LBAS[-1] * SECTOR] = seal(forged[LBAS[-1] * SECTOR])
    check('resealed receipt without matching trial', forged, status=HISTORY)
    check('damaged switch journal', edit(disk, A, 8), status=SWITCH)
    check('other active slot without journal', {**disk, 0: views[0]}, status=SWITCH)
    prepared = journal(2, PREPARED, 2, 0)
    interrupted = {**disk, **{(B + n) * SECTOR: prepared[n * SECTOR:(n + 1) * SECTOR] for n in range(3)}}
    check('interrupted switch', interrupted, status=SWITCH)
    for point in range(1, 9):
        check('cancel', upgrade, status=CANCELLED, fault='cancel', arg=point)
    for reason, status in (('io', IO), ('mirror', IO), ('drift', UNSTABLE)):
        check('unreliable read', disk, status=status, fault=reason, arg=data)

    # Valid FAT16 and FAT32 BPBs inside fixed shared extents. Only this test
    # supplies an earlier reading, never derived from a suspect live disk.
    disk, l1, l3 = shared_headers(disk)
    check = review(work, trio, size, disk, order)
    check('shared data', {**disk, (l1 + 1000) * SECTOR: b'data', (l3 + 9000) * SECTOR: b'file'})
    check('volume status flags', edit(edit(disk, l1, 37), l3, 65))
    check('reformat L1', edit(disk, l1, 39), shared=(CHANGED, MATCH))
    check('reformat L3', edit(disk, l3, 67), shared=(MATCH, CHANGED))
    check('invalid BPB', edit(disk, l1, 510), shared=(INVALID, MATCH))
    check('shared read failure', disk, status=IO, fault='io', arg=l3)
    check('shared drift', disk, status=UNSTABLE, fault='drift', arg=l1)
    check('L1 boundary', edit(disk, TABLES[1], 458), status=LAYOUT, shared=(EXTENT, 0))
    check('L3 type', edit(disk, TABLES[3], 450), status=LAYOUT, shared=(0, TYPE))
    check('L3 visibility', edit(disk, TABLES[3], 450, bytes([0x0B])), status=LAYOUT, shared=(0, TYPE))
    check('L1 link', edit(disk, TABLES[1], 470), status=LAYOUT, shared=(TABLE, 0))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    options = parser.parse_args()
    for rescan in (False, True):
        with tempfile.TemporaryDirectory(dir=ROOT / 'build') as folder:
            campaign(Path(folder), options, rescan=rescan)
    print('Read-only observations passed for single, pair and trio HDD releases and the CD rescan')
