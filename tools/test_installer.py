"""Boot the shipped setup CDs, inspect VGA pages and check exact read-only HDD traffic."""
import argparse
from collections import Counter
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from build_hdd import ROOT, SECTOR, layout, write_fixture
from build_rescue_iso import package as bootable_cd
from install_reference import initial_mbr
from package_mbr_recovery import set_fixture_identity
from rescue_text import load_catalog
from setup_toolchain import sha256
from test_dos_countdown import compare
from test_fat_format_plan import GEOMETRY, LANGUAGES, builds
from test_install_media import write_kit
from test_install_plan import END, START, SYSTEMS, TABLES, HIDE_P1, HIDE_SHARED, SHOW_P2, SHOW_P3
from test_menu import Qmp, screen_rows, wait_marker
from test_rescue import check_memory, trace_reads

KIT, DISK, CD = 'RetroBoot-Installer.zip', 'RetroBoot-Setup.vdi', 'RetroBoot.iso'
# Independent counts from the reference BPBs: reserved + two FATs + root.
METADATA = {1: 1 + 2 * 193 + 32, 2: 32 + 2 * 3075 + 8, 3: 32 + 2 * 4079 + 8}


def package(work, builds_by_lang):
    size, _, extents = layout(True)
    extents[0] = initial_mbr(extents[0])
    raw, disk = work / 'clean.raw', work / DISK
    write_fixture(raw, size, extents)
    subprocess.run(['qemu-img', 'convert', '-f', 'raw', '-O', 'vdi', raw, disk], check=True)
    set_fixture_identity(disk, '52425101-d413-4b6c-a351-000011111111', size // SECTOR, heads=255)
    members = {
        DISK: disk.read_bytes(),
        'README.md': (ROOT / 'docs/Installer.md').read_bytes(),
    }
    # Keep both guides' relative links intact in the extracted kit.
    for name in (
        'Installer-VirtualBox.md', 'images/RetroBoot-Setup.png',
        'images/installer/01-scan.png', 'images/installer/02-slots.png',
        'images/installer/03-select-system.png', 'images/installer/04-order.png',
        'images/installer/05-win95-p2.png', 'images/installer/06-dos-p1.png',
        'images/installer/07-win98-p3.png', 'images/installer/08-shared-drives.png',
        'images/installer/09-verified.png', 'images/installer/10-exit.png',
    ):
        members[name] = (ROOT / 'docs' / name).read_bytes()
    for lang, folder in LANGUAGES.items():
        image = (builds_by_lang[lang][0] / 'installer.img').read_bytes()
        settings = dict(volume_id='RB_SETUP_' + lang.upper(), application='RETROBOOT SETUP',
                        image_path='/SETUP.IMG;1', readme_text=b'RetroBoot setup preview. Read only.\r\n')
        iso = bootable_cd(image, **settings)
        if iso != bootable_cd(image, **settings):
            raise ValueError('Installer ISO did not reproduce')
        members[f'{folder}/{CD}'] = iso
    kit, shipped = write_kit(work, KIT, members)
    return kit, shipped, raw, extents


def scan(slots=(1, 2, 3), occupied=None):
    reads = []
    for slot in slots:
        first = START[slot]
        last = (occupied or {}).get(slot, first + METADATA[slot] - 1)
        reads.extend(TABLES)
        reads.extend(range(first, last + 1))
    return reads + TABLES


@contextmanager
def boot(exe, bios, work, medium, disk, build, name, reads, rom=None):
    log, trace, vga, ram = (work / n for n in ('debug.log', 'io.trace', 'vga.bin', 'ram.bin'))
    for path in (log, trace):
        path.unlink(missing_ok=True)
    args = [exe, '-L', bios.parent, '-bios', bios, '-machine', 'pc-i440fx-8.2,accel=tcg',
            '-cpu', '486', '-m', '16', '-nodefaults', '-vga', 'std', '-display', 'none',
            '-boot', 'order=d,strict=on', '-serial', 'none', '-monitor', 'none', '-nic', 'none',
            '-no-reboot', '-qmp', 'stdio', '-global', 'isa-debugcon.iobase=0xe9', '-debugcon', f'file:{log}',
            '-trace', f'events={work / "events.txt"},file={trace}',
            '-drive', f'file={medium},if=none,id=cd,media=cdrom,format=raw,readonly=on',
            '-device', 'ide-cd,drive=cd,bus=ide.1,unit=0']
    if disk:
        c, h, s = GEOMETRY
        args += ['-drive', f'file={disk},format={disk.suffix[1:]},if=none,id=target',
                 '-device', 'ide-hd,drive=target,bus=ide.0,unit=0,cyls=10,heads=16,secs=63,'
                            f'lcyls={c},lheads={h},lsecs={s}']
    if rom:
        args += ['-option-rom', rom]
    with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1) as proc:
        try:
            q, visits = Qmp(proc), Counter()

            def page(key, state, *expected):
                if key:
                    q.call('send-key', {'keys': [{'type': 'qcode', 'data': key}], 'hold-time': 20})
                visits[state] += 1
                wait_marker(proc, log, 'RB INSTALLER ' + state + '\n', timeout=45,
                            occurrence=visits[state], encoding='cp437')
                q.call('pmemsave', {'val': 0xb8000, 'size': 4000, 'filename': str(vga)})
                rows = screen_rows(vga.read_bytes())
                for item in expected:
                    if not any(item in row for row in rows):
                        raise ValueError(f'{name} {state}: missing {item!r}\n' + '\n'.join(rows))
                return rows

            yield page
            page('esc', 'END')
            q.call('stop')
            q.call('pmemsave', {'val': 0x10000, 'size': 65536, 'filename': str(ram)})
            check_memory(ram.read_bytes(), build['binary'], build['memory'], zero_bss=False)
            devices = {d['device']: d['inserted'] for d in q.call('query-block') if 'inserted' in d}
            if not devices['cd']['ro'] or (disk and devices['target']['ro']):
                raise ValueError('Expected a read-only CD and a writable test HDD')
            q.call('quit')
            if proc.wait(timeout=5):
                raise ValueError('Unexpected QEMU exit')
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
    events = trace.read_text()
    if trace_reads(events) != reads or 'ide_sector_write' in events or 'blk_co_pwritev' in events:
        raise ValueError(name + ': unexpected disk I/O')
    print(f'{name}: {len(reads)} sectors read, zero guest writes', flush=True)


