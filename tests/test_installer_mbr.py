"""Cross-check the F6 matcher without shipping Windows boot code."""
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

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
#include "installer_mbr95.c"

int main(int argc, char **argv)
{
    rb_u8 sector[512];
    rb_u32 state[8];
    FILE *input;
    size_t count;
    int i;
    /* Windows text-mode stdin can stop at 0x1A or translate CRLF. */
    if (argc != 2 || (input = fopen(argv[1], "rb")) == NULL) { return 1; }
    while ((count = fread(sector, 1, sizeof(sector), input)) != 0) {
        if (count != sizeof(sector)) { return 1; }
        digest(sector, state);
        for (i = 0; i < 8; ++i) { printf("%08x", state[i]); }
        printf(" %d %d\n", stamp(sector), rb_mbr95_known(sector));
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
        source = Path(tmp.name) / 'probe.c'
        source.write_text(PROBE, encoding='ascii')
        cls.probe = source.with_suffix('.exe')
        subprocess.run(['cc', '-std=c89', '-pedantic', '-Wall', '-Werror', '-O2',
                        '-I', ROOT / 'include', '-I', ROOT / 'core', source, '-o', cls.probe], check=True)

    def verify(self, cases):
        sectors = self.probe.with_suffix('.bin')
        sectors.write_bytes(b''.join(s for s, _ in cases))
        output = subprocess.run([self.probe, sectors.name], cwd=sectors.parent,
                                capture_output=True, check=True).stdout.splitlines()
        self.assertEqual(len(output), len(cases))
        for (sector, valid), line in zip(cases, output, strict=True):
            normalized = sector[:220] + bytes(4) + sector[224:440]
            self.assertEqual(line.split(), [sha256(normalized).hexdigest().encode(),
                                            b'1' if valid else b'0', b'0'], sector[218:224].hex())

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
