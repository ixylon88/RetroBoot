/* F3 and F10 restart one isolated primary. Each transition has its
   own L2 sector, separate from every earlier step and from the MBR. */
#define RB_FOLLOW_RESTART
static int stamp_pending;
#include "installer_switch_check.h"
#ifdef RB_SETUP_RUN3
#include "installer_third.h"
typedef switch_review prior_review;
#define STEP 2
#define RUN_LBA RUN3_LBA
#define RUN_TEXT(k) RB_RS_WZ_RUN3_##k
#define RUN_EVENT "RB INSTALLER RUN3 "
#else
#include "installer_follow_check.h"
typedef rb_installed_reference prior_review;
#define STEP 1
#define RUN_LBA FOLLOW_LBA
#define RUN_TEXT(k) RB_RS_WZ_FOLLOW_##k
#define RUN_EVENT "RB INSTALLER FOLLOW "
#endif
#include "installer_restart_ui.h"

#define SLOT (plan.order[STEP])
#define TARGET (plan.targets[SLOT])

/* After opening, the MBR scratch sector can hold each expected record. */
static rb_u32 record(rb_u16 index)
{
    return follow_record(next_mbr, STEP, index, media_crc, rb_crc32(MBR, 512), TARGET.start, &observed);
}

static const char *observe(const prior_review *prior, rb_second_prefix *p)
{
    rb_follow_mbr mbr;
#ifdef RB_SETUP_RUN3
    const rb_u8 *journal = prior->record;
    const char *error = check_review(prior);
#else
    const rb_u8 *journal = intent;
    const char *error = recheck(RB_INSTALL_READY, prior);
#endif
    if (error) { return error; }
    follow_bind(&mbr, MBR, journal + 60);
    error = observe_progress(p, &mbr, next_mbr, STEP, journal);
    if (!error && stamp_pending && (p->done > FOLLOW_TRIAL || (p->done == FOLLOW_TRIAL && p->cut))) {
        return RB_RS_WZ_HD_FOREIGN;
    }
    return error;
}