def assign(page, slot, system):
    page(str(slot), 'CHOOSE', *SYSTEMS)
    return page(str(system), 'SLOTS', SYSTEMS[system - 1])


def reverse(rows):
    return [(slot, lba, offset, new, old) for slot, lba, offset, old, new in rows]


def review(page, ui, target, changes, key='ret'):
    if target:
        slot, system = target
        rows = page(key, 'REVIEW', ui['WZ_ISOLATE'], ui['WZ_NEXT'])
        if (rows[4][13:32].strip() != SYSTEMS[system - 1] or rows[4][52:54] != f'P{slot}'
                or rows[6][36:].strip() != f'0x{START[slot]:08X} - 0x{END[slot]:08X}'
                or rows[7][36:].strip() != f'0x{START[slot]:08X} - 0x{START[slot]+METADATA[slot]-1:08X}'):
            raise ValueError('Wrong OS, slot or FAT range in the review')
    else:
        rows = page(key, 'RESTORE', ui['WZ_SHARES'], ui['WZ_LAST'], ui['WZ_FINAL_KEYS'])
    expected = [f'{slot} 0x{lba:08X} 0x{pos:04X} 0x{old:02X} -> 0x{new:02X}'
                for slot, lba, pos, old, new in changes]
    actual = [' '.join(row.split()) for row in rows[13:21] if row.strip()]
    if actual != (expected or [ui['WZ_SAME']]):
        raise ValueError(f'Unexpected visibility preview {actual} != {expected}')


