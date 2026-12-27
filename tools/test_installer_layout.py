"""Build and boot a separate bilingual kit for the selected P1/P2/P3 FAT widths."""
import argparse
from dataclasses import replace
from itertools import permutations
from pathlib import Path
import shutil
import subprocess
import tempfile

from build_hdd import ROOT, SECTOR, write_fixture
from build_rescue import build
from config_records import encode
from install_reference import DISK_ID
from installer_draft import fixture
from installer_layout import InstallerLayout
from package_mbr_recovery import set_fixture_identity
from rescue_text import load_catalog, output_name
from setup_toolchain import sha256
from state_records import encode as encode_state
from test_dos_countdown import compare
from test_fat_format_plan import LANGUAGES
from test_fat_format_write import FAT16, FAT32, check_filesystem, formatted_fat16, formatted_fat32
from test_install_plan import END, HIDE_SHARED, START, SYSTEMS
from test_installer import BACKUP, CD, DISK, STATE_A, STATE_B, assign, boot, package


def entries(disk, order):
    """Independent expected slots, visible types and generation-2 IDs."""
    return [dict(install_id=(2 << 32) | (slot << 16) | os, slot=slot, start=START[slot],
                 sectors=END[slot] - START[slot] + 1, type=6 if disk.bits[slot - 1] == 16 else 11)
            for slot, os in order]


def record(disk, binding, order):
    profiles = [dict(e, id=i, name=SYSTEMS[s-1])
                for e, (i, s) in zip(entries(disk, order), order, strict=True)]
    return encode(**binding, profiles=profiles, generation=2)


def reference(bits, slot):
    """Independent BPBs and write order for the unchanged 8 GB extents."""
    first = START[slot]
    size = {16: (193, 193, 255), 32: (3075, 3075, 4079)}[bits][slot-1]
    if bits == 16:
        root = first + 1 + 2 * size
        offsets = (1, 9, 1 + size, 0)  # The zero sector at +9 is never written.
        template = FAT16
    else:
        root = first + 32 + 2 * size
        offsets = (1, 2, 7, 8, 32, 32 + size, 6, 0)
        template = FAT32
    return replace(template, slot=slot, start=first, length=END[slot] - first + 1, root=root,
                   first_unowned=root + (32 if bits == 16 else 8), order=tuple(first + n for n in offsets))


