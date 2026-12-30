"""Boot the F5 program from both shipped CDs on disposable, isolated Setup targets."""
import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import struct
import subprocess
import tempfile

from build_drive_view import nasm_path
from build_hdd import ROOT, SECTOR, directory_entry, write_fixture
from config_records import seal
from install_reference import DISK_ID
from installer_draft import UUIDS
from package_mbr_recovery import set_fixture_identity
from rescue_text import load_catalog
from setup_toolchain import sha256
from test_dos_countdown import compare
from test_fat_format_plan import LANGUAGES, builds
from test_install_plan import START, SYSTEMS, TABLES
from test_installer import BACKUP, CD, DISK, STATE_A, STATE_B, boot, package
from test_installer_prepare import ORDERS, REFS, history, sample

PASS = 'RB HANDOFF PASS'
# Independent expectation for Windows 98 SE, Windows 98 FE and Windows Me.
RELEASE_CD = (3, 4, 7)
PLANS = {**ORDERS, 3: [(3, 3), (1, 1), (2, 2)]}


def target(work, slot, order=None):
    """Add test boot code and three short system files to an actual A5/B4 layout."""
    size, base, steps = history(slot, restart=True, order=order or PLANS[slot])
    for lba, data in steps[:-1]:
        base[lba * SECTOR] = data
    mbr = bytearray(base[0])
    mbr[:3] = b'\xf4\xeb\xfd'  # Execution of the replacement MBR would halt.
    base[0] = bytes(mbr)
    offset = 446 + 16 * (slot - 1)
    entry = ','.join(map(str, mbr[offset:offset + 16]))
    (work / 'handoff_fixture.inc').write_text(f'%define RB_TEST_ENTRY_BYTES {entry}\n', encoding='ascii')
    ref = REFS[slot]
    flags = ['-DRB_TEST_FAT32'] if ref.bits == 32 else [f'-DRB_TEST_LBA={ref.start}']
    subprocess.run([nasm_path(), *flags, '-DRB_TEST_CONSOLE=1', '-I', str(ROOT) + '/', '-f', 'bin',
                    ROOT / 'tests/handoff/vbr.asm', '-o', 'restart.bin'], cwd=work, check=True)
    vbr = bytearray((work / 'restart.bin').read_bytes())
    header = 62 if ref.bits == 16 else 90
    vbr[3:header] = base[ref.start * SECTOR][3:header]
    base[ref.start * SECTOR] = bytes(vbr)
    if ref.bits == 32:
        base[(ref.start + 6) * SECTOR] = bytes(vbr)
    fat1, fat2 = ref.order[4:6] if ref.bits == 32 else (64, 257)
    fat, root = bytearray(base[fat1 * SECTOR]), bytearray(SECTOR)
    for index, name in enumerate((b'IO      SYS', b'MSDOS   SYS', b'COMMAND COM')):
        n = index + 5
        root[32 * index:32 * (index + 1)] = directory_entry(name, n, len(name))
        if ref.bits == 16:
            struct.pack_into('<H', fat, 2 * n, 0xffff)
            data = ref.first_unowned + (n - 2) * 64
        else:
            struct.pack_into('<I', fat, 4 * n, 0x0fffffff)
            data = ref.root + (n - 2) * 8
        base[data * SECTOR] = name
    base[ref.root * SECTOR] = bytes(root)
    base[fat1 * SECTOR] = base[fat2 * SECTOR] = bytes(fat)
    return size, base, steps[-1][1]


def volume_prompt(page, ui, serial):
    rows = page(None, 'VOLUME CONFIRM', ui['WZ_VOLUME_NOTICE'], ui['WZ_VOLUME_KEYS'],
                ui['WZ_VOLUME_ASK'], ui['WZ_RESTART_FIRST'])
    if (rows[17][4:34].strip() != ui['WZ_VOLUME_PAIR'] or
            rows[17][34:].split() != [f'0x{DISK_ID ^ START[1]:08X}', '->', f'0x{serial:08X}']):
        raise ValueError('Missing prepared or observed FAT16 volume serial')


def check_order(rows, order):
    for index, (slot, profile) in enumerate(order):
        if rows[10 + 2 * index][:40].split() != [str(index + 1), f'P{slot}', *SYSTEMS[profile - 1].split()]:
            raise ValueError(f'Incorrect installation order for {order}')
    slot = order[0][0]
    if rows[10][40:].split() != [f'FAT{REFS[slot].bits}', 'VBR', f'0x{START[slot]:08X}']:
        raise ValueError(f'Wrong first boot target for {order}')


