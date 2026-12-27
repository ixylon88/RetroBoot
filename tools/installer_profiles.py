"""Build the installer's built-in OS choices from versioned UTF-8 templates."""
from dataclasses import dataclass
import json

try:
    from .disk_measure import REFERENCE_SYSTEMS
    from .retroboot_layout import FAT_TYPES, fields, integer, require, text, unique_keys
    from .ui_text import ROOT, c_literal
except ImportError:
    from disk_measure import REFERENCE_SYSTEMS
    from retroboot_layout import FAT_TYPES, fields, integer, require, text, unique_keys
    from ui_text import ROOT, c_literal

# The one-based numbers are already part of saved installation IDs. They
# identify an OS, never a partition. Directory order must not change them.
PROFILE_IDS = ('dos622', 'win95osr2', 'win98se')
PROFILE_DIR = ROOT / 'profiles/os'
DOS_SECTOR_LIMIT = 0x400000


@dataclass(frozen=True)
class Profile:
    id: str
    title: str
    allowed_fat: tuple[int, ...]
    preferred_fat: int

    def accepts(self, partition_type, sectors):
        if sectors <= 0 or FAT_TYPES.get(partition_type) not in self.allowed_fat:
            return False
        # The DOS startup path also requires a CHS FAT16 partition below 2 GiB.
        return self.id != 'dos622' or ((partition_type & ~0x10) == 0x06 and sectors < DOS_SECTOR_LIMIT)


def load_profiles(directory=PROFILE_DIR):
    profiles = []
    for key in PROFILE_IDS:
        path = directory / (key + '.json')
        try:
            item = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_keys)
            fields(item, ('format_version', 'id', 'title', 'allowed_fat', 'preferred_fat'), (), key)
            integer(item['format_version'], 'format_version', 1, 1)
            require(item['id'] == key, 'id must match the built-in profile')
            title = text(item['title'], 'title')
            # The preparation screen has columns 51..68 before the FAT label.
            require(title == title.strip(), 'title has leading or trailing whitespace')
            require(len(title.encode('cp437')) <= 18, 'title exceeds the installer field')
            allowed = item['allowed_fat']
            require(isinstance(allowed, list) and allowed and
                    all(type(n) is int and n in (16, 32) for n in allowed) and
                    len(allowed) == len(set(allowed)), 'expected distinct FAT widths (16 or 32)')
            require(key != 'dos622' or allowed == [16], 'DOS 6.22 requires FAT16')
            preferred = integer(item['preferred_fat'], 'preferred_fat')
            require(preferred in allowed, 'preferred_fat must be in allowed_fat')
        except ValueError as error:
            raise ValueError(f'{path}: {error}') from error
        profiles.append(Profile(key, title, tuple(allowed), preferred))
    return tuple(profiles)


def render_profiles(profiles):
    """Emit constants only. Unrestricted Windows choices need no runtime filter."""
    # The legacy HDD menus are fingerprinted for recovery. A changed label or
    # extra comparison there would create an unrelated new recovery variant.
    reference = ', '.join(c_literal(name) for _, name in REFERENCE_SYSTEMS)
    titles = ', '.join(c_literal(p.title) for p in profiles)
    symbols = ', '.join('RB_INSTALL_' + p.id.upper() for p in profiles)
    # The independent DOS type/size guard already excludes every FAT32 type.
    restrictions = [f'((os) == RB_INSTALL_{p.id.upper()} && (bits) != {p.allowed_fat[0]})'
                    for p in profiles if p.id != 'dos622' and len(p.allowed_fat) == 1]
    excluded = ' || '.join(restrictions) or '0'
    return ('/* Generated built-in installer profiles. */\n'
            f'enum {{ {symbols}, RB_INSTALL_UNASSIGNED }};\n'
            f'#define RB_INSTALL_DOS_SECTOR_LIMIT 0x{DOS_SECTOR_LIMIT:X}UL\n'
            '#ifdef RB_REFERENCE_MENU\n'
            f'#define RB_INSTALL_TITLES {{ {reference} }}\n'
            '#define RB_INSTALL_EXCLUDES_FAT(os, bits) (0)\n'
            '#else\n'
            f'#define RB_INSTALL_TITLES {{ {titles} }}\n'
            f'#define RB_INSTALL_EXCLUDES_FAT(os, bits) ({excluded})\n'
            '#endif\n')
