"""First-target writes, cold recovery and external boot from the two installer CDs."""
import argparse
from contextlib import contextmanager
from dataclasses import replace
import os
from pathlib import Path
import subprocess
import tempfile

from build_hdd import ROOT, SECTOR, write_fixture
from build_dos_guest import freedos, kernel_parts
from build_rescue_iso import package as bootable_cd
from config_records import seal
from installer_identity import draft_record, plan_record
from install_reference import DISK_ID
from installer_draft import SERIALS, UUIDS, fixture
from package_mbr_recovery import set_fixture_identity
from rescue_text import load_catalog
from setup_toolchain import sha256
from test_dos_countdown import compare
from test_fat_format_plan import LANGUAGES, builds
from test_fat_format_write import FAT16, FAT32, check_filesystem, formatted_fat16, formatted_fat32
from test_install_media import boot as dos_boot, probe_floppy
from test_install_plan import END, HIDE_P1, HIDE_SHARED, SHOW_P2, SHOW_P3, START, SYSTEMS, TABLES
from test_installer import BACKUP, CD, DISK, KIT, METADATA, STATE_A, STATE_B, boot, package, rescue_case

# Golden order and addresses independent of the generated ATA whitelist.
P3 = replace(FAT32, slot=3, start=6297480, length=4176900, root=6305670,
             first_unowned=6305678, order=(6297481, 6297482, 6297487, 6297488,
                                           6297512, 6301591, 6297486, 6297480))
REFS = {1: FAT16, 2: FAT32, 3: P3}
ORDERS = {1: [(1, 1)], 2: [(2, 2), (1, 1), (3, 3)], 3: [(3, 2), (2, 3), (1, 1)]}


def history(slot, *, handoff=False, restart=False, order=None):
    """The expected complete disk at each preparation, handoff and restart boundary."""
    size, base, binding, files = fixture()
    if order is None:
        order = ORDERS[slot]
    entries = [dict(install_id=n, revision=1, profile_code=system, slot=i, start=START[i],
                    sectors=END[i] - START[i] + 1, type=6 if i == 1 else 11)
               for n, (i, system) in enumerate(order, 1)]
    profiles = [dict(e, id=i, name=SYSTEMS[s-1]) for e, (i, s) in zip(entries, order, strict=True)]

    def state(gen, phase):
        records = [dict(e, phase=phase if n == 0 else 1) for n, e in enumerate(entries)]
        return plan_record(**binding, installations=records, generation=gen, draft_generation=2)

    base[files[1] * SECTOR] = draft_record(**binding, profiles=profiles, generation=2, last_id=len(entries))
    base[STATE_B * SECTOR] = state(2, 1)
    # A non-selected data sector is outside the operation even on a one-OS plan.
    if slot == 1:
        base[END[2] * SECTOR] = b'unchanged P2 data'
    writes = {STATE_A: state(3, 7)}
    fat = formatted_fat16(FAT16, DISK_ID) if slot == 1 else formatted_fat32(REFS[slot], DISK_ID)
    writes.update({lba: sector for lba, sector in fat.items() if any(sector)})
    changes = {1: [], 2: HIDE_P1 + SHOW_P2, 3: HIDE_P1 + SHOW_P3}[slot]
    for _, lba, offset, old, new in HIDE_SHARED + changes:
        table = bytearray(writes.get(lba, base[lba * SECTOR]))
        if table[offset] != old:
            raise ValueError('Unexpected reference table')
        table[offset] = new
        writes[lba] = bytes(table)
    writes[STATE_B] = state(4, 2)
    steps = list(writes.items())
    if handoff or restart:
        steps.append((STATE_A, state(5, 3)))
    if restart:
        steps.append((STATE_B, state(6, 4)))
    return size, base, steps


def sample(path, slot, completed=0, extra=(), *, handoff=False):
    size, blocks, writes = history(slot, handoff=handoff)
    for lba, data in [*writes[:completed], *extra]:
        blocks[lba * SECTOR] = data
    write_fixture(path, size, blocks)


