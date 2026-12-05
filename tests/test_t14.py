"""Independent small MBR, FAT16 and chained FAT32 directories for the T14 verifier."""
import argparse
from contextlib import redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import uuid

from tools import t14
from tools.virtualbox_host import VBoxDisk, vm_attachment

NAME = 'RB01ABCD'
S = 512


def part(slot, kind, start, length, bits=None):
    result = dict(id=slot, type=kind, start_lba=start, sectors=length)
    if bits:
        result['fat'] = {'bits': bits}
    return result


class Disk:
    def __init__(self):
        self.data = bytearray(512 * S)
        self.plan = {'primary': [part('P1', 6, 1, 64, 16), part('P2', 11, 65, 64, 32),
                                 part('P3', 11, 129, 64, 32), part('P4', 5, 193, 192)],
                     'name': 'test', 'geometry': {},
                     'logical': [dict(part(k, t, first + 1, 63), ebr_lba=first)
                                 for k, t, first in [('L1', 6, 193), ('L2', 22, 257), ('L3', 11, 321)]]}
        self.select(3)
        for j, vol in enumerate(self.plan['logical']):
            blocks = [(0, vol['type'], 1, 63)]
            if j < 2:
                blocks.append((0, 5, 64 * (j + 1), 192 - 64 * (j + 1)))
            self.table(vol['ebr_lba'], blocks)
        for i, vol in enumerate(self.plan['primary'][:3], 1):
            at = vol['start_lba'] * S
            self.data[at + 510:at + 512] = b'\x55\xaa'
            struct.pack_into('<HBHBHH', self.data, at + 11, S, 1, 1, 2, 16 if i == 1 else 0, 64)
            struct.pack_into('<H', self.data, at + 22, int(i == 1))
            if i > 1:
                # First root cluster is full. The second is noncontiguous, in active FAT #1.
                struct.pack_into('<IHHI', self.data, at + 36, 1, 0x81, 0, 2)
                struct.pack_into('<I', self.data, at + 2 * S + 8, 7)
                struct.pack_into('<I', self.data, at + 2 * S + 28, 0x0fffffff)
                self.data[at + 3 * S:at + 4 * S:32] = b'\xe5' * 16

    def table(self, lba, entries):
        at = lba * S
        self.data[at + 510:at + S] = b'\x55\xaa'
        for i, values in enumerate(entries):
            struct.pack_into('<B3xB3xII', self.data, at + 446 + i * 16, *values)

    def select(self, slot):
        entries = []
        for i, v in enumerate(self.plan['primary'], 1):
            entries.append((int(i == slot) * 128, v['type'] | (0x10 if i < 4 and i != slot else 0),
                            v['start_lba'], v['sectors']))
        self.table(0, entries)

    def write_file(self, slot, content=None):
        vol = self.plan['primary'][slot - 1]
        at = vol['start_lba'] * S
        root = at + (3 if slot == 1 else 8) * S
        content = content if content is not None else f'RBT14-P{slot}-OK\r\n'.encode('ascii')
        entry = bytearray(32)
        entry[:11] = (NAME + 'T14').encode()
        entry[11] = 0x20
        struct.pack_into('<HI', entry, 26, 10, len(content))
        self.data[root:root + 32] = entry
        location = at + (12 if slot == 1 else 11) * S
        self.data[location:location + len(content)] = content

    def read(self, offset, count):
        chunk = self.data[offset:offset + count]
        if len(chunk) != count:
            raise ValueError('short read')
        return bytes(chunk)

    def transfer(self, offset, count, consume):
        consume(self.read(offset, count))

    def capture(self, stage=0, prior=None):
        return t14.capture(self, self.plan, NAME, stage, prior, progress=lambda _: None)


