"""Boot the shipped setup CDs, inspect VGA pages and check bounded HDD traffic."""
import argparse
from collections import Counter
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from build_hdd import ROOT, SECTOR, write_fixture
from build_inputs import check_build_inputs
from build_rescue_iso import BLOCK, inspect_iso, package as bootable_cd
from config_records import encode, seal
from installer_draft import SERIALS, fixture
from installer_hdd import FAT3_SOURCE, RESCAN_SOURCE, RUN3_SOURCE, THIRD_SOURCE, TRIO_SOURCE
from installer_layout import DEFAULT_LAYOUT
from installer_identity import Inventory, draft_record, plan_record
from installer_profiles import catalog_id, preview
from rescue_text import load_catalog
from setup_toolchain import sha256
from state_records import encode as encode_state
from test_dos_countdown import compare
from test_fat_format_plan import GEOMETRY, LANGUAGES, builds
from test_fat_format_review import MODEL, enrolled_vdis, paired_floppy
from test_fat_format_write import check_io
from test_hdd import check_c_status
from test_install_media import write_kit
from test_install_plan import END, START, SYSTEMS, TABLES, HIDE_P1, HIDE_SHARED, SHOW_P2, SHOW_P3
from test_menu import Qmp, screen_rows, wait_marker
from test_rescue import check_memory, trace_reads
from test_t17 import boot as rescue_boot

KIT, DISK, CD = 'RetroBoot-Installer.zip', 'RetroBoot-Setup.vdi', 'RetroBoot.iso'
BACKUP = 'RetroBoot-Backup.vdi'
ORIGINAL = 'RetroBoot-Original.mbr'
STATE_A, STATE_B = 11518961, 11518965
# Independent counts from the reference BPBs: reserved + two FATs + root.
METADATA = {1: 1 + 2 * 193 + 32, 2: 32 + 2 * 3075 + 8, 3: 32 + 2 * 4079 + 8}


def original_mbr(raw, members):
    """Capture LBA 0 before Setup. Verify both packaged guest disks, not their VDI headers."""
    with raw.open('rb') as source:
        original = source.read(SECTOR)
    if len(original) != SECTOR or original[510:] != b'\x55\xaa':
        raise ValueError('Missing original MBR')
    with tempfile.TemporaryDirectory(dir=raw.parent) as tmp:
        for name in (DISK, BACKUP):
            image = Path(tmp) / name
            sector = image.with_suffix('.mbr')
            image.write_bytes(members[name])
            subprocess.run(['qemu-img', 'dd', '-f', 'vdi', '-O', 'raw', f'if={image}', f'of={sector}',
                            f'bs={SECTOR}', 'count=1'], check=True)
            if sector.read_bytes() != original:
                raise ValueError(f'{name} differs from the original MBR')
    return original


