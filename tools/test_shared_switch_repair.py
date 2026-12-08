"""Boot the external switch recovery against every distinct sequentially torn MBR."""
from collections import defaultdict
from itertools import permutations
import json
import struct
import subprocess
import zlib

from build_hdd import SECTOR
from install_reference import TARGET_SERIALS
from rescue_text import load_catalog
from shared_recovery_test import boot_recovery, recovery_screen
from test_dual_hdd import DATA, FAT1, SPC
from test_install_media import boot
from test_install_plan import TABLES
from test_install_target import sector_change
from test_installed_mbr import exchange
from test_osr2_hdd import sector, store, writes
from test_t16 import read_fault
from test_three_hdd import BACKUP

PASS, END, INTACT, BLOCKED = ('RB SWITCH REPAIR ' + s for s in ('PASS', 'END', 'INTACT', 'BLOCKED'))


def switch_patterns(views):
    """Enumerate byte boundaries independently of the firmware's prefix matcher."""
    patterns = defaultdict(set)
    for old, new in permutations(range(3), 2):
        for cut in range(SECTOR + 1):
            mixed = bytes(views[new][:cut] + views[old][cut:])
            if mixed not in views:
                patterns[mixed].add((old, new))
    return patterns


def expected_profile(pairs):
    old, new = map(set, zip(*pairs))
    if len(new) == 1:
        return 'SM_SWITCH_FINISH', next(iter(new))
    if len(old) == 1:
        return 'SM_SWITCH_ROLLBACK', next(iter(old))
    return None, None


def check_disk(disk, reference, mbr):
    if sector(disk, 0) != mbr:
        raise ValueError('Unexpected MBR after recovery')
    # Compare all remaining logical bytes without changing the reference MBR.
    def after_mbr(path):
        return 'json:' + json.dumps(dict(driver='raw', offset=SECTOR, file=dict(driver='file', filename=str(path))))
    subprocess.run(['qemu-img', 'compare', '-q', after_mbr(disk), after_mbr(reference)], check=True)


def review_rows(ui, current, proposed, action, index):
    def flags(mbr, offset):
        return f'0x{mbr[offset]:02X}/0x{mbr[offset+4]:02X}'
    start, length = struct.unpack_from('<II', proposed, 446 + 16 * index + 8)
    disk_id, = struct.unpack_from('<I', current, 440)
    systems = ('MS-DOS 6.22', 'Windows 95 OSR2', 'Windows 98 SE')
    rows = [ui['SM_REPAIR_TARGET'] + TARGET_SERIALS[0], f"BIOS 0x80    {ui['DISK_ID']} 0x{disk_id:08X}",
            ui[action] + str(index + 1), f"{systems[index]}    {ui['FP_VOLUME']} 0x{start:08X} - 0x{start+length-1:08X}",
            ui['SM_SWITCH_SCOPE']]
    for number in range(3):
        offset = 446 + 16 * number
        rows.append(f'P{number+1}  {flags(current, offset)} -> {flags(proposed, offset)}')
    return rows


def all_hidden(view):
    hidden = bytearray(view)
    for entry in (446, 462, 478):
        hidden[entry] = 0
        hidden[entry + 4] |= 0x10
    return bytes(hidden)


def choose_profile(qemu, bios, work, disk, floppy, rescue, ui, name, markers, *, keys,
                   eligible=(0, 1, 2), at_choice=None, **opts):
    labels = ('D  MS-DOS 6.22 (P1)', 'W  Windows 95 OSR2 (P2)', '8  Windows 98 SE (P3)')

    def check_menu(q):
        screen = recovery_screen(q, work / 'profile-choice.vga')
        displayed = [row for row in screen if row in labels]
        if (displayed != [labels[i] for i in eligible] or ui['SM_SWITCH_HIDDEN'] not in screen
                or ui['SM_SWITCH_CHOOSE'] not in screen or ui['SM_REPAIR_CONFIRM'] in screen):
            raise ValueError(f'{name}: unexpected profile selection screen {screen}')
        if at_choice:
            at_choice(q)

    boot_recovery(qemu, bios, work, disk, floppy, rescue, ui, 'Switch ' + name, markers,
                  menu_keys=[(ui['SM_SWITCH_CHOOSE'], key) for key in keys], at_menu=check_menu, **opts)


