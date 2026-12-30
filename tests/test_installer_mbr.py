"""Cross-check the F6 matcher without shipping Windows boot code."""
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from tools.installer_profiles import load_profiles, render_profiles, resolve_profiles

ROOT = Path(__file__).resolve().parents[1]

# Only fixed-width integer types are needed on the host. Leave the 16-bit
# Watcom ABI checks and the production digest in the actual CD build intact.
PROBE = r"""
#include <stdio.h>
#include <limits.h>
#if UINT_MAX != 0xffffffffU || CHAR_BIT != 8
#error Expected 32-bit unsigned int and 8-bit bytes
#endif
#define RB_ABI_H
typedef unsigned char rb_u8;
typedef unsigned short rb_u16;
typedef unsigned int rb_u32;
#include "installer_mbr.c"

int main(int argc, char **argv)
{
    rb_u8 sector[512];
    rb_u32 state[8];
    FILE *input;
    size_t count;
    int i;
    if (argc == 9) {
        for (i = 0; i < 8; ++i) {
            if (sscanf(argv[i + 1], "%8x", &state[i]) != 1) { return 1; }
        }
        /* Report all accepted menu keys and FAT widths, including any
           accidental match of a private entry or the unassigned sentinel. */
        for (i = 0; i <= RB_INSTALL_UNASSIGNED; ++i) {
            if (profile_matches(state, i, 16)) { printf("%d/16 ", i + 1); }
            if (profile_matches(state, i, 32)) { printf("%d/32 ", i + 1); }
        }
        return 0;
    }
    /* Windows text-mode stdin can stop at 0x1A or translate CRLF. */
    if (argc != 2 || (input = fopen(argv[1], "rb")) == NULL) { return 1; }
    while ((count = fread(sector, 1, sizeof(sector), input)) != 0) {
        if (count != sizeof(sector)) { return 1; }
        digest(sector, state);
        for (i = 0; i < 8; ++i) { printf("%08x", state[i]); }
        printf(" %d %d\n", stamp(sector), BLANK_STAMP(sector));
        for (i = 0; i <= RB_INSTALL_UNASSIGNED; ++i) {
            if (rb_windows_mbr_known(sector, i, 16) ||
                rb_windows_mbr_known(sector, i, 32) ||
                rb_windows_mbr_pending(sector, i, 16) ||
                rb_windows_mbr_pending(sector, i, 32)) { return 1; }
        }
    }
    return ferror(input) || fclose(input);
}
"""


@unittest.skipUnless(shutil.which('cc'), 'host C compiler unavailable')
class WindowsMbr(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)

        def compile_probe(name, profiles):
            source = Path(tmp.name) / f'{name}.c'
            source.write_text(PROBE, encoding='ascii')
            (source.parent / 'installer_profiles.h').write_text(render_profiles(profiles), encoding='ascii')
            probe = source.with_suffix('.exe')
            subprocess.run(['cc', '-std=c89', '-pedantic', '-Wall', '-Werror', '-O2', '-I', source.parent,
                            '-I', ROOT / 'include', '-I', ROOT / 'core',
                            source, '-o', probe], check=True)
            return probe

        cls.probe = compile_probe('builtin', load_profiles())
        # A legacy copy can look identical in the UI and have the same code.
        old = dict(format_version=1, profiles=[
            dict(id='win98fe', base='win98se', code=4, title='Windows 98 FE'),
            dict(id='win95rtm', base='win95osr2', code=5, title='Windows 95 RTM'),
            dict(id='win95osr1', base='win95osr2', code=6, title='Windows 95 OSR1'),
            dict(id='winme', base='win98se', code=7, title='Windows Me')])
        cls.legacy = compile_probe('legacy', resolve_profiles(old))
        cls.copies = []
        for version, base in ((3, 'win95rtm'), (4, 'win95osr1'), (5, 'winme')):
            doc = dict(format_version=version, profiles=[
                dict(id='copy', base=base, code=version + 3, title='Private copy')])
            cls.copies.append(compile_probe(base, resolve_profiles(doc)))

    def test_setup_fingerprints_are_bound_to_profile_and_fat_width(self):
        early95 = '36645aa7246f89fbb5e50c3785e67a0df5d051bd75c43bdecd4338e5a7161da6'
        osr21 = '6607f7b50753db32939576cd1f1e232a0809f82228c95ac789101ea23944a6d2'
        win98 = 'aff6f9e75c39545069d994c2cee1c7d10f5da18af8080b2e95b3d5216dad15eb'
        for digest, expected in ((early95, [b'5/16', b'6/16']), (osr21, [b'2/32']),
                                 (win98, [b'3/32', b'4/32', b'7/32'])):
            words = [digest[i:i+8] for i in range(0, 64, 8)]
            for probe, builtin_count in ((self.probe, 7), (self.legacy, 3),
                                         *zip(self.copies, (5, 6, 7), strict=True)):
                matches = [item for item in expected if int(item.split(b'/')[0]) <= builtin_count]
                self.assertEqual(subprocess.check_output([probe, *words]).split(), matches)
            for i, word in enumerate(words):
                changed = words.copy()
                changed[i] = f'{int(word, 16) ^ 1:08x}'
                self.assertEqual(subprocess.check_output([self.probe, *changed]), b'')

    def verify(self, cases):
        sectors = self.probe.with_suffix('.bin')
        sectors.write_bytes(b''.join(s for s, _ in cases))
        output = subprocess.run([self.probe, sectors.name], cwd=sectors.parent,
                                capture_output=True, check=True).stdout.splitlines()
        self.assertEqual(len(output), len(cases))
        for (sector, valid), line in zip(cases, output, strict=True):
            normalized = sector[:220] + bytes(4) + sector[224:440]
            self.assertEqual(line.split(), [sha256(normalized).hexdigest().encode(),
                                            b'1' if valid else b'0',
                                            b'0' if any(sector[220:224]) else b'1'], sector[218:224].hex())

    def test_only_a_completely_blank_stamp_allows_pending_classification(self):
        sector = bytearray(b'X' * 512)
        sector[220:224] = bytes(4)
        cases = [(sector, False)]
        for offset in range(220, 224):
            for value in range(1, 256):
                changed = sector.copy()
                changed[offset] = value
                cases.append((changed, offset == 220 and value == 0x80))
        self.verify(cases)

    def test_only_drive_and_clock_are_normalized(self):
        sector = bytearray(bytes(range(256)) * 2)
        sector[218:224] = bytes.fromhex('00 00 80 07 16 14')
        cases = []
        for pos in range(512):
            if not 220 <= pos < 224:
                changed = sector.copy()
                changed[pos] ^= 1
                cases.append((changed, True))
        self.verify(cases)

    def test_drive_and_every_bcd_byte(self):
        sector = bytearray(512)
        sector[220] = 0x80
        cases = [(sector, True), (bytes(512), False)]
        for offset, limit in enumerate((None, 60, 60, 24), 220):
            allowed = {0x80} if limit is None else {int(f'{n:02d}', 16) for n in range(limit)}
            for value in range(256):
                changed = sector.copy()
                changed[offset] = value
                cases.append((changed, value in allowed))
        self.verify(cases)
