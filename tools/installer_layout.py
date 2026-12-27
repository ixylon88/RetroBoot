"""Filesystem choices for the three primaries of the 8 GB installer disk."""
from dataclasses import dataclass
import struct
from uuid import UUID

try:
    from .retroboot_layout import load_plan, validate_plan
    from .ui_text import ROOT
except ImportError:
    from retroboot_layout import load_plan, validate_plan
    from ui_text import ROOT

REFERENCE = (16, 32, 32)


@dataclass(frozen=True)
class InstallerLayout:
    bits: tuple[int, int, int] = REFERENCE

    def __post_init__(self):
        if (type(self.bits) is not tuple or len(self.bits) != 3 or
                any(type(n) is not int or n not in (16, 32) for n in self.bits)):
            raise ValueError('Expected a FAT width of 16 or 32 for each of P1, P2 and P3')

    @property
    def suffix(self):
        return '' if self.bits == REFERENCE else '-' + '-'.join(map(str, self.bits))

    @property
    def uuids(self):
        if self.bits == REFERENCE:
            return ('52425105-d413-4b6c-a351-000055555555', '52425106-d413-4b6c-a351-000066666666')
        # Separate VirtualBox identities even when several kits are registered.
        mask = sum(1 << i for i, width in enumerate(self.bits) if width == 32)
        return tuple(f'524252{2 * mask + index:02x}-d413-4b6c-a352-0000{tail}'
                     for index, tail in enumerate(('55555555', '66666666')))

    @property
    def serials(self):
        words = (struct.unpack('<4I', UUID(guid).bytes_le) for guid in self.uuids)
        return tuple(f'VB{a:08x}-{d:08x}' for a, _, _, d in words)

    def plan(self):
        disk = load_plan(ROOT / 'profiles/rb-8g-chs255.json')
        validate_plan(disk)
        slots = disk['primary'][:3]
        if (tuple(p['id'] for p in slots) != ('P1', 'P2', 'P3') or
                any(p['role'] != 'system' for p in slots) or
                tuple(p['fat']['bits'] for p in slots) != REFERENCE):
            raise ValueError('Unexpected reference primaries')
        disk['name'] += self.suffix
        for partition, bits in zip(slots, self.bits, strict=True):
            # Match the conservative table budget of core/fat_plan.c on these
            # fixed extents. The independent geometry checker validates capacity.
            kind, spc, overhead = (6, 64, 33) if bits == 16 else (11, 8, 32)
            clusters = (partition['sectors'] - overhead) // spc
            fat = dict(bits=bits, sectors_per_cluster=spc, sectors_per_fat=1 + (clusters + 1) // (4096 // bits))
            if partition['fat']['bits'] == bits and (partition['fat'] != fat or partition['type'] != kind):
                raise ValueError('Installer FAT geometry differs from the reference')
            partition.update(type=kind, fat=fat)
        validate_plan(disk)
        return disk


DEFAULT_LAYOUT = InstallerLayout()
