#ifndef RB_STAGE_HEADER_H
#define RB_STAGE_HEADER_H
#include "abi.h"
#include "mbr_compare.h"

static rb_u16 rb_le16(const rb_u8 *p) { return p[0] | ((rb_u16)p[1] << 8); }
static rb_u32 rb_le32(const rb_u8 *p) { return rb_le16(p) | ((rb_u32)rb_le16(p + 2) << 16); }

/* Match the RBS2 contract of boot/bootstrap.asm, including the BSS/stack bounds. */
static int rb_stage_header_valid(const rb_u8 *p, rb_u32 bytes)
{
    return equal(p, (const rb_u8 *)"\xEB\x1ERBS2", 6) && rb_le16(p + 6) == 32 && rb_le32(p + 8) == bytes
        && rb_le16(p + 16) == 0x1000 && rb_le16(p + 18) == 32 && rb_le16(p + 20) == 2
        && rb_le16(p + 22) >= bytes && rb_le16(p + 24) > rb_le16(p + 22) && rb_le16(p + 24) <= 0xE000U
        && rb_le16(p + 26) == 0xE000U && rb_le16(p + 28) == 0xFFFEU && !rb_le16(p + 30);
}

#endif
