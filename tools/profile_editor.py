"""Edit or preview one private installer catalog. No compiler or disk image required."""
import argparse
import json
from pathlib import Path
import tempfile

try:
    from .installer_layout import InstallerLayout, REFERENCE
    from .installer_profiles import (CATALOGS, PROFILE_IDS, ROOT, SLOTS, builtin_ids, encoding, preview,
                                     read_profiles, resolve_profiles)
except ImportError:
    from installer_layout import InstallerLayout, REFERENCE
    from installer_profiles import (CATALOGS, PROFILE_IDS, ROOT, SLOTS, builtin_ids, encoding, preview,
                                    read_profiles, resolve_profiles)


def save(path, document, *, create=False):
    """Validate before opening an output. Never rewrite a supplied template."""
    profiles = resolve_profiles(document)
    if path.is_symlink() or path.resolve().is_relative_to(ROOT / 'profiles'):
        raise ValueError('A separate private catalog outside profiles/ is required')
    data = (json.dumps(document, indent=2, ensure_ascii=False) + '\n').replace('\n', '\r\n')
    payload = data.encode(encoding(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    if create:
        # Exclusive creation also works on FAT volumes without hard links.
        with path.open('xb') as output:
            output.write(payload)
    else:
        with tempfile.TemporaryDirectory(dir=path.parent) as directory:
            tmp = Path(directory) / path.name
            tmp.write_bytes(payload)
            tmp.replace(path)
    return profiles


def modify(document, options):
    key = options.id
    if options.command == 'copy':
        document.setdefault('profiles', []).append(dict(id=key, base=options.base,
                                                        code=options.code, title=options.title))
        if 'menu' in document:
            document['menu'].append(key)
        return
    if options.command == 'reset':
        if key not in builtin_ids(document):
            raise ValueError(f'No shipped profile in this catalog: {key}')
        document.get('overrides', {}).pop(key, None)
        return
    if key in builtin_ids(document):
        item = document.setdefault('overrides', {}).setdefault(key, {})
    else:
        item = next((p for p in document.get('profiles', []) if p['id'] == key), None)
        if item is None:
            raise ValueError(f'Unknown profile: {key}')
    if options.command == 'alias':
        aliases = item.setdefault('aliases', {})
        if options.clear:
            aliases.pop(options.slot, None)
        else:
            aliases[options.slot] = options.title
    else:
        changes = {k: v for k, v in vars(options).items()
                   if k in ('title', 'allowed_fat', 'preferred_fat') and v is not None}
        if not changes:
            raise ValueError('Expected a title, allowed FAT widths or preference')
        item.update(changes)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file', type=Path, default=ROOT / 'build/PROFILES.JSN')
    parser.add_argument('--fat', type=int, nargs=3, choices=(16, 32), default=REFERENCE,
                        metavar=('P1', 'P2', 'P3'), help='layout for the preview only')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('init', help='create without overwriting an existing file')
    commands.add_parser('show', help='validate and preview effective choices')
    copy = commands.add_parser('copy', help='derive a profile from a shipped definition')
    copy.add_argument('base', choices=PROFILE_IDS)
    copy.add_argument('id')
    copy.add_argument('--code', required=True, type=int)
    copy.add_argument('--title', required=True)
    edit = commands.add_parser('set', help='change display title or narrow FAT options')
    edit.add_argument('id')
    edit.add_argument('--title')
    edit.add_argument('--allow', dest='allowed_fat', type=int, nargs='+', choices=(16, 32))
    edit.add_argument('--prefer', dest='preferred_fat', type=int, choices=(16, 32))
    alias = commands.add_parser('alias', help='label one installation without assigning it')
    alias.add_argument('id')
    alias.add_argument('slot', choices=SLOTS)
    label = alias.add_mutually_exclusive_group(required=True)
    label.add_argument('--title')
    label.add_argument('--clear', action='store_true')
    commands.add_parser('reset', help='remove a shipped profile override').add_argument('id', choices=PROFILE_IDS)
    options = parser.parse_args(argv)
    try:
        if options.command == 'init':
            profiles = save(options.file, {'format_version': len(CATALOGS)}, create=True)
        else:
            document, profiles = read_profiles(options.file)
            if options.command != 'show':
                modify(document, options)
                profiles = save(options.file, document)
        print(preview(profiles, InstallerLayout(tuple(options.fat))))
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