def qualify_recovered_files(qemu, bios, work, disk, views, floppy, rescue, ui, lang, read_files):
    """Recover on populated shared volumes, then boot the repaired default and read both witnesses where visible."""
    ui = load_catalog(lang) | ui
    reference = work / 'before-file-recovery.raw'
    subprocess.run(['qemu-img', 'convert', '-f', 'raw', '-O', 'raw', disk, reference], check=True)
    for old, new, cut, target, action in (
            (3, 1, 447, 1, 'SM_SWITCH_FINISH'),
            (1, 2, 447, 1, 'SM_SWITCH_ROLLBACK'),
            (1, 2, 451, 2, 'SM_SWITCH_SELECTED'),
            (2, 3, 463, 3, 'SM_SWITCH_FINISH')):
        if sector(disk, 0) != views[old - 1]:
            raise ValueError(f'Expected P{old} before interrupting the switch to P{new}')
        mixed = views[new - 1][:cut] + views[old - 1][cut:]
        final = views[target - 1]
        store(disk, 0, mixed)
        name = f'P{old} to P{new} after {cut} bytes, recover P{target}'
        options = dict(rows=review_rows(ui, mixed, final, action, target - 1),
                       answer='j' if lang == 'de' else 'y', addresses=[0])
        if action == 'SM_SWITCH_SELECTED':
            choose_profile(qemu, bios, work, disk, floppy, rescue, ui, name, [PASS, END],
                           keys=[('d', 'w', '8')[target - 1]], **options)
        else:
            boot_recovery(qemu, bios, work, disk, floppy, rescue, ui, name, [PASS, END], **options)
        read_files(target)
        check_disk(disk, reference, final)
        print(f'{lang} {name}: default boot and existing shared files PASS', flush=True)


