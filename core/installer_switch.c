/* F7 on the installer CD. Persist intent in L2 before changing LBA 0.
   No format, handoff, automatic replay or update to the approved records. */
#include "installer_first.h"
#include "installer_mbr.h"
#include "installer_transition.h"
#include "setup_switch.h"
#include "installer_unused.h"

#define MBR (plan.base.tables[0])
static rb_u8 intent[512], next_mbr[512];

static const char *read_both(rb_u32 lba, rb_u8 *sector)
{
    rb_u8 physical[512];
    plan.error_lba = lba;
    if (rb_disk_read(lba, sector, 0) || rb_ata_copy_read(0, lba, physical)) { return RB_RS_FP_IO; }
    return equal(sector, physical, 512) ? 0 : RB_RS_IP_CHANGED;
}

static const char *verify(rb_u32 lba, const rb_u8 *expected)
{
    rb_u8 sector[512];
    const char *error = read_both(lba, sector);
    if (error) { return error; }
    return equal(sector, expected, 512) ? 0 : RB_RS_IP_CHANGED;
}

static int classify(const rb_u8 *journal, const rb_trial_info *info)
{
    rb_install_tables view;
    rb_u8 before[512];
    rb_install_render(view, rb_setup_original, plan.order[0] + 1);
    rb_copy_bytes(before, MBR, 440);
    rb_copy_bytes(before + 440, view[0] + 440, 72);
    rb_install_render(view, rb_setup_original, plan.order[1] + 1);
    rb_copy_bytes(next_mbr, MBR, 440);
    rb_copy_bytes(next_mbr + 440, view[0] + 440, 72);
    switch_record(intent, before, next_mbr, info, &observed, evidence.digest);
    return switch_status(MBR, journal, intent, before, next_mbr);
}

static const char *open_switch(rb_u16 drive, rb_u8 *journal, int *status)
{
    rb_trial_info info;
    rb_u16 phase;
    const rb_setup_target *t;
    const char *error;
    plan.error_lba = RB_INSTALL_NO_LBA;
    if (rb_ide_load_pair(drive) != 1) { return RB_RS_WZ_PROFILE; }
    if (!rb_setup_single_disk()) { return RB_RS_WZ_MEDIA_DISKS; }
    error = rb_setup_scan(&plan, 0);
    if (!error) { error = rb_draft_resume(&plan, &phase); }
    if (error) { return error; }
    if (!plan.single || plan.count < 2 || phase != RB_INSTALL_READY) { return RB_RS_WZ_SWITCH_NEED; }
    error = inspect(RB_INSTALL_READY);
    if (error) { return error; }
    rb_trial_get(&info);
    if (!info.staged || info.vbr_crc != observed.boot_crc) { return RB_RS_WZ_TRIAL_CRC; }
    t = &plan.targets[plan.order[0]];
    plan.error_lba = 0;
    if (!fixture_code(MBR) && !rb_windows_mbr_known(MBR, t->os, t->fat.bits)) {
        return RB_RS_WZ_HD_FOREIGN;
    }
    error = read_both(SWITCH_LBA, journal);
    if (error) { return error; }
    *status = classify(journal, &info);
    if (!*status) { return RB_RS_WZ_SWITCH_BAD; }
    return unused();
}

static int progress(rb_u16 step, rb_u32 done, rb_u32 total)
{
    progress_bar(10 + step * 2, done, total);
    if (!done) { marker("RB INSTALLER SWITCH CHECK"); }
    return (rb_key_poll() & 255) != 27;
}

static const char *write_checked(rb_u16 index, rb_u32 lba, const rb_u8 *data)
{
    plan.error_lba = lba;
    if (!rb_ide_can_flush()) { return RB_RS_FW_FLUSH; }
    if (rb_ata_install_write(index, data) || verify(lba, data)) { return RB_RS_WZ_SWITCH_IO; }
    return 0;
}

static const char *apply(int status, const rb_u8 *journal, const rb_installed_reference *review)
{
    const char *error;
    /* The preview is never a write capability. Repeat the checks even
       when the journal on disk already contains the complete intent. */
    page(CHECK, RB_RS_WZ_CANCEL);
    identity();
    sequence();
    text(7, 4, RB_RS_WZ_NEXT_SCAN, BRIGHT);
    error = recheck(RB_INSTALL_READY, review);
    if (!error) { error = rb_trial_check_next(&plan, progress); }
    if (!error) { error = unused(); }
    if (!error) { error = recheck(RB_INSTALL_READY, review); }
    if (!error) { error = verify(SWITCH_LBA, journal); }
    if (error) { return error; }
    if ((rb_key_poll() & 255) == 27) { return RB_RS_FR_CANCEL; }
    key_bar("");
    mode(RB_RS_WZ_DRAFT_WRITE);
    bar(7, 4, 72, NORMAL);
    text(7, 4, RB_RS_WZ_SWITCH_WRITE, GOLD);
    if (status != SWITCH_INTENT) {
        error = write_checked(0, SWITCH_LBA, intent);
        if (error) { return error; }
        marker("RB INSTALLER SWITCH INTENT");
    }
    error = recheck(RB_INSTALL_READY, review);
    if (!error) { error = verify(SWITCH_LBA, intent); }
    if (!error) { error = verify(0, MBR); }
    if (!error) { error = write_checked(1, 0, next_mbr); }
    if (error) { return error; }
    rb_copy_bytes(MBR, next_mbr, 512);
    error = recheck(RB_INSTALL_READY, review);
    return error ? error : verify(SWITCH_LBA, intent);
}

static void targets(void)
{
    rb_u16 i;
    page(REVIEW, RB_RS_WZ_PREP_EXIT);
    identity();
    for (i = 0; i < 2; ++i) {
        rb_u16 s = plan.order[i];
        slot(8 + i, 11, s, BRIGHT);
        text(8 + i, 17, RB_INSTALL_NAME(s, plan.targets[s].os), BRIGHT);
    }
    text(9, 6, "->", GOLD);
    text(8, 41, "L2 LBA", CYAN);
    number(8, 49, SWITCH_LBA, 8, BRIGHT);
    text(18, 4, RB_RS_WZ_SWITCH_LIMIT, GOLD);
}

static const char *run(rb_u16 drive)
{
    rb_installed_reference review;
    rb_u8 journal[512];
    rb_u16 key;
    int status;
    const char *error;
    page(CHECK, "");
    text(7, 4, RB_RS_WZ_SWITCH_SCAN, BRIGHT);
    error = open_switch(drive, journal, &status);
    if (error) { return error; }
    review = evidence;
    if (status == SWITCH_DONE) {
        error = recheck(RB_INSTALL_READY, &review);
        if (!error) { error = verify(SWITCH_LBA, intent); }
        if (error) { return error; }
    } else {
        targets();
        mode(RB_RS_WZ_DRAFT_TITLEBAR);
        text(6, 4, status == SWITCH_NEW ? RB_RS_WZ_SWITCH_NEW : RB_RS_WZ_SWITCH_RESUME, GOLD);
        changes(2);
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
    text(6, 4, RB_RS_WZ_SWITCH_DONE, GREEN);
    marker(status == SWITCH_DONE ? "RB INSTALLER SWITCH INTACT" : "RB INSTALLER SWITCH DONE");
    while (rb_console_key() != 27) {}
    return 0;
}

rb_u16 __cdecl rb_restart_run(rb_u16 drive)
{
    const char *error;
    rb_video_init();
    error = run(drive);
    if (error) { stopped(RB_RS_WZ_SWITCH_HOLD, error); }
    rb_video_init();
    line(RB_RS_WZ_END);
    return 0;
}
