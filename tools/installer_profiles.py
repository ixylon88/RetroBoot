"""Versioned OS templates, private overrides and installer menu generation."""
from dataclasses import asdict, dataclass
import hashlib
import json
import re

try:
    from .disk_measure import REFERENCE_SYSTEMS
    from .retroboot_layout import FAT_TYPES, fields, integer, require, text, unique_keys
    from .ui_text import ROOT, c_literal
except ImportError:
    from disk_measure import REFERENCE_SYSTEMS
    from retroboot_layout import FAT_TYPES, fields, integer, require, text, unique_keys
    from ui_text import ROOT, c_literal

# Released codes are permanent. They identify an OS, never a partition.
V1_IDS = ('dos622', 'win95osr2', 'win98se')
V2_IDS = (*V1_IDS, 'win98fe')
V3_IDS = (*V2_IDS, 'win95rtm')
V4_IDS = (*V3_IDS, 'win95osr1')
PROFILE_IDS = (*V4_IDS, 'winme')
CATALOGS = (V1_IDS, V2_IDS, V3_IDS, V4_IDS, PROFILE_IDS)
CHS16 = {'dos622': 'DOS 6.22', 'win95rtm': 'Windows 95 RTM', 'win95osr1': 'Windows 95 OSR1'}


def builtin_ids(document):
    # Older catalogs already allocated codes starting at 4, 5, 6 or 7 to private
    # profiles. Keep that entire namespace, including inactive definitions.
    version = integer(document['format_version'], 'format_version', 1, len(CATALOGS))
    return CATALOGS[version - 1]


PROFILE_DIR = ROOT / 'profiles/os'
DOS_SECTOR_LIMIT = 0x400000
SETTINGS = ('title', 'allowed_fat', 'preferred_fat')
SLOTS = ('P1', 'P2', 'P3')


@dataclass(frozen=True)
class Profile:
    id: str
    code: int
    base: str
    record_title: str
    title: str
    allowed_fat: tuple[int, ...]
    preferred_fat: int
    aliases: tuple[str, str, str] = ('', '', '')

    def label(self, index):
        return self.aliases[index] or self.title

    def accepts(self, partition_type, sectors):
        if sectors <= 0 or FAT_TYPES.get(partition_type) not in self.allowed_fat:
            return False
        return self.base not in CHS16 or ((partition_type & ~0x10) == 0x06 and sectors < DOS_SECTOR_LIMIT)


def label(value):
    title = text(value, 'title')
    # The preparation screen has columns 51..68 before the FAT label.
    require(title == title.strip(), 'title has leading or trailing whitespace')
    require(len(title.encode('cp437')) <= 18, 'title exceeds the installer field')
    return title


def profile(item, key, code, base=None):
    title = label(item.get('title', base.title if base else None))
    allowed = item.get('allowed_fat', list(base.allowed_fat) if base else None)
    require(isinstance(allowed, list) and allowed and
            all(type(n) is int and n in (16, 32) for n in allowed) and
            len(allowed) == len(set(allowed)), 'expected distinct FAT widths (16 or 32)')
    family = base.id if base else key
    if family in CHS16:
        require(allowed == [16], f'{CHS16[family]} requires FAT16')
    if family == 'winme':
        require(allowed == [32], 'Windows Me requires FAT32 in the reference profile')
    if base:
        require(set(allowed) <= set(base.allowed_fat), 'allowed_fat exceeds the base profile')
    default = base.preferred_fat if base and base.preferred_fat in allowed else allowed[0]
    preferred = integer(item.get('preferred_fat', default), 'preferred_fat')
    require(preferred in allowed, 'preferred_fat must be in allowed_fat')
    aliases = item.get('aliases', {})
    fields(aliases, (), SLOTS, 'aliases')
    names = tuple(label(aliases[s]) if s in aliases else '' for s in SLOTS)
    # Pin the original wire name. A reused code cannot silently adopt a
    # different private ID or family, even if the display labels coincide.
    stored = title if not base else (base.record_title if key == family else f'{family}/{key}')
    return Profile(key, code, family, stored, title, tuple(allowed), preferred, names)


def load_profiles(directory=PROFILE_DIR):
    profiles = []
    for code, key in enumerate(PROFILE_IDS, 1):
        path = directory / (key + '.json')
        try:
            item = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_keys)
            fields(item, ('format_version', 'id', *SETTINGS), (), key)
            integer(item['format_version'], 'format_version', 1, 1)
            require(item['id'] == key, 'id must match the built-in profile')
            profiles.append(profile(item, key, code))
        except ValueError as error:
            raise ValueError(f'{path}: {error}') from error
    return tuple(profiles)


def resolve_profiles(document):
    """Apply a private document to fresh templates, with no inheritance chains."""
    fields(document, ('format_version',), ('overrides', 'profiles', 'menu'), 'catalog')
    ids = builtin_ids(document)
    bases = {p.id: p for p in load_profiles() if p.id in ids}
    changes = document.get('overrides', {})
    fields(changes, (), ids, 'overrides')
    active, private = [], {}
    for key, base in bases.items():
        item = changes.get(key, {})
        fields(item, (), (*SETTINGS, 'aliases'), key)
        active.append(profile(item, key, base.code, base))

    copies = document.get('profiles', [])
    require(isinstance(copies, list), 'profiles must be an array')
    codes = set()
    for item in copies:
        fields(item, ('id', 'code', 'base', 'title'), ('allowed_fat', 'preferred_fat', 'aliases'), 'copy')
        key = text(item['id'], 'id')
        require(re.fullmatch('[a-z][a-z0-9_-]{0,13}', key), 'expected a short lowercase profile ID')
        require(key not in bases and key not in private, f'duplicate profile ID: {key}')
        code = integer(item['code'], 'code', len(ids) + 1, 65535)
        require(code not in codes, f'duplicate profile code: {code}')
        codes.add(code)
        require(item['base'] in ids, f'{key}: expected a shipped base')
        private[key] = profile(item, key, code, bases[item['base']])

    menu = document.get('menu', list(private))
    require(isinstance(menu, list) and all(isinstance(k, str) and k in private for k in menu),
            'menu must list private profile IDs')
    limit = 9 - len(ids)
    require(len(menu) == len(set(menu)) and len(menu) <= limit,
            f'menu accepts up to {limit} distinct private IDs')
    active.extend(private[k] for k in menu)
    for index in (None, 0, 1, 2):
        names = [p.title if index is None else p.label(index) for p in active]
        require(len({s.casefold() for s in names}) == len(names), 'ambiguous title or installation alias')
    return tuple(active)


