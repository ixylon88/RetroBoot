/* A write-ahead format record, canonical FAT sectors, then a separate
   handoff receipt. The approved switch is never patched in place. */
#ifndef RB_INSTALLER_SECOND_H
#define RB_INSTALLER_SECOND_H
#include "installer_transition.h"

typedef struct {
    rb_u16 done, cut;
} rb_second_prefix;

static void second_record(rb_u8 *out, const rb_u8 *intent, const rb_setup_target *t, int media)
{
    rb_u32 length = t->end - t->start + 1, crc;
    rb_copy_bytes(out, (const rb_u8 *)(media ? "RBMED201" : "RBFMT201"), 8);
    rb_copy_bytes(out + 8, intent + 8, 492);
    rb_copy_bytes(out + 500, (const rb_u8 *)&t->start, 4);
    rb_copy_bytes(out + 504, (const rb_u8 *)&length, 4);
    crc = rb_crc32(out, 508);
    rb_copy_bytes(out + 508, (const rb_u8 *)&crc, 4);
}

#if defined(RB_SETUP_FAT3) || defined(RB_SETUP_RUN3) || defined(RB_SETUP_TRIO) || defined(RB_PAIR_VIEWS)
/* The third receipt identifies all 508 bytes of RBNEXT02, including
   the two history fields which have no counterpart in RBNEXT01. */
static void third_record(rb_u8 *out, const rb_u8 *journal, const rb_setup_target *t, int media)
{
    rb_u32 length = t->end - t->start + 1, crc = rb_crc32(journal, 508);
    clear(out, 508);
    rb_copy_bytes(out, (const rb_u8 *)(media ? "RBMED301" : "RBFMT301"), 8);
    rb_copy_bytes(out + 8, (const rb_u8 *)&crc, 4);
    rb_copy_bytes(out + 12, (const rb_u8 *)&t->start, 4);
    rb_copy_bytes(out + 16, (const rb_u8 *)&length, 4);
    crc = rb_crc32(out, 508);
    rb_copy_bytes(out + 508, (const rb_u8 *)&crc, 4);
}
#endif

#ifndef RB_MULTI_ENTRIES
/* At most the first unfinished write may have a new prefix and a zero
   suffix. The last nonzero byte pins the exact observation across reviews,
   including cuts inside zero padding. */
static int second_accept(rb_second_prefix *p, rb_u16 i, const rb_u8 *live, const rb_u8 *next)
{
    rb_u16 cut = 512;
    while (cut && !live[cut - 1]) { --cut; }
    if (!cut) { return 1; }
    if (i != p->done || !equal(live, next, cut)) { return 0; }
    if (equal(live, next, 512)) { ++p->done; }
    else { p->cut = cut; }
    return 1;
}
#endif
#endif