def campaign(exe, bios, work, shipped, raw, extents, lang, build):
    ui, cd, disk = load_catalog(lang), shipped / LANGUAGES[lang] / CD, shipped / DISK

    def case(name, reads, source=disk, rom=None):
        return boot(exe, bios, work, cd, source, build, lang + ' ' + name, reads, rom)

    def alter(lba, offset, value):
        with raw.open('r+b', buffering=0) as f:
            f.seek(lba * SECTOR + offset)
            f.write(bytes([value]))
            os.fsync(f.fileno())

    with case('baseline', scan() * 2) as page:
        page(None, 'SLOTS', ui['WZ_TITLE'], ui['READ_ONLY'], '0x52424931', ui['WZ_LIMIT'])
        page('ret', 'SLOTS', ui['WZ_EMPTY'])
        page('2', 'CHOOSE')
        page('1', 'CHOOSE', ui['IP_DOS_FAT'])
        page('esc', 'SLOTS')
        for slot in (1, 2, 3):
            assign(page, slot, slot)
        review(page, ui, (1, 1), HIDE_SHARED)
        review(page, ui, (2, 2), HIDE_P1 + SHOW_P2)
        review(page, ui, (1, 1), HIDE_SHARED, 'backspace')
        review(page, ui, (2, 2), HIDE_P1 + SHOW_P2)
        review(page, ui, (3, 3), reverse(SHOW_P2) + SHOW_P3)
        review(page, ui, None, reverse(HIDE_SHARED))
        rows = page('r', 'VERIFIED', ui['WZ_DONE'], ui['WZ_BACKUP'])
        for i, os_name in enumerate(SYSTEMS):
            if rows[10 + i * 2].split() != [str(i + 1), f'P{i+1}', *os_name.split()]:
                raise ValueError('Wrong verified sequence')
        page('ret', 'SLOTS', *SYSTEMS)

    # Replace, remove and re-add a profile. Two copies of one release are allowed.
    with case('custom order', scan() + scan((2, 3))) as page:
        page(None, 'SLOTS')
        assign(page, 2, 2)
        assign(page, 3, 3)
        assign(page, 2, 3)
        review(page, ui, (2, 3), HIDE_P1 + SHOW_P2 + HIDE_SHARED)
        page('esc', 'SLOTS')
        page('2', 'CHOOSE')
        page('0', 'SLOTS', ui['WZ_NONE'])
        assign(page, 2, 3)
        review(page, ui, (3, 3), HIDE_P1 + SHOW_P3 + HIDE_SHARED)
        review(page, ui, (2, 3), SHOW_P2 + reverse(SHOW_P3))
        review(page, ui, None, reverse(HIDE_SHARED))
        rows = page('r', 'VERIFIED')
        if 'P3    Windows 98 SE' not in rows[10] or 'P2    Windows 98 SE' not in rows[12] or rows[14].strip():
            raise ValueError('Removal or assignment order lost')

    occupied = {1: START[1] + 9, 2: START[2] + METADATA[2] - 1, 3: START[3]}
    for lba in occupied.values():
        alter(lba, 511, 123)
    with case('occupied FAT and root', scan(occupied=occupied), raw) as page:
        page(None, 'SLOTS', ui['WZ_LOCKED'], *(f'0x{lba:08X}' for lba in occupied.values()))
        for key in '123':
            page(key, 'SLOTS', ui['WZ_OCCUPIED'])
        page('ret', 'SLOTS', ui['WZ_EMPTY'])
    write_fixture(raw, raw.stat().st_size, extents)

    with case('no disk', [], None) as page:
        page(None, 'BLOCKED', ui['FP_DEVICE'])
    if lang != 'en':
        return

    alter(0, 440, 0)
    with case('wrong disk', [0], raw) as page:
        page(None, 'BLOCKED', ui['IP_DISK'])
    write_fixture(raw, raw.stat().st_size, extents)
    for name, lba, reason in [('changed EBR', TABLES[2], 'IP_CHANGED'),
                              ('new root entry', START[1] + METADATA[1] - 1, 'WZ_OCCUPIED')]:
        extra = TABLES if reason == 'IP_CHANGED' else scan((1,))[:-len(TABLES)]
        with case(name, scan() + extra + scan(), raw) as page:
            page(None, 'SLOTS')
            assign(page, 1, 1)
            review(page, ui, (1, 1), HIDE_SHARED)
            review(page, ui, None, reverse(HIDE_SHARED))
            alter(lba, 33, 245)
            page('r', 'BLOCKED', ui[reason])
            alter(lba, 33, 0)
            page('r', 'SLOTS', ui['WZ_NONE'])
            page('ret', 'SLOTS', ui['WZ_EMPTY'])
    # L1 was hidden before setup. Only L3 may reappear after the final step.
    alter(TABLES[1], 450, 0x16)
    with case('CHS and one hidden share', scan(), raw, ROOT / 'build/rescue/int13-1.rom') as page:
        page(None, 'SLOTS', 'BIOS 0x80  CHS')
        assign(page, 1, 2)
        review(page, ui, (1, 2), HIDE_SHARED[1:])
        review(page, ui, None, reverse(HIDE_SHARED[1:]))
        page('esc', 'SLOTS')
    alter(TABLES[3], 450, 0x1b)
    with case('isolated with no changes', scan(), raw) as page:
        page(None, 'SLOTS')
        assign(page, 1, 1)
        review(page, ui, (1, 1), [])
        review(page, ui, None, [])
        page('esc', 'SLOTS')
    write_fixture(raw, raw.stat().st_size, extents)


def run(exe, bios):
    builds_by_lang = builds('installer')
    out = ROOT / 'build/installer'
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        (work / 'events.txt').write_text('ide_sector_read\nide_sector_write\nblk_co_pwritev\n')
        kit, shipped, raw, extents = package(work, builds_by_lang)
        original = {p: sha256(p) for p in shipped.rglob('*') if p.is_file()}
        for lang in LANGUAGES:
            campaign(exe, bios, work, shipped, raw, extents, lang, builds_by_lang[lang][1])
        if any(sha256(p) != h for p, h in original.items()):
            raise ValueError('A shipped file changed')
        compare(shipped / DISK, raw)
        kit.replace(out / KIT)
    print(f'{KIT} {sha256(out / KIT)}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    options = parser.parse_args()
    run(options.qemu, options.bios)
