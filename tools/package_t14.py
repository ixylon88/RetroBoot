"""Package the offline T14 verifier, canonical profile and Windows launcher."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]


def package(destination):
    members = {'RetroBoot-T14.cmd': 'tools/RetroBoot-T14.cmd', 'Liesmich.md': 'docs/T14.md',
               'tools/t14.py': 'tools/t14.py', 'tools/virtualbox_host.py': 'tools/virtualbox_host.py',
               'tools/disk_measure.py': 'tools/disk_measure.py',
               'profiles/rb-8g-chs255.json': 'profiles/rb-8g-chs255.json'}
    destination.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(destination, 'w') as archive:
        for name, source in members.items():
            data = (ROOT / source).read_bytes().replace(b'\r\n', b'\n')
            if name.endswith('.cmd'):
                data = data.replace(b'\n', b'\r\n')
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)


if __name__ == '__main__':
    path = ROOT / 'build/t14/RetroBoot-T14.zip'
    package(path)
    print(path)
