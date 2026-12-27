"""Only the DOS handoff may bind a replacement FAT16 serial."""
from dataclasses import replace
import struct
import unittest
from zlib import crc32

from tools.installer_draft import fixture
from tools.installer_identity import SetupVolume, plan_record


class InstallerVolume(unittest.TestCase):
    def setUp(self):
        _, _, self.binding, _ = fixture()
        self.target = dict(slot=1, start=63, sectors=3148677, type=6, install_id=0x0000000200010001,
                           revision=1, profile_code=1, phase=4)
        self.volume = SetupVolume(0x5D9B9C0F, 0x11223344, 0x01020304, 0xABCDEF12, 513, 18, 4096)

    def state(self, gen=6, volume=None, **changes):
        return plan_record(**self.binding, generation=gen, draft_generation=2,
                           installations=[{**self.target, **changes}], volume=volume)

    def test_exact_record_offsets_across_restart_trial_and_ready(self):
        plain = self.state()
        self.assertEqual(plain[8], 2)
        self.assertEqual(plain[96:128], bytes(32))
        for generation in (6, 7, 8):
            crc = self.volume.boot_crc if generation == 8 else 0
            record = self.state(generation, self.volume, phase=generation - 2, vbr_crc=crc)
            self.assertEqual(record[8:10], bytes([3, 0]))
            self.assertEqual(record[38:42], bytes([2, 0, 0, 0]))
            self.assertEqual(record[64:83], plain[64:83])
            self.assertEqual(record[88:96], plain[88:96])
            self.assertEqual(record[96:124], bytes.fromhex(
                '0F 9C 9B 5D 44 33 22 11 04 03 02 01 12 EF CD AB 01 02 00 00 12 00 00 00 00 10 00 00'))
            self.assertEqual(record[124:508], bytes(384))
            self.assertEqual(record[508:], struct.pack('<I', crc32(record[:508])))

    def test_binding_follows_the_dos_family_and_first_slot_only(self):
        first = dict(self.target, slot=2, start=3148740, sectors=3148740, profile_code=311)
        second = dict(self.target, install_id=7, phase=1)
        record = plan_record(**self.binding, generation=6, draft_generation=2, dos_codes=(1, 311),
                             volume=self.volume, installations=[first, second])
        self.assertEqual(record[80], 2)
        self.assertEqual(record[96:100], struct.pack('<I', self.volume.serial))
        self.assertEqual(record[160:192], bytes(32))
        for changes in (dict(profile_code=2), dict(type=11), dict(phase=3), dict(profile_code=311)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.state(volume=self.volume, **changes)

    def test_reject_invalid_or_redundant_observation(self):
        for changes in (dict(serial=0), dict(serial=self.binding['disk_id'] ^ self.target['start']),
                        dict(serial=1 << 32), dict(io_size=0), dict(msdos_size=0),
                        dict(command_size=0), dict(boot_crc=-1)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.state(volume=replace(self.volume, **changes))
        with self.assertRaises(ValueError):
            self.state(5, self.volume, phase=3)
        with self.assertRaises(ValueError):
            self.state(8, self.volume, phase=6, vbr_crc=self.volume.boot_crc ^ 1)
