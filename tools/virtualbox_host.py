"""Locate VirtualBox and read the powered-off reference VM through VBoxManage."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import uuid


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
        """Stream an exact logical byte range, without exporting a temporary raw disk."""
        command = [self.executable, 'mediumio', '--disk=' + self.disk_uuid, 'cat',
                   f'--offset={offset}', f'--size={count}', '--output=-']
        with tempfile.TemporaryFile() as errors, subprocess.Popen(
                command, stdout=subprocess.PIPE, stderr=errors) as proc:
            received = 0
            try:
                while chunk := proc.stdout.read(1024 * 1024):
                    received += len(chunk)
                    if received > count:
                        raise ValueError('VBoxManage returned extra bytes')
                    consume(chunk)
                status = proc.wait()
            finally:
                if proc.poll() is None:
                    proc.kill()
                proc.stdout.close()
            if status or received != count:
                errors.seek(0)
                detail = errors.read(4000).decode(errors='replace').strip()
                raise ValueError(f'VBoxManage read {received}/{count} bytes at {offset} (exit {status}). {detail}')

    def read(self, offset, count):
        data = bytearray()
        self.transfer(offset, count, data.extend)
        return bytes(data)