def qualify(qemu, bios, work, disk, views, floppy, rescue, ui, lang, build, reference):
    ui = load_catalog(lang) | ui
    prompts = [ui[k] for k in ('HM_LAST_D', 'HM_LAST_W', 'TM_LAST')]
    keys = ('d', 'w', '8')
    yes = 'j' if lang == 'de' else 'y'
    patterns = switch_patterns(views)

    def run(name, markers, **opts):
        medium = opts.pop('medium', rescue)
        boot_recovery(qemu, bios, work, disk, floppy, medium, ui, 'Switch ' + name, markers, **opts)

    def choose(name, markers, **opts):
        choose_profile(qemu, bios, work, disk, floppy, rescue, ui, name, markers, **opts)

    def cold(name, marker, addresses=(), **opts):
        boot(qemu, bios, work, 'Switch ' + name, disk, None, [marker], boot_order='c',
             serial=TARGET_SERIALS[0], hdd_sectors=len(addresses), **opts)
        writes(work, addresses)
        if 'HANDOFF' in (work / 'debug.log').read_text(encoding='cp437'):
            raise ValueError('Unexpected OS handoff')

    fault = work / 'switch-readback.conf'
    fault.write_text('[set-state]\nevent = "write_aio"\nstate = "1"\nnew_state = "2"\n'
                     '[inject-error]\nevent = "read_aio"\nstate = "2"\nsector = "0"\nerrno = "5"\n')
    for old, new in permutations(range(3), 2):
        store(disk, 0, views[old])
        cold(f'P{old+1} to P{new+1} readback failure', 'RB HDD MENU BLOCKED', [0],
             keys=[(prompts[old], keys[new])], read_faults=fault)
        run(f'P{new+1} already complete', [ui['SM_SWITCH_INTACT'] + str(new + 1), INTACT, END])
        check_disk(disk, reference, views[new])
        cold('complete after HDD readback failure', prompts[new])

    hidden = all_hidden(views[0])
    outcomes = defaultdict(int)
    for number, (mixed, pairs) in enumerate(patterns.items(), 1):
        name = f'mixed MBR {number}'
        action, target = expected_profile(pairs)
        store(disk, 0, mixed)
        cold(name + ' blocks HDD', 'RB HDD MENU BLOCKED')
        if mixed == hidden:
            if action is not None:
                raise ValueError('The original switch should be ambiguous on the reference disk')
            choose(name + ' requires a new choice', [END], keys=['ret', yes, 'esc'])
            check_disk(disk, reference, mixed)
            outcomes['manual choice'] += 1
            continue
        if action is None:
            raise ValueError('Unexpected ambiguous switch in the reference matrix')
        rows = review_rows(ui, mixed, views[target], action, target)
        run(name + ' repair', [PASS, END], answer=yes, rows=rows, addresses=[0])
        check_disk(disk, reference, views[target])
        cold(name + ' repaired HDD', prompts[target])
        outcomes[action] += 1
    # A second power cut during a confirmed repair must never suggest a different OS.
    # Every resulting partial sector must have been booted in the matrix above.
    for mixed, pairs in patterns.items():
        _, target = expected_profile(pairs)
        if target is None:
            continue
        for cut in range(SECTOR + 1):
            partial = bytes(views[target][:cut] + mixed[cut:])
            if partial == views[target]:
                continue
            if partial not in patterns or expected_profile(patterns[partial])[1] not in (None, target):
                raise ValueError('A partially applied repair can redirect to an unrelated profile')
    if set(outcomes) != {'SM_SWITCH_FINISH', 'SM_SWITCH_ROLLBACK', 'manual choice'}:
        raise ValueError(f'Missing switch outcome: {dict(outcomes)}')

    for slot, view in enumerate(views):
        store(disk, 0, hidden)
        rows = review_rows(ui, hidden, view, 'SM_SWITCH_SELECTED', slot)
        choose(f'P{slot+1} cancel review', [END], keys=[keys[slot]], answer='esc', rows=rows)
        check_disk(disk, reference, hidden)
        choose(f'P{slot+1} select and confirm', [PASS, END], keys=[keys[slot]], answer=yes, rows=rows, addresses=[0])
        check_disk(disk, reference, view)
        cold(f'new P{slot+1} default', prompts[slot])
        run(f'new P{slot+1} intact', [ui['SM_SWITCH_INTACT'] + str(slot + 1), INTACT, END])

        # Two edited bytes yield exactly three outcomes at all 513 power-cut boundaries.
        entry = 446 + 16 * slot
        partial = bytes(view[:entry + 1] + hidden[entry + 1:])
        if {bytes(view[:i] + hidden[i:]) for i in range(SECTOR + 1)} != {hidden, partial, bytes(view)}:
            raise ValueError('Activation changes bytes outside the selected flag and FAT type')
        store(disk, 0, partial)
        cold('interrupted activation blocks HDD', 'RB HDD MENU BLOCKED')
        action = expected_profile(patterns[partial])[0] if partial in patterns else 'SM_SWITCH_RESUME'
        rows = review_rows(ui, partial, view, action, slot)
        run(f'complete partial P{slot+1} activation', [PASS, END], answer=yes, rows=rows, addresses=[0])
        check_disk(disk, reference, view)

    store(disk, 0, hidden)
    rows = review_rows(ui, hidden, views[0], 'SM_SWITCH_SELECTED', 0)
    choose('Enter cannot confirm new profile', [END], keys=['d'], answer='ret', rows=rows)
    with sector_change(disk, 0, 0, views[1]) as change:
        choose('MBR changed before choice', [BLOCKED], keys=['d'], at_choice=lambda q: change())
    with sector_change(disk, FAT1, 2 * 96, b'\xf7\xff') as change:
        choose('FAT changed after choice', [BLOCKED], keys=['d'], answer=yes, rows=rows, at_confirm=lambda q: change())
    choose('replaced rescue before choice', [BLOCKED], keys=['d'], at_choice=lambda q: exchange(q, floppy, False))
    run('all hidden on foreign disk', [BLOCKED], serial=TARGET_SERIALS[1])
    unknown_hidden = bytearray(hidden)
    for entry in (446, 462, 478):
        unknown_hidden[entry + 4] &= ~0x10
    with sector_change(disk, 0, 0, unknown_hidden) as change:
        change()
        run('inactive but all visible', [BLOCKED])
    check_disk(disk, reference, hidden)

    mixed = next(m for m, pairs in patterns.items() if expected_profile(pairs)[1] == 1)
    action, target = expected_profile(patterns[mixed])
    rows = review_rows(ui, mixed, views[target], action, target)
    store(disk, 0, mixed)
    run('cancel', [END], answer='esc', rows=rows)
    run('Enter cannot confirm', [END], answer='ret', rows=rows)
    run('other rescue diskette', [BLOCKED], medium=floppy)
    run('exchanged rescue after review', [BLOCKED], answer=yes, rows=rows,
        at_confirm=lambda q: exchange(q, floppy, False))
    run('other disk identity', [BLOCKED], serial=TARGET_SERIALS[1])
    run('permanent read error', [BLOCKED], read_faults=read_fault(work / 'unreadable-mbr.conf', 0))

    unknown = bytearray(mixed)
    for slot in range(3):
        unknown[446 + slot * 16] = 0x80
    if bytes(unknown) in patterns or unknown in views:
        raise ValueError('Expected an impossible MBR')
    for name, lba, offset, replacement, after in (
            ('impossible mixture', 0, 0, unknown, False),
            ('changed geometry', 0, 454, bytes([mixed[454] ^ 1]), False),
            ('changed boot code', 0, 0, bytes([mixed[0] ^ 1]), False),
            ('different MBR after review', 0, 0, views[0], True),
            ('changed FAT after review', FAT1, 2 * 96, b'\xf7\xff', True),
            ('changed archive after review', BACKUP + 1, 0, b'!', True),
            ('changed EBR', TABLES[2], 450, b'\x06', False),
            ('changed installed file', DATA + (96 - 2) * SPC, 2, b'!', False),
            ('primary GPT', 1, 0, b'EFI PART', False),
            ('backup GPT after review', disk.stat().st_size // SECTOR - 1, 0, b'EFI PART', True)):
        with sector_change(disk, lba, offset, replacement) as change:
            if after:
                run(name, [BLOCKED], answer=yes, rows=rows, at_confirm=lambda q: change())
            else:
                change()
                run(name, [BLOCKED])
    check_disk(disk, reference, mixed)

    # An installed P3 can legitimately carry a cleared disk ID. No ID byte may be repaired.
    native = bytearray(sector(disk, BACKUP))
    native[440:446] = bytes(6)
    proof = bytearray(sector(disk, BACKUP + 1))
    struct.pack_into('<I', proof, 32, zlib.crc32(native))
    struct.pack_into('<I', proof, 508, zlib.crc32(proof[:508]))
    cleared = bytes(views[2][:440] + native[440:])
    with sector_change(disk, BACKUP, 0, native) as set_native, sector_change(disk, BACKUP + 1, 0, proof) as set_proof:
        set_native()
        set_proof()
        store(disk, 0, views[1][:441] + cleared[441:])
        run('protected disk identity', [ui['SM_SWITCH_PROTECTED'], BLOCKED])
        store(disk, 0, cleared)
        run('legitimate cleared P3 identity', [ui['SM_SWITCH_INTACT'] + '3', INTACT, END])

        # Each choice must preserve the ID of the live MBR, including a native all-zero P3 ID.
        for neutral, offered, rejected, compatible_slot, view in (
                (hidden, (0, 1), '8', 1, views[1]),
                (all_hidden(cleared), (2,), 'd', 2, cleared)):
            store(disk, 0, neutral)
            choose('protected choice rejected', [END], keys=[rejected, 'esc'], eligible=offered)
            choice_rows = review_rows(ui, neutral, view, 'SM_SWITCH_SELECTED', compatible_slot)
            choose('choice preserves disk ID', [PASS, END], keys=[keys[compatible_slot]], eligible=offered,
                   answer=yes, rows=choice_rows, addresses=[0])
            if sector(disk, 0) != view:
                raise ValueError('Explicit choice changed a protected identity')

    store(disk, 0, mixed)
    run('repair readback failure', [BLOCKED], answer=yes, rows=rows, addresses=[0], read_faults=fault)
    run('retry after failed readback', [ui['SM_SWITCH_INTACT'] + str(target + 1), INTACT, END])
    check_disk(disk, reference, views[target])
    store(disk, 0, mixed)
    run('CHS cannot verify last sector', [ui['SM_SWITCH_CHS'], BLOCKED], rom=build / 'int13-no-edd.rom')
    check_disk(disk, reference, mixed)
    store(disk, 0, views[2])
    print(f'{lang} switch boundaries: {len(patterns)} distinct mixed MBRs, {dict(outcomes)}', flush=True)
