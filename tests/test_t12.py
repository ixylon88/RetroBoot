"""Exercise setup measurements across all three primaries on an independent FAT fixture."""
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from test_t14 import Disk, S
from tools import t12


class SetupDisk(Disk):
    def __init__(self):
        super().__init__()
        self.plan['disk_bytes'] = len(self.data)
        for volume in self.plan['logical']:
            self.data[volume['ebr_lba'] * S + 450] |= 0x10

    def install(self, slot):
        volume = self.plan['primary'][slot - 1]
        root = (volume['start_lba'] + (3 if slot == 1 else 8)) * S
        for i, name in enumerate(t12.SYSTEM_FILES):
            entry = bytearray(32)
            entry[:11] = name
            entry[11] = 0x20
            struct.pack_into('<HI', entry, 26, 10 + i, 10)
            self.data[root + 32 * i:root + 32 * (i + 1)] = entry

    def sample(self, slot, phase, previous=None):
        return t12.measure(self, self.plan, f'P{slot}', phase, previous, progress=lambda _: None)


class T12Tests(unittest.TestCase):
    def test_all_six_foreign_comparisons_include_the_last_byte(self):
        for slot in (1, 2, 3):
            for foreign in {1, 2, 3} - {slot}:
                with self.subTest(slot=slot, foreign=foreign):
                    disk = SetupDisk()
                    disk.select(slot)
                    before = disk.sample(slot, 'before')
                    disk.install(slot)
                    volume = disk.plan['primary'][foreign - 1]
                    last = (volume['start_lba'] + volume['sectors']) * S - 1
                    disk.data[last] ^= 1
                    after = disk.sample(slot, 'after', before)
                    self.assertEqual((after['result'], after['changed_foreign']), ('FAIL', [f'P{foreign}']))

    def test_target_boot_and_partition_metadata_evidence(self):
        disk = SetupDisk()
        disk.select(1)
        before = disk.sample(1, 'before')
        with self.assertRaisesRegex(ValueError, 'Missing installed'):
            disk.sample(1, 'after', before)
        disk.install(1)
        with self.assertRaisesRegex(ValueError, 'already contains'):
            disk.sample(1, 'before')
        disk.data[:446] = b'\0' * 446   # Native setup can replace code and clear the disk signature.
        self.assertEqual(disk.sample(1, 'after', before)['result'], 'PASS')
        disk.data[447] ^= 1             # A changed CHS byte still matters.
        self.assertTrue(disk.sample(1, 'after', before)['layout_changed'])
        disk.data[447] ^= 1
        disk.data[193 * S + 133] ^= 1
        self.assertTrue(disk.sample(1, 'after', before)['layout_changed'])
        disk.data[193 * S + 450] &= 0xef
        with self.assertRaisesRegex(ValueError, 'Unexpected EBR'):
            disk.sample(1, 'after', before)

    def test_cli_reports_bind_the_same_offline_image_and_previous_checkpoint(self):
        disk = SetupDisk()
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            raw = folder / 'test.raw'
            plan = folder / 'plan.json'
            plan.write_text(json.dumps(disk.plan))
            args = ['--raw', str(raw), '--report-dir', str(folder / 'reports')]

            def run(*cmd):
                with patch('sys.argv', ['t12.py', *cmd, *args]), redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(t12.main(), 0)
                    return output.getvalue()

            with patch.object(t12, 'PROFILE', plan):
                for slot in (2, 1, 3):
                    disk.select(slot)
                    raw.write_bytes(disk.data)
                    self.assertIn('BEFORE', run('before', f'P{slot}'))
                    disk.install(slot)
                    raw.write_bytes(disk.data)
                    output = run('after', f'P{slot}', '--media', 'fixture', '--boot', 'test observation')
                    self.assertIn(f'P{slot} PASS', output)
                    self.assertEqual('RB T12 PASS' in output, slot == 3)
            reports = sorted((folder / 'reports').glob('*.json'))
            self.assertEqual(len(reports), 6)
            for prior, current in zip(reports, reports[1:]):
                self.assertEqual(json.loads(current.read_bytes())['previous'], hashlib.sha256(prior.read_bytes()).hexdigest())
            reports[0].write_bytes(reports[0].read_bytes() + b' ')
            with self.assertRaisesRegex(ValueError, 'mixed'):
                t12.history(folder / 'reports')

    def test_changes_between_two_setup_handoffs_are_detected(self):
        disk = SetupDisk()
        disk.select(2)
        before = disk.sample(2, 'before')
        disk.install(2)
        after = disk.sample(2, 'after', before)
        disk.select(1)
        disk.data[120 * S] ^= 1         # P2 changed before DOS Setup was released.
        result = disk.sample(1, 'before', after)
        self.assertEqual((result['result'], result['changed_foreign']), ('FAIL', ['P2']))

    def test_raw_file_changed_during_capture_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            raw = Path(temp) / 'disk.raw'
            raw.write_bytes(bytes(S))
            with self.assertRaisesRegex(ValueError, 'changed during measurement'):
                with t12.offline_disk(SimpleNamespace(raw=raw), {'disk_bytes': S}):
                    with raw.open('ab') as writer:
                        writer.write(b'x')
