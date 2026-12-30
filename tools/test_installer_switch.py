"""Exercise the sealed F7 switch and cold recovery on disposable QEMU disks."""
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
from test_install_plan import END, HIDE_P1, SHOW_P2, SHOW_P3, START, SYSTEMS
from test_installer import CD, STATE_B, boot, check_changes, package, reverse
from test_installer_restart import REFS, change
from test_installer_verify import CONFIG, boot_fields, enter, records

JOURNAL = STATE_B + 1
CHANGES = reverse(HIDE_P1) + reverse(SHOW_P3)


def expected_sectors(base, first=3, changes=CHANGES, *, history=None):
    """Independent switch oracle for the two FAT fixtures, including both evidence chains."""
    before = base[0]
    after = bytearray(before)
    for _, _, offset, old, new in changes:
        if after[offset] != old:
            raise ValueError('Unexpected isolated MBR fixture')
        after[offset] = new
    ref = REFS[first]
    digest = [0, 0]

    def add(lba, normalize=False):
        data = base.get(lba * SECTOR, b'').ljust(SECTOR, b'\0')
        if normalize:  # volatile FAT32 free-count and allocation hint
            data = data[:488] + bytes(8) + data[496:]
        for n, part in enumerate((data[:508], data[508:])):
            digest[n] = crc32(struct.pack('<III', digest[n], lba, crc32(part)))

    fats = ref.order[4:6] if ref.bits == 32 else (64, 257)
    for lba in (ref.start, *fats, ref.start):
        add(lba)
    if ref.bits == 32:
        for delta in (1, 2, 6, 7, 8):
            add(ref.start + delta)
            add(ref.start + delta, delta in (1, 7))
    add(ref.root)
    for cluster in range(3, 6):
        lba = ref.root + 8 * cluster if ref.bits == 32 else ref.first_unowned + 64 * cluster
        add(lba)
        add(lba)  # all bytes after the 11-byte test file are zero
    config, old_crc, vbr, *trial = boot_fields(base, first)
    serial = struct.unpack_from('<I', base[ref.start * SECTOR], 39 if ref.bits == 16 else 67)[0]
    if history:  # Approval advanced A. Both switches bind the original draft in B.
        config = crc32(base[CONFIG[1] * SECTOR][:508])
    tag = b'RBNEXT02' if history else b'RBNEXT01'
    parent = struct.pack('<2I', *(crc32(r[:508]) for r in history)) if history else bytes(8)
    head = struct.pack('<8s13I', tag, 2, config, old_crc, crc32(after), serial, vbr, *trial, *digest)
    return bytes(after), seal(head + before[:440] + parent + bytes(4))


