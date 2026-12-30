/* F3 and later programs verify the same F7 intent, F4 receipts and F3
   progress. F1 always uses the pre-switch MBR CRC, even on a cold return. */
#ifndef RB_INSTALLER_FOLLOW_CHECK_H
#define RB_INSTALLER_FOLLOW_CHECK_H
#include "installer_follow.h"

static rb_u32 media_crc;

static const char *observe_progress(rb_second_prefix *p, const rb_follow_mbr *mbr, rb_u8 *scratch,
                                    rb_u16 step, const rb_u8 *journal)
{
    const rb_setup_target *t = &plan.targets[plan.order[step]];
    rb_u16 i;
    rb_u8 live[512];
    rb_u32 base = SWITCH_LBA, run = FOLLOW_LBA;
    const char *missing = RB_RS_WZ_FOLLOW_NEED, *bad = RB_RS_WZ_FOLLOW_BAD, *error;
#ifdef RB_SETUP_RUN3
    if (step == 2) {
        base = THIRD_LBA;
        run = RUN3_LBA;
        missing = RB_RS_WZ_RUN3_NEED;
        bad = RB_RS_WZ_RUN3_BAD;
    }
#endif
    error = verify(base, journal);
    if (error) { return error; }
    for (i = 0; i < 2; ++i) {
#ifdef RB_SETUP_RUN3
        if (step == 2) { third_record(scratch, journal, t, i); }
        else
#endif
        { second_record(scratch, journal, t, i); }
        error = read_both(base + 1 + i, live);
        if (error) { return error; }
        if (!equal(live, scratch, 512)) { return missing; }
    }
    media_crc = rb_crc32(scratch, 508);
    error = inspect_target(RB_INSTALL_READY, step);
    if (error) { return error; }
    p->done = p->cut = 0;
    for (i = 0; i < FOLLOW_DONE; ++i) {
        error = read_both(run + i, live);
        if (error) { return error; }
        follow_expected(scratch, live, step, i, media_crc, mbr, t->start, &observed);
        if (!second_accept(p, i, live, scratch)) { return bad; }
    }
    plan.error_lba = RB_INSTALL_NO_LBA;
    return 0;
}

#endif
