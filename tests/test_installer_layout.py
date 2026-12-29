"""The disk layout is independent of the OS catalog and the order of selection."""
from itertools import product
from pathlib import Path
import struct
import tempfile
import unittest

from tools.install_reference import reference_header
from tools.installer_draft import draft_choices, fixture, write_reference
from tools.installer_layout import DEFAULT_LAYOUT, InstallerLayout
from tools.installer_profiles import load_profiles
from tools.retroboot_layout import load_plan, validate_plan


class InstallerLayoutTests(unittest.TestCase):
    def test_reference_identity_and_geometry_stay_fixed(self):
        plan = load_plan(Path(__file__).resolve().parents[1] / 'profiles/rb-8g-chs255.json')
        self.assertEqual(DEFAULT_LAYOUT.plan(), plan)
        self.assertEqual(DEFAULT_LAYOUT.suffix, '')
        self.assertEqual(DEFAULT_LAYOUT.uuids, ('52425105-d413-4b6c-a351-000055555555',
                                                '52425106-d413-4b6c-a351-000066666666'))
        self.assertEqual(DEFAULT_LAYOUT.serials, ('VB52425105-55555555', 'VB52425106-66666666'))
        self.assertEqual(reference_header(), reference_header(DEFAULT_LAYOUT.plan()))

    def test_only_three_exact_fat_widths(self):
        for bits in ((), (16,), (16, 16), (16, 16, 16, 16), (16, 12, 32), (0, 16, 16),
                     ('16', 16, 32), (16, 32.0, 32), (16, True, 32), [16, 32, 32]):
            with self.subTest(bits=bits), self.assertRaises(ValueError):
                InstallerLayout(bits)

    def test_all_eight_layouts_bind_the_same_extents_to_different_media(self):
        size, sectors, binding, files = fixture()
        profiles = load_profiles()
        layouts, paths, uuids, serials = set(), set(), set(), set()
        for widths in product((16, 32), repeat=3):
            disk = InstallerLayout(widths)
            with self.subTest(bits=widths):
                report = validate_plan(disk.plan())
                self.assertEqual([v['fat']['bits'] for v in report['volumes'][:3]], list(widths))
                other_size, actual, key, own_files = fixture(disk)
                self.assertEqual((other_size, own_files), (size, files))
                self.assertEqual(set(actual), set(sectors))
                for offset in sectors:
                    if offset and offset // 512 not in files:
                        self.assertEqual(sectors[offset], actual[offset])
                expected = bytearray(sectors[0])
                for i, bits in enumerate(widths):
                    expected[450 + 16*i] = (6 if bits == 16 else 11) | (16 if i else 0)
                self.assertEqual(actual[0], expected)
                self.assertEqual(key, dict(binding, layout=key['layout']))
                layouts.add(key['layout'])
                paths.add(disk.suffix)
                uuids.update(disk.uuids)
                serials.update(disk.serials)
                choices = list(draft_choices(actual[0], key, profiles))
                allowed = {16: (0, 1, 2, 3, 4, 5), 32: (1, 2, 3, 6)}
                self.assertEqual([(i, os) for i, os, *_ in choices],
                                 [(i, os) for i, bits in enumerate(widths) for os in allowed[bits]])
                for i, os, config, state in choices:
                    expected_type = 6 if widths[i] == 16 else 11
                    self.assertEqual((config[13], state[17]), (expected_type, expected_type))
                    self.assertEqual(struct.unpack_from('<I', config, 44)[0], ((i + 1) << 16) | (os + 1))
        self.assertEqual(tuple(map(len, (layouts, paths, uuids, serials))), (8, 8, 16, 16))

    def test_format_addresses_follow_the_selected_fat_and_preserve_shared_tables(self):
        expected = {
            16: [(64, 257, 63), (3148741, 3148934, 3148740), (6297481, 6297736, 6297480)],
            32: [(64, 65, 70, 71, 95, 3170, 69, 63),
                 (3148741, 3148742, 3148747, 3148748, 3148772, 3151847, 3148746, 3148740),
                 (6297481, 6297482, 6297487, 6297488, 6297512, 6301591, 6297486, 6297480)]}
        fixed = reference_header()
        profiles = load_profiles()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            for widths in product((16, 32), repeat=3):
                with self.subTest(bits=widths):
                    disk = InstallerLayout(widths)
                    write_reference(path, profiles, disk)
                    self.assertEqual(reference_header(disk.plan()) == fixed, widths == (16, 32, 32))
                    writes = [11518953, 11518957, 11518965, 11518961]
                    header = (path / 'installer_prepare_data.h').read_text()
                    second = (path / 'installer_second_data.h').read_text()
                    target_writes = [11518967]
                    for i, bits in enumerate(widths):
                        targets = expected[bits][i]
                        self.assertIn(f'{{{len(writes)},{len(targets)}}}', header)
                        self.assertIn(f'{{{len(target_writes)},{len(targets)}}}', second)
                        writes.extend(targets)
                        target_writes.extend(targets)
                    self.assertIn(f'#define MEDIA_INDEX {len(target_writes)}\n', second)
                    target_writes.append(11518968)
                    self.assertEqual((path / 'setup_target_lbas.inc').read_text(),
                                     'dd ' + ', '.join(map(str, target_writes)) + '\n')
                    self.assertIn('{' + ','.join(f'{lba}UL' for lba in target_writes) + '}', second)
                    self.assertEqual((path / 'setup_follow_lbas.inc').read_text(),
                                     'dd 11518962, 11518963, 11518964\n')
                    self.assertIn(f'#define VIEW_INDEX {len(writes)}\n', header)
                    writes.extend((10474380, 11647125, 0))
                    self.assertEqual((path / 'installer_draft_lbas.inc').read_text(),
                                     'dd ' + ', '.join(map(str, writes)) + '\n')
                    self.assertIn('{' + ','.join(f'{lba}UL' for lba in writes) + '}', header)
        self.assertEqual(reference_header(), fixed)
