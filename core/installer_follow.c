/* F3 on the installer CD. Restart only the second isolated primary.
   Each transition has its own L2 sector, separate from F4, F5 and F7. */
#include "installer_switch_check.h"
#include "installer_follow_check.h"
#include "installer_restart_ui.h"

/* After open_switch the rendered MBR is no longer needed. Reuse its
   workspace for the F4 receipts and the three expected progress records. */
static rb_u32 record(rb_u16 index)
{
    return follow_record(next_mbr, index, media_crc, rb_crc32(MBR, 512), TARGET.start, &observed);
}

static const char *observe(rb_second_prefix *p)
{
    return observe_second(p, rb_crc32(MBR, 512), next_mbr);
}

static const char *check(const rb_installed_reference *first, const rb_installed_reference *second,
                         const rb_second_prefix *p)
{
    rb_second_prefix now;
    const char *error = unused();
    if (!error) { error = recheck(RB_INSTALL_READY, first); }
    if (!error) { error = observe(&now); }
    if (error) { return error; }
    if (now.done != p->done || now.cut != p->cut ||
            !equal((const rb_u8 *)&evidence, (const rb_u8 *)second, sizeof(evidence))) {
        return RB_RS_IP_CHANGED;
    }
    return 0;
}

static void review(const char *title, rb_u16 index)
{
    page(CHECK, "");
    identity();
    text(7, 4, title, GOLD);
    sequence();
    text(12, 40, TARGET.fat.bits == 16 ? "FAT16" : "FAT32", CYAN);
    text(12, 48, "VBR", CYAN);
    number(12, 52, TARGET.start, 8, BRIGHT);
    if (index < FOLLOW_DONE) {
        mode(RB_RS_WZ_DRAFT_TITLEBAR);
        text(16, 4, "L2  LBA", CYAN);
        number(16, 19, FOLLOW_LBA + index, 8, BRIGHT);
    }
}

static int confirm(const rb_second_prefix *p)
{
    rb_u16 key;
    int action;
    if (p->done == FOLLOW_APPROVAL) {
        review(RB_RS_WZ_TRIAL_PENDING, FOLLOW_APPROVAL);
        text(8, 4, RB_RS_WZ_FOLLOW_LIMIT, BRIGHT);
        return approval_input(record(FOLLOW_TRIAL), RB_RS_WZ_FOLLOW_KEYS);
    }
    if (p->done == FOLLOW_RUN) {
        review(RB_RS_WZ_FOLLOW_FIRST, FOLLOW_RUN);
        return restart_input(1, observed.serial != (rb_install_disk_id ^ TARGET.start));
    }
    if (p->cut) {
        /* Once a trial record has begun, no ordinary restart is legal. */
        review(RB_RS_WZ_TRIAL_START, FOLLOW_TRIAL);
        key_bar(RB_RS_WZ_FOLLOW_RESUME);
        marker("RB INSTALLER FOLLOW RESUME");
        do { key = rb_console_key(); } while (key != 27 && key != 'V');
        if (key == 27) { return 0; }
    } else {
        review(RB_RS_WZ_FOLLOW_NEXT, FOLLOW_DONE);
        action = restart_input(0, 0);
        if (action != 'V') { return action; }
    }
    review(RB_RS_WZ_TRIAL_START, FOLLOW_TRIAL);
    text(8, 4, RB_RS_WZ_FOLLOW_RETURN, BRIGHT);
    return trial_input(record(FOLLOW_TRIAL)) ? 'V' : 0;
}

static rb_u16 approved(const rb_installed_reference *first, const rb_installed_reference *second,
                       const rb_second_prefix *p)
{
    const char *error;
    review(RB_RS_WZ_FOLLOW_DONE, FOLLOW_DONE);
    text(16, 4, "VBR CRC32", CYAN);
    number(16, 19, observed.boot_crc, 8, BRIGHT);
    if (!request_preview("RB INSTALLER FOLLOW APPROVED", RB_RS_WZ_THIRD_SCAN)) { return 0; }
    error = check(first, second, p);
    if (!error) { error = rb_trial_check_next(&plan, PREVIEW_STEP, next_progress); }
    if (!error) { error = check(first, second, p); }
    return error ? stopped(RB_RS_WZ_THIRD_HOLD, error) : show_preview(RB_RS_WZ_THIRD_DONE, RB_RS_WZ_THIRD_LIMIT);
}

static rb_u16 run(rb_u16 drive)
{
    rb_installed_reference first, second;
    rb_second_prefix p;
    rb_u8 journal[512];
    int status, action;
    const char *error;
    page(CHECK, "");
    text(9, 4, RB_RS_WZ_SWITCH_SCAN, BRIGHT);
    error = open_switch(drive, journal, &status);
    if (error) { return stopped(RB_RS_WZ_FOLLOW_HOLD, error); }
    /* open_switch scans unused L2 after checking the first volume.
       Refresh that proof before presenting even a read-only approval. */
    first = evidence;
    error = recheck(RB_INSTALL_READY, &first);
    if (!error) { error = observe(&p); }
    if (error) { return stopped(RB_RS_WZ_FOLLOW_HOLD, error); }
    second = evidence;
    if (p.done == FOLLOW_DONE) { return approved(&first, &second, &p); }
    action = confirm(&p);
    if (!action) { return 0; }
    page(CHECK, "");
    text(9, 4, RB_RS_WZ_RESTART_CHECK, BRIGHT);
    marker("RB INSTALLER FOLLOW CHECK");
    error = check(&first, &second, &p);
    if (error) { return stopped(RB_RS_WZ_FOLLOW_HOLD, error); }
    if (p.done != FOLLOW_TRIAL || action == 'V') {
        mode(RB_RS_WZ_DRAFT_WRITE);
        text(11, 4, RB_RS_WZ_FOLLOW_WRITE, BRIGHT);
        record(p.done);
        error = write_checked(p.done, FOLLOW_LBA + p.done, next_mbr);
        if (error) { return stopped(RB_RS_WZ_FOLLOW_HOLD, error); }
        ++p.done;
        p.cut = 0;
        marker("RB INSTALLER FOLLOW VERIFIED");
        error = check(&first, &second, &p);
        if (error) { return stopped(RB_RS_WZ_FOLLOW_HOLD, error); }
        if (p.done == FOLLOW_DONE) { return approved(&first, &second, &p); }
    }
    return transfer(drive, SLOT, action);
}

rb_u16 __cdecl rb_restart_run(rb_u16 drive)
{
    rb_u16 result;
    rb_video_init();
    result = run(drive);
    rb_video_init();
    line(RB_RS_WZ_END);
    return result;
}
