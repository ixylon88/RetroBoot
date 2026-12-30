/* Identify the measured Windows bootstraps without distributing them.
   The disk number and BCD clock must pass their own check. Normalization
   is local to this comparison, never to the saved sector or trial proof. */
#include "installer_mbr.h"
#include "installer_profiles.h"

static int bcd(rb_u8 value, rb_u8 maximum)
{
    return (value & 15) <= 9 && value <= maximum;
}

static int stamp(const rb_u8 *sector)
{
    return sector[220] == 0x80 && bcd(sector[221], 0x59)
        && bcd(sector[222], 0x59) && bcd(sector[223], 0x23);
}

/* FIPS 180-4, SHA-256 for exactly 440 bytes. Eight blocks, with the
   aligned four-byte stamp in word 55, padding from word 110 and bit length in word 127. */
static const rb_u32 k[64] = {
    0x428a2f98UL, 0x71374491UL, 0xb5c0fbcfUL, 0xe9b5dba5UL,
    0x3956c25bUL, 0x59f111f1UL, 0x923f82a4UL, 0xab1c5ed5UL,
    0xd807aa98UL, 0x12835b01UL, 0x243185beUL, 0x550c7dc3UL,
    0x72be5d74UL, 0x80deb1feUL, 0x9bdc06a7UL, 0xc19bf174UL,
    0xe49b69c1UL, 0xefbe4786UL, 0x0fc19dc6UL, 0x240ca1ccUL,
    0x2de92c6fUL, 0x4a7484aaUL, 0x5cb0a9dcUL, 0x76f988daUL,
    0x983e5152UL, 0xa831c66dUL, 0xb00327c8UL, 0xbf597fc7UL,
    0xc6e00bf3UL, 0xd5a79147UL, 0x06ca6351UL, 0x14292967UL,
    0x27b70a85UL, 0x2e1b2138UL, 0x4d2c6dfcUL, 0x53380d13UL,
    0x650a7354UL, 0x766a0abbUL, 0x81c2c92eUL, 0x92722c85UL,
    0xa2bfe8a1UL, 0xa81a664bUL, 0xc24b8b70UL, 0xc76c51a3UL,
    0xd192e819UL, 0xd6990624UL, 0xf40e3585UL, 0x106aa070UL,
    0x19a4c116UL, 0x1e376c08UL, 0x2748774cUL, 0x34b0bcb5UL,
    0x391c0cb3UL, 0x4ed8aa4aUL, 0x5b9cca4fUL, 0x682e6ff3UL,
    0x748f82eeUL, 0x78a5636fUL, 0x84c87814UL, 0x8cc70208UL,
    0x90befffaUL, 0xa4506cebUL, 0xbef9a3f7UL, 0xc67178f2UL
};

#define R(x,n) (((x) >> (n)) | ((x) << (32 - (n))))

static void digest(const rb_u8 *sector, rb_u32 *state)
{
    static const rb_u32 initial[8] = {
        0x6a09e667UL, 0xbb67ae85UL, 0x3c6ef372UL, 0xa54ff53aUL,
        0x510e527fUL, 0x9b05688cUL, 0x1f83d9abUL, 0x5be0cd19UL
    };
    rb_u32 w[16], v[8], x, y, t1, t2;
    rb_u16 i, j, block, word;
    for (i = 0; i < 8; ++i) { state[i] = initial[i]; }
    for (block = 0; block < 8; ++block) {
        for (i = 0; i < 8; ++i) { v[i] = state[i]; }
        for (i = 0; i < 64; ++i) {
            j = i & 15;
            if (i < 16) {
                word = block * 16 + i;
                if (word == 55) { w[j] = 0; }
                else if (word == 110) { w[j] = 0x80000000UL; }
                else if (word > 110) { w[j] = word == 127 ? 440 * 8 : 0; }
                else {
                    const rb_u8 *p = sector + word * 4;
                    w[j] = ((rb_u32)p[0] << 24) | ((rb_u32)p[1] << 16)
                         | ((rb_u32)p[2] << 8) | p[3];
                }
            } else {
                x = w[(i - 15) & 15];
                y = w[(i - 2) & 15];
                w[j] += (R(x, 7) ^ R(x, 18) ^ (x >> 3)) + w[(i - 7) & 15]
                      + (R(y, 17) ^ R(y, 19) ^ (y >> 10));
            }
            x = v[0];
            y = v[4];
            t1 = v[7] + (R(y, 6) ^ R(y, 11) ^ R(y, 25))
               + ((y & v[5]) ^ (~y & v[6])) + k[i] + w[j];
            t2 = (R(x, 2) ^ R(x, 13) ^ R(x, 22))
               + ((x & v[1]) ^ (x & v[2]) ^ (v[1] & v[2]));
            for (j = 7; j; --j) { v[j] = v[j - 1]; }
            v[4] += t1;
            v[0] = t1 + t2;
        }
        for (i = 0; i < 8; ++i) { state[i] += v[i]; }
    }
}

static int profile_matches(const rb_u32 *state, rb_u16 os, rb_u16 bits)
{
    /* German CD Setup. All digests cover the zero word at 0xDA. */
    /* RTM and OSR1 share the same fixed MBR bytes. */
    static const rb_u32 early95[8] = {
        0x36645aa7UL, 0x246f89fbUL, 0xb5e50c37UL, 0x85e67a0dUL,
        0xf5d051bdUL, 0x75c43bdeUL, 0xcd4338e5UL, 0xa7161da6UL
    };
    static const rb_u32 osr21[8] = {
        0x6607f7b5UL, 0x0753db32UL, 0x939576cdUL, 0x1f1e232aUL,
        0x0809f822UL, 0x28c95ac7UL, 0x89101ea2UL, 0x3944a6d2UL
    };
    /* Windows 98 FE, SE and Me share the same fixed MBR bytes. */
    static const rb_u32 win98_or_me[8] = {
        0xaff6f9e7UL, 0x5c395450UL, 0x69d994c2UL, 0xcee1c7d1UL,
        0x0f5da18aUL, 0xf8080b2eUL, 0x95b3d521UL, 0x6dad15ebUL
    };
    const rb_u32 *known;
    rb_u16 i;
    if (bits == 16 && RB_INSTALL_IS_EARLY_WIN95(os)) { known = early95; }
    else if (bits == 32 && os == RB_INSTALL_WIN95OSR2) { known = osr21; }
    else if (bits == 32 && RB_INSTALL_IS_WIN98_OR_ME(os)) { known = win98_or_me; }
    else { return 0; }
    for (i = 0; i < 8; ++i) {
        if (state[i] != known[i]) { return 0; }
    }
    return 1;
}

static int known_code(const rb_u8 *sector, rb_u16 os, rb_u16 bits)
{
    rb_u32 state[8];
    digest(sector, state);
    return profile_matches(state, os, bits);
}

int rb_windows_mbr_known(const rb_u8 *sector, rb_u16 os, rb_u16 bits)
{
    return stamp(sector) && known_code(sector, os, bits);
}

#define BLANK_STAMP(s) (!((s)[220] | (s)[221] | (s)[222] | (s)[223]))

int rb_windows_mbr_pending(const rb_u8 *sector, rb_u16 os, rb_u16 bits)
{
    return BLANK_STAMP(sector) && known_code(sector, os, bits);
}
