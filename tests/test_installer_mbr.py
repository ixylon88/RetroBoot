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
        printf("%d%d%d%d%d%d%d%d%d%d%d%d\n",
               profile_matches(state, RB_INSTALL_WIN95OSR2, 32),
               profile_matches(state, RB_INSTALL_WIN98SE, 32),
               profile_matches(state, FOURTH, 32),
               profile_matches(state, RB_INSTALL_WIN95OSR2, 16),
               profile_matches(state, RB_INSTALL_WIN98SE, 16),
               profile_matches(state, FOURTH, 16),
               profile_matches(state, RB_INSTALL_DOS622, 32),
               profile_matches(state, RB_INSTALL_UNASSIGNED, 32),
               profile_matches(state, FIFTH, 16),
               profile_matches(state, FIFTH, 32),
               profile_matches(state, SIXTH, 16),
               profile_matches(state, SIXTH, 32));
        return 0;
    }
    /* Windows text-mode stdin can stop at 0x1A or translate CRLF. */
    if (argc != 2 || (input = fopen(argv[1], "rb")) == NULL) { return 1; }
    while ((count = fread(sector, 1, sizeof(sector), input)) != 0) {
        if (count != sizeof(sector)) { return 1; }
        digest(sector, state);
        for (i = 0; i < 8; ++i) { printf("%08x", state[i]); }
        printf(" %d %d %d %d\n", stamp(sector),
               rb_windows_mbr_known(sector, RB_INSTALL_WIN95OSR2, 32),
               rb_windows_mbr_known(sector, RB_INSTALL_WIN98SE, 32),
               rb_windows_mbr_known(sector, FOURTH, 32));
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

        def compile_probe(profiles, fourth, fifth, sixth):
            source = Path(tmp.name) / f'{fourth}_{fifth}_{sixth}.c'
            source.write_text(PROBE, encoding='ascii')
            (source.parent / 'installer_profiles.h').write_text(render_profiles(profiles), encoding='ascii')
            probe = source.with_suffix('.exe')
            subprocess.run(['cc', '-std=c89', '-pedantic', '-Wall', '-Werror', '-O2', f'-DFOURTH={fourth}',
                            f'-DFIFTH={fifth}', f'-DSIXTH={sixth}', '-I', source.parent,
                            '-I', ROOT / 'include', '-I', ROOT / 'core',
                            source, '-o', probe], check=True)
            return probe

        cls.probe = compile_probe(load_profiles(), 'RB_INSTALL_WIN98FE', 'RB_INSTALL_WIN95RTM',
                                  'RB_INSTALL_WIN95OSR1')
        # A legacy copy can look identical in the UI and have the same code.
        old = dict(format_version=1, profiles=[
            dict(id='win98fe', base='win98se', code=4, title='Windows 98 FE'),
            dict(id='win95rtm', base='win95osr2', code=5, title='Windows 95 RTM'),
            dict(id='win95osr1', base='win95osr2', code=6, title='Windows 95 OSR1')])
        cls.legacy = compile_probe(resolve_profiles(old), 'RB_INSTALL_LOCAL_4', 'RB_INSTALL_LOCAL_5',
                                   'RB_INSTALL_LOCAL_6')
        copy = dict(format_version=3, profiles=[
            dict(id='rtmcopy', base='win95rtm', code=6, title='RTM copy')])
        cls.copy = compile_probe(resolve_profiles(copy), 'RB_INSTALL_WIN98FE', 'RB_INSTALL_WIN95RTM',
                                 'RB_INSTALL_LOCAL_6')
        osr1 = dict(format_version=4, profiles=[
            dict(id='osr1copy', base='win95osr1', code=7, title='OSR1 copy')])
        cls.osr1_copy = compile_probe(resolve_profiles(osr1), 'RB_INSTALL_WIN98FE', 'RB_INSTALL_WIN95RTM',
                                      'RB_INSTALL_LOCAL_7')

    def test_setup_fingerprints_are_bound_to_profile_and_fat_width(self):
        early95 = '36645aa7246f89fbb5e50c3785e67a0df5d051bd75c43bdecd4338e5a7161da6'
        osr21 = '6607f7b50753db32939576cd1f1e232a0809f82228c95ac789101ea23944a6d2'
        win98 = 'aff6f9e75c39545069d994c2cee1c7d10f5da18af8080b2e95b3d5216dad15eb'
        for digest, expected, old in ((early95, b'000000001010', b'000000000000'),
                                      (osr21, b'100000000000', b'100000000000'),
                                      (win98, b'011000000000', b'010000000000')):
            words = [digest[i:i+8] for i in range(0, 64, 8)]
            self.assertEqual(subprocess.check_output([self.probe, *words]).strip(), expected)
            self.assertEqual(subprocess.check_output([self.legacy, *words]).strip(), old)
            for copy in (self.copy, self.osr1_copy):
                self.assertEqual(subprocess.check_output([copy, *words]).strip(), expected[:10] + b'00')
            for i, word in enumerate(words):
                changed = words.copy()
                changed[i] = f'{int(word, 16) ^ 1:08x}'
                self.assertEqual(subprocess.check_output([self.probe, *changed]).strip(), b'000000000000')

    def verify(self, cases):
        sectors = self.probe.with_suffix('.bin')
        sectors.write_bytes(b''.join(s for s, _ in cases))
        output = subprocess.run([self.probe, sectors.name], cwd=sectors.parent,
                                capture_output=True, check=True).stdout.splitlines()
        self.assertEqual(len(output), len(cases))
        for (sector, valid), line in zip(cases, output, strict=True):
            normalized = sector[:220] + bytes(4) + sector[224:440]
            self.assertEqual(line.split(), [sha256(normalized).hexdigest().encode(),
                                            b'1' if valid else b'0', b'0', b'0', b'0'], sector[218:224].hex())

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
