"""Locate VirtualBox and read the powered-off reference VM through VBoxManage."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import uuid


SECTOR_BYTES = 512
EXPORT_BYTES = 64 * 1024 * 1024


def vboxmanage():
    executable = shutil.which('VBoxManage')
    if not executable:
        candidates = [Path(os.environ.get('VBOX_MSI_INSTALL_PATH', '')) / 'VBoxManage.exe',
                      Path(os.environ.get('ProgramFiles', 'C:/Program Files')) / 'Oracle/VirtualBox/VBoxManage.exe',
                      Path('/Applications/VirtualBox.app/Contents/MacOS/VBoxManage')]
        executable = next((str(p.resolve()) for p in candidates if p.is_absolute() and p.is_file()), None)
    if not executable:
        raise ValueError('VBoxManage was not found. Install VirtualBox or add VBoxManage to PATH.')
    return executable


def vm_attachment(executable, vm):
    """Bind to the current IDE primary master, including a snapshot's current leaf."""
    if not vm or vm.startswith('-'):
        raise ValueError('A VirtualBox VM name or UUID is required')
    raw = subprocess.check_output([executable, 'showvminfo', vm, '--machinereadable'])
    fields = {}
    for line in raw.decode('utf-8', errors='replace').splitlines():
        key, sep, value = line.partition('=')
        if sep:
            fields[key.strip('"')] = value.strip('"')
    if fields.get('VMState') != 'poweroff':
        raise ValueError('VirtualBox VM must be powered off / VM vollständig ausschalten')
    names = [fields.get(key.replace('storagecontrollertype', 'storagecontrollername', 1)) for key, value in fields.items()
             if re.fullmatch(r'storagecontrollertype\d+', key) and value in ('PIIX3', 'PIIX4', 'ICH6')]
    if len(names) != 1 or not names[0]:
        raise ValueError('Expected one IDE controller in the reference VM')
    uuid_key = names[0] + '-ImageUUID-0-0'
    if not fields.get(uuid_key) or not fields.get('VMStateChangeTime'):
        raise ValueError('Missing IDE primary-master disk or VM state-change timestamp')
    return {'vm_uuid': str(uuid.UUID(fields['UUID'])), 'disk_uuid': str(uuid.UUID(fields[uuid_key])),
            'powered_off_since': fields['VMStateChangeTime'], 'controller': names[0],
            'firmware': fields.get('firmware', 'unknown')}


class VBoxDisk:
    def __init__(self, executable, disk_uuid):
        self.executable = executable
        self.disk_uuid = disk_uuid

    def transfer(self, offset, count, consume):
        """Pass only validated bytes from the requested logical range to the consumer."""
        if offset < 0 or count < 0:
            raise ValueError('Negative disk offset or read length')
        if count == 0:
            return

        end = offset + count
        block = offset - offset % SECTOR_BYTES
        aligned_end = end + (-end % SECTOR_BYTES)
        with tempfile.TemporaryDirectory(prefix='retroboot-t14-') as folder:
            output = Path(folder) / 'sectors.bin'
            while block < aligned_end:
                size = min(EXPORT_BYTES, aligned_end - block)
                # The explicit destination is opened by VBoxManage in binary mode.
                # Console text and Windows stdout translation cannot enter it.
                command = [self.executable, 'mediumio', '--disk=' + self.disk_uuid, 'cat',
                           f'--offset={block}', f'--size={size}', f'--output={output}']
                result = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
                received = output.stat().st_size if output.is_file() else 0
                if result.returncode or received != size:
                    detail = result.stderr.decode(errors='replace').strip()[:2000]
                    raise OSError(f'VBoxManage read {received}/{size} bytes at byte offset {block} '
                                  f'(exit {result.returncode}). {detail}'.rstrip())

                first = max(offset, block)
                remaining = min(end, block + size) - first
                with output.open('rb') as stream:
                    stream.seek(first - block)
                    while remaining:
                        chunk = stream.read(min(1024 * 1024, remaining))
                        if not chunk:
                            raise OSError(f'Incomplete temporary disk read at byte offset {first}')
                        consume(chunk)
                        remaining -= len(chunk)
                        first += len(chunk)
                output.unlink()
                block += size

    def read(self, offset, count):
        data = bytearray()
        self.transfer(offset, count, data.extend)
        return bytes(data)
