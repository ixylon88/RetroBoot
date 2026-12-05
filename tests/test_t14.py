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
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch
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
        with self.assertRaisesRegex(t14.WitnessError, r'C:\\RB01ABCD\.T14 missing in P1 root.*P1 SHA-256 unchanged.*P2, P3 unchanged'):
            disk.capture(1, before)
        disk.data[30 * S] ^= 1
        with self.assertRaisesRegex(t14.WitnessError, r'missing in P1 root.*P1 SHA-256 changed'):
            disk.capture(1, before)
        disk.write_file(1, b'RBT14-P2-OK\r\n')
        with self.assertRaisesRegex(t14.WitnessError, r'13 bytes.*Expected DOS line RBT14-P1-OK.*52 42 54'):
            disk.capture(1, before)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            disk.capture()
        disk.data[454] ^= 1
        with self.assertRaisesRegex(ValueError, 'P1 extent'):
            disk.capture()

    def test_only_a_complete_matching_dos_line_confirms_the_write(self):
        disk = Disk()
        before = disk.capture()
        disk.select(1)
        for bad in (b'', b'RBT14-P1-OK', b'RBT14-P1-OK\n', b'xRBT14-P1-OK\r\n',
                    b'RBT14-P1-OKx\r\n', b'RBT14-P2-OK\r\n', b'RBT14-P 1-OK\r\n'):
            with self.subTest(bad=bad):
                disk.write_file(1, bad)
                with self.assertRaisesRegex(t14.WitnessError, rf'found \({len(bad)} bytes\)'):
                    disk.capture(1, before)
        disk.write_file(1, b'wrong first line\r\n  rbt14-p1-ok \t\r\n')
        accepted = disk.capture(1, before)
        self.assertEqual(accepted['witness'], 'RBT14-P1-OK')
        with self.assertRaisesRegex(t14.WitnessError, 'contains the marker.*P1 SHA-256 unchanged'):
            disk.capture(1, accepted)
        disk.data[66 * S] ^= 1
        disk.write_file(1, b'')
        failed = disk.capture(1, before)
        self.assertEqual((failed['result'], failed['changed_foreign']), ('FAIL', ['P2']))

    def test_appended_marker_across_fragmented_fat16_and_fat32_clusters(self):
        for slot in (1, 2, 3):
            with self.subTest(slot=slot):
                disk = Disk()
                before = disk.capture()
                disk.select(slot)
                base = disk.plan['primary'][slot - 1]['start_lba'] * S
                disk.write_file(slot, b'')
                # The marker starts in cluster 10 and finishes in nonadjacent cluster 14.
                first = base + (12 if slot == 1 else 11) * S
                root = base + (3 if slot == 1 else 8) * S
                tag = f'RBT14-P{slot}-OK\r\n'.encode()
                body = b'x' * (S - 5) + b'\r\n' + tag
                disk.data[first:first + S] = body[:S]
                disk.data[first + 4*S:first + 4*S + len(body) - S] = body[S:]
                struct.pack_into('<I', disk.data, root + 28, len(body))
                width, fmt = (2, '<H') if slot == 1 else (4, '<I')
                fat = base + (1 if slot == 1 else 2) * S
                struct.pack_into(fmt, disk.data, fat + 10 * width, 14)
                self.assertEqual(disk.capture(slot, before)['result'], 'PASS')
                struct.pack_into(fmt, disk.data, fat + 10 * width, 10)
                with self.assertRaisesRegex(ValueError, 'Loop'):
                    disk.capture(slot, before)
                struct.pack_into(fmt, disk.data, fat + 10 * width, (1 << (16 if slot == 1 else 28)) - 1)
                with self.assertRaisesRegex(ValueError, 'ends before'):
                    disk.capture(slot, before)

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
                baseline = (folder / t14.FILES[0]).read_bytes()
                disk.write_file(1, b'RBT14-PI-OK\r\n')
                attach.side_effect = [machine.copy(), dict(machine, powered_off_since='intervening boot')]
                with self.assertRaisesRegex(ValueError, 'during measurement'):
                    t14.run(args)
                attach.side_effect = lambda *_: machine.copy()
                with redirect_stdout(io.StringIO()) as retry:
                    self.assertEqual(t14.run(args), 1)
                self.assertLess(retry.getvalue().index('RB T14 BLOCKED'), retry.getvalue().index('ECHO'))
                self.assertIn('TYPE C:\\RB01ABCD.T14', retry.getvalue())
                self.assertFalse((folder / t14.FILES[1]).exists())
                self.assertEqual((folder / t14.FILES[0]).read_bytes(), baseline)
                with patch.object(disk, 'transfer', side_effect=OSError('invalid binary output')), redirect_stdout(io.StringIO()) as log:
                    with self.assertRaisesRegex(OSError, r'invalid binary output .*VBoxManage 7\.2'):
                        t14.run(args)
                self.assertNotIn('ECHO', log.getvalue())
                self.assertFalse((folder / t14.FILES[1]).exists())
                self.assertEqual((folder / t14.FILES[0]).read_bytes(), baseline)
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

    def test_binary_output_isolated_from_stdout_and_aligned_ranges(self):
        # Simulate console text and CRLF expansion on stdout, and binary data in --output.
        stub = r"""
import sys
from pathlib import Path
offset, size, dest = [arg.split('=', 1)[1] for arg in sys.argv[-3:]]
offset, size = int(offset), int(size)
data = bytes((offset + n) % 256 for n in range(size))
sys.stdout.buffer.write(b'console header\r\n')
if dest == '-':
    sys.stdout.buffer.write(data.replace(b'\n', b'\r\n'))
else:
    Path(dest).write_bytes(data)
"""
        run_process = subprocess.run
        old = run_process([sys.executable, '-c', stub, '--offset=0', '--size=512', '--output=-'],
                          capture_output=True, check=True)
        self.assertGreater(len(old.stdout), S)
        calls = []

        def invoke(cmd, **kwargs):
            calls.append(cmd)
            return run_process([sys.executable, '-c', stub, *cmd[1:]], **kwargs)

        high = 1 << 32
        with patch('tools.virtualbox_host.subprocess.run', side_effect=invoke), patch('tools.virtualbox_host.EXPORT_BYTES', 2*S):
            result = VBoxDisk('VBoxManage', 'fixture').read(high + S - 1, 2*S + 21)
        expected = (bytes(range(256)) * 8)[S - 1:3*S + 20]
        self.assertEqual(result, expected)
        self.assertEqual([c[4:6] for c in calls], [[f'--offset={high}', '--size=1024'],
                                                   [f'--offset={high + 2*S}', '--size=1024']])
        self.assertFalse(Path(calls[0][-1].split('=', 1)[1]).parent.exists())

    def test_wrong_size_or_failed_export_never_reaches_consumer(self):
        for received, status in ((0, 0), (S - 1, 0), (S + 1, 0), (S, 1)):
            with self.subTest(received=received, status=status):
                files = []

                def export(command, **kwargs):
                    target = Path(command[-1].split('=', 1)[1])
                    files.append(target)
                    if received:
                        target.write_bytes(bytes(received))
                    return subprocess.CompletedProcess(command, status, stderr=b'VirtualBox diagnostic')

                consume = Mock()
                with patch('tools.virtualbox_host.subprocess.run', side_effect=export):
                    message = rf'{received}/512 bytes at byte offset 512 .*exit {status}.*VirtualBox diagnostic'
                    with self.assertRaisesRegex(OSError, message):
                        VBoxDisk('fixture', 'uuid').transfer(S, S, consume)
                consume.assert_not_called()
                self.assertFalse(files[0].parent.exists())

    def test_a_missing_later_block_cannot_reuse_an_old_export(self):
        calls = 0

        def export(command, **kwargs):
            nonlocal calls
            if calls == 0:
                Path(command[-1].split('=', 1)[1]).write_bytes(b'A' * S)
            calls += 1
            return subprocess.CompletedProcess(command, 0, stderr=b'')

        chunks = []
        with patch('tools.virtualbox_host.subprocess.run', side_effect=export), patch('tools.virtualbox_host.EXPORT_BYTES', S):
            with self.assertRaisesRegex(OSError, '0/512 bytes at byte offset 512'):
                VBoxDisk('fixture', 'uuid').transfer(0, 2*S, chunks.append)
        self.assertEqual(chunks, [b'A' * S])


