/* F7 and F1 on the installer CD. Persist intent in L2 before changing LBA 0.
   No format, handoff, automatic replay or update to the approved records. */
#include "installer_switch_check.h"

#ifdef RB_SETUP_THIRD
#include "installer_third.h"
#define SWITCH_STEP 2
#define JOURNAL_LBA THIRD_LBA
#define SWITCH_RECORD(r) ((r)->record)
#define SPAN_TEXT RB_RS_WZ_THIRD_SCAN
#define SWITCH_SCAN_TEXT RB_RS_WZ_THIRD_CHECK
#define SWITCH_NEW_TEXT RB_RS_WZ_THIRD_NEW
#define SWITCH_DONE_TEXT RB_RS_WZ_THIRD_ACTIVE
#define SWITCH_LIMIT_TEXT RB_RS_WZ_THIRD_STOP
#define SWITCH_HOLD_TEXT RB_RS_WZ_THIRD_BLOCK
#else
#define SWITCH_STEP 1
#define JOURNAL_LBA SWITCH_LBA
#define SWITCH_RECORD(r) intent
#define SPAN_TEXT RB_RS_WZ_NEXT_SCAN
#define SWITCH_SCAN_TEXT RB_RS_WZ_SWITCH_SCAN
#define SWITCH_NEW_TEXT RB_RS_WZ_SWITCH_NEW
#define SWITCH_DONE_TEXT RB_RS_WZ_SWITCH_DONE
#define SWITCH_LIMIT_TEXT RB_RS_WZ_SWITCH_LIMIT
#define SWITCH_HOLD_TEXT RB_RS_WZ_SWITCH_HOLD

typedef rb_installed_reference switch_review;

static const char *open_review(rb_u16 drive, rb_u8 *journal, int *status, switch_review *review)
{
    const char *error = open_switch(drive, journal, status);
    if (!error) { *review = evidence; }
    return error;
}

static const char *check_review(const switch_review *review)
{
    return recheck(RB_INSTALL_READY, review);
}
#endif

static int progress(rb_u16 step, rb_u32 done, rb_u32 total)
{
    progress_bar(10 + step * 2, done, total);
    if (!done) { marker("RB INSTALLER SWITCH CHECK"); }
    return (rb_key_poll() & 255) != 27;
}

static const char *apply(int status, const rb_u8 *journal, const switch_review *review)
{
    const rb_u8 *record = SWITCH_RECORD(review);
    const char *error;
    /* The preview is never a write capability. Repeat the checks even
       when the journal on disk already contains the complete intent. */
    page(CHECK, RB_RS_WZ_CANCEL);
    identity();
    sequence();
    text(7, 4, SPAN_TEXT, BRIGHT);
    error = check_review(review);
    if (!error) { error = rb_trial_check_next(&plan, SWITCH_STEP, progress); }
    if (!error) { error = unused(); }
    if (!error) { error = check_review(review); }
    if (!error) { error = verify(JOURNAL_LBA, journal); }
    if (error) { return error; }
    if ((rb_key_poll() & 255) == 27) { return RB_RS_FR_CANCEL; }
    key_bar("");
    mode(RB_RS_WZ_DRAFT_WRITE);
    bar(7, 4, 72, NORMAL);
    text(7, 4, RB_RS_WZ_SWITCH_WRITE, GOLD);
    if (status != SWITCH_INTENT) {
        error = write_checked(0, JOURNAL_LBA, record);
        if (error) { return error; }
        marker("RB INSTALLER SWITCH INTENT");
    }
    error = check_review(review);
    if (!error) { error = verify(JOURNAL_LBA, record); }
    if (!error) { error = verify(0, MBR); }
    if (!error) { error = write_checked(1, 0, next_mbr); }
    if (error) { return error; }
    rb_copy_bytes(MBR, next_mbr, 512);
    error = check_review(review);
    return error ? error : verify(JOURNAL_LBA, record);
}

static void targets(void)
{
    rb_u16 i;
    page(REVIEW, RB_RS_WZ_PREP_EXIT);
    identity();
    for (i = 0; i < 2; ++i) {
        rb_u16 s = plan.order[SWITCH_STEP - 1 + i];
        slot(8 + i, 11, s, BRIGHT);
        text(8 + i, 17, RB_INSTALL_NAME(s, plan.targets[s].os), BRIGHT);
    }
    text(9, 6, "->", GOLD);
    text(8, 41, "L2 LBA", CYAN);
    number(8, 49, JOURNAL_LBA, 8, BRIGHT);
    text(18, 4, SWITCH_LIMIT_TEXT, GOLD);
}

static const char *run(rb_u16 drive)
{
    switch_review review;
    rb_u8 journal[512];
    rb_u16 key;
    int status;
    const char *error;
    page(CHECK, "");
    text(7, 4, SWITCH_SCAN_TEXT, BRIGHT);
    error = open_review(drive, journal, &status, &review);
    if (error) { return error; }
    if (status == SWITCH_DONE) {
        error = check_review(&review);
        if (!error) { error = verify(JOURNAL_LBA, SWITCH_RECORD(&review)); }
        if (error) { return error; }
    } else {
        targets();
        mode(RB_RS_WZ_DRAFT_TITLEBAR);
        text(6, 4, status == SWITCH_NEW ? SWITCH_NEW_TEXT : RB_RS_WZ_SWITCH_RESUME, GOLD);
        changes(SWITCH_STEP + 1);
        if (!confirm_id("RB INSTALLER SWITCH REVIEW", RB_RS_WZ_HD_CONFIRM,
                        RB_RS_WZ_HD_KEYS, "RB INSTALLER SWITCH READY")) { return 0; }
        bar(20, 4, 72, NORMAL);
        text(20, 4, RB_RS_WZ_HD_ASK, GOLD);
        key_bar(RB_RS_WZ_HD_YES);
        marker("RB INSTALLER SWITCH CONFIRM");
        do { key = rb_console_key(); } while (key != 27 && key != RB_RS_WZ_TRIAL_KEY[0]);
        if (key == 27) { return 0; }
        error = apply(status, journal, &review);
        if (error) { return error; }
    }
    targets();
    text(6, 4, SWITCH_DONE_TEXT, GREEN);
    marker(status == SWITCH_DONE ? "RB INSTALLER SWITCH INTACT" : "RB INSTALLER SWITCH DONE");
    while (rb_console_key() != 27) {}
    return 0;
}

rb_u16 __cdecl rb_restart_run(rb_u16 drive)
{
    const char *error;
    rb_video_init();
    error = run(drive);
    if (error) { stopped(SWITCH_HOLD_TEXT, error); }
    rb_video_init();
    line(RB_RS_WZ_END);
    return 0;
}