def encoding(path):
    require(path.suffix.lower() in ('.jsn', '.json'), 'expected .JSN (CP437) or .json (UTF-8)')
    return 'cp437' if path.suffix.lower() == '.jsn' else 'utf-8'


def read_profiles(path):
    try:
        data = path.read_text(encoding=encoding(path))
        document = json.loads(data, object_pairs_hook=unique_keys)
        return document, resolve_profiles(document)
    except ValueError as error:
        raise ValueError(f'{path}: {error}') from error


def preview(profiles, disk):
    lines = []
    partitions = disk.plan()['primary'][:3]
    for key, p in enumerate(profiles, 1):
        widths = '/'.join(f'FAT{x}' for x in p.allowed_fat)
        lines.append(f'{key}  {p.title}  [{p.id}, code {p.code}, base {p.base}]  '
                     f'{widths}, preferred FAT{p.preferred_fat}')
        for index, part in enumerate(partitions):
            if p.accepts(part['type'], part['sectors']):
                info = p.label(index)
            elif p.base == 'dos622':
                info = 'blocked (DOS needs CHS FAT16 below 2 GiB)'
            elif p.base in CHS16:
                version = CHS16[p.base].removeprefix('Windows 95 ')
                info = f'blocked ({version} needs CHS FAT16 below 2 GiB)'
            else:
                info = f'blocked (requires {widths})'
            lines.append(f"   {part['id']}  FAT{part['fat']['bits']}  {info}")
    return '\n'.join(lines)


def catalog_id(profiles):
    data = json.dumps([asdict(p) for p in profiles], sort_keys=True).encode('ascii')
    return hashlib.sha256(data).hexdigest()


def render_profiles(profiles):
    """Emit constants only. Never interpolate private identifiers into C."""
    builtins = ['RB_INSTALL_' + key.upper() for key in V1_IDS]
    symbols = ['RB_INSTALL_' + p.id.upper() if p.id == p.base else f'RB_INSTALL_LOCAL_{n}'
               for n, p in enumerate(profiles, 1)]
    pairs = list(zip(symbols, profiles, strict=True))
    dos = ' || '.join(f'(os) == {s}' for s, p in pairs if p.base == 'dos622')
    chs16 = ' || '.join(f'(os) == {s}' for s, p in pairs if p.base in CHS16)

    def builtins_only(*ids):
        return ' || '.join(f'(os) == {s}' for s, p in pairs if p.id == p.base and p.id in ids) or '0'

    early95 = builtins_only('win95rtm', 'win95osr1')
    win98_or_me = builtins_only('win98se', 'win98fe', 'winme')
    excluded = ' || '.join(f'((os) == {s} && (bits) != {p.allowed_fat[0]})'
                           for s, p in pairs if p.base not in CHS16 and len(p.allowed_fat) == 1)
    restriction = f'#define RB_INSTALL_EXCLUDES_FAT(os, bits) ({excluded})\n' if excluded else ''

    def row(names):
        return '{ ' + ', '.join(c_literal(name) for name in names) + ' }'

    aliases = ''
    if any(any(p.aliases) for p in profiles):
        rows = [row(p.label(i) for p in profiles) for i in range(3)]
        aliases = '#define RB_INSTALL_SLOT_TITLES { ' + ', '.join(rows) + ' }\n'
    # The legacy HDD menus are fingerprinted for recovery.
    return ('/* Generated installer profiles. */\n'
            f'#define RB_INSTALL_DOS_SECTOR_LIMIT 0x{DOS_SECTOR_LIMIT:X}UL\n'
            '#ifdef RB_REFERENCE_MENU\n'
            f'enum {{ {", ".join(builtins)}, RB_INSTALL_UNASSIGNED }};\n'
            f'#define RB_INSTALL_TITLES {row(name for _, name in REFERENCE_SYSTEMS)}\n'
            '#define RB_INSTALL_IS_DOS(os) ((os) == RB_INSTALL_DOS622)\n'
            '#define RB_INSTALL_NEEDS_CHS16(os) RB_INSTALL_IS_DOS(os)\n'
            '#else\n'
            f'enum {{ {", ".join(symbols)}, RB_INSTALL_UNASSIGNED }};\n'
            f'#define RB_INSTALL_MENU_SIZE {len(profiles)}\n'
            f'#define RB_INSTALL_TITLES {row(p.title for p in profiles)}\n'
            f'{aliases}'
            f'#define RB_INSTALL_IS_DOS(os) ({dos})\n'
            f'#define RB_INSTALL_NEEDS_CHS16(os) ({chs16})\n'
            f'#define RB_INSTALL_IS_EARLY_WIN95(os) ({early95})\n'
            f'#define RB_INSTALL_IS_WIN98_OR_ME(os) ({win98_or_me})\n'
            f'{restriction}'
            '#endif\n')
