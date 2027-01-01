"""Install the joint HDD menu from F2, then cold-boot both entries without a CD."""
import argparse
from contextlib import contextmanager
from pathlib import Path
import struct
import subprocess
import tempfile
from zlib import crc32

from build_hdd import ROOT, SECTOR, write_fixture
from config_records import seal
from install_reference import DISK_ID
from rescue_text import load_catalog
from setup_toolchain import sha256
from test_fat_format_plan import LANGUAGES, builds
from test_install_plan import START, SYSTEMS
from test_installer import BACKUP, CD, boot, package
from test_installer_follow import LBAS, history, progress
from test_installer_hdd import SAVED, deployment
from test_installer_restart import PASS, REFS, change
from test_installer_second import HOLD, MEDIA
from test_installer_switch import JOURNAL
from test_installer_verify import CONFIG, boot_fields, enter


def deployed_pair(work, build, first, second, profile, serial, dos=False, *, pair_only=False):
    size, base = history(work, second, profile, serial, dos, pair_only=pair_only)
    records = progress(base, second, serial, dos)
    base.update({lba * SECTOR: value for lba, value in zip(LBAS, records)})
    # First approved configuration, second pre-deployment MBR and last F3 receipt.
    # The approved flags occupy generation 3 in A. F7 and both HDD
    # formats bind the original generation 2 draft retained in B.
    config = crc32(base[CONFIG[1] * SECTOR][:508])
    _, mbr, *rest = boot_fields(base, first)
    proof = seal(struct.pack('<8s10I', b'RBHDD002', mbr, config, *rest, 2,
                             crc32(records[2][:508])).ljust(SECTOR, b'\0'))
    steps = deployment(build, base, proof, 'setup-pair-stage2')
    final = {**base, **{lba * SECTOR: value for lba, value in steps}}
    # Only the two active flags and two visibility bits may change.
    other = bytearray(final[0])
    for slot in (first, second):
        other[446 + (slot - 1) * 16] ^= 0x80
        other[450 + (slot - 1) * 16] ^= 0x10
    views = (bytes(other), final[0])
    return size, base, steps, final, views


