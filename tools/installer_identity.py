"""Media-local identities for the three-primary wizard. No disk access."""
from dataclasses import dataclass, replace
import struct

try:
    from .config_records import encode as config, seal
    from .state_records import encode as state
except ImportError:
    from config_records import encode as config, seal
    from state_records import encode as state


def _check(number, bits, field, minimum=1):
    if type(number) is not int or not minimum <= number < 1 << bits:
        raise ValueError(f'Invalid or exhausted {field}')


@dataclass(frozen=True)
class Installation:
    install_id: int
    revision: int
    slot: int
    profile_code: int

    def __post_init__(self):
        _check(self.install_id, 64, 'installation ID')
        _check(self.revision, 32, 'installation revision')
        _check(self.profile_code, 16, 'profile code')
        if type(self.slot) is not int or self.slot not in (1, 2, 3):
            raise ValueError('Invalid primary')

    def revise(self, slot, profile_code):
        """One confirmed change of target or profile, independent of record saves."""
        updated = replace(self, slot=slot, profile_code=profile_code)
        return self if self == updated else replace(updated, revision=self.revision + 1)

    def fields(self):
        return dict(install_id=self.install_id, revision=self.revision,
                    slot=self.slot, profile_code=self.profile_code)


@dataclass(frozen=True)
class Inventory:
    last_id: int = 0
    entries: tuple[Installation, ...] = ()

    def __post_init__(self):
        _check(self.last_id, 64, 'last allocated ID', 0)
        if (len({i.slot for i in self.entries}) != len(self.entries)
                or len({i.install_id for i in self.entries}) != len(self.entries)
                or any(i.install_id > self.last_id for i in self.entries)):
            raise ValueError('Duplicate target, duplicate ID or ID outside allocation range')

    def edit(self, order):
        """Reconcile a draft on empty targets. A saved removal retires its ID."""
        previous = {e.slot: e for e in self.entries}
        last, result = self.last_id, []
        for slot, code in order:
            if slot in previous:
                item = previous[slot].revise(slot, code)
            else:
                last += 1
                item = Installation(last, 1, slot, code)
            result.append(item)
        return Inventory(last, tuple(result))


def _entry(e):
    return Installation(e['install_id'], e['revision'], e['slot'], e['profile_code'])


def draft_record(*, profiles, generation, last_id, **binding):
    """Wizard RBCFG v3. Retain the checked v2 header and entry prefix."""
    items = Inventory(last_id, tuple(map(_entry, profiles)))
    if not items.entries or not binding.get('media_id') or generation < 2:
        raise ValueError('Expected a nonempty bound draft')
    original = config(**binding, profiles=profiles, generation=generation)
    result = bytearray(512)
    result[:64] = original[:64]
    result[8] = 3
    for i, item in enumerate(items.entries):
        offset, source = 64 + i * 64, 64 + i * 52
        result[offset:offset+52] = original[source:source+52]
        struct.pack_into('<IH', result, offset + 52, item.revision, item.profile_code)
    struct.pack_into('<Q', result, 256, last_id)
    return seal(result)


def plan_record(*, installations, draft_generation, **params):
    """Wizard RBSTATE v2. Pin the original draft generation independently."""
    _check(draft_generation, 32, 'draft generation', 2)
    if not installations:
        raise ValueError('Expected a nonempty installation plan')
    result = bytearray(state(**params, installations=installations))
    result[8] = 2
    struct.pack_into('<I', result, 38, draft_generation)
    for i, item in enumerate(map(_entry, installations)):
        struct.pack_into('<IH', result, 64 + i * 64 + 24, item.revision, item.profile_code)
    return seal(result)