@unittest.skipUnless(os.environ.get('RB_T14_VBOX_SMOKE'), 'dedicated offline VirtualBox integration job')
class VBoxIntegration(unittest.TestCase):
    def test_registered_vdi_and_snapshot_leaf(self):
        # No VM boot or kernel driver required. Give the process its own VirtualBox registry.
        exe = shutil.which('VBoxManage')
        self.assertIsNotNone(exe)
        workspace = tempfile.TemporaryDirectory()

        def cleanup_registry():
            # VBoxSVC on Windows holds its registry log briefly after the last command.
            for _ in range(30):
                try:
                    workspace.cleanup()
                    return
                except PermissionError:
                    time.sleep(1)
            workspace.cleanup()

        self.addCleanup(cleanup_registry)
        with patch.dict(os.environ, VBOX_USER_HOME=workspace.name):
            base = Path(workspace.name)
            raw = base / 'probe.raw'
            vdi = base / 'probe.vdi'
            disk = Disk()
            probe_at = 400 * S
            binary = bytes(range(256)) * 8
            disk.data[probe_at:probe_at + len(binary)] = binary
            high = 1 << 32
            high_sector = binary[:S][::-1]
            with raw.open('wb') as stream:
                stream.write(disk.data)
                stream.seek(high)
                stream.write(high_sector)
                stream.truncate(high + 16 * 1024 * 1024)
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
                self.assertEqual(base_disk.read(probe_at, len(binary)), binary)
                self.assertEqual(base_disk.read(probe_at + 255, 1027), binary[255:1282])
                # Record how the old transport treats the same synthetic byte pattern.
                # Its behavior varies by host and is not a requirement for a pass.
                piped = subprocess.run([exe, 'mediumio', '--disk=' + machine['disk_uuid'], 'cat',
                                        f'--offset={probe_at}', f'--size={len(binary)}', '--output=-'],
                                       capture_output=True)
                crlf_expanded = piped.stdout == binary.replace(b'\n', b'\r\n')
                print(f'Legacy VBoxManage stdout probe: {len(piped.stdout)}/{len(binary)} bytes, '
                      f'exit {piped.returncode}, exact={piped.stdout == binary}, '
                      f'CRLF-expanded={crlf_expanded}')
                # The second export starts at 4 GiB and contains the independent sentinel.
                large = 64 * 1024 * 1024
                digest = hashlib.sha256()
                base_disk.transfer(high - large, large + S, digest.update)
                expected = hashlib.sha256()
                zeroes = bytes(1024 * 1024)
                for _ in range(large // len(zeroes)):
                    expected.update(zeroes)
                expected.update(high_sector)
                self.assertEqual(digest.digest(), expected.digest())
                before = t14.capture(base_disk, disk.plan, NAME, 0, progress=lambda _: None)
                command('snapshot', name, 'take', 'offline baseline')
                leaf = vm_attachment(exe, name)
                self.assertNotEqual(machine['disk_uuid'], leaf['disk_uuid'])
                after = t14.capture(VBoxDisk(exe, leaf['disk_uuid']), disk.plan, NAME, 0, progress=lambda _: None)
                self.assertEqual(after, before)
            finally:
                command('unregistervm', name, '--delete')