def prompt(page, ui, slot, completed=0):
    held = completed > 0
    page(None, 'PREP HOLD' if held else 'PLAN FOUND', ui['WZ_PREP_HOLD' if held else 'WZ_PLAN_FOUND'])
    rows = page('f', 'PREP CONFIRM', ui['WZ_PREP_RESUME' if held else 'WZ_PREP_TITLE'],
                ui['WZ_PREP_CONFIRM'], ui['WZ_ISOLATE'], 'RBSTATE.B', '0x00AFC3F5', '2 -> 4')
    done = max(0, completed - 1)
    if (rows[4][47:].split() != [f'P{slot}', *SYSTEMS[ORDERS[slot][0][1] - 1].split(), f'FAT{REFS[slot].bits}']
            or rows[7][36:].strip() != f'0x{START[slot]:08X} - 0x{START[slot]+METADATA[slot]-1:08X}'
            or rows[8][36:].split() != [str(done), '/', '5' if slot == 1 else '11']
            or rows[9][8:40].split() != ([] if held else ['RBSTATE.A', '0x00AFC3F1', '1', '->', '3'])):
        raise ValueError('Wrong target, state or progress in the confirmation')
    if not held:
        changes = {1: [], 2: HIDE_P1 + SHOW_P2, 3: HIDE_P1 + SHOW_P3}[slot]
        expected = [f'{name} 0x{lba:08X} 0x{pos:04X} 0x{old:02X} -> 0x{new:02X}'
                    for name, lba, pos, old, new in changes + HIDE_SHARED]
        if [' '.join(row.split()) for row in rows[13:19] if row.strip()] != expected:
            raise ValueError('Unexpected table change on the format page')
    for digit in '52424931':
        page(digit, 'DRAFT DIGIT')
    page(None, 'PREP READY', ui['WZ_PREP_READY'])


def prepared(page, ui, slot, timeout=45):
    rows = page(None, 'PREPARED', ui['WZ_PREP_DONE'], ui['WZ_PREP_FIRST'], ui['WZ_PREP_STOP'],
                ui['WZ_MEDIA_RESTART'], ui['WZ_PREP_EXIT'], ui['READ_ONLY'], timeout=timeout)
    for n, (target, system) in enumerate(ORDERS[slot]):
        if rows[10 + 2*n][:40].split() != [str(n + 1), f'P{target}', *SYSTEMS[system - 1].split()]:
            raise ValueError('Prepared target, OS or remaining order changed')


def media_prompt(page, ui, slot, correct=False):
    page(None, 'MEDIA OFFER', ui['WZ_PREP_DONE'], ui['WZ_MEDIA_KEYS'], ui['READ_ONLY'])
    rows = page('h', 'MEDIA CONFIRM', ui['WZ_MEDIA_TITLE'], ui['WZ_MEDIA_LIMIT'],
                ui['WZ_MEDIA_CONFIRM'], ui['WZ_ISOLATE'], ui['WZ_MEDIA_STOP'])
    if (rows[4][47:].split() != [f'P{slot}', *SYSTEMS[ORDERS[slot][0][1] - 1].split(), f'FAT{REFS[slot].bits}']
            or rows[9].split() != ['L2', 'RBSTATE.A', '0x00AFC3F1', '3', '->', '5']
            or rows[6][36:].strip() != f'0x{START[slot]:08X} - 0x{END[slot]:08X}'):
        raise ValueError('Wrong handoff or unexpected write set')
    if correct:
        page('0', 'DRAFT DIGIT')
        page('ret', 'DRAFT INVALID', ui['WZ_DRAFT_SHORT'])
        page('backspace', 'DRAFT BACKSPACE')
    for digit in '5242493':
        page(digit, 'DRAFT DIGIT')
    if correct:
        page('0', 'DRAFT DIGIT', ui['WZ_DRAFT_WRONG'])
        page('ret', 'DRAFT INVALID', ui['WZ_DRAFT_WRONG'])
        page('backspace', 'DRAFT BACKSPACE')
    page('1', 'DRAFT DIGIT')
    page(None, 'MEDIA READY', ui['WZ_MEDIA_READY'])


def pending(page, ui, slot, timeout=45):
    rows = page(None, 'MEDIA HANDOFF', ui['WZ_MEDIA_PENDING'], ui['WZ_MEDIA_BOOT'], ui['WZ_MEDIA_FLOPPY'],
                ui['WZ_MEDIA_STOP'], ui['WZ_MEDIA_VOL'], f'0x{DISK_ID ^ START[slot]:08X}',
                ui['READ_ONLY'], ui['WZ_PREP_EXIT'], timeout=timeout)
    if any(ui['WZ_MEDIA_KEYS'] in row for row in rows):
        raise ValueError('A pending handoff must not offer a repeat')
    for n, (target, system) in enumerate(ORDERS[slot]):
        if rows[10 + 2*n][:40].split() != [str(n + 1), f'P{target}', *SYSTEMS[system - 1].split()]:
            raise ValueError('Handoff changed the installation order')


