"""Exercise private menus and unchanged installation identities on two BIOS CDs."""
import argparse
from pathlib import Path
import shutil
import tempfile

from build_hdd import ROOT, SECTOR, write_fixture
from build_profile_kit import build_pair
from installer_identity import draft_record, plan_record
from installer_draft import fixture
from installer_layout import DEFAULT_LAYOUT
from installer_profiles import builtin_ids, read_profiles
from profile_editor import save
from rescue_text import load_catalog
from test_dos_countdown import compare
from test_fat_format_plan import LANGUAGES
from test_installer import BACKUP, CD, DISK, STATE_B, boot, package
from test_installer_layout import entries


def campaign(options, work):
    disk = DEFAULT_LAYOUT
    size, _, binding, files = fixture()
    doc, profiles = read_profiles(ROOT / 'profiles/examples/custom.json')
    binaries = build_pair(disk, profiles)
    _, shipped, clean, extents = package(work, binaries, user_profiles=profiles)
    target, expected = work / 'target.vdi', work / 'expected.raw'
    shutil.copyfile(shipped / DISK, target)

    def case(lang, name, drive, **kwargs):
        return boot(options.qemu, options.bios, work, shipped / LANGUAGES[lang] / CD, drive,
                    binaries[lang][1], name, None, backup=shipped / BACKUP, **kwargs)

    # A DOS copy keeps the DOS guard. The two Windows instances share key
    # five and receive independent installation IDs and display names.
    ui = load_catalog('de', profiles)
    original = [(3, 5, 'Win95 Office'), (1, 4, 'DOS 6.22 + Win3.11'), (2, 5, 'Win95 CAD')]
    with case('de', 'save copies', target, writes=(files[1],)) as page:
        page(None, 'SLOTS')
        for slot, key, name in original:
            page(str(slot), 'CHOOSE', '1-5', 'Windows 95 C', 'DOS 6.22 + Win3.11')
            if slot != 1:
                page('4', 'CHOOSE', ui['IP_CHS_FAT'])
            page(str(key), 'SLOTS', name)
        for slot, _, name in original:
            rows = page('ret', 'REVIEW', name)
            if rows[4][52:54] != f'P{slot}':
                raise ValueError('Wrong review order')
        page('ret', 'RESTORE')
        page('r', 'VERIFIED')
        page('s', 'DRAFT CONFIRM', 'RBCFG.B')
        for digit in '52424931':
            page(digit, 'DRAFT DIGIT')
        page(None, 'DRAFT READY')
        page('ret', 'DRAFT SAVED', timeout=120)

    # Independent codes and immutable wire names, unrelated to menu indices.
    order = entries(disk, [(3, 950), (1, 311), (2, 950)])
    records = [dict(e, id=e['slot'], name='dos622/dos622win311' if e['slot'] == 1 else 'win95osr2/win95c')
               for e in order]
    extents[files[1] * SECTOR] = draft_record(**binding, last_id=3, profiles=records, generation=2)
    write_fixture(expected, size, extents)
    compare(target, expected)
    compare(shipped / DISK, clean)
    compare(shipped / BACKUP, clean)

    # Rebuild from CP437 with renamed labels, a different menu order and
    # four further copies. The stored profile keys must remain usable.
    # Exercise the 16-bit memory guard with distinct labels for all
    # 27 slots. DOS on P1 still falls back to the renamed title.
    def names(i):
        return dict(title=f'Long System Name {i}',
                    aliases={f'P{s}': f'Partition {s} Test {i}' for s in (1, 2, 3)})

    dos, win = names(4)['aliases'], names(5)['aliases']
    del dos['P1']
    doc['profiles'][0].update(title='DOS + WfW', aliases=dos)
    doc['profiles'][1].update(title='Win95 C', aliases={**win, 'P3': 'Win95 Büro', 'P2': 'Win95 Werkstatt'})
    for i, key in enumerate(builtin_ids(doc), 1):
        doc['overrides'].setdefault(key, {}).update(names(i))
    for i in range(6, 10):
        doc['profiles'].append(dict(id=f'win{i}', base='win98se', code=1000+i,
                                    allowed_fat=[16 if i % 2 else 32], **names(i)))
    doc['menu'] = ['win95c', 'win6', 'win7', 'win8', 'win9', 'dos622win311']
    path = work / 'PROFILES.JSN'
    save(path, doc, create=True)
    _, profiles = read_profiles(path)
    binaries = build_pair(disk, profiles)
    other = work / 'edited'
    other.mkdir()
    _, shipped, clean, _ = package(other, binaries, user_profiles=profiles)
    labels = [(3, 'Win95 Büro'), (1, 'DOS + WfW'), (2, 'Win95 Werkstatt')]
    ui = load_catalog('en', profiles)
    with case('en', 'reordered menu', target) as page:
        page(None, 'SLOTS')
        page('1', 'CHOOSE', '1-9', '9  DOS + WfW', '4  Win95 C')
        page('5', 'CHOOSE', ui['IP_ONLY_FAT32'])
        page('9', 'SLOTS', 'DOS + WfW')
        page('1', 'CHOOSE')
        page('0', 'SLOTS')
        page('2', 'CHOOSE')
        page('6', 'CHOOSE', ui['IP_ONLY_FAT16'])
        page('esc', 'SLOTS')
        rows = page('l', 'SLOTS', ui['WZ_DRAFT_LOADED'])
        for n, (slot, name) in enumerate(labels, 1):
            row = rows[6 + 2*slot]
            if row[33:55].strip() != name or row[62] != str(n):
                raise ValueError('Changed profile identity, alias or installation order')
    compare(target, expected)

    # A matching code with a different wire ID is rejected even with a
    # valid CRC. An independently seeded state must match in full.
    foreign = [dict(records[0], name='win95osr2/other'), *records[1:]]
    bad = draft_record(**binding, last_id=3, profiles=foreign, generation=2)
    write_fixture(expected, size, {**extents, files[1] * SECTOR: bad})
    with case('en', 'reused profile code', expected) as page:
        page(None, 'SLOTS')
        page('l', 'BLOCKED', ui['WZ_DRAFT_BAD'])
    extents[STATE_B * SECTOR] = plan_record(**binding, draft_generation=2, generation=2,
                                             installations=[dict(e, phase=1) for e in order])
    write_fixture(expected, size, extents)
    with case('en', 'reload committed plan', expected) as page:
        rows = page(None, 'PLAN FOUND')
        for i, (slot, label) in enumerate(labels):
            if rows[10 + 2*i][:40].split() != [str(i + 1), f'P{slot}', *label.split()]:
                raise ValueError('Unexpected committed plan')
    compare(shipped / DISK, clean)
    compare(shipped / BACKUP, clean)
    print('Private catalogs: duplicate installations, DOS guard, aliases, reordered IDs and state verified')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', default='qemu-system-i386')
    parser.add_argument('--bios', type=Path, default=Path('/usr/share/seabios/bios-256k.bin'))
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=ROOT / 'build') as tmp:
        campaign(options, Path(tmp))


if __name__ == '__main__':
    main()
