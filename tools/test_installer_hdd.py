"""Install from the shipped F6 CD, boot with no CD and repair only the reviewed MBR code."""
import argparse
from contextlib import contextmanager
from pathlib import Path
import struct
import subprocess
import tempfile
from zlib import crc32

from build_hdd import ROOT, SECTOR, directory_entry, patch_mbr, seal_sum, write_fixture
from config_records import seal
from install_reference import DISK_ID
from installer_draft import UUIDS
from package_mbr_recovery import set_fixture_identity
from rescue_text import load_catalog
from setup_toolchain import sha256
from test_dos_countdown import compare
from test_fat_format_plan import LANGUAGES, builds
from test_install_plan import START, SYSTEMS
from test_installer import BACKUP, CD, ORIGINAL, STATE_A, STATE_B, boot, package
from test_installer_restart import PASS, PLANS, change
from test_installer_verify import CONFIG, boot_fields, consent, enter, records, reference_code, trial

# Explicit offsets on the enrolled 8 GB disk, independent of the writer table.
L2, ROOT_LBA, SAVED = 11518668, 11518921, 11518969
BOOT, STAGE = SAVED + 4, SAVED + 20


def installation(work, build, slot, generation=2, dos=False, serial=None, legacy=False, *, order=None):
    """Build the expected complete HDD from independent file and sector layouts."""
    size, _, base, pending, staged, ready = records(
        work, slot, generation, dos, serial, legacy, order=order)
    if slot == 1:
        base[0] = bytes(440) + base[0][440:]
    elif slot == 3:
        base[0] = (build / 'setup-native.bin').read_bytes() + base[0][440:]
    pending[0] = staged[0] = ready[0] = base[0]
    config, mbr, *rest = boot_fields(base, slot, dos)
    proof = seal(struct.pack('<8s9I', b'RBHDD001', mbr, config, *rest, generation).ljust(SECTOR, b'\0'))
    return size, base, pending, staged, ready, deployment(build, ready, proof, 'setup-stage2')