def campaign(exe, bios, work, shipped, scope, *, raw=None, continued=False):
    programs = builds('setup-switch', embedded=True)
    raw = raw or work / 'fixture.raw'
    oracle = work / 'expected.raw'
    size, _, base, pending, _, ready = records(work, 3)
    before = base[0]
    after, intent = expected_sectors(base)

    def image(blocks=ready, mbr=before, journal=bytes(SECTOR), path=raw):
        write_fixture(path, size, {**blocks, 0: mbr, JOURNAL * SECTOR: journal})

    def compare(mbr, journal):
        image(mbr=mbr, journal=journal, path=oracle)
        subprocess.run(['qemu-img', 'compare', '-q', '-f', 'raw', '-F', 'raw', raw, oracle], check=True)

    @contextmanager
    def case(name, lang='en', **options):
        with boot(exe, bios, work, shipped / LANGUAGES[lang] / CD, raw, programs[lang][1],
                  lang + ' F7 ' + name, None, switch=True, **options) as page:
            yield page, load_catalog(lang)

    def review(page, ui, resume=False, cut=0):
        rows = page(None, 'SWITCH REVIEW', ui['WZ_SWITCH_RESUME' if resume else 'WZ_SWITCH_NEW'],
                    ui['WZ_SWITCH_LIMIT'], ui['WZ_HD_CONFIRM'], f'0x{JOURNAL:08X}', timeout=120)
        if (rows[8][:40].split() != ['P3', *SYSTEMS[2].split()]
                or rows[9].split() != ['->', 'P1', *SYSTEMS[0].split()]):
            raise ValueError('Wrong source or target in F7')
        check_changes(rows[:17], ui, [item for item in CHANGES if item[2] >= cut])

    def confirm(page, ui, **options):
        review(page, ui, **options)
        enter(page, f'{DISK_ID:08X}')
        page(None, 'SWITCH READY', ui['WZ_HD_KEYS'])
        page('ret', 'SWITCH CONFIRM', ui['WZ_HD_ASK'])

    def blocked(name, reason):
        with case(name) as (page, ui):
            page(None, 'BLOCKED', ui['WZ_SWITCH_HOLD'], ui[reason], timeout=120)

    def cold():
        with case('cold complete') as (page, ui):
            page(None, 'SWITCH INTACT', ui['WZ_SWITCH_DONE'], ui['WZ_SWITCH_LIMIT'], timeout=120)

    if scope in ('all', 'guards'):
        image(pending)
        blocked('unapproved', 'WZ_SWITCH_NEED')
        image()
        change(raw, 0, 40, b'!')
        blocked('unknown code', 'WZ_HD_FOREIGN')
        image()
        change(raw, JOURNAL + 1, 200, b'!')
        blocked('occupied slack', 'WZ_HD_USED')
        image()
        change(raw, STATE_B + 4, 0, before)  # first write of an interrupted F6 deployment
        blocked('HDD deployment in progress', 'WZ_HD_USED')
        image(mbr=after)
        blocked('unauthorized switch', 'WZ_SWITCH_BAD')
        image(journal=seal(intent[:53] + bytes([intent[53] ^ 1]) + intent[54:]))
        blocked('resealed wrong intent', 'WZ_SWITCH_BAD')
        image(mbr=before[:482] + after[482:], journal=intent)
        blocked('out-of-order change', 'WZ_SWITCH_BAD')
        image(mbr=after[:447] + before[447:], journal=intent[:65] + bytes(447))
        blocked('incomplete intent and torn MBR', 'WZ_SWITCH_BAD')
        image(journal=intent)
        change(raw, REFS[3].root + 24, 100, b'!')
        blocked('changed first file slack', 'WZ_SWITCH_BAD')
        for cut in (451, 479):
            image(mbr=after[:cut] + before[cut:], journal=intent)
            with case(f'cold MBR cut {cut}') as (page, ui):
                review(page, ui, resume=True, cut=cut)
        image(journal=intent[:65] + bytes(447))
        with case('cold torn intent', 'de') as (page, ui):
            confirm(page, ui, resume=True)
        image(journal=intent)
        with case('cold intent') as (page, ui):
            confirm(page, ui, resume=True)
        with boot(exe, bios, work, shipped / LANGUAGES['en'] / CD,
                  raw, builds('setup-hdd', embedded=True)['en'][1], 'F6 after intent', None,
                  deploy=True) as page:
            page(None, 'BLOCKED', load_catalog('en')['WZ_HD_USED'])
        image()
        with case('occupied last byte') as (page, ui):
            confirm(page, ui)
            change(raw, END[1], 511, b'!')
            page('y', 'BLOCKED', ui['WZ_USED'], f'0x{END[1]:08X}')
        image()
        with case('first system changed') as (page, ui):
            confirm(page, ui)
            change(raw, REFS[3].root + 24, 100, b'!')
            page('y', 'BLOCKED', ui['IP_CHANGED'])
        image()
        with case('cancel scan') as (page, ui):
            confirm(page, ui)
            page('y', 'SWITCH CHECK', ui['WZ_NEXT_SCAN'])
            page('esc', 'BLOCKED', ui['FR_CANCEL'])
        compare(before, bytes(SECTOR))

        # In the opposite direction a torn MBR can have no active primary.
        # The two entries have identical display names and distinct identities.
        _, _, other, *_, approved = records(work, 2, order=[(2, 2), (3, 2), (1, 1)])
        changes = reverse(SHOW_P2) + SHOW_P3
        target, journal = expected_sectors(other, 2, changes)
        image(approved, target[:467] + other[0][467:], journal)
        with case('P2 to P3 with duplicate profiles and no active partition') as (page, ui):
            rows = page(None, 'SWITCH REVIEW', ui['WZ_SWITCH_RESUME'], timeout=120)
            if (rows[8][:40].split() != ['P2', *SYSTEMS[1].split()]
                    or rows[9].split() != ['->', 'P3', *SYSTEMS[1].split()]):
                raise ValueError('Repeated profile lost its slot')
            check_changes(rows[:17], ui, SHOW_P3)

        *_, dos = records(work, 1, order=[(1, 1), (3, 3), (2, 2)])
        image(dos, dos[0])
        with case('FAT16 first') as (page, ui):
            rows = page(None, 'SWITCH REVIEW', ui['WZ_SWITCH_NEW'], timeout=120)
            check_changes(rows[:17], ui, HIDE_P1 + SHOW_P3)

    span = END[1] - START[1] + 1
    for name, lang, cut, writes in (('normal', 'de', 0, (JOURNAL, 0)), ('recovery', 'en', 447, (0,))):
        if scope in ('all', name):
            if continued:
                compare(before, bytes(SECTOR))
            else:
                image(mbr=after[:cut] + before[cut:], journal=intent if cut else bytes(SECTOR))
            with case(name, lang, writes=writes, minimum_reads=span) as (page, ui):
                confirm(page, ui, resume=bool(cut), cut=cut)
                page(ui['WZ_TRIAL_KEY'].lower(), 'SWITCH CHECK', ui['WZ_NEXT_SCAN'])
                page(None, 'SWITCH DONE', ui['WZ_SWITCH_DONE'], ui['WZ_SWITCH_LIMIT'], timeout=900)
            compare(after, intent)
            cold()

    for name, lba in (('journal', JOURNAL), ('mbr', 0)):
        for fault in ('write', 'flush'):
            if scope not in ('all', name + '-' + fault):
                continue
            # One injected failure per guest, always at its first write or flush.
            prior = intent if lba == 0 else intent[:65] + bytes(447)
            image(journal=prior)
            with case(name + ' ' + fault, writes=(lba,), fault=fault, minimum_reads=span) as (page, ui):
                confirm(page, ui, resume=True)
                page('y', 'SWITCH CHECK', ui['WZ_NEXT_SCAN'])
                page(None, 'BLOCKED', ui['WZ_SWITCH_IO'], timeout=900)
            # QEMU exposes the changed bytes after a simulated flush error.
            completed = fault == 'flush'
            committed = completed and lba == 0
            compare(after if committed else before, intent if completed else prior)
            if committed:
                cold()
            else:
                with case('cold after ' + name + ' ' + fault) as (page, ui):
                    review(page, ui, resume=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    parser.add_argument('--kit', type=Path)
    parser.add_argument('--case', default='all', choices=('all', 'guards', 'normal', 'recovery',
                        'journal-write', 'journal-flush', 'mbr-write', 'mbr-flush'))
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=ROOT / 'build') as tmp:
        folder = Path(tmp)
        kit, shipped, _, _ = package(folder, builds('installer'))
        if options.kit and sha256(kit) != sha256(options.kit):
            raise ValueError('Installer package differs from the submitted kit')
        original = {p: sha256(p) for p in shipped.rglob('*') if p.is_file()}
        campaign(options.qemu, options.bios, folder, shipped, options.case)
        if any(sha256(p) != h for p, h in original.items()):
            raise ValueError('A shipped file changed')
        print(f'{kit.name} {sha256(kit)} F7 {options.case} passed', flush=True)