static const char *check(const prior_review *prior, const rb_installed_reference *current,
                         const rb_second_prefix *p)
{
    rb_second_prefix now;
    const char *error = unused();
    if (!error) { error = observe(prior, &now); }
    if (error) { return error; }
    if (now.done != p->done || now.cut != p->cut ||
            !equal((const rb_u8 *)&evidence, (const rb_u8 *)current, sizeof(evidence))) {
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
    text(10 + 2 * STEP, 40, TARGET.fat.bits == 16 ? "FAT16" : "FAT32", CYAN);
    text(10 + 2 * STEP, 48, "VBR", CYAN);
    number(10 + 2 * STEP, 52, TARGET.start, 8, BRIGHT);
    if (index < FOLLOW_DONE) {
        mode(RB_RS_WZ_DRAFT_TITLEBAR);
        text(16, 4, "L2  LBA", CYAN);
        number(16, 19, RUN_LBA + index, 8, BRIGHT);
    }
}

static int confirm(const rb_second_prefix *p)
{
    rb_u16 key;
    int action;
    if (p->done == FOLLOW_APPROVAL) {
        review(RB_RS_WZ_TRIAL_PENDING, FOLLOW_APPROVAL);
        text(8, 4, RUN_TEXT(LIMIT), BRIGHT);
        return approval_input(record(FOLLOW_TRIAL), RUN_TEXT(KEYS));
    }
    if (p->done == FOLLOW_RUN) {
        review(RUN_TEXT(FIRST), FOLLOW_RUN);
        return restart_input(1, observed.serial != (rb_install_disk_id ^ TARGET.start));
    }
    if (p->cut) {
        /* Once a trial record has begun, no ordinary restart is legal. */
        review(RB_RS_WZ_TRIAL_START, FOLLOW_TRIAL);
        key_bar(RB_RS_WZ_FOLLOW_RESUME);
        marker(RUN_EVENT "RESUME");
        do { key = rb_console_key(); } while (key != 27 && key != 'V');
        if (key == 27) { return 0; }
    } else {
        review(RUN_TEXT(NEXT), FOLLOW_DONE);
        action = restart_input(stamp_pending, 0);
        if (action != 'V') { return action; }
    }
    review(RB_RS_WZ_TRIAL_START, FOLLOW_TRIAL);
    text(8, 4, RUN_TEXT(RETURN), BRIGHT);
    return trial_input(record(FOLLOW_TRIAL)) ? 'V' : 0;
}

#ifdef RB_SETUP_RUN3
static rb_u16 approved(void)
{
    review(RUN_TEXT(DONE), FOLLOW_DONE);
    text(16, 4, "VBR CRC32", CYAN);
    number(16, 19, observed.boot_crc, 8, BRIGHT);
    key_bar(RB_RS_WZ_PREP_EXIT);
    marker(RUN_EVENT "APPROVED");
    while (rb_console_key() != 27) {}
    return 0;
}
#else
static rb_u16 approved(const rb_installed_reference *first, const rb_installed_reference *second,
                       const rb_second_prefix *p)
{
    const char *error;
    review(RUN_TEXT(DONE), FOLLOW_DONE);
    text(16, 4, "VBR CRC32", CYAN);
    number(16, 19, observed.boot_crc, 8, BRIGHT);
    if (!request_preview(RUN_EVENT "APPROVED", RB_RS_WZ_THIRD_SCAN)) { return 0; }
    error = check(first, second, p);
    if (!error) { error = rb_trial_check_next(&plan, PREVIEW_STEP, next_progress); }
    if (!error) { error = check(first, second, p); }
    return error ? stopped(RB_RS_WZ_THIRD_HOLD, error) : show_preview(RB_RS_WZ_THIRD_DONE, RB_RS_WZ_THIRD_LIMIT);
}

#endif

static rb_u16 run(rb_u16 drive)
{
    prior_review prior;
    rb_installed_reference current;
    rb_second_prefix p;
    rb_u8 journal[512];
    int status, action;
    const char *error;
    stamp_pending = 0;
    page(CHECK, "");
    text(9, 4, RB_RS_WZ_SWITCH_SCAN, BRIGHT);
#ifdef RB_SETUP_RUN3
    error = open_review(drive, journal, &status, &prior);
#else
    error = open_switch(drive, journal, &status);
    if (!error) { prior = evidence; }
#endif
    if (!error) { error = observe(&prior, &p); }
    if (error) { return stopped(RUN_TEXT(HOLD), error); }
    current = evidence;
    if (p.done == FOLLOW_DONE) { goto complete; }
    action = confirm(&p);
    if (!action) { return 0; }
    page(CHECK, "");
    text(9, 4, RB_RS_WZ_RESTART_CHECK, BRIGHT);
    marker(RUN_EVENT "CHECK");
    error = check(&prior, &current, &p);
    if (error) { return stopped(RUN_TEXT(HOLD), error); }
    if (p.done != FOLLOW_TRIAL || action == 'V') {
        mode(RB_RS_WZ_DRAFT_WRITE);
        text(11, 4, RUN_TEXT(WRITE), BRIGHT);
        record(p.done);
        error = write_checked(p.done, RUN_LBA + p.done, next_mbr);
        if (error) { return stopped(RUN_TEXT(HOLD), error); }
        ++p.done;
        p.cut = 0;
        marker(RUN_EVENT "VERIFIED");
        error = check(&prior, &current, &p);
        if (error) { return stopped(RUN_TEXT(HOLD), error); }
        if (p.done == FOLLOW_DONE) { goto complete; }
    }
    return transfer(drive, SLOT, action);
complete:
#ifdef RB_SETUP_RUN3
    return approved();
#else
    return approved(&prior, &current, &p);
#endif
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
