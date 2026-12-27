"""Measure the three installed FAT partitions before and after each controlled write."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import secrets
import subprocess
import sys

try:
    from .disk_measure import (PROFILE, REFERENCE_SYSTEMS as SYSTEMS, SECTOR, entries, partition_tables,
                               primary_hashes, require, root_file, save_new)
    from .virtualbox_host import VBoxDisk, vboxmanage, vm_attachment
except ImportError:
    from disk_measure import (PROFILE, REFERENCE_SYSTEMS as SYSTEMS, SECTOR, entries, partition_tables,
                               primary_hashes, require, root_file, save_new)
    from virtualbox_host import VBoxDisk, vboxmanage, vm_attachment

FILES = ('00-baseline.json', '01-dos.json', '02-win95.json', '03-win98.json')


def witness_file(disk, vol, name):
    return root_file(disk, vol, (name + 'T14').encode('ascii'))


class WitnessError(ValueError):
    """The active FAT volume could be read, but the controlled write is unconfirmed."""


def check_witness(disk, volume, name, stage, active_changed, unchanged):
    marker = f'RBT14-P{stage}-OK'.encode('ascii')
    path = f'C:\\{name}.T14'
    active_status = 'changed' if active_changed else 'unchanged'
    hashes = f'P{stage} SHA-256 {active_status}. {", ".join(unchanged)} unchanged.'
    witness = witness_file(disk, volume, name)
    if witness is None:
        raise WitnessError(f'{path} missing in P{stage} root. {hashes}')

    size, blocks = witness
    # Each ECHO appends a DOS line. A correct retry can follow an earlier typo.
    # Collapse horizontal spacing and retain enough bytes for a line across clusters.
    pattern = re.compile(rb'\n ?' + marker + rb' ?\r\n', re.IGNORECASE)
    tail = b'\n'
    preview = b''
    for block in blocks:
        preview += block[:32 - len(preview)]
        text = re.sub(rb'[ \t]+', b' ', tail + block)
        if pattern.search(text):
            if not active_changed:
                raise WitnessError(f'{path} contains the marker. {hashes}')
            return marker.decode('ascii')
        tail = text[-(len(marker) + 5):]

    first = preview.hex(' ').upper() or '(empty)'
    raise WitnessError(f'{path} found ({size} bytes). Expected DOS line {marker.decode("ascii")}. '
                       f'First file bytes: {first}. {hashes}')


def capture(disk, plan, name, stage, previous=None, *, progress=print):
    active, tables = partition_tables(disk, plan)
    require(not stage or active == stage, f'Expected P{stage}, found P{active}. Check the HDD menu selection')
    hashes = primary_hashes(disk, plan, progress)

    sample = {'stage': stage, 'active': f'P{active}', 'sha256': hashes,
              'table_sector_bytes': {k: v.hex(' ').upper() for k, v in tables.items()}}
    if stage == 0:
        for vol in plan['primary'][:3]:
            require(witness_file(disk, vol, name) is None, 'Test filename already exists. Repeat the baseline')
        sample['result'] = 'BASELINE'
    else:
        target = f'P{stage}'
        changed = [key for key in hashes if key != target and hashes[key] != previous['sha256'][key]]
        sample['changed_foreign'] = changed
        sample['active_changed'] = hashes[target] != previous['sha256'][target]
        if changed:
            sample['result'] = 'FAIL'
        else:
            sample['witness'] = check_witness(disk, plan['primary'][stage - 1], name, stage,
                                              sample['active_changed'], [v for v in hashes if v != target])
            sample['result'] = 'PASS'
    return sample


def next_step(stage, name):
    key, system = SYSTEMS[stage - 1]
    print(f'\nIm Festplattenmenü / HDD menu: {key}  {system}')
    print('Im Gast eingeben / Type in the guest:')
    print(f'ECHO RBT14-P{stage}-OK>>C:\\{name}.T14\nTYPE C:\\{name}.T14')
    print(f'Erst nach der TYPE-Ausgabe / After TYPE shows: RBT14-P{stage}-OK')
    print('SMARTDRV /C' if stage == 1 else 'Windows herunterfahren / Shut down Windows')
    print('VM ausschalten, dann T14 erneut starten. / Power off the VM and run T14 again.')


def run(args):
    folder = args.report_dir
    folder.mkdir(parents=True, exist_ok=True)
    stages = [i for i, file in enumerate(FILES) if (folder / file).exists()]
    require(stages == list(range(len(stages))), 'Missing earlier T14 checkpoint')
    stage = len(stages)
    prev = None
    if stage:
        for i in stages:
            item = json.loads((folder / FILES[i]).read_bytes())
            require(item['stage'] == i and item['format'] == 1, 'Invalid checkpoint')
            if prev is not None:
                require(prev['result'] == ('BASELINE' if i == 1 else 'PASS') and
                        all(item[k] == prev[k] for k in ('vm_uuid', 'disk_uuid', 'test_name')),
                        'Mixed T14 checkpoints')
            prev = item
        name = prev['test_name']
        require(re.fullmatch(r'RB[0-9A-F]{6}', name), 'Invalid test filename in checkpoint')
        if prev['result'] == 'FAIL':
            print('RB T14 FAIL  ' + ', '.join(prev['changed_foreign']))
            return 1
        require(prev['result'] == ('BASELINE' if stage == 1 else 'PASS'), 'Incomplete checkpoint')
        if stage == len(FILES):
            print('RB T14 PASS')
            return 0
        selector = args.vm or prev['vm_uuid']
    else:
        name = 'RB' + secrets.token_hex(3).upper()
        selector = args.vm or input('VirtualBox VM [RetroBoot-Test]: ').strip() or 'RetroBoot-Test'

    exe = vboxmanage()
    machine = vm_attachment(exe, selector)
    if prev:
        require(all(prev[key] == machine[key] for key in ('vm_uuid', 'disk_uuid')),
                'VM or attached disk changed. Use the original VM and current medium from the baseline')
        if machine['powered_off_since'] == prev['powered_off_since']:
            print('Warte auf den nächsten Gaststart. / Waiting for the next guest boot.')
            next_step(stage, name)
            return 0
    version = subprocess.check_output([exe, '--version']).decode(errors='replace').strip()
    plan = json.loads(PROFILE.read_bytes())
    witness_error = None
    try:
        sample = capture(VBoxDisk(exe, machine['disk_uuid']), plan, name, stage, prev)
    except OSError as exc:
        raise OSError(f'{exc} [VBoxManage {version}]') from exc
    except WitnessError as exc:
        witness_error = str(exc)
    require(vm_attachment(exe, machine['vm_uuid']) == machine, 'VM state changed during measurement. Retry powered off')
    if witness_error is not None:
        print(f'RB T14 BLOCKED  {witness_error}', flush=True)
        next_step(stage, name)
        return 1
    sample.update(machine, format=1, profile=plan['name'], geometry=plan['geometry'], virtualbox=version,
                  test_name=name, utc=datetime.now(timezone.utc).isoformat(),
                  extents={v['id']: [v['start_lba'], v['sectors']] for v in plan['primary'][:3]})
    save_new(folder / FILES[stage], sample)
    if sample['result'] == 'FAIL':
        print('RB T14 FAIL  ' + ', '.join(sample['changed_foreign']))
        return 1
    print(f'RB T14 P{stage} PASS' if stage else 'RB T14 BASELINE')
    if stage == 3:
        print('RB T14 PASS')
    else:
        next_step(stage + 1, name)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vm', help='VirtualBox VM name or UUID (prompted on first run)')
    parser.add_argument('--report-dir', type=Path, default=Path('T14-Protokoll'))
    try:
        return run(parser.parse_args())
    except (OSError, ValueError, KeyError, EOFError, subprocess.CalledProcessError) as exc:
        print(f'RB T14 BLOCKED  {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