def package(work, builds_by_lang, disk_layout=DEFAULT_LAYOUT, *, user_profiles=None):
    size, extents, _, _ = fixture(disk_layout)
    raw, disk = work / 'clean.raw', work / 'base.vdi'
    write_fixture(raw, size, extents)
    subprocess.run(['qemu-img', 'convert', '-f', 'raw', '-O', 'vdi', raw, disk], check=True)
    members = enrolled_vdis(work, disk, size // SECTOR, (DISK, BACKUP), disk_layout.uuids, disk_layout.serials)
    members[ORIGINAL] = original_mbr(raw, members)
    if disk_layout.suffix:
        members['README.md'] = (ROOT / 'docs/InstallerLayouts.md').read_bytes()
        members['layout.json'] = (json.dumps(disk_layout.plan(), indent=2) + '\n').encode('utf-8')
    else:
        members['README.md'] = (ROOT / 'docs/Installer.md').read_bytes()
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
    catalog = None
    if user_profiles is not None:
        catalog = catalog_id(user_profiles)
        members['PROFILES.TXT'] = (preview(user_profiles, disk_layout) + '\n').replace('\n', '\r\n').encode('cp437')
    for lang, folder in LANGUAGES.items():
        directory = builds_by_lang[lang][0]
        manifest = json.loads((directory / 'manifest.json').read_bytes())
        if manifest.get('installer_catalog') != catalog:
            raise ValueError('Installer CD and profile catalog differ')
        if catalog:
            check_build_inputs(manifest, ROOT)
            if sha256(directory / 'installer.img') != manifest['artifacts']['installer.img']['sha256']:
                raise ValueError('Installer image changed after build')
        if manifest['installer_fat'] != list(disk_layout.bits) or manifest['ui']['language'] != lang:
            raise ValueError('Installer CD and disk layout differ')
        image = paired_floppy((directory / 'installer.img').read_bytes(), disk_layout.serials, size // SECTOR)
        settings = dict(volume_id='RB_SETUP_' + lang.upper(), application='RETROBOOT SETUP',
                        image_path='/SETUP.IMG;1', readme_text=(
                            b'RetroBoot. Enter: plan. F1: switch to third. F2: two-system HDD menu. F3: second Setup. '
                            b'F4: second FAT and handoff. F5: first Setup. F6: single-system HDD startup. '
                            b'F7: switch to second. F8: read-only rescue. F9: third FAT and handoff. F10: third Setup. '
                            b'3: three-system HDD menu. R: read-only rescan.\r\n'))
        iso = bootable_cd(image, **settings)
        if iso != bootable_cd(image, **settings):
            raise ValueError('Installer ISO did not reproduce')
        members[f'{folder}/{CD}'] = iso
    name = KIT.removesuffix('.zip') + disk_layout.suffix + ('-user.zip' if catalog else '.zip')
    kit, shipped = write_kit(work, name, members)
    return kit, shipped, raw, extents


def scan(slots=(1, 2, 3), occupied=None):
    reads = []
    for slot in slots:
        first = START[slot]
        last = (occupied or {}).get(slot, first + METADATA[slot] - 1)
        reads.extend(TABLES)
        reads.extend(range(first, last + 1))
    return reads + TABLES


def inventory(occupied=None):
    return scan(occupied=occupied) + [STATE_A, STATE_B]


@contextmanager
def boot(exe, bios, work, medium, disk, build, name, reads, rom=None, *,
         backup=None, serials=SERIALS, totals=None, writes=(), fault=None, cut=False, minimum_reads=0,
         slave=None, restart=False, guest=None, trial=False, deploy=False, switch=False, second=False,
         follow=False, pair=False, third=False, fat3=False, run3=False, trio=False, rescan=False):
    log, trace, vga, ram = (work / n for n in ('debug.log', 'io.trace', 'vga.bin', 'ram.bin'))
    for path in (log, trace):
        path.unlink(missing_ok=True)
    # A full check can read over 20 million sectors. Use per-device counters
    # instead of recording a trace line for every sector of the large scans.
    events = 'ide_sector_write\nblk_co_pwritev\n'
    if writes:
        events += 'ide_bus_exec_cmd\n'
    if reads is not None:
        events += 'ide_sector_read\n'
    (work / 'events.txt').write_text(events)
    if fault:
        config = work / 'draft-fault.conf'
        event = 'write_aio' if fault == 'write' else 'flush_to_disk'
        config.write_text(f'[inject-error]\nevent = "{event}"\niotype = "{fault}"\nerrno = "5"\nonce = "on"\n'
                          + (f'sector = "{writes[-1]}"\n' if fault == 'write' else ''))
    hdd = medium is None
    args = [exe, '-L', bios.parent, '-bios', bios, '-machine', 'pc-i440fx-8.2,accel=tcg',
            '-cpu', '486', '-m', '16', '-nodefaults', '-vga', 'std', '-display', 'none',
            '-boot', 'order=c,strict=on' if hdd else 'order=d,strict=on',
            '-serial', 'none', '-monitor', 'none', '-nic', 'none',
            '-no-reboot', '-qmp', 'stdio', '-global', 'isa-debugcon.iobase=0xe9', '-debugcon', f'file:{log}',
            '-trace', f'events={work / "events.txt"},file={trace}']
    if not hdd:
        args += ['-drive', f'file={medium},if=none,id=cd,media=cdrom,format=raw,readonly=on',
                 '-device', f'ide-cd,drive=cd,bus=ide.1,unit={int(backup is not None)}']
    for channel, path, node in ((0, disk, 'target'), (1, backup, 'backup')):
        if path is None:
            continue
        c, h, s = GEOMETRY
        source = f'blkdebug:{config}:{path}' if fault and channel == 0 else path
        args += ['-drive', f'file={source},format={path.suffix[1:]},if=none,id={node}',
                 '-device', f'ide-hd,drive={node},bus=ide.{channel},unit=0,cyls=10,heads=16,secs=63,'
                            f'lcyls={c},lheads={h},lsecs={s},model={MODEL},serial={serials[channel]}']
    if rom:
        args += ['-option-rom', rom]
    if slave:
        args += ['-drive', f'file={slave},format=vdi,if=none,id=slave',
                 '-device', 'ide-hd,drive=slave,bus=ide.0,unit=1']
    with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1) as proc:
        try:
            q, visits = Qmp(proc), Counter()
            if not hdd:
                wait_marker(proc, log, '\nRB CD READY\n', encoding='cp437')
                for drive in q.call('query-blockstats'):
                    if drive.get('device') in ('target', 'backup'):
                        if drive['stats']['rd_operations'] or drive['stats']['wr_operations']:
                            raise ValueError(name + ': disk accessed before CD selection')
                selection = ('r' if rescan else '3' if trio else 'f9' if fat3 else 'f10' if run3 else 'f1' if third else
                             'f2' if pair else 'f3' if follow else 'f4' if second else 'f7' if switch else
                             'f6' if deploy else 'f5' if restart else 'ret')
                q.call('send-key', {'keys': [{'type': 'qcode', 'data': selection}], 'hold-time': 20})

            def page(key, state, *expected, timeout=45):
                if key:
                    q.call('send-key', {'keys': [{'type': 'qcode', 'data': key}], 'hold-time': 20})
                if state is None:
                    return
                visits[state] += 1
                wait_marker(proc, log, 'RB INSTALLER ' + state + '\n', timeout=max(120, timeout) if deploy or pair or third or fat3 or run3 or trio else timeout,
                            occurrence=visits[state], encoding='cp437')
                q.call('pmemsave', {'val': 0xb8000, 'size': 4000, 'filename': str(vga)})
                rows = screen_rows(vga.read_bytes())
                for item in expected:
                    if not any(item in row for row in rows):
                        raise ValueError(f'{name} {state}: missing {item!r}\n' + '\n'.join(rows))
                return rows

            yield page
            transfer = 'RB INSTALLER TRIAL BOOT' if trial else 'RB INSTALLER RESTART BOOT'
            if hdd:
                transfer = 'RB INSTALLER HDD BOOT'
            if guest:
                data = wait_marker(proc, log, guest + '\n', encoding='cp437')
                if transfer + '\n' not in data.split(guest)[0]:
                    raise ValueError('Missing checked transfer before guest')
            elif not cut and not hdd:
                page('esc', 'END')
            q.call('stop')
            if rescan or restart or hdd or deploy or switch or second or follow or pair or third or fat3 or run3 or trio:
                transfers = [s for s in log.read_text(encoding='cp437').splitlines()
                             if s in ('RB INSTALLER RESTART BOOT', 'RB INSTALLER TRIAL BOOT', 'RB INSTALLER HDD BOOT')]
                if transfers != ([transfer] if guest else []):
                    raise ValueError('Unexpected Setup or verification boot')
            if not guest or guest == 'RB HANDOFF PASS':  # FreeDOS takes over conventional memory.
                q.call('pmemsave', {'val': 0x10000, 'size': 65536, 'filename': str(ram)})
                if hdd:
                    # The normal HDD bootstrap does not poison free RAM as the CD does.
                    check_c_status(log.read_text(encoding='cp437'), 'EDD')
                    data = ram.read_bytes()
                    guard = build['memory']['header']['stack_low']
                    if not data.startswith(build['binary']) or data[guard:guard + 2] != b'\x5a\xa5':
                        raise ValueError('HDD stage or stack guard changed')
                else:
                    check_memory(ram.read_bytes(), build['binary'], build['memory'], zero_bss=False)
            devices = {d['device']: d['inserted'] for d in q.call('query-block') if 'inserted' in d}
            if ((not hdd and not devices['cd']['ro'])
                    or any(devices[n]['ro'] for n in ('target', 'backup') if n in devices)):
                raise ValueError('Expected a read-only CD and writable test HDDs')
            stats = {d['device']: d['stats'] for d in q.call('query-blockstats')}
            if writes:
                check_io(writes, failed_write=fault == 'write', failed_flush=fault == 'flush')(
                    trace.read_text(), {'rb': stats['target'], 'recovery': stats.get('backup', {})})
            if any(s['wr_bytes'] for n, s in stats.items() if n != 'target' or not writes):
                raise ValueError(name + ': unexpected write')
            counts = tuple(stats.get(n, {}).get('rd_bytes', 0) // SECTOR for n in ('target', 'backup'))
            if (min(counts) if backup else counts[0]) < minimum_reads:
                raise ValueError(f'{name}: incomplete scan on target or backup: {counts}')
            if totals is not None and counts != totals:
                raise ValueError(f'{name}: physical sectors read {counts}, expected {totals}')
            q.call('quit')
            if proc.wait(timeout=5):
                raise ValueError('Unexpected QEMU exit')
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
    events = trace.read_text()
    if not writes and ('ide_sector_write' in events or 'blk_co_pwritev' in events):
        raise ValueError(name + ': unexpected disk I/O')
    if reads is not None and trace_reads(events) != reads:
        raise ValueError(name + ': unexpected disk read order')
    print(f'{name}: {sum(counts)} sectors read, guest write commands: {len(writes)}', flush=True)


def rescue_case(exe, bios, work, lang, medium, name, disk, mbr, capacity, rescue, *,
                spec=None, reads=None, failure=None):
    """Exercise the shipped CD selector, then the ordinary T17 checks on a writable test HDD."""
    def select(q, proc, log, vga):
        if failure != 'rescue':
            wait_marker(proc, log, '\nRB CD READY\n', encoding='cp437')
            q.call('pmemsave', {'val': 0xb8000, 'size': 4000, 'filename': str(vga)})
            rows, ui = screen_rows(vga.read_bytes()), load_catalog(lang)
            if any(ui['WZ_BOOT_' + key] not in rows[row] for row, key in
                   [(3, 'MENU'), (5, 'FIRST'), (6, 'SECOND'), (7, 'THIRD'), (9, 'HDD'), (10, 'RESCUE')]):
                raise ValueError('Missing CD boot menu')
            selection = {'installer': 'ret', 'restart': 'f5', 'hdd': 'f6', 'switch': 'f7',
                         'target': 'f4', 'follow': 'f3', 'pair': 'f2', 'third': 'f1',
                         'fat3': 'f9', 'run3': 'f10', 'trio': '3', 'rescan': 'r', None: 'f8'}
            for key in ('0', '1', 'h', 'esc', 'x', selection[failure]):
                q.call('send-key', {'keys': [{'type': 'qcode', 'data': key}], 'hold-time': 20})
        if failure:
            data = wait_marker(proc, log, 'RB RESCUE LOAD ERROR\n', encoding='cp437')
            if (('RB CD READY' in data) != (failure != 'rescue')
                    or 'RB RESCUE READY' in data or 'RB INSTALLER' in data):
                raise ValueError('CD did not stop at the expected load error')
            return False
        wait_marker(proc, log, 'RB RESCUE READY', encoding='cp437')
        ram = work / 'rescue.ram'
        q.call('pmemsave', {'val': 0x10000, 'size': 65536, 'filename': str(ram)})
        check_memory(ram.read_bytes(), rescue['binary'], rescue['memory'], zero_bss=False)
        return True

    (work / 'events.txt').write_text('ide_sector_read\nide_sector_write\nblk_co_preadv\nblk_co_pwritev\n')
    rescue_boot(exe, bios, work, lang, 'cd', medium, disk, mbr, capacity,
                spec if spec is not None else dict(entries=7, ebrs=3),
                reads if reads is not None else [*TABLES, 0], select=select)
    print(f'{lang} CD {name} | {"load stopped" if failure else "F8, F4, Esc, Enter"} | zero writes', flush=True)


def rescue_campaign(exe, bios, work, shipped, raw, lang, installer, rescue, restart, deploy, switch,
                    target_program, follow, pair, third_program, fat3, run3, trio):
    medium = shipped / LANGUAGES[lang] / CD
    with raw.open('rb') as f:
        mbr = f.read(SECTOR)
    capacity = raw.stat().st_size // SECTOR
    disk = work / 'rescue.raw'

    def case(name, target=disk, sector=mbr, cd=medium, **kwargs):
        rescue_case(exe, bios, work, lang, cd, name, target, sector, capacity, rescue, **kwargs)

    case('no HDD', None, spec=dict(status=1), reads=[])
    case('setup VDI', shipped / DISK)
    # Only the tables exist on this sparse disk. No manager, FAT, state or loader.
    with raw.open('rb') as f:
        tables = {}
        for lba in TABLES:
            f.seek(lba * SECTOR)
            tables[lba * SECTOR] = f.read(SECTOR)
    replaced = b'\xcc' * 440 + mbr[440:]
    write_fixture(disk, capacity * SECTOR, {**tables, 0: replaced})
    case('replaced bootstrap', sector=replaced)
    write_fixture(disk, capacity * SECTOR, {**tables, TABLES[1] * SECTOR: bytes(SECTOR)})
    case('erased EBR', spec=dict(layout=2, error_lba=TABLES[1]), reads=[0, TABLES[1], 0])
    write_fixture(disk, capacity * SECTOR, {})
    case('erased MBR', sector=bytes(SECTOR), spec=dict(layout=2, signature=0), reads=[0, 0])

    image = paired_floppy((installer[0] / 'installer.img').read_bytes(), SERIALS, capacity)
    original = medium.read_bytes()
    start = inspect_iso(original, image)['image_lba'] * BLOCK
    damaged = work / 'damaged.iso'
    # The wizard and F5 use enrollment. Rescue must remain independent.
    data = bytearray(original)
    end = start + len(image)
    data[end - SECTOR:end] = bytes(SECTOR)
    damaged.write_bytes(data)
    case('missing CD profile', shipped / DISK, cd=damaged)
    with boot(exe, bios, work, damaged, shipped / DISK, restart, lang + ' F5 missing CD profile',
              None, restart=True, totals=(0, 0)) as page:
        page(None, 'BLOCKED', load_catalog(lang)['WZ_PROFILE'])
    # Flip the last byte of each embedded program independently.
    first = start + 33 * SECTOR
    menu = first + ((len(rescue['binary']) + SECTOR - 1) // SECTOR) * SECTOR
    second = menu + SECTOR
    third = second + ((len(installer[1]['binary']) + SECTOR - 1) // SECTOR) * SECTOR
    fourth = third + ((len(restart['binary']) + SECTOR - 1) // SECTOR) * SECTOR
    fifth = fourth + ((len(deploy['binary']) + SECTOR - 1) // SECTOR) * SECTOR
    sixth = fifth + ((len(switch['binary']) + SECTOR - 1) // SECTOR) * SECTOR
    seventh = sixth + ((len(target_program['binary']) + SECTOR - 1) // SECTOR) * SECTOR
    eighth = seventh + ((len(follow['binary']) + SECTOR - 1) // SECTOR) * SECTOR
    for program, offset, binary in (('installer', second, installer[1]['binary']),
                                    ('restart', third, restart['binary']),
                                    ('hdd', fourth, deploy['binary']),
                                    ('switch', fifth, switch['binary']),
                                    ('target', sixth, target_program['binary']),
                                    ('follow', seventh, follow['binary']),
                                    ('pair', eighth, pair['binary']),
                                    ('third', start + THIRD_SOURCE * SECTOR, third_program['binary']),
                                    ('fat3', start + FAT3_SOURCE * SECTOR, fat3['binary']),
                                    ('run3', start + RUN3_SOURCE * SECTOR, run3['binary']),
                                    ('trio', start + TRIO_SOURCE * SECTOR, trio['binary']),
                                    ('rescan', start + RESCAN_SOURCE * SECTOR,
                                     (installer[0] / 'setup-rescan.bin').read_bytes()),
                                    ('rescue', menu, original[menu:menu + 12]),
                                    ('rescue', first, rescue['binary'])):
        if original[offset:offset + len(binary)] != binary:
            raise ValueError('Embedded CD program differs from the verified build')
        data = bytearray(original)
        data[offset + len(binary) - 1] ^= 1
        damaged.write_bytes(data)
        case('damaged ' + program, cd=damaged, reads=[], failure=program)
        if program != 'rescue':
            case('rescue without ' + program, shipped / DISK, cd=damaged)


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
    check_changes(rows, ui, changes)


def check_changes(rows, ui, changes):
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

    with case('baseline', inventory() + scan()) as page:
        page(None, 'SLOTS', ui['WZ_TITLE'], ui['READ_ONLY'], '0x52424931', ui['WZ_LIMIT'])
        page('ret', 'SLOTS', ui['WZ_EMPTY'])
        # The shipped disk has one FAT16 and two FAT32 targets. Exercise all
        # 21 pairs against independent UI expectations in both languages.
        for slot in (1, 2, 3):
            for system in range(1, len(SYSTEMS) + 1):
                if (system in (1, 5, 6) and slot != 1) or (system == 7 and slot == 1):
                    page(str(slot), 'CHOOSE')
                    page(str(system), 'CHOOSE', ui['IP_ONLY_FAT32' if system == 7 else 'IP_CHS_FAT'])
                    page('esc', 'SLOTS')
                else:
                    rows = assign(page, slot, system)
                    row = rows[6 + 2 * slot]
                    if row[33:55].strip() != SYSTEMS[system - 1] or row[62] != '1':
                        raise ValueError('Wrong OS or order after single assignment')
                    page(str(slot), 'CHOOSE')
                    page('0', 'SLOTS', ui['WZ_NONE'])
        for slot in (1, 2, 3):
            assign(page, slot, slot)
        review(page, ui, (1, 1), HIDE_SHARED)
        review(page, ui, (2, 2), HIDE_P1 + SHOW_P2)
        review(page, ui, (1, 1), HIDE_SHARED, 'backspace')
        review(page, ui, (2, 2), HIDE_P1 + SHOW_P2)
        review(page, ui, (3, 3), reverse(SHOW_P2) + SHOW_P3)
        review(page, ui, None, reverse(HIDE_SHARED))
        rows = page('r', 'VERIFIED', ui['WZ_DONE'], ui['WZ_BACKUP'])
        for i, os_name in enumerate(SYSTEMS[:3]):
            if rows[10 + i * 2].split() != [str(i + 1), f'P{i+1}', *os_name.split()]:
                raise ValueError('Wrong verified sequence')
        page('ret', 'SLOTS', *SYSTEMS[:3])

    # Replace, remove and re-add a profile. Two copies of one release are allowed.
    with case('custom order', inventory() + scan((2, 3))) as page:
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
    with case('occupied FAT and root', inventory(occupied), raw) as page:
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
        with case(name, inventory() + extra + inventory(), raw) as page:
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
    with case('CHS and one hidden share', inventory(), raw, ROOT / 'build/rescue/int13-1.rom') as page:
        page(None, 'SLOTS', 'BIOS 0x80  CHS')
        assign(page, 1, 2)
        review(page, ui, (1, 2), HIDE_SHARED[1:])
        review(page, ui, None, reverse(HIDE_SHARED[1:]))
        page('esc', 'SLOTS')
    alter(TABLES[3], 450, 0x1b)
    with case('isolated with no changes', inventory(), raw) as page:
        page(None, 'SLOTS')
        assign(page, 1, 1)
        review(page, ui, (1, 1), [])
        review(page, ui, None, [])
        page('esc', 'SLOTS')
    write_fixture(raw, raw.stat().st_size, extents)


def pair_campaign(exe, bios, work, shipped, raw, extents, lang, build, full):
    ui = load_catalog(lang)
    cd, disk, copy = shipped / LANGUAGES[lang] / CD, shipped / DISK, shipped / BACKUP

    @contextmanager
    def case(name, extra, slots=(1,), target=disk, backup=copy, serials=SERIALS, rom=None):
        # Initial inventory, R, then a fresh scan on B. Extra counts include
        # the two independent ATA reads of each table and GPT location.
        n = len(inventory()) + 2 * len(scan(sorted(slots)))
        counts = None if extra is None else (n + extra[0], extra[1])
        with boot(exe, bios, work, cd, target, build, lang + ' ' + name, None, rom,
                  backup=backup, serials=serials, totals=counts) as page:
            page(None, 'SLOTS')
            for slot in slots:
                assign(page, slot, slot)
            for _ in slots:
                page('ret', 'REVIEW')
            page('ret', 'RESTORE')
            page('r', 'VERIFIED', ui['WZ_PAIR_KEYS'])
            yield page

    def change(lba, value):
        with raw.open('r+b', buffering=0) as image:
            image.seek(lba * SECTOR + 511)
            image.write(bytes([value]))
            os.fsync(image.fileno())

    if lang == 'de':
        with case('no separate backup', (0, 0), backup=None) as page:
            page('b', 'BLOCKED', ui['FR_COPY_BAD'], ui['WZ_IDE_DISKS'], ui['WZ_IDE_CD'])
        # The plan starts with P2 despite P1 appearing first in the table.
        with case('last byte of P2 after review', (6 + 32, 6), (2, 1, 3), target=raw) as page:
            change(END[2], 1)
            page('b', 'BLOCKED', ui['WZ_USED'], f'0x{END[2]:08X}')
        write_fixture(raw, raw.stat().st_size, extents)
        with case('cancel while reading', None) as page:
            page('b', 'SPAN', ui['WZ_CHECKING'], ui['WZ_CANCEL'])
            page('esc', 'BLOCKED', ui['FR_CANCEL'])
            page('r', 'SLOTS', ui['WZ_NONE'])
            page('ret', 'SLOTS', ui['WZ_EMPTY'])
        return

    with case('swapped disks', (0, 0), serials=SERIALS[::-1]) as page:
        page('b', 'BLOCKED', ui['FR_SOURCE_BAD'])
    with case('duplicate serial', (0, 0), serials=(SERIALS[0], SERIALS[0])) as page:
        page('b', 'BLOCKED', ui['FR_COPY_BAD'])
    with case('CHS preview only', (0, 0), rom=ROOT / 'build/rescue/int13-1.rom') as page:
        page('b', 'BLOCKED', ui['WZ_PAIR_BIOS'])
    with case('stale backup EBR', (3, 3), backup=raw) as page:
        change(TABLES[2], 0)
        page('b', 'BLOCKED', ui['FR_DIFFERENT'], f'0x{TABLES[2]:08X}')
    write_fixture(raw, raw.stat().st_size, extents)
    with case('backup GPT area', (6, 6), backup=raw) as page:
        change(raw.stat().st_size // SECTOR - 1, 1)
        page('b', 'BLOCKED', ui['WZ_FOREIGN'])
    write_fixture(raw, raw.stat().st_size, extents)
    first_data = START[1] + METADATA[1]
    # Six table/header checks, the far boundary, then fourteen 32-sector reads.
    with case('data beyond FAT on backup', (486, 486), backup=raw) as page:
        change(first_data, 1)
        page('b', 'BLOCKED', ui['WZ_COPY_USED'], f'0x{first_data:08X}')
    write_fixture(raw, raw.stat().st_size, extents)

    if full:
        sectors = sum(END[i] - START[i] + 1 for i in full)
        extra = (12 + sectors + len(scan(sorted(full))), 12 + sectors)
        with case('full disk pair', extra, full) as page:
            rows = page('b', 'PAIR VERIFIED', ui['WZ_PAIR_DONE'], ui['WZ_MATCHED'], ui['WZ_SCOPE'],
                        timeout=900 * len(full))
            if [rows[10 + 2*i].split()[1] for i in range(len(full))] != [f'P{i}' for i in full]:
                raise ValueError('Wrong installation order after the full check')
            page('ret', 'SLOTS')


def draft_campaign(exe, bios, work, shipped, builds_by_lang, plan_faults=False):
    size, extents, binding, files = fixture()
    a, b = files[:2]
    if files != (11518953, 11518957, STATE_A, STATE_B):
        raise ValueError('Unexpected physical draft or state sectors')
    disk, backup, expected = work / 'editing.vdi', shipped / BACKUP, work / 'expected.raw'
    shutil.copyfile(shipped / DISK, disk)
    source = work / 'fault.raw'
    dos, trio = [(1, 1)], [(2, 2), (1, 1), (3, 3)]

    def identities(generation, order):
        prev = Inventory().edit(dos) if generation == 3 else Inventory()
        current = prev.edit(order)
        entries = [dict(item.fields(), start=START[item.slot], sectors=END[item.slot] - START[item.slot] + 1,
                        type=6 if item.slot == 1 else 11) for item in current.entries]
        return current.last_id, entries

    def record(generation, order):
        last, entries = identities(generation, order)
        profiles = [dict(e, id=e['slot'], name=SYSTEMS[e['profile_code'] - 1]) for e in entries]
        return draft_record(**binding, profiles=profiles, last_id=last, generation=generation)

    def planned(generation, order, phase=1):
        _, entries = identities(generation, order)
        return plan_record(**binding, installations=[dict(e, phase=phase) for e in entries],
                           generation=2, draft_generation=generation)

    def sample(path, *changes):
        blocks = extents.copy()
        for lba, data in changes:
            blocks[lba * SECTOR] = data
        write_fixture(path, size, blocks)

    @contextmanager
    def case(name, lang='en', target=disk, copy=backup, *, editing=True, **options):
        ui = load_catalog(lang)
        with boot(exe, bios, work, shipped / LANGUAGES[lang] / CD, target, builds_by_lang[lang][1],
                  lang + ' draft ' + name, None, backup=copy, **options) as page:
            if editing:
                page(None, 'SLOTS', ui['WZ_NONE'])
            yield page, ui

    def preview(page, order):
        for slot, os in order:
            assign(page, slot, os)
        for _ in order:
            page('ret', 'REVIEW')
        page('ret', 'RESTORE')
        page('r', 'VERIFIED')

    def check_field(rows, ui, digits, ready=False):
        if (rows[22][16:26] != '0x52424931' or rows[22][44:54] != '0x' + digits.ljust(8)
                or rows[24].strip() != ui['WZ_DRAFT_READY' if ready else 'WZ_DRAFT_CANCEL']):
            raise ValueError('Unexpected disk ID, editable digits or confirmation keys')

    def begin_id(page, ui, lba):
        rows = page('s', 'DRAFT CONFIRM', ui['WZ_DRAFT_CONFIRM'], ui['WZ_DRAFT_ID'],
                    ui['WZ_DRAFT_INPUT'], f'0x{lba:08X}', 'RBCFG.A' if lba == a else 'RBCFG.B')
        check_field(rows, ui, '')
        colors = (work / 'vga.bin').read_bytes()[22 * 160 + 1:23 * 160:2]
        if colors[16:26] != bytes([0x17] * 2 + [0x1e] * 8):
            raise ValueError('Only the eight ID digits should be highlighted')

    def enter_id(page, ui, lba):
        begin_id(page, ui, lba)
        for digit in '52424931':
            page(digit, 'DRAFT DIGIT')
        check_field(page(None, 'DRAFT READY'), ui, '52424931', ready=True)

    def confirm(page, ui, lba, blocked=None):
        enter_id(page, ui, lba)
        if blocked:
            page('ret', 'BLOCKED', ui[blocked])
        else:
            return page('ret', 'DRAFT SAVED', ui['WZ_DRAFT_SAVED'])

    def load(page, ui, order, message='WZ_DRAFT_LOADED'):
        rows = page('l', 'SLOTS', ui[message])
        for n, (slot, os) in enumerate(order, 1):
            row = rows[6 + 2*slot]
            if row[33:55].strip() != SYSTEMS[os - 1] or row[62].strip() != str(n):
                raise ValueError('Draft OS or installation order lost')

    # One edition on every compatible primary, with P1 installed last.
    repeated = [(3, 2), (2, 2), (1, 2)]
    repeated_disk = work / 'repeated.vdi'
    shutil.copyfile(shipped / DISK, repeated_disk)
    with case('same OS three times', 'de', target=repeated_disk, writes=(b,)) as (page, ui):
        preview(page, repeated)
        confirm(page, ui, b)
    sample(expected, (b, record(2, repeated)))
    compare(repeated_disk, expected)
    with case('same OS cold load', target=repeated_disk) as (page, ui):
        load(page, ui, repeated)

    with case('first save after correction', 'de', writes=(b,)) as (page, ui):
        page('l', 'SLOTS', ui['WZ_DRAFT_EMPTY'])
        preview(page, dos)
        begin_id(page, ui, b)
        check_field(page('0', 'DRAFT DIGIT'), ui, '0')
        check_field(page('backspace', 'DRAFT BACKSPACE'), ui, '')
        for digit in '52424930':
            page(digit, 'DRAFT DIGIT')
        check_field(page('ret', 'DRAFT INVALID', ui['WZ_DRAFT_WRONG']), ui, '52424930')
        check_field(page('backspace', 'DRAFT BACKSPACE'), ui, '5242493')
        page('1', 'DRAFT DIGIT')
        check_field(page(None, 'DRAFT READY'), ui, '52424931', ready=True)
        page('ret', 'DRAFT SAVED', ui['WZ_DRAFT_SAVED'])
    sample(expected, (b, record(2, dos)))
    compare(disk, expected)
    with case('cold load and edit', writes=(a,)) as (page, ui):
        load(page, ui, dos)
        page('l', 'SLOTS', ui['WZ_DRAFT_BUSY'])
        page('1', 'CHOOSE')
        page('0', 'SLOTS', ui['WZ_NONE'])
        preview(page, trio)
        confirm(page, ui, a)
    sample(expected, (a, record(3, trio)), (b, record(2, dos)))
    compare(disk, expected)
    with case('cold load and unchanged', 'de') as (page, ui):
        load(page, ui, trio)
        preview(page, trio)
        page('s', 'DRAFT SAME', ui['WZ_DRAFT_SAME'])
    with case('mistaken LBA stays editable') as (page, ui):
        preview(page, dos)
        begin_id(page, ui, b)
        check_field(page('backspace', 'DRAFT BACKSPACE'), ui, '')
        check_field(page('ret', 'DRAFT INVALID', ui['WZ_DRAFT_SHORT']), ui, '')
        check_field(page('0', 'DRAFT DIGIT'), ui, '0')
        check_field(page('x', 'DRAFT INVALID', ui['WZ_DRAFT_HEX']), ui, '0')
        check_field(page('ret', 'DRAFT INVALID', ui['WZ_DRAFT_SHORT']), ui, '0')
        for digit in '0afc3ed':
            page(digit, 'DRAFT DIGIT')
        check_field(page('ret', 'DRAFT INVALID', ui['WZ_DRAFT_WRONG']), ui, '00AFC3ED')
        page('esc', 'SLOTS', 'MS-DOS 6.22')
    # Even a complete, correct ID must leave both disks untouched until Enter.
    for lang in LANGUAGES:
        with case('cancel after full ID', lang) as (page, ui):
            preview(page, dos)
            enter_id(page, ui, b)
            if lang == 'en':
                check_field(page('0', 'DRAFT INVALID', ui['WZ_DRAFT_FULL']), ui, '52424931')
                check_field(page('ret', 'DRAFT INVALID', ui['WZ_DRAFT_FULL']), ui, '52424931')
                check_field(page('backspace', 'DRAFT BACKSPACE'), ui, '5242493')
                check_field(page('ret', 'DRAFT INVALID', ui['WZ_DRAFT_SHORT']), ui, '5242493')
            page('esc', 'SLOTS', 'MS-DOS 6.22')
    compare(disk, expected)

    sample(source)
    with case('changed between ID and Enter', target=source) as (page, ui):
        preview(page, dos)
        enter_id(page, ui, b)
        with source.open('r+b', buffering=0) as f:
            f.seek(b * SECTOR)
            f.write(record(2, dos))
            os.fsync(f.fileno())
        page('ret', 'BLOCKED', ui['IP_CHANGED'])

    damaged = bytearray(record(3, trio))
    damaged[511] ^= 1
    sample(source, (a, damaged), (b, record(2, dos)))
    with case('recover surviving copy', target=source) as (page, ui):
        load(page, ui, dos, 'WZ_DRAFT_DAMAGED')
        preview(page, dos)
        page('s', 'BLOCKED', ui['WZ_DRAFT_BAD'])

    foreign = bytearray(record(2, dos))
    foreign[48] ^= 1
    approved = bytearray(record(2, dos))
    approved[79:81] = bytes([2, 1])
    for name, changes, reason in (
            ('foreign medium', [(b, seal(foreign))], 'WZ_DRAFT_BAD'),
            ('approved boot entry', [(b, seal(approved))], 'WZ_DRAFT_BAD'),
            ('equal generations disagree', [(a, record(2, trio)), (b, record(2, dos))], 'WZ_DRAFT_BAD'),
            ('skipped generation', [(b, record(4, dos))], 'WZ_DRAFT_BAD'),
            ('FAT mirror changed', [(11518795, bytes(SECTOR))], 'WZ_DRAFT_OWNER'),
            ('root changed', [(11518921, bytes(SECTOR))], 'WZ_DRAFT_OWNER'),
            ('generation exhausted', [(a, record(0xffffffff, trio)),
                                      (b, record(0xfffffffe, trio))], 'WZ_DRAFT_MAX')):
        sample(source, *changes)
        with case(name, target=source) as (page, ui):
            preview(page, dos)
            page('s', 'BLOCKED', ui[reason])
    sample(source, (b, record(2, dos)))
    with case('modified backup', copy=source) as (page, ui):
        preview(page, dos)
        page('s', 'BLOCKED', ui['WZ_DRAFT_BACKUP'])
    with case('missing backup', copy=None) as (page, ui):
        preview(page, dos)
        page('s', 'BLOCKED', ui['FR_COPY_BAD'], ui['WZ_IDE_DISKS'], ui['WZ_IDE_CD'])

    for op in ('write', 'flush'):
        sample(source)
        with case(op + ' fault', target=source, writes=(b,), fault=op) as (page, ui):
            preview(page, dos)
            confirm(page, ui, b, 'WZ_DRAFT_IO')
        with case(op + ' fault restart', target=source) as (page, ui):
            if op == 'write':
                page('l', 'SLOTS', ui['WZ_DRAFT_EMPTY'])
            else:
                load(page, ui, dos)

    def plan_prompt(page, ui):
        rows = page('p', 'PLAN CONFIRM', ui['WZ_PLAN_TITLE'], ui['WZ_PLAN_LIMIT'], 'RBSTATE.B',
                    f'0x{STATE_B:08X}', ui['WZ_PLAN_CONFIRM'], ui['WZ_DRAFT_SIZE'])
        check_field(rows, ui, '')
        if rows[16][16:].split() != ['1', '->', '2']:
            raise ValueError('Unexpected state generations')
        for digit in '52424931':
            page(digit, 'DRAFT DIGIT')
        page(None, 'PLAN READY', ui['WZ_PLAN_READY'])

    def check_summary(page, ui, order, found=True):
        rows = page(None, 'PLAN FOUND' if found else 'PLAN SAVED',
                    ui['WZ_PLAN_FOUND' if found else 'WZ_PLAN_SAVED'], ui['WZ_PLAN_LIMIT'],
                    ui['WZ_PLAN_VERIFY'], ui['WZ_PLAN_EXIT'], ui['READ_ONLY'], timeout=45 if found else 900)
        if rows[10][40:].strip() != ui['WZ_PLAN_FIRST']:
            raise ValueError('The next installation must be the first planned step')
        for i, (slot, system) in enumerate(order):
            if rows[10 + 2*i][:40].split() != [str(i + 1), f'P{slot}', *SYSTEMS[system - 1].split()]:
                raise ValueError('Committed order or OS changed')

    def change(lba, data):
        with source.open('r+b', buffering=0) as f:
            f.seek(lba * SECTOR)
            f.write(data)
            os.fsync(f.fileno())

    # Cold boots intentionally start with an empty editor. The saved slot,
    # even with two equal OS choices, determines draft continuity.
    def save_ids(name, order, gen, ids, last):
        lba = a if gen & 1 else b
        lang = 'de' if gen & 1 else 'en'
        with case(name, lang, target=source, writes=(lba,)) as (page, ui):
            preview(page, order)
            rows = confirm(page, ui, lba)
            for i, (iid, rev) in enumerate(ids):
                if rows[10 + 2*i][39:].split() != ['ID', f'0x{iid:016X}', ui['WZ_DRAFT_REV'], str(rev)]:
                    raise ValueError(f'Wrong installation ID or revision on screen: {rows[10 + 2*i]!r}')
        profiles = [dict(install_id=iid, revision=rev, profile_code=os, slot=slot, id=slot,
                         name=SYSTEMS[os - 1], start=START[slot], sectors=END[slot] - START[slot] + 1,
                         type=6 if slot == 1 else 11)
                    for (slot, os), (iid, rev) in zip(order, ids, strict=True)]
        sector = draft_record(**binding, profiles=profiles, last_id=last, generation=gen)
        with source.open('rb') as f:
            f.seek(lba * SECTOR)
            if f.read(SECTOR) != sector:
                raise ValueError('Unexpected saved installation identity')
        return sector

    sample(source)
    save_ids('two OSR2 copies', [(3, 2), (2, 2)], 2, [(1, 1), (2, 1)], 2)
    old = save_ids('reorder copies', [(2, 2), (3, 2)], 3, [(2, 1), (1, 1)], 2)
    new = save_ids('change P2 only', [(2, 3), (3, 2)], 4, [(2, 2), (1, 1)], 2)
    save_ids('remove P2', [(3, 2)], 5, [(1, 1)], 2)
    save_ids('new P2', [(2, 3), (3, 2)], 6, [(3, 1), (1, 1)], 3)
    for name in ('exchanged identities', 'lost revision', 'counter rollback', 'counter jump'):
        forged = bytearray(new)
        if name == 'exchanged identities':
            forged[108], forged[172] = 1, 2
        elif name == 'lost revision':
            forged[116] = 1
        else:
            forged[256] = 1 if name == 'counter rollback' else 3
        sample(source, (a, old), (b, seal(forged)))
        with case(name, target=source) as (page, ui):
            page('l', 'BLOCKED', ui['WZ_DRAFT_BAD'])

    # Switching editions preserves the slot's identity and revises only that
    # installation, even when both entries initially use the same release.
    sample(source)
    save_ids('two SE copies', [(3, 3), (2, 3)], 2, [(1, 1), (2, 1)], 2)
    split = [(3, 4), (2, 3)]
    save_ids('P3 first edition', split, 3, [(1, 2), (2, 1)], 2)
    with case('both Windows 98 editions', target=source) as (page, ui):
        load(page, ui, split)

    # A private copy may have the new built-in's code, ID and display
    # label. Its original stored name must still prevent a silent match.
    for code, stored in ((4, 'win98se/win98fe'), (7, 'win98se/winme')):
        last, entries = identities(2, [(3, code)])
        other = dict(entries[0], id=3, name=stored)
        sample(source, (b, draft_record(**binding, profiles=[other], last_id=last, generation=2)))
        with case(f'private code {code}', target=source) as (page, ui):
            page('l', 'BLOCKED', ui['WZ_DRAFT_BAD'])

    # Legacy plan on disk, then a separate first edit of an uncommitted v2 draft.
    legacy_id = 0x0000000200010001
    entry = dict(install_id=legacy_id, slot=1, start=START[1], sectors=END[1]-START[1]+1, type=6)
    legacy = encode(**binding, generation=2, profiles=[dict(entry, id=1, name=SYSTEMS[0])])
    state = encode_state(**binding, generation=2, installations=[dict(entry, phase=1)])
    sample(source, (b, legacy), (STATE_B, state))
    with case('legacy committed plan', target=source, editing=False) as (page, ui):
        check_summary(page, ui, dos)
    sample(source, (b, legacy))
    save_ids('legacy first edit', [(1, 2), (2, 2)], 3,
             [(legacy_id, 2), (legacy_id + 1, 1)], legacy_id + 1)

    # Each P requires a separate ID and Enter even on an unchanged draft.
    saved = (b, record(2, dos))
    for action in ('cancel', 'stale draft', 'new state', 'occupied tail', 'cut'):
        sample(source, saved)
        with case(action + ' before plan write', target=source, cut=action == 'cut') as (page, ui):
            preview(page, dos)
            page('s', 'DRAFT SAME', ui['WZ_PLAN_OFFER'])
            plan_prompt(page, ui)
            if action == 'cancel':
                page('esc', 'SLOTS', SYSTEMS[0])
            elif action == 'stale draft':
                change(a, record(3, dos))
                page('ret', 'BLOCKED', ui['IP_CHANGED'])
            elif action == 'new state':
                change(STATE_B, planned(2, dos))
                page('ret', 'BLOCKED', ui['IP_CHANGED'])
                page('r', 'PLAN FOUND', ui['WZ_PLAN_FOUND'])
            elif action == 'occupied tail':
                change(END[1], bytes(511) + b'!')
                page('ret', 'BLOCKED', ui['WZ_USED'], f'0x{END[1]:08X}')
            else:
                page('ret', 'SPAN', ui['WZ_CANCEL'])
    with case('cold boot after power cut during check', target=source) as (page, ui):
        load(page, ui, dos)

    # Independent state encoder, including a newer configuration in A.
    drafts = [(a, record(3, trio)), saved]
    fixed = planned(3, trio)
    sample(source, *drafts, (STATE_B, fixed))
    with case('three-system plan', 'de', source, editing=False) as (page, ui):
        check_summary(page, ui, trio)
    for name, serials, reason in (
            ('replaced target', ('OTHER-TARGET', SERIALS[1]), 'FR_SOURCE_BAD'),
            ('replaced backup', (SERIALS[0], 'OTHER-BACKUP'), 'FR_COPY_BAD')):
        with case(name, target=source, editing=False, serials=serials) as (page, ui):
            page(None, 'BLOCKED', ui[reason])

    empty = extents[STATE_B * SECTOR]
    damaged = bytearray(record(3, trio))
    damaged[511] ^= 1
    foreign = bytearray(fixed)
    foreign[48] ^= 1
    for name, changes, reason in (
            ('torn state header', [(STATE_B, fixed[:37] + empty[37:])], 'WZ_PLAN_BAD'),
            ('torn state entry', [(STATE_B, fixed[:89] + empty[89:])], 'WZ_PLAN_BAD'),
            ('damaged state CRC', [(STATE_B, fixed[:-1] + bytes([fixed[-1] ^ 1]))], 'WZ_PLAN_BAD'),
            ('unexpected A', [(STATE_A, fixed)], 'WZ_PLAN_BAD'),
            ('foreign state', [(STATE_B, seal(foreign))], 'WZ_PLAN_BAD'),
            ('wrong order', [(STATE_B, planned(3, trio[::-1]))], 'WZ_PLAN_BAD'),
            ('different Windows on P2', [(STATE_B, planned(3, [(2, 3), *trio[1:]]))], 'WZ_PLAN_BAD'),
            ('older draft', [(STATE_B, planned(2, dos))], 'WZ_PLAN_BAD'),
            ('unexpected ready', [(STATE_B, planned(3, trio, 6))], 'WZ_PLAN_BAD'),
            ('damaged draft after commit', [(a, damaged)], 'WZ_PLAN_BAD'),
            ('occupied after commit', [(START[2], b'!')], 'WZ_OCCUPIED')):
        sample(source, *drafts, (STATE_B, fixed), *changes)
        with case(name, target=source, editing=False) as (page, ui):
            page(None, 'BLOCKED', ui[reason])

    # A real save and commit on a copy of the shipped VDI. The seven L2
    # observations include both readbacks. P scans P1 on both drives in full.
    shutil.copyfile(shipped / DISK, disk)
    sectors = END[1] - START[1] + 1
    l2 = a - binding['admin_start'] + len(files)
    quick = len(scan((1,)))
    totals = (len(inventory()) + 3*quick + 7*(quick + 12 + 2*l2) + 2 + 12 + sectors,
              7*(12 + l2) + 12 + sectors)
    with case('save then commit', 'de', writes=(b, STATE_B), totals=totals) as (page, ui):
        preview(page, dos)
        confirm(page, ui, b)
        plan_prompt(page, ui)
        page('ret', 'PLAN CHECK')
        page(None, 'SPAN', ui['WZ_CHECKING'])
        check_summary(page, ui, dos, found=False)
    sample(expected, saved, (STATE_B, planned(2, dos)))
    compare(disk, expected)
    with case('cold plan across languages', editing=False) as (page, ui):
        check_summary(page, ui, dos)
    compare(disk, expected)

    if plan_faults:
        for fault in ('write', 'flush'):
            sample(source, saved)
            with case('plan ' + fault, target=source, writes=(STATE_B,), fault=fault) as (page, ui):
                preview(page, dos)
                page('s', 'DRAFT SAME')
                plan_prompt(page, ui)
                page('ret', 'BLOCKED', ui['WZ_DRAFT_IO'], timeout=900)
            with case('plan restart after ' + fault, target=source, editing=fault == 'write') as (page, ui):
                if fault == 'write':
                    load(page, ui, dos)
                else:
                    check_summary(page, ui, dos)


def run(exe, bios, full=(), plan_faults=False):
    builds_by_lang = builds('installer')
    rescue = builds('retroboot-rescue')
    restart = builds('setup-restart', embedded=True)
    deploy = builds('setup-hdd', embedded=True)
    switch = builds('setup-switch', embedded=True)
    target = builds('setup-target', embedded=True)
    follow = builds('setup-follow', embedded=True)
    pair = builds('setup-pair', embedded=True)
    third = builds('setup-third', embedded=True)
    fat3 = builds('setup-fat3', embedded=True)
    run3 = builds('setup-run3', embedded=True)
    trio = builds('setup-trio', embedded=True)
    out = ROOT / 'build/installer'
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        kit, shipped, raw, extents = package(work, builds_by_lang)
        original = {p: sha256(p) for p in shipped.rglob('*') if p.is_file()}
        for lang in LANGUAGES:
            rescue_campaign(exe, bios, work, shipped, raw, lang, builds_by_lang[lang],
                            rescue[lang][1], restart[lang][1], deploy[lang][1], switch[lang][1], target[lang][1],
                            follow[lang][1], pair[lang][1], third[lang][1], fat3[lang][1], run3[lang][1], trio[lang][1])
            campaign(exe, bios, work, shipped, raw, extents, lang, builds_by_lang[lang][1])
            pair_campaign(exe, bios, work, shipped, raw, extents, lang, builds_by_lang[lang][1], full)
        draft_campaign(exe, bios, work, shipped, builds_by_lang, plan_faults)
        if any(sha256(p) != h for p, h in original.items()):
            raise ValueError('A shipped file changed')
        compare(shipped / DISK, raw)
        compare(shipped / BACKUP, raw)
        kit.replace(out / KIT)
    print(f'{KIT} {sha256(out / KIT)}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    parser.add_argument('--full-pair', nargs='+', type=int, choices=(1, 2, 3), default=[],
                        help='Also scan these complete partitions on both VDIs in the given order')
    parser.add_argument('--plan-faults', action='store_true',
                        help='Also inject write and flush failures after two more full P1 checks')
    options = parser.parse_args()
    if len(set(options.full_pair)) != len(options.full_pair):
        parser.error('A partition can occur only once in the installation order')
    run(options.qemu, options.bios, options.full_pair, options.plan_faults)