class T14Tests(unittest.TestCase):
    def test_three_writes_and_ignored_shared_data(self):
        disk = Disk()
        prior = disk.capture()
        for slot in (1, 2, 3):
            disk.select(slot)
            disk.write_file(slot)
            disk.data[194 * S] ^= 1
            disk.data[258 * S] ^= 1
            disk.data[322 * S] ^= 1
            sample = disk.capture(slot, prior)
            self.assertEqual(sample['result'], 'PASS')
            for i, start in enumerate((1, 65, 129), 1):
                self.assertEqual(sample['sha256'][f'P{i}'], hashlib.sha256(disk.data[start*S:(start+64)*S]).hexdigest())
            prior = sample

    def test_last_foreign_byte_in_each_slot_blocks_match(self):
        for slot in (1, 2, 3):
            for foreign in {1, 2, 3} - {slot}:
                with self.subTest(slot=slot, foreign=foreign):
                    disk = Disk()
                    prior = disk.capture()
                    disk.select(slot)
                    disk.write_file(slot)
                    vol = disk.plan['primary'][foreign - 1]
                    disk.data[(vol['start_lba'] + vol['sectors']) * S - 1] ^= 1
                    current = disk.capture(slot, prior)
                    self.assertEqual((current['result'], current['changed_foreign']), ('FAIL', [f'P{foreign}']))

    def test_witness_and_mbr_are_checked(self):
        disk = Disk()
        before = disk.capture()
        with self.assertRaisesRegex(ValueError, 'Expected P1'):
            disk.capture(1, before)
        disk.select(1)
        disk.data[30 * S] ^= 1
        with self.assertRaisesRegex(ValueError, 'not confirmed'):
            disk.capture(1, before)
        disk.write_file(1, b'RBT14-P2-OK\r\n')
        with self.assertRaisesRegex(ValueError, 'not confirmed'):
            disk.capture(1, before)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            disk.capture()
        disk.data[454] ^= 1
        with self.assertRaisesRegex(ValueError, 'P1 extent'):
            disk.capture()

    def test_hidden_share_and_cyclic_root_block(self):
        disk = Disk()
        disk.data[193*S + 450] = 0x16
        with self.assertRaisesRegex(ValueError, 'EBR'):
            disk.capture()
        disk.data[193*S + 450] = 6
        struct.pack_into('<I', disk.data, 67*S + 8, 2)
        with self.assertRaisesRegex(ValueError, 'Loop'):
            disk.capture()

    def test_checkpoints_resume_and_bind_the_disk(self):
        with tempfile.TemporaryDirectory() as name, redirect_stdout(io.StringIO()):
            folder = Path(name)
            args = argparse.Namespace(report_dir=folder, vm='RetroBoot-Test')
            disk = Disk()
            machine = dict(vm_uuid=str(uuid.uuid4()), disk_uuid=str(uuid.uuid4()), powered_off_since='start')
            profile = folder / 'profile.json'
            profile.write_text(json.dumps(disk.plan))
            with (patch.object(t14, 'PROFILE', profile), patch.object(t14, 'vboxmanage', return_value='VBoxManage'),
                  patch.object(t14, 'VBoxDisk', return_value=disk), patch.object(t14, 'vm_attachment', side_effect=lambda *_: machine.copy()) as attach,
                  patch.object(t14.subprocess, 'check_output', return_value=b'7.2'),
                  patch.object(t14.secrets, 'token_hex', return_value='01abcd')):
                self.assertEqual(t14.run(args), 0)
                self.assertEqual(t14.run(args), 0)
                self.assertFalse((folder / t14.FILES[1]).exists())
                with patch.dict(machine, disk_uuid=str(uuid.uuid4())), self.assertRaisesRegex(ValueError, 'disk changed'):
                    t14.run(args)
                disk.select(1)
                disk.write_file(1)
                machine['powered_off_since'] = 't1'
                attach.side_effect = [machine.copy(), dict(machine, powered_off_since='intervening boot')]
                with self.assertRaisesRegex(ValueError, 'during measurement'):
                    t14.run(args)
                self.assertFalse((folder / t14.FILES[1]).exists())
                attach.side_effect = lambda *_: machine.copy()
                for slot in (1, 2, 3):
                    disk.select(slot)
                    disk.write_file(slot)
                    machine['powered_off_since'] = str(slot)
                    self.assertEqual(t14.run(args), 0)
                with self.assertRaises(FileExistsError):
                    t14.save_new(folder / t14.FILES[0], {})
                self.assertEqual(t14.run(args), 0)
                last = json.loads((folder / t14.FILES[3]).read_bytes())
                self.assertEqual((last['stage'], last['result']), (3, 'PASS'))

    def test_running_or_saved_vm_blocked(self):
        for state in ('running', 'saved', 'paused', 'aborted'):
            with patch('tools.virtualbox_host.subprocess.check_output', return_value=f'VMState="{state}"'.encode()):
                with self.assertRaisesRegex(ValueError, 'powered off'):
                    vm_attachment('VBoxManage', 'RetroBoot-Test')

    def test_short_or_extra_transport_data_rejected(self):
        import sys
        for size in (511, 513):
            with tempfile.TemporaryDirectory() as tmp:
                output = Path(tmp) / 'out.py'
                output.write_text(f'import sys\nsys.stdout.buffer.write(bytes({size}))\n')
                real_popen = subprocess.Popen
                with patch('tools.virtualbox_host.subprocess.Popen',
                           side_effect=lambda cmd, **kwargs: real_popen([sys.executable, str(output)], **kwargs)):
                    with self.assertRaises(ValueError):
                        VBoxDisk('unused', 'uuid').read(0, S)


@unittest.skipUnless(os.environ.get('RB_T14_VBOX_SMOKE'), 'dedicated offline VirtualBox integration job')
class VBoxIntegration(unittest.TestCase):
    def test_registered_vdi_and_snapshot_leaf(self):
        # No VM boot or kernel driver required. Give the process its own VirtualBox registry.
        exe = shutil.which('VBoxManage')
        self.assertIsNotNone(exe)
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, VBOX_USER_HOME=tmp):
            base = Path(tmp)
            raw = base / 'probe.raw'
            vdi = base / 'probe.vdi'
            disk = Disk()
            with raw.open('wb') as stream:
                stream.write(disk.data)
                stream.truncate(16 * 1024 * 1024)
            name = 'RB T14 media test'
            def command(*args):
                subprocess.run([exe, *args], check=True, stdout=subprocess.DEVNULL)
            command('convertfromraw', str(raw), str(vdi), '--format', 'VDI')
            command('createvm', '--name', name, '--basefolder', str(base), '--register')
            try:
                command('storagectl', name, '--name', 'PIIX IDE', '--add', 'ide')
                command('storageattach', name, '--storagectl', 'PIIX IDE', '--port', '0', '--device', '0',
                        '--type', 'hdd', '--medium', str(vdi))
                machine = vm_attachment(exe, name)
                base_disk = VBoxDisk(exe, machine['disk_uuid'])
                self.assertEqual(base_disk.read(129*S, S), disk.read(129*S, S))
                before = t14.capture(base_disk, disk.plan, NAME, 0, progress=lambda _: None)
                command('snapshot', name, 'take', 'offline baseline')
                leaf = vm_attachment(exe, name)
                self.assertNotEqual(machine['disk_uuid'], leaf['disk_uuid'])
                after = t14.capture(VBoxDisk(exe, leaf['disk_uuid']), disk.plan, NAME, 0, progress=lambda _: None)
                self.assertEqual(after, before)
            finally:
                command('unregistervm', name, '--delete')
