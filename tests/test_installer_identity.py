"""Wizard identity, record and shared-volume invariants."""
from dataclasses import replace
import struct
import unittest
from zlib import crc32

from tools.config_records import encode, layout_crc
from tools.installer_draft import fixture
from tools.installer_identity import Installation, Inventory, draft_record, plan_record
from tools.state_records import encode as state


class InstallerIdentity(unittest.TestCase):
    def test_allocation_and_reorder_do_not_encode_slot_profile_or_generation(self):
        for slot, code in ((1, 1), (2, 2), (3, 0x9234)):
            self.assertEqual(Inventory().edit([(slot, code)]).entries,
                             (Installation(1, 1, slot, code),))
        copies = Inventory().edit([(3, 2), (2, 2)])
        second = copies.edit([(2, 2), (3, 2)])
        self.assertEqual(second, Inventory(2, copies.entries[::-1]))
        self.assertEqual(second.edit([(2, 2), (3, 2)]), second)

    def test_change_only_one_copy_and_retire_the_highest_id(self):
        copies = Inventory().edit([(3, 2), (2, 2)])
        upgraded = copies.edit([(2, 3), (3, 2)])
        self.assertEqual(upgraded.entries, (Installation(2, 2, 2, 3), copies.entries[0]))
        remaining = upgraded.edit([(3, 2)])
        self.assertEqual(remaining.last_id, 2)
        again = remaining.edit([(2, 3), (3, 2)])
        self.assertEqual(again.entries, (Installation(3, 1, 2, 3), copies.entries[0]))

    def test_explicit_relocation_differs_from_adding_a_similar_target(self):
        original = Installation(7, 5, 1, 2)
        self.assertEqual(original.revise(2, 2), Installation(7, 6, 2, 2))
        self.assertEqual(original.revise(2, 3), Installation(7, 6, 2, 3))
        self.assertEqual(Inventory(7, (original,)).edit([(2, 2)]).entries,
                         (Installation(8, 1, 2, 2),))

    def test_carry_and_exhaustion_never_recycle_an_id_or_revision(self):
        self.assertEqual(Inventory(0xffffffff).edit([(1, 1)]).last_id, 1 << 32)
        last = Inventory((1 << 64) - 2).edit([(1, 1)])
        self.assertEqual(last.last_id, (1 << 64) - 1)
        self.assertEqual(last.edit([(1, 3)]).entries[0].revision, 2)
        with self.assertRaises(ValueError):
            last.edit([(2, 1)])
        final = Installation(5, 0xffffffff, 2, 2)
        self.assertEqual(final.revise(2, 2), final)
        with self.assertRaises(ValueError):
            final.revise(2, 3)

    def test_reject_invalid_bindings_and_duplicate_targets(self):
        item = Installation(7, 1, 2, 2)
        for key, width in [('install_id', 64), ('revision', 32), ('slot', 2), ('profile_code', 16)]:
            for value in (0, -1, True, 1 << width):
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    replace(item, **{key: value})
        for args in ((6, (item,)), (8, (item, replace(item, slot=3))),
                     (8, (item, replace(item, install_id=8)))):
            with self.assertRaises(ValueError):
                Inventory(*args)
        with self.assertRaises(ValueError):
            Inventory().edit([(1, 1), (1, 3)])

    def test_new_records_keep_revision_separate_from_both_generations(self):
        _, blocks, binding, files = fixture()
        self.assertEqual([blocks[n * 512] for n in files], [encode(**binding)]*2 + [state(**binding)]*2)
        entry = dict(install_id=0x1020304050607080, slot=1, revision=0xA1B2C3D4,
                     profile_code=0x1234, start=63, sectors=100000, type=6)
        profile = dict(entry, id=1, name='Demo')
        cfg = draft_record(**binding, profiles=[profile], last_id=entry['install_id']+5, generation=32)
        self.assertEqual(cfg[8:10], b'\x03\x00')
        self.assertEqual(cfg[108:122], bytes.fromhex('80 70 60 50 40 30 20 10 D4 C3 B2 A1 34 12'))
        self.assertEqual(cfg[122:256], bytes(134))
        self.assertEqual(cfg[256:264], bytes.fromhex('85 70 60 50 40 30 20 10'))
        self.assertEqual(cfg[264:508], bytes(244))
        for generation, phase in [(2, 1), (6, 4), (7, 5), (8, 6)]:
            record = plan_record(**binding, installations=[dict(entry, phase=phase)],
                                 draft_generation=32, generation=generation)
            self.assertEqual(record[8:10], b'\x02\x00')
            self.assertEqual(struct.unpack_from('<I', record, 16)[0], generation)
            self.assertEqual(struct.unpack_from('<I', record, 38)[0], 32)
            self.assertEqual(record[64:72] + record[88:94], cfg[108:122])
            self.assertEqual(record[94:508], bytes(414))
            self.assertEqual(record[508:], struct.pack('<I', crc32(record[:508])))
        self.assertEqual(cfg[508:], struct.pack('<I', crc32(cfg[:508])))

    def test_shared_volume_file_bytes_are_independent_but_ebr_geometry_and_type_bind(self):
        _, blocks, binding, _ = fixture()
        for lba in (10474380, 11647125):  # Shared L1 and L3 on the reference pair.
            key = lba * 512
            self.assertEqual(layout_crc({**blocks, (lba+63+9000)*512: b'!'*512}), binding['layout'])
            for offset in (450, 454, 458):  # Partition type, relative start, length.
                ebr = bytearray(blocks[key])
                ebr[offset] = 7 if offset == 450 else ebr[offset] ^ 1
                self.assertNotEqual(layout_crc({**blocks, key: ebr}), binding['layout'])