def campaign(exe, bios, work, shipped, scope):
    dos = scope == 'freedos'
    first, second, lang = {'duplicates': (2, 3, 'de'), 'freedos': (3, 2, 'en')}.get(scope, (3, 1, 'en'))
    profile = 1 if second == 1 else 2
    serial = 0x93456781 if second == 1 else None
    raw, oracle = work / 'pair.raw', work / 'expected.raw'
    build, installer = builds('setup-pair', embedded=True)[lang]
    _, menu = builds('setup-pair-stage2', embedded=True)[lang]
    ui = load_catalog(lang)
    size, base, steps, final, views = deployed_pair(
        work, build, first, second, profile, serial, dos, pair_only=scope == 'duplicates')

    @contextmanager
    def case(name, *, cd=False, **options):
        medium = shipped / LANGUAGES[lang] / CD if cd else None
        with boot(exe, bios, work, medium, raw, installer if cd else menu,
                  f'{lang} pair {scope} {name}', None, pair=cd, **options) as page:
            yield page

    def compare(active):
        write_fixture(oracle, size, {**final, 0: views[active]})
        subprocess.run(['qemu-img', 'compare', '-q', '-f', 'raw', '-F', 'raw', raw, oracle], check=True)

    def review(rows, active):
        for i, (slot, os) in enumerate(((first, first), (second, profile))):
            fields = [str(i + 1), f'P{slot}', *SYSTEMS[os - 1].split(), f'FAT{REFS[slot].bits}',
                      'VBR', f'0x{START[slot]:08X}']
            if i == active:
                fields.append(ui['WZ_PAIR_CURRENT'])
            if rows[10 + 2 * i].split() != fields:
                raise ValueError(f'Incorrect HDD entry {i + 1}: {rows[10 + 2 * i]}')
        if (scope == 'duplicates' and rows[14].strip()
                or scope != 'duplicates' and ui['WZ_HD_PLANNED'] not in rows[14]):
            raise ValueError('Unexpected third entry')

    def confirm(page, n=0):
        rows = page(None, 'HDD REVIEW', ui['WZ_HD_RESUME' if n else 'WZ_PAIR_INSTALL'],
                    ui['WZ_HD_TAIL'], ui['WZ_HD_CONFIRM'])
        review(rows, 1)
        if rows[16].split()[-1] != str(len(steps) - 1 - n):
            raise ValueError('Incorrect L2 sector count')
        enter(page, f'{DISK_ID:08X}')
        page(None, 'HDD READY', ui['WZ_HD_KEYS'])
        page('ret', 'HDD CONFIRM', ui['WZ_HD_ASK'], ui['WZ_HD_YES'])

    def select(page, active, target):
        review(page(None, 'PAIR MENU', ui['WZ_PAIR_MENU'], ui['WZ_PAIR_START'], ui['READ_ONLY']), active)
        for key in ('0', '3', 'v'):
            page(key, None)
        if target != active:
            page(str(target + 1), 'PAIR MENU')
            review(page('ret', 'PAIR CONFIRM', ui['WZ_PAIR_CHANGE'], ui['WZ_PAIR_CONFIRM']), active)
            return ui['WZ_TRIAL_KEY'].lower()
        return 'ret'

    def transfer(active, target):
        with case(f'boot {active + 1} -> {target + 1}', writes=(0,) if active != target else (),
                  guest='RB P2 DOS PASS' if dos and target else PASS) as page:
            page(select(page, active, target), 'HDD BOOT')
        compare(target)

    if scope == 'guards':
        for lba in (JOURNAL, HOLD, MEDIA, *LBAS, SAVED, SAVED + 1):
            write_fixture(raw, size, final)
            change(raw, lba, 8, bytes([final[lba * SECTOR][8] ^ 1]))
            with case(f'bad proof {lba}') as page:
                page(None, 'BLOCKED', ui['WZ_HD_HOLD'])
        for slot in (first, second):
            write_fixture(raw, size, final)
            with case(f'changed P{slot} after review') as page:
                key = select(page, 1, 0)
                offset = REFS[slot].root + 24 if slot == first else REFS[slot].first_unowned + 3 * 64
                change(raw, offset, 0, b'!')
                page(key, 'BLOCKED', ui['WZ_HD_HOLD'])
        write_fixture(raw, size, final)
        change(raw, 0, 446, views[0][446:447])
        change(raw, 0, 482, views[0][482:483])
        with case('non-prefix MBR') as page:
            page(None, 'BLOCKED', ui['WZ_HD_HOLD'])
        write_fixture(raw, size, final)
        with case('second disk attached', backup=shipped / BACKUP) as page:
            page(None, 'BLOCKED', ui['WZ_MEDIA_DISKS'])
        with case('cancel switch') as page:
            select(page, 1, 0)
            page('j', None)
            page('esc', 'HDD STOP', ui['WZ_PAIR_STOP'])
        compare(1)
        for lba in (JOURNAL, HOLD, MEDIA, *LBAS):
            write_fixture(raw, size, {**base, lba * SECTOR: bytes(SECTOR)})
            with case(f'incomplete history {lba}', cd=True) as page:
                page(None, 'BLOCKED', ui['WZ_HD_HOLD'])
        return

    if scope == 'cuts':
        for target in (0, 1):
            # The only three distinct mixed sectors between P1 and P3.
            for cut in (447, 451, 479):
                mixed = views[target][:cut] + views[1 - target][cut:]
                write_fixture(raw, size, {**final, 0: mixed})
                with case(f'cancel cut {cut}') as page:
                    page(None, 'PAIR CONFIRM', ui['WZ_PAIR_RESUME'])
                    page(str(2 - target), None)
                    page('ret', None)
                    page('esc', 'HDD STOP')
                with case(f'resume {target + 1} cut {cut}', writes=(0,), guest=PASS) as page:
                    page(None, 'PAIR CONFIRM', ui['WZ_PAIR_RESUME'], ui['WZ_PAIR_CONFIRM'])
                    page('y', 'HDD BOOT')
                compare(target)
        for fault in ('write', 'flush'):
            write_fixture(raw, size, final)
            with case(fault, writes=(0,), fault=fault) as page:
                page(select(page, 1, 0), 'BLOCKED', ui['WZ_PAIR_IO'])
            active = int(fault == 'write')
            compare(active)
            transfer(active, 0)
        return

    n = 3 if dos else 0
    write_fixture(raw, size, {**base, **{lba * SECTOR: value for lba, value in steps[:n]}})
    with case('install', cd=True, writes=tuple(dict(steps[n:])), minimum_reads=256000) as page:
        confirm(page, n)
        page(ui['WZ_TRIAL_KEY'].lower(), 'HDD DONE', ui['WZ_HD_DONE'], ui['WZ_HD_NEXT'])
    compare(1)
    transfer(1, 1)
    transfer(1, 0)
    with case('F2 after switch', cd=True) as page:
        page(None, 'HDD INTACT', ui['WZ_HD_OK'])
    compare(0)
    transfer(0, 0)
    transfer(0, 1)


CASES = ('fat16', 'duplicates', 'cuts', 'guards')
if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    parser.add_argument('--case', default='all', choices=('all', 'freedos', *CASES))
    parser.add_argument('--freedos', action='store_true', help='Include a FreeDOS kernel transfer on P2')
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=ROOT / 'build') as tmp:
        folder = Path(tmp)
        kit, shipped, _, _ = package(folder, builds('installer'))
        original = {p: sha256(p) for p in shipped.rglob('*') if p.is_file()}
        for name in (CASES + ('freedos',) * options.freedos if options.case == 'all' else [options.case]):
            campaign(options.qemu, options.bios, folder, shipped, name)
        if any(sha256(p) != h for p, h in original.items()):
            raise ValueError('A shipped file changed')
        print(f'{kit.name} {sha256(kit)} F2 {options.case} passed', flush=True)
