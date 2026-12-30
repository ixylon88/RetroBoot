"""Exercise the third FAT, media handoff and Setup using the shared F4/F3 oracles."""
import argparse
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
from test_fat_format_write import formatted_fat16, formatted_fat32
from test_install_plan import END, START
from test_installer import CD, STATE_A, STATE_B, boot, package
from test_installer_follow import campaign as restart, overlay
from test_installer_restart import PASS, REFS, check_cd_release, review, target
from test_installer_second import campaign as prepare
from test_installer_switch import campaign as first_switch
from test_installer_third import THIRD, approved, campaign as switch, three_systems
from test_installer_verify import check_approved, consent, records, reference_code, trial

FAT = ('guards', 'fat16', 'fat32', 'resume', 'handoff', 'write', 'flush', 'cold')
# (third primary, profile). Exercise the older FAT16 editions after two
# identical Windows 95 B installations, and 98 SE on the last primary.
PROFILES = {'adopt': (1, 1), 'rtm': (1, 5), 'osr1': (1, 6), 'duplicates': (2, 3),
            'win98': (3, 3), 'win98fe': (2, 4), 'me': (2, 7)}
RUN = ('guards', *PROFILES, 'resume', 'faults')
CASES = tuple('fat-' + n for n in FAT) + tuple('run-' + n for n in RUN)


def fixture(work, order):
    slot = order[-1][0]
    size, base, after, intent = approved(work, order)
    ref = REFS[slot]
    body = struct.pack('<III', crc32(intent[:508]), ref.start, ref.length)
    fat = (formatted_fat16 if slot == 1 else formatted_fat32)(ref, DISK_ID)
    steps = [(THIRD + 1, seal((b'RBFMT301' + body).ljust(SECTOR, b'\0'))),
             *((lba, data) for lba, data in fat.items() if any(data)),
             (THIRD + 2, seal((b'RBMED301' + body).ljust(SECTOR, b'\0')))]
    return size, {**base, 0: after, THIRD * SECTOR: intent}, steps, base[0], order


def install_volume(raw, base, slot):
    """Simulate external Setup on the active primary alone. Retain the actual MBR and L2."""
    with raw.open('r+b') as disk:
        for offset, extent in base.items():
            if START[slot] * SECTOR <= offset < (END[slot] + 1) * SECTOR:
                if offset + len(extent) > (END[slot] + 1) * SECTOR:
                    raise ValueError('Setup fixture exceeds target')
                disk.seek(offset)
                disk.write(extent)


def chain(exe, bios, work, shipped, raw, freedos):
    """Start at first Setup return. Never replace the disk between the three approvals."""
    order = three_systems(2, 2)
    size, older, base, pending, _, ready = records(work, 3, order=order)
    restarts = builds('setup-restart', embedded=True)
    _, initial, _ = target(work, 3, order)
    write_fixture(raw, size, initial)

    def visit(name, lang, writes, **kw):
        return boot(exe, bios, work, shipped / LANGUAGES[lang] / CD, raw, restarts[lang][1],
                    lang + ' F5 ' + name, None, restart=True, writes=writes, **kw)

    def compare(blocks):
        oracle = work / 'expected.raw'
        write_fixture(oracle, size, blocks)
        subprocess.run(['qemu-img', 'compare', '-q', '-f', 'raw', '-F', 'raw', raw, oracle], check=True)

    with visit('restart', 'de', (STATE_B,), guest=PASS) as page:
        review(page, load_catalog('de'), 3, order=order)
        page('ret', 'RESTART BOOT')
    check_cd_release(work, True)
    compare(base)
    with visit('trial', 'en', (STATE_A,), trial=True, guest=PASS) as page:
        code = trial(page, load_catalog('en'))
        if code != reference_code(base, 3):
            raise ValueError('First trial reference changed')
        page('ret', 'TRIAL BOOT')
    check_cd_release(work, True)
    compare(pending)
    with visit('approval', 'de', (older, STATE_B)) as page:
        ui = load_catalog('de')
        consent(page, ui, code, older)
        rows = page(ui['WZ_TRIAL_KEY'].lower(), 'APPROVED', ui['WZ_TRIAL_DONE'], ui['WZ_TRIAL_STOP'])
        check_approved(rows, ui, order)
    compare(ready)

    first_switch(exe, bios, work, shipped, 'normal', raw=raw, continued=True)
    prepare(exe, bios, work, shipped, 'fat16', freedos, raw=raw)
    # P1 simulates DOS Setup replacing the FAT16 volume serial.
    dos = {}
    overlay(work, dos, 1, 1, 0x93456781, False)
    install_volume(raw, dos, 1)
    restart(exe, bios, work, shipped, 'adopt', raw=raw)


def campaign(exe, bios, work, shipped, name, freedos):
    if name == 'chain':
        chain(exe, bios, work, shipped, work / 'complete.raw', freedos)
        phase, scope = 'fat', 'fat32'
    else:
        phase, scope = name.split('-')
    if phase == 'fat':
        slot, last = {'fat32': (2, 2), 'p3': (3, 3)}.get(scope, (1, 1))
    else:
        slot, last = PROFILES.get(scope, (2, 2))
    order = three_systems(slot, last)
    data = fixture(work, order)
    raw = None
    if phase == 'fat':
        if slot != 1:
            scope = 'fat32'
            # Keep the actual F1 disk for the entire F9 and F10 path.
            raw = work / 'complete.raw'
            switch(exe, bios, work, shipped, 'normal', raw=raw, order=order, continued=name == 'chain')
        prepare(exe, bios, work, shipped, scope, freedos, final=data, raw=raw)
        if not raw:
            return
        scope = 'win98' if slot == 3 else 'freedos' if freedos else 'fat32'
    size, base, steps, _, _ = data
    for lba, sector in (steps[0], steps[-1]):
        base[lba * SECTOR] = sector
    overlay(work, base, slot, last, 0x93456781 if scope == 'adopt' else None, scope == 'freedos')
    if raw:
        install_volume(raw, base, slot)
    restart(exe, bios, work, shipped, scope, final=(size, base, order), raw=raw)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    parser.add_argument('--case', default='all', choices=('all', 'fat', 'run', 'run-freedos', 'fat-p3', 'chain', *CASES))
    parser.add_argument('--freedos', action='store_true', help='Check C: externally and boot FreeDOS on P2')
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=ROOT / 'build') as tmp:
        folder = Path(tmp)
        kit, shipped, _, _ = package(folder, builds('installer'))
        original = {p: sha256(p) for p in shipped.rglob('*') if p.is_file()}
        # Longer full-disk chains and standalone FreeDOS are opt-in.
        cases = CASES if options.case in ('all', 'run', 'fat') else (options.case,)
        for name in cases:
            if options.case in ('all', name.split('-')[0], name):
                campaign(options.qemu, options.bios, folder, shipped, name, options.freedos)
        if any(sha256(p) != h for p, h in original.items()):
            raise ValueError('A shipped file changed')
        print(f'{kit.name} {sha256(kit)} F9/F10 {options.case} passed', flush=True)
