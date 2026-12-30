"""Three installed primaries, including cold returns with ambiguous MBRs."""
from collections import defaultdict
from itertools import permutations
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

from tools.installer_draft import fixture
from tools.installer_layout import DEFAULT_LAYOUT, InstallerLayout
from tools.journal_records import COMMITTED, EMPTY, PREPARED, encode

ROOT = Path(__file__).resolve().parents[1]
BLOCKED, STABLE, CUTS = 0, 1, 3


def images(layout):
    size, extents, identity, _ = fixture(layout)
    lbas = [0] + [item['ebr_lba'] for item in layout.plan()['logical']]
    tables = [bytearray(extents[lba * 512]) for lba in lbas]
    for ebr in tables[1:]:
        ebr[450] |= 0x10
    identity['capacity'] = size // 512
    header = struct.pack('<II16s4I', identity['capacity'], identity['disk_id'], identity['media_id'], *lbas)
    mbr = tables[0]
    struct.pack_into('<4sI', mbr, 432, b'RBM1', identity['admin_start'])
    views = []
    for target in range(3):
        live = bytearray(mbr)
        for slot in range(3):
            offset = 446 + 16 * slot
            live[offset] = 0x80 if slot == target else 0
            live[offset + 4] = (mbr[offset + 4] & ~0x10) | (0 if slot == target else 0x10)
        views.append(bytes(live))
    return header + b''.join(tables), identity, views


def torn_records(old, new):
    """Enumerate distinct partial sectors in snapshot, snapshot, header order."""
    current = bytearray(old)
    for start in (512, 1024, 0):
        for i in range(start, start + 512):
            if current[i] != new[i]:
                current[i] = new[i]
                if current != new:
                    yield bytes(current)


def examples(views, identity):
    def record(old, new, n, phase):
        return encode(before=old, after=new, sequence=n, phase=phase, **identity)

    def case(a, b, live, state=BLOCKED, src=0, dst=0, slot=0, seq=0, mask=3, order=views):
        return struct.pack('<5BI', state, src, dst, slot, mask, seq) + b''.join(order) + a + b + live

    v0, v1, last = views
    empty = record(last, last, 1, EMPTY)
    yield case(empty, empty, last, STABLE, 2, 2, 0, 1)
    yield case(empty, empty, v1)
    yield case(empty, empty, last, order=(v0, v0, last))
    wrong = record(v0, v0, 1, EMPTY)
    yield case(wrong, wrong, v0)
    # A valid generic journal must also belong to this particular deployment.
    bad = record(v1, v0, 2, PREPARED)
    yield case(wrong, record(v0, v1, 2, PREPARED), v0)
    yield case(record(v1, v0, 2, COMMITTED), record(v0, last, 3, PREPARED), v0)
    yield case(bad, record(v1, v0, 2, COMMITTED), v0)
    # Later generations may leave the third installation again. Both slots
    # must independently name a known view even with valid checksums.
    late = record(last, v0, 4, PREPARED)
    yield case(record(v1, last, 3, COMMITTED), late, b'', CUTS, 2, 0, 1, 4)
    yield case(late, record(last, v0, 4, COMMITTED), v0, STABLE, 2, 0, 1, 4)
    foreign = bytearray(v1)
    hidden = next(i for i in (450, 466, 482) if foreign[i] & 0x10)
    foreign[hidden] &= ~0x10
    foreign = bytes(foreign)
    yield case(record(foreign, last, 3, COMMITTED), late, last)
    yield case(empty, record(last, foreign, 2, PREPARED), last)
    yield case(record(last, foreign, 2, COMMITTED), record(foreign, v1, 3, PREPARED), foreign)
    yield case(record(v1, last, 3, COMMITTED), record(last, v0, 5, PREPARED), last)
    for src, dst in permutations(range(3), 2):
        before, after = views[src], views[dst]
        seq = 2 if src == 2 else 3
        old = empty if src == 2 else record(last, before, 2, COMMITTED)
        pending = record(before, after, seq, PREPARED)
        done = record(before, after, seq, COMMITTED)
        for slot in range(2):
            a, b = (old, pending) if slot else (pending, old)
            yield case(a, b, b'', CUTS, src, dst, slot, seq)
            a, b = (done, pending) if slot else (pending, done)
            yield case(a, b, after, STABLE, src, dst, 1 - slot, seq)
            yield case(a, b, before)
        # Before the MBR write, prepare replaces the previous prepare.
        # After the MBR write, commit replaces the previous end. Neither
        # operation may let a surviving record authorize a partial pair.
        previous = empty if seq == 2 else record(last, before, seq - 1, PREPARED)
        for partial in torn_records(previous, pending):
            yield case(old, partial, before)
            yield case(partial, old, before)
        for partial in torn_records(old, done):
            yield case(pending, partial, after)
            yield case(partial, pending, after)
        yield case(old, pending, views[3 - src - dst])
        yield case(pending, pending, before)
        yield case(done, done, after)
        yield case(old, pending, before, mask=1)
        yield case(old, pending, before, mask=2)
        yield case(old, pending, after, mask=0)
        yield case(old, pending[:512] + old[512:], before)
        for offset in (0, 508, 512, 1024, 1535):
            damaged = bytearray(pending)
            damaged[offset] ^= 1
            yield case(old, damaged, before)
            yield case(done, damaged, after)
        yield case(old, pending, after[:444] + b'!' + after[445:])
        # An arbitrary subset of changed bytes is not necessarily a prefix.
        changed = [i for i in range(512) if before[i] != after[i]]
        assert len(changed) == 4
        for mask in range(1, 15):
            if mask in (1, 3, 7):
                continue
            live = bytearray(before)
            for bit, offset in enumerate(changed):
                if mask & (1 << bit):
                    live[offset] = after[offset]
            yield case(old, pending, live)


class InstallerMenu(unittest.TestCase):
    def test_torn_mbr_alone_is_ambiguous(self):
        _, _, views = images(DEFAULT_LAYOUT)
        candidates = defaultdict(list)
        for old, new in permutations(views, 2):
            for cut in range(513):
                mbr = new[:cut] + old[cut:]
                if mbr not in views:
                    candidates[mbr].append(new)
        self.assertEqual(len(candidates), 14)
        self.assertEqual(sum(map(len, candidates.values())), 152)
        self.assertEqual(sum(len(rows) for rows in candidates.values() if len(set(rows)) > 1), 60)

    @unittest.skipUnless(shutil.which('cc'), 'host C compiler unavailable')
    def test_cold_observation(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            exe, data = path / 'probe.exe', path / 'vectors.bin'
            subprocess.run(['cc', '-std=c89', '-Wall', '-Werror', '-O2', '-Iinclude', '-Icore',
                            '-include', 'tests/installer/host.h', '-DRB_LAYOUT_ONLY', 'tests/installer/menu.c',
                            'core/installer_menu.c', 'core/journal.c', 'core/config.c', 'core/partitions.c',
                            '-o', exe], cwd=ROOT, check=True)
            for layout in (DEFAULT_LAYOUT, InstallerLayout((32, 16, 32))):
                header, identity, physical = images(layout)
                cases = [item for order in permutations(physical) for item in examples(order, identity)]
                data.write_bytes(header + b''.join(cases))
                self.assertEqual(int(subprocess.check_output([exe, data])), len(cases))