def deployment(build, ready, proof, stage_name, baseline=None):
    """Expected L2 files in publication order, without the generated writer table."""
    steps = [(SAVED, ready[0]), (SAVED + 1, proof)]
    loader = bytearray((build / 'osr2-bootstrap.bin').read_bytes())
    struct.pack_into('<H', loader, 6, len(loader))
    loader = seal_sum(loader, 8)
    stage = (build / (stage_name + '.bin')).read_bytes()
    fat = bytearray(ready[(L2 + 1) * SECTOR])
    directory = bytearray(ready[ROOT_LBA * SECTOR])
    files = [
            (b'RBSTART BIN', 6, SAVED, ready[0] + proof),
            (b'RBBOOT  SYS', 7, BOOT, loader), (b'RBSTG2  BIN', 11, STAGE, stage)]
    if baseline:
        for index, suffix in enumerate((b'A', b'B')):
            start = SAVED + 168 + index * 4
            files.append((b'RBTXN   ' + suffix + b'  ', 48 + index, start, baseline))
            steps.extend((start + n, baseline[n * SECTOR:(n + 1) * SECTOR]) for n in (1, 2, 0))
    for n, (name, first, lba, data) in enumerate(files, 4):
        directory[32 * n:32 * (n + 1)] = directory_entry(name, first, len(data))
        count = (len(data) + 2047) // 2048
        struct.pack_into(f'<{count}H', fat, first * 2, *range(first + 1, first + count), 0xffff)
        if lba in (BOOT, STAGE):
            for i in range(0, len(data), SECTOR):
                sector = data[i:i + SECTOR].ljust(SECTOR, b'\0')
                if any(sector):
                    steps.append((lba + i // SECTOR, sector))
    vbr = bytearray((build / 'osr2-vbr.bin').read_bytes())
    vbr[3:62] = ready[L2 * SECTOR][3:62]
    struct.pack_into('<IH', vbr, 66, BOOT, len(loader) // SECTOR)
    steps.extend([(L2 + 1, bytes(fat)), (L2 + 127, bytes(fat)), (ROOT_LBA, bytes(directory)),
                  (L2, seal_sum(vbr, 72)), (0, patch_mbr(ready[0], (build / 'restore-stage1.bin').read_bytes(), L2))])
    if (len(dict(steps)) != len(steps) or set(CONFIG + (STATE_A, STATE_B)) & dict(steps).keys()
            or any(not L2 <= lba < L2 + 128457 for lba, _ in steps[:-1])):
        raise ValueError('Invalid or overlapping write list')
    return steps


def campaign(exe, bios, work, shipped, freedos):
    programs = {source: builds(stem, embedded=True) for source, stem in
                (('F5', 'setup-restart'), ('F6', 'setup-hdd'), ('HDD', 'setup-stage2'))}
    raw, expected, vdi = (work / name for name in ('hdd.raw', 'expected.raw', 'hdd.vdi'))
    original = {p: sha256(p) for p in shipped.rglob('*') if p.is_file()}
    with (work / 'clean.raw').open('rb') as clean:
        if (shipped / ORIGINAL).read_bytes() != clean.read(SECTOR):
            raise ValueError('Missing pre-Setup MBR in the kit')

    @contextmanager
    def case(name, lang='en', path=raw, *, source='F6', medium=None, **options):
        cd = None if source == 'HDD' else medium or shipped / LANGUAGES[lang] / CD
        with boot(exe, bios, work, cd, path, programs[source][lang][1], f'{lang} {source} {name}',
                  None, restart=source == 'F5', deploy=source == 'F6', **options) as page:
            yield page, load_catalog(lang)

    def review(page, ui, title, remaining, before, after):
        rows = page(None, 'HDD REVIEW', ui['WZ_HD_' + title], ui['WZ_HD_TAIL'], ui['WZ_HD_CONFIRM'])
        if (rows[17].split() != ['L2', 'LBA', f'0x{L2:08X}', 'MBR', 'CRC32', f'0x{crc32(before[:440]):08X}',
                                 '->', f'0x{crc32(after[:440]):08X}']
                or (remaining and rows[16].split()[-1] != str(remaining))
                or (not remaining and rows[16].strip())):
            raise ValueError('Wrong HDD scope or proposed MBR')
        enter(page, f'{DISK_ID:08X}')
        page(None, 'HDD READY', ui['WZ_HD_KEYS'])
        page('ret', 'HDD CONFIRM', ui['WZ_HD_ASK'], ui['WZ_HD_YES'])

    def blocked(name, reason=None, **options):
        with case(name, **options) as (page, ui):
            page(None, 'BLOCKED', ui['WZ_HD_HOLD'], ui[reason] if reason else ui['READ_ONLY'])

    def transfer(name, lang, slot, dos=False, path=raw, *, order=None):
        order = order or PLANS[slot]
        with case(name, lang, path, source='HDD', guest='RB P2 DOS PASS' if dos else PASS) as (page, ui):
            rows = page(None, 'HDD MENU', ui['WZ_HD_MENU'], ui['WZ_HD_START'], ui['READ_ONLY'])
            if (rows[10][:40].split() != ['>', f'P{slot}', *SYSTEMS[order[0][1] - 1].split()]
                    or rows[10].split()[-1] != f'0x{START[slot]:08X}'
                    or (len(order) > 1 and ui['WZ_HD_PLANNED'] not in rows[12])):
                raise ValueError('Unexpected first HDD choice or pending entry')
            for key in ('0', '2', '3', 'v'):
                page(key, None)
            page('ret', 'HDD BOOT')

    def verify_legacy(size, base, pending, ready):
        # Keep the same VDI from A5/B6 through the first CD-free boot.
        with case('legacy DOS trial', 'de', vdi, source='F5', writes=(STATE_A,),
                  trial=True, guest=PASS) as (page, ui):
            code = trial(page, ui)
            if code != reference_code(base, 1):
                raise ValueError('Wrong trial code for the legacy DOS draft')
            page('ret', 'TRIAL BOOT')
        write_fixture(expected, size, pending)
        compare(vdi, expected)
        blocked('legacy DOS awaiting approval', 'WZ_HD_NEED', path=vdi)
        compare(vdi, expected)
        with case('legacy DOS approval', 'en', vdi, source='F5',
                  writes=(CONFIG[0], STATE_B)) as (page, ui):
            consent(page, ui, code, CONFIG[0])
            page(ui['WZ_TRIAL_KEY'].lower(), 'APPROVED', ui['WZ_TRIAL_DONE'])
        write_fixture(expected, size, ready)
        compare(vdi, expected)

    def cycle(slot, lang, generation=2, dos=False, serial=None, legacy=False, *, order=None):
        size, base, pending, _, ready, steps = installation(
            work, programs['F6'][lang][0], slot, generation, dos, serial, legacy, order=order)
        name = 'FreeDOS' if dos else f'P{slot}' + (' changed DOS serial' if serial else '')
        if order:
            name += ' ' + SYSTEMS[order[0][1] - 1]
        write_fixture(raw, size, base if legacy else ready)
        subprocess.run(['qemu-img', 'convert', '-f', 'raw', '-O', 'vdi', raw, vdi], check=True)
        set_fixture_identity(vdi, UUIDS[0], size // SECTOR, heads=255)
        if legacy:
            name = 'legacy DOS'
            verify_legacy(size, base, pending, ready)
        with case(name + ' install', lang, vdi, writes=tuple(dict(steps)), minimum_reads=256000) as (page, ui):
            review(page, ui, 'INSTALL', len(steps) - 1, ready[0], steps[-1][1])
            page(ui['WZ_TRIAL_KEY'].lower(), 'HDD DONE', ui['WZ_HD_DONE'], ui['WZ_HD_NEXT'])
        write_fixture(expected, size, {**ready, **{lba * SECTOR: data for lba, data in steps}})
        compare(vdi, expected)
        with case(name + ' cold check', lang, vdi) as (page, ui):
            page(None, 'HDD INTACT', ui['WZ_HD_OK'], ui['READ_ONLY'])
        compare(vdi, expected)
        transfer(name, lang, slot, dos, vdi, order=order)
        compare(vdi, expected)
        if legacy:
            # The serial originally prepared by RetroBoot is now stale.
            change(expected, START[1], 39, struct.pack('<I', DISK_ID ^ START[1]))
            blocked('legacy DOS serial reverted', 'WZ_RESTART_VOLUME', lang=lang, path=expected, source='HDD')

    cycle(1, 'de')
    cycle(1, 'en', serial=0x8A012345)
    cycle(1, 'de', serial=0x5D9B9C0F, legacy=True)
    cycle(3, 'de', 3)
    cycle(3, 'en', order=[(3, 7)])
    cycle(2, 'en')
    if freedos:
        cycle(2, 'en', dos=True)

    build = programs['F6']['en'][0]
    size, _, pending, staged, ready, steps = installation(work, build, 2)
    order = tuple(dict(steps))
    final = {**ready, **{lba * SECTOR: data for lba, data in steps}}
    native = (build / 'setup-native.bin').read_bytes()
    write_fixture(expected, size, final)

    def reset(extents=final):
        write_fixture(raw, size, extents)

    def unchanged():
        subprocess.run(['qemu-img', 'compare', '-q', '-f', 'raw', '-F', 'raw', raw, expected], check=True)

    for name, state in [('trial pending', pending), ('profile only', staged)]:
        reset(state)
        blocked(name, 'WZ_HD_NEED')
    reset(ready)
    blocked('backup attached', 'WZ_MEDIA_DISKS', backup=shipped / BACKUP)
    blocked('wrong serial', 'FR_SOURCE_BAD', serials=('WRONG', 'WRONG'))
    change(raw, 0, 64, b'x')
    blocked('unknown original', 'WZ_HD_FOREIGN')
    reset(ready)
    change(raw, 0, 218, bytes.fromhex('00 00 80 07 16 14'))
    blocked('valid Windows clock on foreign code', 'WZ_HD_FOREIGN')
    reset(ready)
    change(raw, SAVED + 2, 100, b'x')
    blocked('occupied L2 slack', 'WZ_HD_USED')
    reset(ready)
    change(raw, STAGE + 1, 0, dict(steps)[STAGE + 1])
    blocked('non-prefix stage', 'WZ_HD_USED')
    reset(ready)
    medium = (shipped / LANGUAGES['en'] / CD).read_bytes()
    release = (build / 'setup-release.bin').read_bytes()
    pos = medium.index(release) + len(release) - 1
    damaged = work / 'damaged.iso'
    damaged.write_bytes(medium[:pos] + bytes([medium[pos] ^ 1]) + medium[pos + 1:])
    blocked('damaged CD release', 'WZ_HD_SOURCE', medium=damaged)
    with case('cancel install') as (page, ui):
        review(page, ui, 'INSTALL', len(steps) - 1, ready[0], final[0])
        page('j', None)  # wrong language
    reset()
    blocked('other release language', lang='de')
    with case('no automatic start', source='HDD') as (page, ui):
        page(None, 'HDD MENU')
        page('esc', 'HDD STOP', ui['WZ_HD_STOP'])
    with case('changed after menu', source='HDD') as (page, ui):
        page(None, 'HDD MENU')
        change(raw, SAVED + 1, 42, b'x')
        page('ret', 'BLOCKED', ui['WZ_HD_BIND'])
    for name, lba, offset in [('other code', 0, 191), ('disk identity', 0, 440), ('reserved', 0, 444),
                              ('partition', 0, 450), ('GPT', 1, 0), ('configuration', CONFIG[0], 91),
                              ('approval', STATE_B, 32), ('original MBR', SAVED, 64),
                              ('binding', SAVED + 1, 44), ('FAT copy', L2 + 127, 25),
                              ('root', ROOT_LBA, 135), ('stage', STAGE, 200), ('bootstrap', BOOT, 101),
                              ('VBR', START[2], 300)]:
        reset()
        change(raw, lba, offset, b'\x9b' if final.get(lba * SECTOR, bytes(SECTOR))[offset] != 155 else b'\x7e')
        blocked('bad ' + name)
    reset()
    change(raw, 0, 0, native)
    change(raw, STAGE + 1, 54, bytes([final[(STAGE + 1) * SECTOR][54] ^ 1]))
    blocked('overwritten MBR and damaged stage')
    reset()
    change(raw, SAVED + 1, 48, b'x')
    blocked('changed binding', 'WZ_HD_BIND', source='HDD')
    reset()
    change(raw, STATE_B, 33, b'x')
    blocked('lost approval', source='HDD')
    reset()
    change(raw, 0, 0, native)
    with case('changed after review') as (page, ui):
        review(page, ui, 'REPAIR', 0, native, final[0])
        change(raw, 0, 43, b'x')
        page('y', 'BLOCKED')
    reset()
    change(raw, 0, 0, native)
    with case('cancel repair') as (page, ui):
        review(page, ui, 'REPAIR', 0, native, final[0])
    # Stop while the data are staged, with the original metadata still live.
    reset(ready)
    n = order.index(L2 + 1)
    with case('interrupted at FAT', writes=order[:n + 1], fault='write') as (page, ui):
        review(page, ui, 'INSTALL', len(steps) - 1, ready[0], final[0])
        page('y', 'BLOCKED', ui['WZ_HD_IO'])
    with case('resume at FAT', writes=order[n:]) as (page, ui):
        review(page, ui, 'RESUME', 4, ready[0], final[0])
        page('y', 'HDD DONE')
    unchanged()
    for name, code in [('erased', bytes(440)), ('native replacement', native),
                       ('torn switch', final[0][:123] + native[123:]),
                       ('changed L2 pointer', final[0][:436] + bytes(4))]:
        change(raw, 0, 0, code)
        with case(name, writes=(0,)) as (page, ui):
            review(page, ui, 'REPAIR', 0, code, final[0])
            page('y', 'HDD DONE')
        unchanged()
    transfer('after repair', 'en', 2)
    for fault in ('write', 'flush'):
        change(raw, 0, 0, native)
        with case('MBR ' + fault, writes=(0,), fault=fault) as (page, ui):
            review(page, ui, 'REPAIR', 0, native, final[0])
            page('y', 'BLOCKED', ui['WZ_HD_IO'])
        with case('cold after MBR ' + fault) as (page, ui):
            if fault == 'write':
                review(page, ui, 'REPAIR', 0, native, final[0])
            else:
                page(None, 'HDD INTACT')
                unchanged()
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
        kit, shipped, _, _ = package(folder, builds('installer'))
        if options.kit and sha256(kit) != sha256(options.kit):
            raise ValueError('Installer package differs from the submitted kit')
        campaign(options.qemu, options.bios, folder, shipped, options.freedos)
        print(f'{kit.name} {sha256(kit)} HDD startup and repair checks passed', flush=True)