def review(page, ui, slot, first=True, *, order=None):
    rows = page(None, 'RESTART CONFIRM', ui['WZ_RESTART_FIRST' if first else 'WZ_RESTART_NEXT'],
                ui['WZ_RESTART_DIRECT'], ui['WZ_RESTART_CONFIRM'])
    if rows[16].split() != ['L2', 'RBSTATE.B', f'0x{STATE_B:08X}', *(['4', '->', '6'] if first else ['6'])]:
        raise ValueError('Incorrect restart write set')
    check_order(rows, order or PLANS[slot])
    for digit in f'{DISK_ID:08X}':
        page(digit, 'DRAFT DIGIT')
    page(None, 'RESTART READY', ui['WZ_RESTART_READY'])


def change(path, lba, offset, data):
    with path.open('r+b', buffering=0) as disk:
        disk.seek(lba * SECTOR + offset)
        disk.write(data)
        os.fsync(disk.fileno())


def with_freedos(work, base):
    """Keep the original tables, L2 and history, replacing only the P2 test volume."""
    from test_installed_boot import fixture as installed
    source = installed(work, freedos_loader=True)
    with source.open('rb') as src:
        src.seek(START[2] * SECTOR)
        image = src.read((REFS[2].root - START[2] + 256 * 8) * SECTOR)
    last = START[2] * SECTOR + len(image)
    spans = {pos: data for pos, data in base.items() if not START[2] * SECTOR <= pos < last}
    spans[START[2] * SECTOR] = image
    return spans


def check_cd_release(work, required):
    """SeaBIOS reports the 1.44 MB emulation on both shipped CDs."""
    lines = (work / 'debug.log').read_text(encoding='cp437').splitlines()
    marker = 'RB INSTALLER CD FLOPPY RELEASED'
    if lines.count(marker) != int(required):
        raise ValueError('Unexpected CD emulation status at handoff')
    if required and lines[lines.index(marker) + 1] not in (
            'RB INSTALLER RESTART BOOT', 'RB INSTALLER TRIAL BOOT'):
        raise ValueError('CD emulation released outside the final handoff')


