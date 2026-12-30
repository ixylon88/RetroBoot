/* Each switch has exactly two destinations. Build both sectors from the
   checked plan and approved volume. A disk record never supplies an address. */
#ifndef RB_INSTALLER_TRANSITION_H
#define RB_INSTALLER_TRANSITION_H
#include "installer_draft.h"
#include "config.h"
#include "mbr_compare.h"

enum { PAIR_FIRST, PAIR_SECOND, PAIR_TO_FIRST, PAIR_TO_SECOND, PAIR_INVALID };
enum { SWITCH_INVALID, SWITCH_NEW, SWITCH_PARTIAL, SWITCH_INTENT, SWITCH_DONE };

/* The template and ordered draft reproduce the 72-byte MBR tail.
   Store the other 440 bytes verbatim, including the Windows stamp.
   The two digests cover every visited sector of the source volume. */
static void switch_build(rb_u8 *record, const rb_u8 *before, const rb_u8 *after,
                          const rb_trial_info *info, const rb_setup_volume *volume,
                          const rb_u32 *digest, const rb_u32 *history)
{
    rb_u32 fields[4], crc;
    fields[0] = info->generation;
    fields[1] = info->config_crc;
    fields[2] = rb_crc32(before, 512);
    fields[3] = rb_crc32(after, 512);
    rb_copy_bytes(record, (const rb_u8 *)(history ? "RBNEXT02" : "RBNEXT01"), 8);
    rb_copy_bytes(record + 8, (const rb_u8 *)fields, 16);
    rb_copy_bytes(record + 24, (const rb_u8 *)volume, 28);
    rb_copy_bytes(record + 52, (const rb_u8 *)digest, 8);
    rb_copy_bytes(record + 60, before, 440);
    /* Version two binds both the original intent and second approval. */
    if (history) { rb_copy_bytes(record + 500, (const rb_u8 *)history, 8); }
    else { clear(record + 500, 8); }
    crc = rb_crc32(record, 508);
    rb_copy_bytes(record + 508, (const rb_u8 *)&crc, 4);
}

static void switch_record(rb_u8 *record, const rb_u8 *before, const rb_u8 *after,
                          const rb_trial_info *info, const rb_setup_volume *volume,
                          const rb_u32 *digest)
{
    switch_build(record, before, after, info, volume, digest, 0);
}

#if !defined(RB_SETUP_FOLLOW) || defined(RB_HDD_STAGE) || (defined(RB_SETUP_THIRD) && !defined(RB_SETUP_RUN3))
/* A completed prefix of the new sector followed by the old suffix.
   Equal bytes make the cut ambiguous, never the resulting image. */
static int switch_prefix(const rb_u8 *live, const rb_u8 *next, const rb_u8 *old)
{
    rb_u16 i = 0;
    while (i < 512 && live[i] == next[i]) { ++i; }
    for (; i < 512; ++i) {
        if (live[i] != (old ? old[i] : 0)) { return 0; }
    }
    return 1;
}

#endif

#if defined(RB_HDD_STAGE) || defined(RB_PAIR_VIEWS)
/* A mixed table may only finish in its original direction. Both complete
   images have the same released code and differ only in active flags and types. */
static int pair_view(const rb_u8 *live, const rb_u8 *first, const rb_u8 *second)
{
    if (equal(live, first, 512)) { return PAIR_FIRST; }
    if (equal(live, second, 512)) { return PAIR_SECOND; }
    if (switch_prefix(live, first, second)) { return PAIR_TO_FIRST; }
    if (switch_prefix(live, second, first)) { return PAIR_TO_SECOND; }
    return PAIR_INVALID;
}
#endif

#if !defined(RB_SETUP_FOLLOW) || (defined(RB_SETUP_THIRD) && !defined(RB_SETUP_RUN3))
static int switch_status(const rb_u8 *live, const rb_u8 *journal, const rb_u8 *expected,
                         const rb_u8 *before, const rb_u8 *after)
{
    rb_u16 i;
    if (equal(journal, expected, 512)) {
        if (equal(live, after, 512)) { return SWITCH_DONE; }
        return switch_prefix(live, after, before) ? SWITCH_INTENT : SWITCH_INVALID;
    }
    if (!equal(live, before, 512) || !switch_prefix(journal, expected, 0)) {
        return SWITCH_INVALID;
    }
    for (i = 0; i < 512; ++i) {
        if (journal[i]) { return SWITCH_PARTIAL; }
    }
    return SWITCH_NEW;
}
#endif
#endif
