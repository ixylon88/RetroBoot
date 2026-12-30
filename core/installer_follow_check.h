/* F3 and F1 verify the same F7 intent, F4 receipts and ordered F3
   progress. F1 always uses the pre-switch MBR CRC, even on a cold return. */
#ifndef RB_INSTALLER_FOLLOW_CHECK_H
#define RB_INSTALLER_FOLLOW_CHECK_H
#include "installer_follow.h"

#define SLOT (plan.order[1])
#define TARGET (plan.targets[SLOT])

static rb_u32 media_crc;

static const char *observe_second(rb_second_prefix *p, rb_u32 mbr_crc, rb_u8 *scratch)
{
    rb_u16 i;
    rb_u8 live[512];
    const char *error = verify(SWITCH_LBA, intent);
    if (error) { return error; }
    for (i = 0; i < 2; ++i) {
        second_record(scratch, intent, &TARGET, i);
        error = read_both(SWITCH_LBA + 1 + i, live);
        if (error) { return error; }
        if (!equal(live, scratch, 512)) { return RB_RS_WZ_FOLLOW_NEED; }
    }
    media_crc = rb_crc32(scratch, 508);
    error = inspect_target(RB_INSTALL_READY, 1);
    if (error) { return error; }
    p->done = p->cut = 0;
    for (i = 0; i < FOLLOW_DONE; ++i) {
        error = read_both(FOLLOW_LBA + i, live);
        if (error) { return error; }
        follow_record(scratch, i, media_crc, mbr_crc, TARGET.start, &observed);
        if (!second_accept(p, i, live, scratch)) { return RB_RS_WZ_FOLLOW_BAD; }
    }
    plan.error_lba = RB_INSTALL_NO_LBA;
    return 0;
}

#endif
