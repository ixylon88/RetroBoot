/* F1 inherits the first and second approvals, but never their write
   addresses. Only this program may complete a switch to position three. */
#ifndef RB_INSTALLER_THIRD_H
#define RB_INSTALLER_THIRD_H
#include "installer_follow_check.h"

typedef struct {
    rb_installed_reference first, second;
    rb_u32 mbr_crc;
    rb_u8 record[512];
} switch_review;

static const char *approved_second(const switch_review *review, rb_u8 *scratch)
{
    rb_second_prefix p;
    const char *error = recheck(RB_INSTALL_READY, &review->first);
    if (!error) { error = observe_second(&p, review->mbr_crc, scratch); }
    if (error) { return error; }
    return p.done == FOLLOW_DONE ? 0 : RB_RS_WZ_THIRD_NEED;
}

static const char *check_review(const switch_review *review)
{
    rb_u8 scratch[512];
    const char *error = approved_second(review, scratch);
    if (error) { return error; }
    return equal((const rb_u8 *)&evidence, (const rb_u8 *)&review->second, sizeof(evidence))
        ? 0 : RB_RS_IP_CHANGED;
}

static int classify_third(switch_review *review, const rb_u8 *journal, rb_u32 approval)
{
    rb_install_tables after;
    rb_trial_info info;
    rb_u32 history[2];
    int status;
    history[0] = rb_crc32(intent, 508);
    history[1] = approval;
    rb_trial_get(&info);
    rb_install_render(after, rb_setup_original, plan.order[2] + 1);
    rb_copy_bytes(after[0], MBR, 440);
    switch_build(review->record, next_mbr, after[0], &info, &observed, evidence.digest, history);
    status = switch_status(MBR, journal, review->record, next_mbr, after[0]);
    rb_copy_bytes(next_mbr, after[0], 512);
    return status;
}

static const char *open_review(rb_u16 drive, rb_u8 *journal, int *status, switch_review *review)
{
    rb_u32 approval;
    const char *error = open_switch(drive, journal, status);
    if (error) { return error; }
    review->first = evidence;
    review->mbr_crc = rb_crc32(next_mbr, 512);
    /* The F7 intent is pinned separately. Reuse the read buffer until
       the last F3 receipt has been reproduced and matched byte for byte. */
    error = approved_second(review, journal);
    if (error) { return error; }
    review->second = evidence;
    approval = rb_crc32(journal, 508);
    error = read_both(THIRD_LBA, journal);
    if (error) { return error; }
    *status = classify_third(review, journal, approval);
    return *status ? 0 : RB_RS_WZ_SWITCH_BAD;
}

#endif
