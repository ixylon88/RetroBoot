"""Private installer inputs must preserve the identity and safety of each target."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from itertools import product
import json
from pathlib import Path
import tempfile
import unittest

from tools.installer_draft import draft_choices, fixture, write_reference
from tools.installer_layout import InstallerLayout
from tools.installer_profiles import (PROFILE_DIR, ROOT, catalog_id, load_profiles, preview, read_profiles,
                                      render_profiles, resolve_profiles)
from tools.profile_editor import main, save
from tools.rescue_text import load_catalog, render_header

EXAMPLE = ROOT / 'profiles/examples/custom.json'


class UserProfiles(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.path = self.directory / 'PROFILES.JSN'
        self.doc, self.profiles = read_profiles(EXAMPLE)

    def test_inheritance_and_no_implicit_override(self):
        self.assertEqual(resolve_profiles({'format_version': 1}), load_profiles()[:3])
        self.assertEqual(resolve_profiles({'format_version': 2}), load_profiles()[:4])
        self.assertEqual(resolve_profiles({'format_version': 3}), load_profiles()[:5])
        self.assertEqual(resolve_profiles({'format_version': 4}), load_profiles()[:6])
        self.assertEqual(resolve_profiles({'format_version': 5}), load_profiles())
        dos, win, win98, dos31, win95c = self.profiles
        self.assertEqual([p.code for p in self.profiles], [1, 2, 3, 311, 950])
        self.assertEqual((win.preferred_fat, win95c.preferred_fat), (16, 32))
        self.assertEqual([win95c.label(i) for i in range(3)], ['Windows 95 C', 'Win95 CAD', 'Win95 Office'])
        self.assertEqual(dos.allowed_fat, dos31.allowed_fat)
        for t in (6, 0x16, 0x0e, 0x1e, 11, 0x1b, 12, 0x1c, 7):
            for size in (0, 1, 0x3fffff, 0x400000):
                self.assertEqual(dos.accepts(t, size), dos31.accepts(t, size))
        self.doc['overrides']['win98se'] = {'allowed_fat': [16]}
        restricted = resolve_profiles(self.doc)[2]
        self.assertEqual(restricted.preferred_fat, 16)
        self.assertFalse(restricted.accepts(11, 100000))
        self.assertEqual(win98, load_profiles()[2])

    def test_identity_across_all_layouts_and_menu_orders(self):
        self.doc['overrides']['win95osr2'].update(title='OSR2 privat', aliases={'P1': 'Rechner A'})
        self.doc['profiles'][1].update(title='Win95 privat', aliases={'P2': 'Büro'})
        self.doc['menu'] = ['win95c', 'dos622win311']
        changed = resolve_profiles(self.doc)
        self.assertNotEqual(catalog_id(changed), catalog_id(self.profiles))
        for widths in product((16, 32), repeat=3):
            disk = InstallerLayout(widths)
            _, extents, key, _ = fixture(disk)

            def records(profiles):
                return {(slot, profiles[i].id): (entry, state) for slot, i, entry, state
                        in draft_choices(extents[0], key, profiles)}

            actual = records(changed)
            self.assertEqual(actual, records(self.profiles))
            for k, v in records(load_profiles()[:3]).items():
                self.assertEqual(actual[k], v)
            for i, bits in enumerate(widths):
                self.assertEqual((i, 'dos622win311') in actual, bits == 16)
                self.assertIn((i, 'win95c'), actual)
            write_reference(self.directory, changed, disk)

    def test_old_code_four_and_fe_have_incompatible_saved_names(self):
        old = dict(format_version=1, profiles=[
            dict(id='win98fe', base='win98se', code=4, title='Windows 98 FE')])
        legacy = resolve_profiles(old)
        current = load_profiles()
        self.assertEqual(legacy[3].code, current[3].code)
        self.assertEqual(legacy[3].title, current[3].title)
        self.assertEqual(legacy[3].record_title, 'win98se/win98fe')
        self.assertEqual(current[3].record_title, 'Windows 98 FE')
        self.assertNotIn('RB_INSTALL_WIN98FE', render_profiles(legacy))
        with self.assertRaises(ValueError):
            resolve_profiles(old | dict(format_version=2))
        old['profiles'][0].update(id='copy', title='Copy')
        with self.assertRaises(ValueError):
            resolve_profiles(old | dict(format_version=2, menu=[]))
        old['profiles'][0]['base'] = 'win98fe'
        with self.assertRaises(ValueError):
            resolve_profiles(old)

    def test_version_two_limits_and_renamed_edition(self):
        entries = [dict(id=f'copy{n}', base='win98fe', code=5+n, title=f'Copy {n}') for n in range(6)]
        doc = dict(format_version=2, overrides={'win98fe': {'title': 'First Edition'}}, profiles=entries)
        with self.assertRaisesRegex(ValueError, 'up to 5'):
            resolve_profiles(doc)
        profiles = resolve_profiles(doc | dict(menu=[p['id'] for p in entries[:5]]))
        self.assertEqual([p.code for p in profiles], list(range(1, 10)))
        self.assertEqual(profiles[3].record_title, 'Windows 98 FE')
        self.assertEqual(profiles[3].title, 'First Edition')
        self.assertEqual(profiles[4].record_title, 'win98fe/copy0')
        self.assertIn('1-9', load_catalog('de', profiles)['WZ_EDIT'])

    def test_version_two_keeps_private_code_five(self):
        old = dict(format_version=2, profiles=[
            dict(id='win95rtm', base='win95osr2', code=5, title='Windows 95 RTM')])
        legacy = resolve_profiles(old)
        self.assertEqual(legacy[4].record_title, 'win95osr2/win95rtm')
        self.assertTrue(legacy[4].accepts(11, 3148740))
        self.assertNotIn('RB_INSTALL_WIN95RTM', render_profiles(legacy))
        with self.assertRaises(ValueError):
            resolve_profiles(old | dict(format_version=3))
        old['profiles'][0].update(id='copy', title='Copy')
        with self.assertRaises(ValueError):
            resolve_profiles(old | dict(format_version=3, menu=[]))
        old['profiles'][0]['base'] = 'win95rtm'
        with self.assertRaises(ValueError):
            resolve_profiles(old)

    def test_version_three_copies_inherit_rtm_limits(self):
        entries = [dict(id=f'copy{n}', base='win95rtm', code=6+n, title=f'Copy {n}') for n in range(5)]
        doc = dict(format_version=3, profiles=entries)
        with self.assertRaisesRegex(ValueError, 'up to 4'):
            resolve_profiles(doc)
        profiles = resolve_profiles(doc | dict(menu=[p['id'] for p in entries[:4]]))
        self.assertEqual([p.code for p in profiles], list(range(1, 10)))
        self.assertEqual(profiles[5].record_title, 'win95rtm/copy0')
        self.assertFalse(profiles[5].accepts(0x0E, 3148740))
        self.assertFalse(profiles[5].accepts(0x06, 0x400000))
        self.assertIn('1-9', load_catalog('de', profiles)['WZ_EDIT'])

    def test_version_three_keeps_private_code_six(self):
        old = dict(format_version=3, profiles=[
            dict(id='win95osr1', base='win95osr2', code=6, title='Windows 95 OSR1')])
        legacy = resolve_profiles(old)
        self.assertEqual(legacy[5].record_title, 'win95osr2/win95osr1')
        self.assertTrue(legacy[5].accepts(11, 3148740))
        self.assertNotIn('RB_INSTALL_WIN95OSR1', render_profiles(legacy))
        with self.assertRaises(ValueError):
            resolve_profiles(old | dict(format_version=4))
        old['profiles'][0].update(id='copy', title='Copy')
        with self.assertRaises(ValueError):
            resolve_profiles(old | dict(format_version=4, menu=[]))
        old['profiles'][0]['base'] = 'win95osr1'
        with self.assertRaises(ValueError):
            resolve_profiles(old)

    def test_version_four_copies_inherit_osr1_limits(self):
        entries = [dict(id=f'copy{n}', base='win95osr1', code=7+n, title=f'Copy {n}') for n in range(4)]
        doc = dict(format_version=4, profiles=entries)
        with self.assertRaisesRegex(ValueError, 'up to 3'):
            resolve_profiles(doc)
        profiles = resolve_profiles(doc | dict(menu=[p['id'] for p in entries[:3]]))
        self.assertEqual([p.code for p in profiles], list(range(1, 10)))
        self.assertEqual(profiles[6].record_title, 'win95osr1/copy0')
        self.assertTrue(profiles[6].accepts(0x16, 3148740))
        self.assertFalse(profiles[6].accepts(0x0E, 3148740))
        self.assertFalse(profiles[6].accepts(0x06, 0x400000))
        self.assertIn('1-9', load_catalog('de', profiles)['WZ_EDIT'])

    def test_version_four_keeps_private_me_identity(self):
        for code in (7, 490):
            item = dict(id='winme', base='win98se', code=code, title='Windows Me')
            old = dict(format_version=4, profiles=[item])
            legacy = resolve_profiles(old)
            self.assertEqual((legacy[6].record_title, legacy[6].code), ('win98se/winme', code))
            self.assertTrue(legacy[6].accepts(6, 3148740))
            self.assertNotIn('RB_INSTALL_WINME', render_profiles(legacy))
            with self.assertRaises(ValueError):
                resolve_profiles(old | dict(format_version=5, menu=[]))
        with self.assertRaises(ValueError):
            resolve_profiles(dict(format_version=5, profiles=[
                dict(id='copy', base='win98se', code=7, title='Copy')], menu=[]))

    def test_version_five_me_copies_inherit_fat32_limit(self):
        entries = [dict(id=f'copy{n}', base='winme', code=8+n, title=f'Copy {n}') for n in range(3)]
        doc = dict(format_version=5, profiles=entries)
        with self.assertRaisesRegex(ValueError, 'up to 2'):
            resolve_profiles(doc)
        doc['menu'] = [p['id'] for p in entries[:2]]
        profiles = resolve_profiles(doc)
        self.assertEqual([p.code for p in profiles], list(range(1, 10)))
        self.assertEqual(profiles[7].record_title, 'winme/copy0')
        self.assertEqual(profiles[7].allowed_fat, (32,))
        self.assertIn('1-9', load_catalog('de', profiles)['WZ_EDIT'])
        for item in ({'allowed_fat': [16, 32]}, {'preferred_fat': 16}):
            with self.assertRaises(ValueError):
                resolve_profiles(doc | dict(overrides={'winme': item}))
        entries[0]['allowed_fat'] = [16]
        with self.assertRaises(ValueError):
            resolve_profiles(doc)

    def test_private_menu_subset_and_reference_menu(self):
        originals = render_profiles(load_profiles()).split('#else')[0]
        self.assertEqual(render_profiles(self.profiles).split('#else')[0], originals)
        self.doc['profiles'] += [dict(id=f'new{n}', base='win98se', code=65535-n,
                                     title=f'Büro {n}') for n in range(8)]
        with self.assertRaisesRegex(ValueError, 'up to 6'):
            resolve_profiles(self.doc)
        self.doc['menu'] = [f'new{n}' for n in range(6)]
        menu = resolve_profiles(self.doc)
        self.assertEqual(len(menu), 9)
        self.assertEqual(menu[3].code, 65535)
        self.assertNotIn('win95c', [p.id for p in menu])
        for lang in ('de', 'en'):
            self.assertIn('1-9', load_catalog(lang, menu)['WZ_EDIT'])
            self.assertIn('#define RB_IP_LIST', render_header(lang, menu))
        disk = InstallerLayout((32, 16, 32))
        summary = preview(self.profiles, disk)
        self.assertIn('P1  FAT32  blocked', summary)
        self.assertIn('P2  FAT16  DOS 6.22 + Win3.11', summary)
        self.assertIn('P2  FAT16  Win95 CAD', summary)
        self.assertIn('P3  FAT32  Win95 Office', summary)

    def test_invalid_inputs_including_hidden_copies(self):
        dos, win = self.doc['profiles']
        for field in (dict(id='dos622'), dict(id='UPPER'), dict(id='abc/d'), dict(id='a'*15),
                      dict(base='win95c'), dict(base=[]), dict(code=3), dict(code=65536), dict(code=True),
                      dict(code=4.0), dict(code=950), dict(id=win['id']), dict(preferred_fat=32),
                      dict(allowed_fat=[16, 32]), dict(approved=True), dict(slot=2), dict(aliases={'P4': 'A'}),
                      dict(aliases={'P1': ''}), dict(aliases={'P3': 'Win95 Office'}), dict(title='WINdows 95 c'),
                      dict(title=None), dict(title='A'*19), dict(title='€'), dict(title=' A')):
            with self.subTest(field=field), self.assertRaises(ValueError):
                resolve_profiles(dict(self.doc, profiles=[dos | field, win]))
        for changes in (dict(format_version=6), dict(format_version=False), dict(menu=['x']),
                        dict(overrides={'unknown': {}}), dict(overrides={'dos622': {'code': 4}}),
                        dict(profiles={}), dict(menu=['win95c']*2), dict(menu=[{}]), dict(layout={}),
                        dict(menu=[], profiles=[dos | dict(approved=True)])):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                resolve_profiles(self.doc | changes)
        self.path.write_bytes(b'{"format_version":1,"overrides":{"dos622":{},"dos622":{}}}')
        with self.assertRaisesRegex(ValueError, 'duplicate JSON key'):
            read_profiles(self.path)

    def test_no_compatible_slot(self):
        profiles = resolve_profiles(dict(format_version=1, overrides={
            key: {'allowed_fat': [16]} for key in ('win95osr2', 'win98se')}))
        with self.assertRaisesRegex(ValueError, 'No profile'):
            write_reference(self.directory, profiles, InstallerLayout((32, 32, 32)))
        self.assertFalse(list(self.directory.iterdir()))

    def editor(self, *args):
        with redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()):
            main(['--file', str(self.path), *args])
            return out.getvalue()

    def test_editor_preserves_version_one_private_win98fe(self):
        save(self.path, dict(format_version=1, profiles=[
            dict(id='win98fe', base='win98se', code=4, title='Windows 98 FE')]))
        self.editor('set', 'win98fe', '--title', 'Local FE')
        doc, profiles = read_profiles(self.path)
        self.assertEqual(doc['format_version'], 1)
        self.assertEqual((profiles[3].title, profiles[3].record_title), ('Local FE', 'win98se/win98fe'))
        self.assertNotIn('overrides', doc)
        with self.assertRaises(SystemExit):
            self.editor('reset', 'win98fe')
        self.assertEqual(read_profiles(self.path)[0], doc)

    def test_editor_round_trip_and_reset(self):
        self.assertIn('7  Windows Me', self.editor('init'))
        self.editor('copy', 'win95osr2', 'win95c', '--code', '950', '--title', 'Windows 95 C')
        self.editor('set', 'win95osr2', '--title', 'Test', '--allow', '16')
        self.editor('alias', 'win95c', 'P2', '--title', 'Win95 Büro')
        payload = self.path.read_bytes()
        self.assertIn(b'B\x81ro', payload)
        self.assertNotIn(b'\n', payload.replace(b'\r\n', b''))
        self.assertIn('P2  FAT16  Win95 Büro', self.editor('--fat', '16', '16', '32', 'show'))
        self.assertEqual(self.path.read_bytes(), payload)
        for cmd in (('init',), ('set', 'win95osr2', '--prefer', '32'),
                    ('copy', 'dos622', 'another', '--code', '950', '--title', 'AAA')):
            with self.assertRaises(SystemExit):
                self.editor(*cmd)
            self.assertEqual(self.path.read_bytes(), payload)
        self.path.write_bytes(payload.replace(b'B\x81ro', b'B\x81ro 2'))
        self.assertEqual(read_profiles(self.path)[1][7].label(1), 'Win95 Büro 2')
        self.editor('alias', 'win95c', 'P2', '--clear')
        self.editor('reset', 'win95osr2')
        doc, profiles = read_profiles(self.path)
        self.assertEqual(profiles[:7], load_profiles())
        self.assertEqual(profiles[7].label(1), 'Windows 95 C')
        doc['profiles'][0]['title'] = 'Büro'
        path = self.directory / 'personal.json'
        save(path, doc, create=True)
        self.assertEqual(json.loads(path.read_bytes()), doc)
        self.assertIn('Büro'.encode('utf-8'), path.read_bytes())

    def test_damaged_file_and_shipped_definitions_are_preserved(self):
        self.path.write_bytes(b'{')
        with self.assertRaises(SystemExit):
            self.editor('reset', 'win95osr2')
        self.assertEqual(self.path.read_bytes(), b'{')
        with self.assertRaisesRegex(ValueError, 'separate'):
            save(PROFILE_DIR / 'private.json', self.doc, create=True)