def campaign(exe, bios, work, shipped, wizard, freedos):
    restarts = builds('setup-restart', embedded=True)
    raw, expected, vdi = (work / name for name in ('setup.raw', 'expected.raw', 'setup.vdi'))
    backup = shipped / BACKUP
    original = {p: sha256(p) for p in shipped.rglob('*') if p.is_file()}

    @contextmanager
    def case(name, lang='en', path=raw, **options):
        with boot(exe, bios, work, shipped / LANGUAGES[lang] / CD, path, restarts[lang][1],
                  lang + ' F5 ' + name, None, restart=True, **options) as page:
            yield page, load_catalog(lang)

    def blocked(name, reason, **options):
        with case(name, **options) as (page, ui):
            page(None, 'BLOCKED', ui['WZ_RESTART_HOLD'], ui[reason])

    # A release follows the selected edition, even on a different primary.
    extra = [(1, 5), (1, 6), (3, 4), (2, 4), (3, 7), (2, 7), (3, 2)]
    cases = list(PLANS.items()) + [(slot, [(slot, profile)]) for slot, profile in extra]
    for slot, order in cases:
        size, base, state = target(work, slot, order)
        release = order[0][1] in RELEASE_CD
        label = f'P{slot} {SYSTEMS[order[0][1] - 1]}'
        # Ordinary data changes on shared L1 and L3 leave the installation
        # records intact. The full disk comparisons below include both markers.
        for table in (TABLES[1], TABLES[3]):
            base[(table + 63 + 9000) * SECTOR] = b'shared data'
        write_fixture(raw, size, base)
        write_fixture(expected, size, {**base, STATE_B * SECTOR: state})
        subprocess.run(['qemu-img', 'convert', '-f', 'raw', '-O', 'vdi', raw, vdi], check=True)
        set_fixture_identity(vdi, UUIDS[0], size // SECTOR, heads=255)
        with case(f'{label} cancel', 'de', vdi, cut=True) as (page, ui):
            review(page, ui, slot, order=order)
            page('esc', 'END')
        check_cd_release(work, False)
        compare(vdi, raw)
        with case(f'{label} first', 'de', vdi, writes=(STATE_B,), guest=PASS) as (page, ui):
            review(page, ui, slot, order=order)
            page('ret', 'RESTART BOOT')
        check_cd_release(work, release)
        compare(vdi, expected)
        with case(f'{label} repeat', 'en', vdi, guest=PASS) as (page, ui):
            review(page, ui, slot, first=False, order=order)
            page('ret', 'RESTART BOOT')
        check_cd_release(work, release)
        compare(vdi, expected)
        if slot == 1 and order[0][1] in (5, 6):
            change(raw, START[1], 39, struct.pack('<I', 0x5D9B9C0F))
            blocked(label + ' cannot adopt a DOS serial', 'WZ_RESTART_VOLUME')
        elif slot == 1:
            # The measured number must never grant a restart on its own.
            serial = 0x5D9B9C0F
            change(raw, START[1], 39, struct.pack('<I', serial))
            for lang in LANGUAGES:
                with case('cancel changed serial', lang) as (page, ui):
                    volume_prompt(page, ui, serial)
                    for key in ('ret', 'v', 'y' if lang == 'de' else 'j'):
                        page(key, None)
                    page(ui['WZ_TRIAL_KEY'].lower(), None)
                    review(page, ui, 1)
            with case('decline serial') as (page, ui):
                volume_prompt(page, ui, serial)
            with case('serial changed after confirmation') as (page, ui):
                volume_prompt(page, ui, serial)
                page(ui['WZ_TRIAL_KEY'].lower(), None)
                review(page, ui, 1)
                change(raw, START[1], 39, struct.pack('<I', serial + 1))
                page('ret', 'BLOCKED', ui['IP_CHANGED'])
            for fault in ('write', 'flush'):
                write_fixture(raw, size, base)
                change(raw, START[1], 39, struct.pack('<I', serial))
                with case('adoption ' + fault, writes=(STATE_B,), fault=fault) as (page, ui):
                    volume_prompt(page, ui, serial)
                    page(ui['WZ_TRIAL_KEY'].lower(), None)
                    review(page, ui, 1)
                    page('ret', 'BLOCKED', ui['WZ_RESTART_IO'])
                with case('cold after adoption ' + fault) as (page, ui):
                    if fault == 'write':
                        volume_prompt(page, ui, serial)
                    else:
                        review(page, ui, 1, first=False)
            for name, lba, offset, reason in (
                    ('DOS bad BPB', START[1], 28, 'WZ_RESTART_VOLUME'),
                    ('DOS file missing', REFS[1].root, 32, 'WZ_RESTART_FILES'),
                    ('DOS FAT mismatch', 257, 10, 'WZ_RESTART_FILES')):
                write_fixture(raw, size, base)
                change(raw, START[1], 39, struct.pack('<I', serial))
                change(raw, lba, offset, bytes(1))
                blocked(name, reason)
            _, windows, _ = target(work, 1, [(1, 2)])
            write_fixture(raw, size, windows)
            change(raw, START[1], 39, struct.pack('<I', serial))
            blocked('Windows on FAT16 with DOS serial', 'WZ_RESTART_VOLUME')
            write_fixture(raw, size, base)
            change(raw, START[1], 39, bytes(4))
            blocked('foreign FAT16 volume', 'WZ_RESTART_VOLUME')
            write_fixture(raw, size, base)
            change(raw, 257, 10, bytes(2))
            blocked('different FAT16 chains', 'WZ_RESTART_FILES')

    # OSR2 stamps the MBR on the first Windows start. Later Setup stages
    # can restart through B6 again, but the reviewed clock must stay put.
    order = [(2, 2)]
    size, base, state = target(work, 2, order)
    write_fixture(raw, size, {**base, STATE_B * SECTOR: state})
    change(raw, 0, 220, bytes.fromhex('80 59 59 23'))
    with case('OSR2 repeat with clock', 'de', guest=PASS) as (page, ui):
        review(page, ui, 2, first=False, order=order)
        page('ret', 'RESTART BOOT')
    check_cd_release(work, False)
    with case('OSR2 clock changed during repeat') as (page, ui):
        review(page, ui, 2, first=False, order=order)
        change(raw, 0, 221, b'\x58')
        page('ret', 'BLOCKED', ui['IP_CHANGED'])

    blocked('fresh disk', 'WZ_RESTART_NEED', path=shipped / DISK)
    sample(raw, 2, 13)
    blocked('no H', 'WZ_RESTART_NEED')
    sample(raw, 2, 14, handoff=True)
    blocked('empty H target', 'WZ_RESTART_VOLUME')
    size, base, state = target(work, 2)
    write_fixture(raw, size, {**base, STATE_B * SECTOR: state})
    change(raw, 0, 0, bytes(440))
    with boot(exe, bios, work, shipped / LANGUAGES['de'] / CD, raw, wizard['de'][1],
              'de wizard after B6', None) as page:
        ui = load_catalog('de')
        page(None, 'RESTART PENDING', ui['WZ_RESTART_PENDING'], ui['WZ_RESTART_HINT'])
        page('f', None)
        page('h', None)
    change(raw, REFS[2].root, 32, b'!')
    blocked('system file missing on repeat', 'WZ_RESTART_FILES')
    write_fixture(raw, size, {**base, STATE_B * SECTOR: state,
                              STATE_A * SECTOR: history(2)[2][0][1]})
    blocked('B6 without A5', 'WZ_PLAN_BAD')
    write_fixture(raw, size, base)
    with case('incomplete and wrong ID') as (page, ui):
        page(None, 'RESTART CONFIRM')
        page('ret', 'DRAFT INVALID', ui['WZ_DRAFT_SHORT'])
        for digit in f'{DISK_ID ^ 1:08X}':
            page(digit, 'DRAFT DIGIT')
        page('ret', 'DRAFT INVALID', ui['WZ_DRAFT_WRONG'])
    blocked('backup attached', 'WZ_MEDIA_DISKS', backup=backup)
    blocked('wrong serial', 'FR_SOURCE_BAD', serials=('WRONG-TARGET',))
    blocked('slave attached', 'WZ_MEDIA_DISKS', slave=backup)
    wrong = bytearray(state)
    wrong[83 + 64] = 4
    for name, lba, offset, data, reason in (
            ('foreign disk ID', 0, 440, b'!', 'IP_DISK'),
            ('visible L1', TABLES[1], 450, b'\x06', 'WZ_PREFIX'),
            ('hidden target', 0, 466, b'\x1b', 'WZ_PREFIX'),
            ('inactive target', 0, 462, b'\x00', 'WZ_PREFIX'),
            ('retyped shared L3', TABLES[3], 450, b'\x17', 'IP_LAYOUT'),
            ('resized shared L1', TABLES[1], 458, b'!', 'IP_LAYOUT'),
            ('changed EBR boot code', TABLES[2], 0, b'!', 'WZ_FOREIGN'),
            ('changed GPT area', 1, 0, b'!', 'WZ_FOREIGN'),
            ('torn B6', STATE_B, 0, state[:84], 'WZ_PLAN_BAD'),
            ('second entry advanced', STATE_B, 0, seal(wrong), 'WZ_PLAN_BAD'),
            ('no VBR signature', START[2], 510, bytes(2), 'WZ_RESTART_VOLUME'),
            ('foreign volume', START[2], 67, b'!', 'WZ_RESTART_VOLUME'),
            ('backup VBR differs', START[2] + 6, 201, b'!', 'WZ_RESTART_VOLUME'),
            ('missing IO.SYS', REFS[2].root, 0, b'\xe5', 'WZ_RESTART_FILES'),
            ('different FATs', REFS[2].order[5], 20, bytes(4), 'WZ_RESTART_FILES'),
            ('cross-linked files', REFS[2].root, 64 + 26, b'\x05', 'WZ_RESTART_FILES')):
        write_fixture(raw, size, base)
        change(raw, lba, offset, data)
        blocked(name, reason)

    for name, lba, offset in (('MBR', 0, 11), ('system file', REFS[2].root + 24, 0),
                              ('volume label', START[2], 71)):
        write_fixture(raw, size, base)
        with case(name + ' changed after ID') as (page, ui):
            review(page, ui, 2)
            change(raw, lba, offset, b'!')
            if lba == START[2]:
                change(raw, lba + 6, offset, b'!')
            page('ret', 'BLOCKED', ui['IP_CHANGED'])

    for fault in ('write', 'flush'):
        write_fixture(raw, size, base)
        with case(fault, writes=(STATE_B,), fault=fault) as (page, ui):
            review(page, ui, 2)
            page('ret', 'BLOCKED', ui['WZ_RESTART_IO'])
        with case(fault + ' cold return', cut=True) as (page, ui):
            review(page, ui, 2, first=fault == 'write')
            page('esc', 'END')

    if freedos:
        write_fixture(raw, size, with_freedos(work, base))
        with case('FreeDOS P2', writes=(STATE_B,), guest='RB P2 DOS PASS') as (page, ui):
            review(page, ui, 2)
            page('ret', 'RESTART BOOT')
    if any(sha256(p) != h for p, h in original.items()):
        raise ValueError('A shipped file changed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    parser.add_argument('--kit', type=Path)
    parser.add_argument('--freedos', action='store_true')
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=ROOT / 'build') as tmp:
        folder = Path(tmp)
        binaries = builds('installer')
        kit, shipped, _, _ = package(folder, binaries)
        if options.kit and sha256(kit) != sha256(options.kit):
            raise ValueError('Installer package differs from the submitted kit')
        campaign(options.qemu, options.bios, folder, shipped, binaries, options.freedos)
        print(f'{kit.name} {sha256(kit)} Setup restart checks passed', flush=True)