def media_cases(case, raw, backup, faults):
    _, base, steps = history(2, handoff=True)
    a5 = steps[-1]
    wrong = bytearray(a5[1])
    wrong[83 + 64] = 3  # Another entry advanced, with an otherwise valid checksum.
    for name, cut, extra, reason in (
            ('plan still needs backup', 0, [], 'FR_COPY_BAD'),
            ('hold still needs backup', 12, [], 'WZ_PAIR_BIOS'),
            ('missing A3', 13, [(STATE_A, base[STATE_A * SECTOR])], 'FR_COPY_BAD'),
            ('A5 without B4', 12, [a5], 'WZ_PLAN_BAD'),
            ('torn A5', 13, [(STATE_A, a5[1][:84] + steps[0][1][84:])], 'WZ_PLAN_BAD'),
            ('foreign A5', 13, [history(3, handoff=True)[2][-1]], 'WZ_PLAN_BAD'),
            ('two handoffs', 13, [(STATE_A, seal(wrong))], 'WZ_PLAN_BAD'),
            ('missing FAT', 13, [(steps[1][0], bytes(SECTOR))], 'WZ_PREFIX'),
            ('changed root', 13, [(REFS[2].root, b'!')], 'WZ_USED'),
            ('pending without isolation', 14, [(0, base[0])], 'WZ_PREFIX'),
            ('pending with changed root', 14, [(REFS[2].root, b'!')], 'WZ_USED')):
        sample(raw, 2, cut, extra, handoff=True)
        with case(name, copy=None) as (page, ui):
            page(None, 'BLOCKED', ui[reason])
    sample(raw, 2, 13)
    with case('backup still attached') as (page, ui):
        prepared(page, ui, 2)
        page('h', None)
    for name, kwargs, reason in (
            ('wrong primary', dict(serials=('OTHER-TARGET',)), 'FR_SOURCE_BAD'),
            ('unexpected hard disk', dict(slave=backup), 'FR_COPY_BAD')):
        with case(name, copy=None, **kwargs) as (page, ui):
            page(None, 'BLOCKED', ui[reason])
    for action in ('cancel', 'data', 'changed state', 'abort scan', 'cut'):
        sample(raw, 2, 13, [(END[2], b'!')] if action == 'data' else [])
        with case('media ' + action, 'de', copy=None, cut=action == 'cut') as (page, ui):
            media_prompt(page, ui, 2, correct=action == 'cancel')
            if action == 'cancel':
                page('esc', 'MEDIA OFFER', ui['WZ_MEDIA_KEYS'])
            elif action == 'data':
                page('ret', 'BLOCKED', ui['WZ_USED'], f'0x{END[2]:08X}')
            elif action == 'changed state':
                with raw.open('r+b', buffering=0) as f:
                    f.seek(STATE_A * SECTOR)
                    f.write(a5[1])
                    os.fsync(f.fileno())
                page('ret', 'BLOCKED', ui['IP_CHANGED'])
            else:
                page('ret', 'SPAN', ui['WZ_MEDIA_CHECK'])
                if action == 'abort scan':
                    page('esc', 'BLOCKED', ui['FR_CANCEL'])
    with case('cold after interrupted handoff scan', copy=None) as (page, ui):
        page(None, 'MEDIA OFFER', ui['WZ_MEDIA_KEYS'])
    for slot in REFS:
        sample(raw, slot, len(history(slot)[2]) + 1, handoff=True)
        with case(f'P{slot} pending', copy=None) as (page, ui):
            pending(page, ui, slot)
            page('h', None)
    with case('backup reattached after handoff') as (page, ui):
        page(None, 'MEDIA HANDOFF', ui['WZ_MEDIA_PENDING'], ui['WZ_PREP_STOP'], ui['WZ_MEDIA_RESTART'])
    if faults:
        for fault in ('write', 'flush'):
            sample(raw, 1, 7)
            with case('media ' + fault, copy=None, writes=(STATE_A,), fault=fault) as (page, ui):
                media_prompt(page, ui, 1)
                page('ret', 'BLOCKED', ui['WZ_DRAFT_IO'], timeout=900)
            with case('media restart after ' + fault, copy=None) as (page, ui):
                if fault == 'write':
                    page(None, 'MEDIA OFFER', ui['WZ_MEDIA_KEYS'])
                else:
                    pending(page, ui, 1)


