"""Package the DOS drive and optional shared-file check on a FAT12 data floppy."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from build_dos_guest import boot_floppy
from build_hdd import ROOT
from install_reference import DISK_ID
from retroboot_layout import load_plan, validate_plan
from setup_toolchain import LOCK, TOOLCHAIN, sha256
from test_fat_format_plan import LANGUAGES
from test_install_media import write_kit
from ui_text import unique_keys

OUT = ROOT / 'build/drive-view'
KIT, FLOPPY = 'RetroBoot-Laufwerkssicht.zip', 'laufwerkssicht.img'
PROFILE = ROOT / 'profiles/rb-8g-chs255.json'
KEYS = {'title', 'usage', 'boot', 'boot_unknown', 'expected', 'optical', 'remote',
        'alias', 'missing', 'unknown', 'error'}


def catalog(language):
    data = json.loads((ROOT / 'ui/drive_view' / (language + '.json')).read_text(encoding='utf-8'),
                      object_pairs_hook=unique_keys)
    if set(data) != KEYS or any(not isinstance(s, str) or not s or not s.isprintable() or '$' in s
                                or len(s.encode('cp437')) > 78 for s in data.values()):
        raise ValueError('Invalid DOS drive-check catalog')
    return data


def nasm_path():
    return TOOLCHAIN / ('nasm-' + json.loads(LOCK.read_bytes())['nasm']['version']) / 'nasm'


def package(work):
    plan = load_plan(PROFILE)
    validate_plan(plan)
    volumes = [*plan['primary'][:3], *plan['logical']]
    if [v['id'] for v in volumes] != ['P1', 'P2', 'P3', 'L1', 'L2', 'L3']:
        raise ValueError('Unsupported reference layout')
    table = ['extents:']
    for v in volumes:
        table.extend([f"extent_{v['id']}:", f"dd {v['start_lba']}, {v['sectors']}", f"db {v['fat']['bits']}"])
    table += ['extents_end:', 'volume_names dw ' + ','.join('name_' + v['id'] for v in volumes)]
    for v in volumes:
        table.append(f"name_{v['id']} db \"{v['id']} (FAT{v['fat']['bits']})$\"")
    table.append('relative_shares:')
    for v in plan['logical']:
        if v['role'] == 'shared':
            table.extend([f"dw extent_{v['id']}", f"dd {v['start_lba'] - v['ebr_lba']}, {DISK_ID ^ v['start_lba']}"])
    table.append('relative_shares_end:')
    # A data floppy with a valid FAT12 BPB. If accidentally started, return
    # to the BIOS boot sequence. No guest kernel is distributed with the kit.
    sector = bytearray(512)
    sector[:3] = b'\xeb\x3c\x90'
    sector[62:67] = b'\xcd\x18\xf4\xeb\xfd'
    sector[510:] = b'\x55\xaa'
    members = {}
    for language, folder in LANGUAGES.items():
        strings = ['msg_' + key + ' db ' + ','.join(map(str, s.encode('cp437') + b'$'))
                   for key, s in catalog(language).items()]
        (work / 'drive_view.inc').write_text('\n'.join([*table, *strings]) + '\n', encoding='ascii')
        out = work / 'RBVIEW.COM'
        subprocess.run([nasm_path(), '-Werror', '-f', 'bin', ROOT / 'core/drive_view.asm', '-o', out],
                       cwd=work, check=True)
        members[folder + '/' + FLOPPY] = boot_floppy(sector, {b'RBVIEW  COM': out.read_bytes()}, oem=b'RBVIEW01')
    members['README.md'] = (ROOT / 'docs/DriveView.md').read_bytes()
    return write_kit(work, KIT, members)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        kit, _ = package(Path(tmp))
        kit.replace(OUT / KIT)
    print(f'{KIT} {sha256(OUT / KIT)}')


if __name__ == '__main__':
    main()
