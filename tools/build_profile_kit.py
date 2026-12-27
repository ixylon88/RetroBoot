"""Build separate English and German installer CDs with a validated private catalog."""
import argparse
from pathlib import Path
import tempfile

from build_hdd import ROOT
from build_rescue import build, installer_suffix
from installer_layout import InstallerLayout, REFERENCE
from installer_profiles import preview, read_profiles
from rescue_text import output_name
from setup_toolchain import sha256
from test_fat_format_plan import LANGUAGES
from test_installer import package


def build_pair(disk, user_profiles=None):
    binaries = {}
    for lang in LANGUAGES:
        manifest = build(language=lang, installer_disk=disk, user_profiles=user_profiles)
        directory = ROOT / 'build' / (output_name('rescue', lang) + installer_suffix(disk, user_profiles))
        binaries[lang] = directory, dict(binary=(directory / 'installer.bin').read_bytes(),
                                         memory=manifest['memory']['installer'])
    return binaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file', type=Path, required=True)
    parser.add_argument('--fat', type=int, nargs=3, choices=(16, 32), default=REFERENCE,
                        metavar=('P1', 'P2', 'P3'))
    options = parser.parse_args()
    disk = InstallerLayout(tuple(options.fat))
    try:
        _, profiles = read_profiles(options.file)
        print(preview(profiles, disk))
        binaries = build_pair(disk, profiles)
        out = ROOT / 'build' / ('installer' + installer_suffix(disk, profiles))
        out.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            kit, *_ = package(Path(tmp), binaries, disk, user_profiles=profiles)
            result = kit.replace(out / kit.name)
            print(result, sha256(result))
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
