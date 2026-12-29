"""Installer menu keys and persisted IDs predate the JSON templates."""
from itertools import permutations
import json
from pathlib import Path
import shutil
import struct
import tempfile
import unittest

from tools.install_reference import initial_mbr
from tools.installer_draft import draft_choices, fixture
from tools.installer_profiles import PROFILE_DIR, load_profiles, render_profiles
from tools.rescue_text import load_catalog, render_header
from tools.ui_text import c_literal


class InstallerProfiles(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        # Reversed creation order must not renumber any saved installation.
        for path in sorted(PROFILE_DIR.glob('*.json'), reverse=True):
            shutil.copyfile(path, self.directory / path.name)
        self.profiles = load_profiles(self.directory)
        _, blocks, self.binding, _ = fixture()
        self.mbr = blocks[0]

    def test_released_profiles_and_bilingual_menu(self):
        self.assertEqual([(p.id, p.title, p.allowed_fat, p.preferred_fat) for p in self.profiles], [
            ('dos622', 'MS-DOS 6.22', (16,), 16),
            ('win95osr2', 'Windows 95 OSR2', (16, 32), 32),
            ('win98se', 'Windows 98 SE', (16, 32), 32),
            ('win98fe', 'Windows 98 FE', (16, 32), 32),
            ('win95rtm', 'Windows 95 RTM', (16,), 16),
            ('win95osr1', 'Windows 95 OSR1', (16,), 16),
            ('winme', 'Windows Me', (32,), 32)])
        self.assertEqual([p.code for p in self.profiles], [1, 2, 3, 4, 5, 6, 7])
        for lang, exit_text in [('en', 'Exit'), ('de', 'Ende')]:
            self.assertEqual(load_catalog(lang)['IP_OS'], 'Esc  ' + exit_text)
            self.assertIn('1-7', load_catalog(lang)['WZ_EDIT'])

    def test_released_draft_and_state_prefixes(self):
        # Independent frozen bytes, including entry ID, visible type, mask,
        # CP437 name and the low half of the 64-bit installation ID.
        choices = list(draft_choices(self.mbr, self.binding, self.profiles))
        self.assertEqual([(i, os) for i, os, *_ in choices],
                         [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4), (0, 5),
                          (1, 1), (1, 2), (1, 3), (1, 6), (2, 1), (2, 2), (2, 3), (2, 6)])
        for i, os, config, state in choices:
            start, size, kind = [(63, 3148677, 6), (3148740, 3148740, 11), (6297480, 4176900, 11)][i]
            title = [b'MS-DOS 6.22', b'Windows 95 OSR2', b'Windows 98 SE', b'Windows 98 FE',
                     b'Windows 95 RTM', b'Windows 95 OSR1', b'Windows Me'][os]
            slot, iid = i + 1, ((i + 1) << 16) | (os + 1)
            self.assertEqual(config, struct.pack('<III8B24sI', slot, start, size, slot, kind, 1,
                                                 0, 0, 1 << i, len(title), 0, title, iid))
            self.assertEqual(state, struct.pack('<QII4B', iid, start, size, slot, kind, 1, 1))

    def test_chs_profiles_follow_fat16_on_any_primary_even_when_hidden(self):
        for slot in range(3):
            mbr = bytearray(self.mbr)
            for i in range(3):
                mbr[450 + 16 * i] = 6 if i == slot else 11
            choices = list(draft_choices(initial_mbr(mbr), self.binding, self.profiles))
            for system in (0, 4, 5):
                self.assertEqual([i for i, os, *_ in choices if os == system], [slot])
        for item in (self.profiles[0], self.profiles[4], self.profiles[5]):
            for kind in (0x06, 0x16):
                self.assertTrue(item.accepts(kind, 0x3FFFFF))
                self.assertFalse(item.accepts(kind, 0x400000))
            for kind in (0x0E, 0x1E, 0x0B, 0x1B, 0x0C, 0x1C, 0x07):
                self.assertFalse(item.accepts(kind, 3148740))

    def test_early_win95_templates_cannot_enable_fat32(self):
        for edition in ('RTM', 'OSR1'):
            path = self.directory / f'win95{edition.lower()}.json'
            data = json.loads(path.read_bytes())
            path.write_text(json.dumps(data | dict(allowed_fat=[16, 32])), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, edition + ' requires FAT16'):
                load_profiles(self.directory)
            path.write_text(json.dumps(data), encoding='utf-8')

    def test_me_template_is_limited_to_fat32(self):
        me = self.profiles[6]
        for kind in (0x0B, 0x1B, 0x0C, 0x1C):
            self.assertTrue(me.accepts(kind, 4176900))
        for kind in (0x06, 0x16, 0x0E, 0x1E, 0x07):
            self.assertFalse(me.accepts(kind, 3148740))
        path = self.directory / 'winme.json'
        data = json.loads(path.read_bytes())
        path.write_text(json.dumps(data | dict(allowed_fat=[16, 32])), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Windows Me requires FAT32'):
            load_profiles(self.directory)

    def test_three_dos_targets_have_distinct_ids_in_every_order(self):
        mbr = bytearray(self.mbr)
        mbr[450:483:16] = bytes([6, 6, 6])
        mbr = initial_mbr(mbr)
        self.assertEqual(mbr[450:483:16], bytes([6, 0x16, 0x16]))
        choices = list(draft_choices(mbr, self.binding, self.profiles))
        self.assertEqual(len(choices), 18)
        for os in range(6):
            records = {i + 1: (c, s) for i, system, c, s in choices if system == os}
            for order in permutations((1, 2, 3)):
                expected = [(slot << 16) | (os + 1) for slot in order]
                for part, offset in ((0, 44), (1, 0)):
                    ids = [struct.unpack_from('<I', records[slot][part], offset)[0] for slot in order]
                    self.assertEqual(ids, expected)

    def test_custom_build_inputs_reach_native_and_saved_choices(self):
        path = self.directory / 'win95osr2.json'
        data = json.loads(path.read_bytes())
        name = 'Test für FAT32'
        data.update(title=name, allowed_fat=[32])
        path.write_text(json.dumps(data), encoding='utf-8')
        profiles = load_profiles(self.directory)
        self.assertIn(c_literal(name), render_profiles(profiles))
        for lang in ('de', 'en'):
            self.assertIn('#define RB_IP_LIST', render_header(lang, profiles))
            self.assertIn(name, load_catalog(lang, profiles[:3])['IP_OS'])
        choices = [(i, c[20:20+len(name)]) for i, os, c, _ in draft_choices(
            self.mbr, self.binding, profiles) if os == 1]
        self.assertEqual(choices, [(1, name.encode('cp437')), (2, name.encode('cp437'))])

    def test_edited_template_preserves_the_released_menu(self):
        path = self.directory / 'win95osr2.json'
        data = json.loads(path.read_bytes())
        data.update(title='Test', allowed_fat=[32])
        path.write_text(json.dumps(data), encoding='utf-8')

        def branches(profiles):
            settings = render_profiles(profiles).split('#ifdef RB_REFERENCE_MENU', 1)[1]
            return settings.split('#else', 1)

        released, wizard = branches(self.profiles)
        pinned, edited = branches(load_profiles(self.directory))
        self.assertIn(c_literal('Windows 95 OSR2'), released)
        self.assertEqual(pinned, released)
        self.assertNotEqual(edited, wizard)
        self.assertIn(c_literal('Test'), edited)
        self.assertIn('RB_INSTALL_WIN95OSR2 && (bits) != 32', edited)

    def test_invalid_templates_fail_before_generation(self):
        path = self.directory / 'dos622.json'
        data = json.loads(path.read_bytes())
        for change in (dict(id='win98se'), dict(format_version=True), dict(format_version=2),
                       dict(slot=1), dict(approved=True), dict(title=''), dict(title='x'*19),
                       dict(title='€'), dict(title='DOS\n'), dict(allowed_fat=[]),
                       dict(allowed_fat=[16, 16]), dict(allowed_fat=[16.0]), dict(allowed_fat=[12]),
                       dict(allowed_fat=[16, 32]), dict(preferred_fat=32), dict(preferred_fat=16.0)):
            path.write_text(json.dumps({**data, **change}), encoding='utf-8')
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'dos622.json'):
                load_profiles(self.directory)
        path.write_text('{"title":"duplicate",' + json.dumps(data)[1:], encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'duplicate JSON key'):
            load_profiles(self.directory)
        path.unlink()
        with self.assertRaises(FileNotFoundError):
            load_profiles(self.directory)