def prepare(case, work, disk, slot, host_tools):
    """Prepare a fresh single-entry plan. Check every sector against an independent image."""
    ref = reference(disk.bits[slot-1], slot)
    os = 1 if ref.bits == 16 else 2
    order = [(slot, os)]
    size, base, binding, files = fixture(disk)

    def state(generation, phase):
        return encode_state(**binding, generation=generation,
                            installations=[dict(entries(disk, order)[0], phase=phase)])

    base[files[1] * SECTOR] = record(disk, binding, order)
    base[STATE_B * SECTOR] = state(2, 1)
    raw, target = work / 'prep.raw', work / 'prep.vdi'
    write_fixture(raw, size, base)
    subprocess.run(['qemu-img', 'convert', '-f', 'raw', '-O', 'vdi', raw, target], check=True)
    set_fixture_identity(target, disk.uuids[0], size // SECTOR, heads=255)
    writes = {STATE_A: state(3, 7)}
    fat = (formatted_fat16 if ref.bits == 16 else formatted_fat32)(ref, DISK_ID)
    writes.update({lba: data for lba, data in fat.items() if any(data)})
    for _, lba, pos, orig, hidden in HIDE_SHARED:
        table = bytearray(base[lba * SECTOR])
        if table[pos] != orig:
            raise ValueError('Unexpected shared partition type')
        table[pos] = hidden
        writes[lba] = bytes(table)
    if slot != 1:
        mbr = bytearray(base[0])
        mbr[446], mbr[450] = 0, mbr[450] | 0x10
        off = 446 + (slot - 1) * 16
        mbr[off], mbr[off + 4] = 0x80, mbr[off + 4] & ~0x10
        writes[0] = bytes(mbr)
    writes[STATE_B] = state(4, 2)
    with case('de', f'prepare P{slot}', target, writes=tuple(writes), minimum_reads=ref.length) as page:
        page(None, 'PLAN FOUND')
        rows = page('f', 'PREP CONFIRM')
        if (rows[4][47:].split() != [f'P{slot}', *SYSTEMS[os-1].split(), f'FAT{ref.bits}']
                or rows[8][36:].split() != ['0', '/', str(len(writes) - 2)]):
            raise ValueError('Unexpected target or number of format steps')
        for digit in '52424931':
            page(digit, 'DRAFT DIGIT')
        page(None, 'PREP READY')
        page('ret', 'PREP CHECK')
        page(None, 'SPAN')
        page(None, 'RECHECK', timeout=900)
        page(None, 'PREPARED', timeout=120)
    base.update({lba * SECTOR: data for lba, data in writes.items()})
    write_fixture(raw, size, base)
    compare(target, raw)
    with case('en', f'cold P{slot}', target) as page:
        rows = page(None, 'PREPARED', load_catalog('en')['WZ_PREP_DONE'])
        if rows[10][:40].split() != ['1', f'P{slot}', *SYSTEMS[os-1].split()]:
            raise ValueError('First target changed after preparation')
    compare(target, raw)
    if host_tools:
        check_filesystem(work, target, ref)


def campaign(options, disk, binaries):
    out = ROOT / 'build' / ('installer' + disk.suffix)
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        kit, shipped, raw, extents = package(work, binaries, disk)
        size, _, binding, files = fixture(disk)
        original = {p: sha256(p) for p in shipped.rglob('*') if p.is_file()}

        def case(lang, name, target, **kwargs):
            return boot(options.qemu, options.bios, work, shipped / LANGUAGES[lang] / CD, target,
                        binaries[lang][1], name, None, backup=shipped / BACKUP, serials=disk.serials, **kwargs)

        # A stock table with the right serials must still be rejected before selection.
        wrong = work / 'other.raw'
        write_fixture(wrong, size, fixture()[1])
        with case('en', 'different layout', wrong) as page:
            page(None, 'BLOCKED', load_catalog('en')['IP_LAYOUT'])

        for slot in options.prepare:
            prepare(case, work, disk, slot, options.host_tools)

        target, expected = work / 'draft.vdi', work / 'expected.raw'
        for slots in permutations((1, 2, 3)):
            order = [(i, 1 if disk.bits[i-1] == 16 else 2) for i in slots]
            shutil.copyfile(shipped / DISK, target)
            with case('de', f'save {slots}', target, writes=(files[1],)) as page:
                rows = page(None, 'SLOTS')
                for i, os in order:
                    if rows[6 + 2*i][13:19].strip() != f'FAT{disk.bits[i-1]}':
                        raise ValueError('Wrong FAT on the inventory page')
                    if os == 2:
                        page(str(i), 'CHOOSE')
                        page('1', 'CHOOSE', load_catalog('de')['IP_DOS_FAT'])
                        page('esc', 'SLOTS')
                    assign(page, i, os)
                for i, os in order:
                    rows = page('ret', 'REVIEW', SYSTEMS[os-1])
                    if rows[4][52:54] != f'P{i}':
                        raise ValueError('Unexpected target order')
                page('ret', 'RESTORE')
                page('r', 'VERIFIED')
                page('s', 'DRAFT CONFIRM', 'RBCFG.B')
                for digit in '52424931':
                    page(digit, 'DRAFT DIGIT')
                page(None, 'DRAFT READY')
                page('ret', 'DRAFT SAVED', timeout=120)
            write_fixture(expected, size, {**extents, files[1]*SECTOR: record(disk, binding, order)})
            compare(target, expected)
            with case('en', f'load {slots}', target) as page:
                page(None, 'SLOTS')
                rows = page('l', 'SLOTS', load_catalog('en')['WZ_DRAFT_LOADED'])
                for n, (i, os) in enumerate(order, 1):
                    row = rows[6 + 2*i]
                    if row[33:55].strip() != SYSTEMS[os-1] or row[62] != str(n):
                        raise ValueError('Lost installation identity or position')
        if any(sha256(p) != digest for p, digest in original.items()):
            raise ValueError('Shipped media changed')
        compare(shipped / DISK, raw)
        compare(shipped / BACKUP, raw)
        kit.replace(out / kit.name)
        print(kit.name, sha256(out / kit.name))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fat', type=int, nargs=3, choices=(16, 32), required=True, metavar=('P1', 'P2', 'P3'))
    parser.add_argument('--prepare', type=int, nargs='+', choices=(1, 2, 3), default=[])
    parser.add_argument('--host-tools', action='store_true')
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    options = parser.parse_args()
    disk = InstallerLayout(tuple(options.fat))
    if not disk.suffix:
        parser.error('The reference layout is covered by tools/test_installer.py')
    binaries = {}
    for lang in LANGUAGES:
        manifest = build(language=lang, installer_disk=disk)
        directory = ROOT / 'build' / (output_name('rescue', lang) + disk.suffix)
        binaries[lang] = directory, dict(binary=(directory / 'installer.bin').read_bytes(),
                                         memory=manifest['memory']['installer'])
    campaign(options, disk, binaries)


if __name__ == '__main__':
    main()
