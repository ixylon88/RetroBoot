"""All ordered selections on the reference installer disk, without guest media."""
from collections import Counter
from itertools import permutations, product
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

from tools.install_reference import reference_header
from tools.installer_draft import fixture, write_reference
from tools.installer_identity import Inventory, draft_record, plan_record
from tools.installer_layout import DEFAULT_LAYOUT, InstallerLayout
from tools.installer_profiles import load_profiles, render_profiles
from tools.rescue_text import render_header

ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / 'tests' / 'installer'


def reference(disk):
    _, extents, binding, _ = fixture(disk)
    parts = {s: struct.unpack_from('<B3xII', extents[0], 450 + 16 * (s - 1)) for s in (1, 2, 3)}
    return parts, binding


def orders(parts, profiles):
    allowed = {slot: [p.code for p in profiles if p.accepts(kind, sectors)]
               for slot, (kind, _, sectors) in parts.items()}
    for length in range(1, len(parts) + 1):
        for slots in permutations(parts, length):
            for codes in product(*(allowed[s] for s in slots)):
                yield tuple(zip(slots, codes))


def vectors(order, parts, names, binding):
    """First save in slot order, then reorder without changing IDs or revisions."""
    def entries(inventory):
        for entry in inventory.entries:
            kind, start, sectors = parts[entry.slot]
            yield dict(entry.fields(), type=kind & ~0x10, start=start, sectors=sectors)

    def draft(items, generation, approved=False):
        profiles = [dict(e, id=e['slot'], name=names[e['profile_code']]) for e in items]
        if approved:
            profiles[0].update(installed=2, approved=1)
        return draft_record(**binding, profiles=profiles, last_id=len(order), generation=generation)

    original = Inventory().edit(sorted(order))
    edited = original.edit(order)
    generation = 2 if original == edited else 3
    items = list(entries(edited))
    yield draft(entries(original), 2)
    yield draft(items, generation)
    # B2, A3, B4, A5, B6, A7 and B8. Later entries must remain planned.
    for gen, phase in enumerate((1, 7, 2, 3, 4, 5, 6), 2):
        installations = [dict(e, phase=1) for e in items]
        installations[0].update(phase=phase, vbr_crc=0x1234abcd if phase == 6 else 0)
        yield plan_record(**binding, installations=installations, generation=gen, draft_generation=generation)
    yield draft(items, generation + 1, approved=True)


class InstallerSequence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles = load_profiles()
        parts, _ = reference(DEFAULT_LAYOUT)
        cls.orders = list(orders(parts, cls.profiles))

    def test_reference_matrix(self):
        self.assertEqual(Counter(map(len, self.orders)), {1: 14, 2: 128, 3: 576})
        self.assertEqual(len(set(self.orders)), 718)
        self.assertTrue(set(permutations(((1, 1), (2, 2), (3, 3)))).issubset(self.orders))

    @unittest.skipUnless(shutil.which('cc'), 'host C compiler unavailable')
    def test_wizard_and_restart_records(self):
        self.run_probe(DEFAULT_LAYOUT, self.orders)

    @unittest.skipUnless(shutil.which('cc'), 'host C compiler unavailable')
    def test_dos_on_second_primary(self):
        # Windows 3.x uses the DOS volume. It has no separate boot entry.
        layout = InstallerLayout((32, 16, 32))
        self.run_probe(layout, list(permutations(((2, 1), (1, 2), (3, 3)))))

    def run_probe(self, layout, selections):
        parts, binding = reference(layout)
        names = {p.code: p.record_title for p in self.profiles}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            write_reference(path, self.profiles, layout)
            for name, text in [('installer_profiles', render_profiles(self.profiles)),
                               ('installer_reference', reference_header(layout.plan())), ('rescue_text', render_header('en'))]:
                (path / f'{name}.h').write_text(text, encoding='ascii')
            data = path / 'plans.bin'
            with data.open('wb') as stream:
                for order in selections:
                    stream.write(bytes([len(order)]))
                    for pair in order:
                        stream.write(bytes(pair))
                    stream.writelines(vectors(order, parts, names, binding))

            for stage, flags in [('wizard', []), ('restart', ['-DRB_SETUP_RESTART', '-DRB_SETUP_PREVIEW'])]:
                with self.subTest(stage=stage):
                    exe = path / f'{stage}.exe'
                    subprocess.run(['cc', '-std=c89', '-Wall', '-Werror', '-O2', '-I', path,
                                    '-I', ROOT / 'include', '-I', ROOT / 'core', '-include', PROBE / 'host.h',
                                    '-DRB_INSTALLER_DRAFT', '-DRB_LAYOUT_ONLY', *flags, PROBE / 'sequence.c',
                                    'core/installer_plan.c', 'core/install_layout.c', 'core/installer_check.c',
                                    'core/partitions.c', 'core/config.c', 'core/fat_plan.c', '-o', exe],
                                   cwd=ROOT, check=True)
                    self.assertEqual(int(subprocess.check_output([exe, data])), len(selections))