def external_boot(qemu, bios, work, disk, slot):
    """A separate, read-only FreeDOS boot. No probe or DOS files in the installer kit."""
    cache = ROOT / 'build/freedos-2046'
    freedos(cache)
    nasm, loader, kernel, _ = kernel_parts(work, cache)
    floppy = probe_floppy(work, nasm, loader, kernel, 'en', volume_serial=DISK_ID ^ START[slot],
                          installer_slot=slot)
    medium = work / 'external.iso'
    medium.write_bytes(bootable_cd(floppy))
    dos_boot(qemu, bios, work, f'P{slot} FreeDOS', disk, None,
             [load_catalog('en')['WZ_DOS_OK'], 'RB INSTALLER DRIVE PASS'], cd=medium, serial=SERIALS[0])


def campaign(qemu, bios, work, shipped, binaries, targets, host_tools=False, resume=False, faults=False,
             handoff=False):
    raw, expected, vdi = work / 'preparation.raw', work / 'expected.raw', work / 'preparation.vdi'
    backup = shipped / BACKUP
    original = sha256(backup)

    @contextmanager
    def case(name, lang='en', path=raw, copy=backup, **kwargs):
        with boot(qemu, bios, work, shipped / LANGUAGES[lang] / CD, path, binaries[lang][1],
                  lang + ' prepare ' + name, None, backup=copy, **kwargs) as page:
            yield page, load_catalog(lang)

    if handoff:
        rescue = builds('retroboot-rescue')
        media_cases(case, raw, backup, faults)

    # Recreate every complete write boundary. A cold start must never retry,
    # including after a complete FAT and table view with the hold still active.
    for slot in REFS:
        total = len(history(slot)[2])
        for cut in range(1, total + 1):
            sample(raw, slot, cut)
            with case(f'P{slot} after {cut}/{total}', 'de' if cut % 2 else 'en') as (page, ui):
                if cut == total:
                    prepared(page, ui, slot)
                elif cut in (1, total - 2, total - 1):
                    prompt(page, ui, slot, cut)
                    page('esc', 'PREP HOLD', ui['WZ_PREP_KEYS'])
                else:
                    page(None, 'PREP HOLD', ui['WZ_PREP_KEYS'])

    _, base, writes = history(2)
    # A phase, VBR signature or active flag alone is insufficient.
    hold, first, second = writes[:3]
    bad_fat = first[1][:490] + bytes(22)
    wrong = history(3)[2][0]
    for name, cut, extra, reason in (
            ('foreign hold', 0, [wrong], 'WZ_PLAN_BAD'),
            ('torn hold', 0, [(STATE_A, hold[1][:84] + base[STATE_A * SECTOR][84:])], 'WZ_PLAN_BAD'),
            ('torn FAT', 1, [(first[0], bad_fat)], 'WZ_PREFIX'),
            ('FAT hole', 1, [second], 'WZ_PREFIX'),
            ('unowned root', 2, [(START[2] + METADATA[2] - 1, b'!')], 'WZ_USED'),
            ('L3 before L1', 9, [writes[10]], 'WZ_PREFIX'),
            ('MBR before shares', 9, [writes[11]], 'WZ_PREFIX'),
            ('early prepared', 2, [writes[-1]], 'WZ_PREFIX'),
            ('prepared without hold', 0, [writes[-1]], 'WZ_PLAN_BAD'),
            ('prepared lost FAT', 13, [(first[0], bytes(SECTOR))], 'WZ_PREFIX'),
            ('prepared changed root', 13, [(REFS[2].root, b'!')], 'WZ_USED'),
            ('prepared lost isolation', 13, [(0, base[0])], 'WZ_PREFIX')):
        sample(raw, 2, cut, extra)
        with case(name) as (page, ui):
            page(None, 'BLOCKED', ui[reason])

    sample(raw, 2, 10)
    with case('swapped backup', serials=(SERIALS[0], 'OTHER-BACKUP')) as (page, ui):
        page(None, 'BLOCKED', ui['FR_COPY_BAD'])
    with case('backup already modified', copy=raw, path=shipped / DISK) as (page, ui):
        page(None, 'SLOTS')
        page('l', 'BLOCKED', ui['FR_DIFFERENT'])
    for action in ('cancel', 'data', 'changed state', 'cut'):
        sample(raw, 2, extra=[(END[2], b'!')] if action == 'data' else [])
        with case(action, 'de', cut=action == 'cut') as (page, ui):
            prompt(page, ui, 2)
            if action == 'cancel':
                page('esc', 'PLAN FOUND', ui['WZ_PLAN_EXIT'])
            elif action == 'data':
                page('ret', 'BLOCKED', ui['WZ_USED'], f'0x{END[2]:08X}')
            elif action == 'changed state':
                with raw.open('r+b', buffering=0) as f:
                    f.seek(STATE_A * SECTOR)
                    f.write(hold[1])
                    os.fsync(f.fileno())
                page('ret', 'BLOCKED', ui['IP_CHANGED'])
            else:
                page('ret', 'SPAN', ui['WZ_CANCEL'])
    with case('restart after scan interruption') as (page, ui):
        page(None, 'PLAN FOUND', ui['WZ_PLAN_FOUND'])

    for slot, completed in [(i, 0) for i in targets] + ([(2, 10)] if resume else []):
        sample(raw, slot, completed)
        subprocess.run(['qemu-img', 'convert', '-f', 'raw', '-O', 'vdi', raw, vdi], check=True)
        set_fixture_identity(vdi, UUIDS[0], raw.stat().st_size // SECTOR, heads=255)
        order = tuple(lba for lba, _ in history(slot)[2])
        with case(f'P{slot} from {completed}', 'de', vdi, writes=order[completed:],
                  minimum_reads=REFS[slot].length) as (page, ui):
            prompt(page, ui, slot, completed)
            page('ret', 'PREP CHECK')
            page(None, 'SPAN', ui['WZ_PREP_CHECK'])
            page(None, 'RECHECK', ui['WZ_PREP_WRITE'], timeout=900)
            prepared(page, ui, slot, timeout=120)
        sample(expected, slot, len(order))
        compare(vdi, expected)
        with case(f'P{slot} cold across languages', 'en', vdi) as (page, ui):
            prepared(page, ui, slot)
        compare(vdi, expected)
        if host_tools:
            check_filesystem(work, vdi, REFS[slot])
        if handoff and not completed:
            with case(f'P{slot} handoff', 'en', vdi, copy=None, writes=(STATE_A,),
                      minimum_reads=REFS[slot].length) as (page, ui):
                media_prompt(page, ui, slot)
                page('ret', 'MEDIA CHECK')
                page(None, 'SPAN', ui['WZ_MEDIA_CHECK'])
                page(None, 'RECHECK', ui['WZ_MEDIA_WRITE'], timeout=900)
                pending(page, ui, slot, timeout=120)
            sample(expected, slot, len(order) + 1, handoff=True)
            compare(vdi, expected)
            with expected.open('rb') as f:
                mbr = f.read(SECTOR)
            lang = 'de' if slot == 1 else 'en'
            rescue_case(qemu, bios, work, lang, shipped / LANGUAGES[lang] / CD, f'P{slot} after H',
                        vdi, mbr, expected.stat().st_size // SECTOR, rescue[lang][1])
            compare(vdi, expected)
            external_boot(qemu, bios, work, vdi, slot)
            compare(vdi, expected)
            with case(f'P{slot} cold return', 'de', vdi, copy=None) as (page, ui):
                pending(page, ui, slot)
            compare(vdi, expected)

    if faults:
        # Simulate write or flush failure on the first shared EBR after FAT16.
        for fault in ('write', 'flush'):
            sample(raw, 1, 4)
            with case(fault, writes=(TABLES[1],), fault=fault) as (page, ui):
                prompt(page, ui, 1, 4)
                page('ret', 'BLOCKED', ui['WZ_PREP_IO'], timeout=900)
            with case(fault + ' restart') as (page, ui):
                prompt(page, ui, 1, 4 if fault == 'write' else 5)
                page('esc', 'PREP HOLD')
    if sha256(backup) != original:
        raise ValueError('Comparison disk modified')


def run(options):
    binaries = builds('installer')
    out = ROOT / 'build/installer'
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        kit, shipped, raw, _ = package(work, binaries)
        if options.kit and sha256(kit) != sha256(options.kit):
            raise ValueError('Installer package differs from the submitted kit')
        campaign(options.qemu, options.bios, work, shipped, binaries, options.targets,
                 options.host_tools, options.resume, options.faults, options.handoff)
        compare(shipped / DISK, raw)
        compare(shipped / BACKUP, raw)
        print(f'{KIT} {sha256(kit)} first-target checks passed', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    parser.add_argument('--kit', type=Path, help='Compare the tested package with this published ZIP')
    parser.add_argument('--targets', nargs='*', type=int, choices=tuple(REFS), default=[1, 2])
    parser.add_argument('--host-tools', action='store_true')
    parser.add_argument('--handoff', action='store_true', help='Detach the backup and test the external DOS boot')
    parser.add_argument('--resume', action='store_true', help='Continue after the first shared EBR')
    parser.add_argument('--faults', action='store_true', help='Inject ATA write and cache flush errors')
    run(parser.parse_args())
