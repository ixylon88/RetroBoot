/* F5 on the installer CD. Never execute Setup's MBR, select another
   partition or treat a request to restart as installation success. */
#include "installer_first.h"

extern rb_u16 __cdecl rb_release_cd_floppy(void);

static int confirm_restart(int first, int changed)
{
    rb_u16 key;
    review_target(first ? RB_RS_WZ_RESTART_FIRST : RB_RS_WZ_RESTART_NEXT);
    text(16, 4, "L2  RBSTATE.B", CYAN);
    number(16, 19, rb_draft_state_lba(1), 8, BRIGHT);
    text(16, 31, first ? "4 -> 6" : "6", GOLD);
    text(18, 4, RB_RS_WZ_RESTART_DIRECT, NORMAL);
    if (changed) {
        text(8, 4, RB_RS_WZ_VOLUME_NOTICE, GOLD);
        text(17, 4, RB_RS_WZ_VOLUME_PAIR, CYAN);
        number(17, 34, rb_install_disk_id ^ plan.base.start, 8, BRIGHT);
        text(17, 45, "->", CYAN);
        number(17, 48, observed.serial, 8, GOLD);
        text(20, 4, RB_RS_WZ_VOLUME_ASK, GOLD);
        key_bar(RB_RS_WZ_VOLUME_KEYS);
        marker("RB INSTALLER VOLUME CONFIRM");
        do { key = rb_console_key(); } while (key != 27 && key != RB_RS_WZ_TRIAL_KEY[0]);
        if (key == 27) { return 0; }
    }
    if (!first) { text(19, 4, RB_RS_WZ_TRIAL_OFFER, GOLD); }
    return confirm_hex("RB INSTALLER RESTART CONFIRM", RB_RS_WZ_RESTART_CONFIRM,
                       RB_RS_WZ_RESTART_READY, "RB INSTALLER RESTART READY",
                       rb_install_disk_id, first ? ASK_DISK : OFFER_TRIAL);
}

/* External, operator-held comparison across the cold boot. Exclude runtime
   metadata such as FSInfo counters. The stricter live review above still
   includes every observed byte. This code cannot prove boot success. */
static rb_u32 trial_code(const rb_trial_info *info)
{
    rb_u32 fields[8];
    fields[0] = info->config_crc;
    fields[1] = rb_crc32(plan.base.tables[0], 512);
    fields[2] = rb_crc32(boot.sector, 512);
    fields[3] = evidence.trial[0];
    fields[4] = evidence.trial[1];
    fields[5] = evidence.sizes[0];
    fields[6] = evidence.sizes[1];
    fields[7] = evidence.sizes[2];
    return rb_crc32((const rb_u8 *)fields, sizeof(fields));
}

static int confirm_trial(const rb_trial_info *info)
{
    review_target(RB_RS_WZ_TRIAL_START);
    text(8, 4, RB_RS_WZ_TRIAL_RETURN, BRIGHT);
    text(16, 4, "L2  RBSTATE.A", CYAN);
    number(16, 19, rb_draft_state_lba(0), 8, BRIGHT);
    text(16, 31, "5 -> 7", GOLD);
    text(18, 4, RB_RS_WZ_TRIAL_CODE, CYAN);
    number(18, 19, trial_code(info), 8, BRIGHT);
    return confirm_id("RB INSTALLER TRIAL CONFIRM", RB_RS_WZ_TRIAL_NOTE,
                      RB_RS_WZ_TRIAL_BOOT, "RB INSTALLER TRIAL READY");
}

static int confirm_approval(const rb_trial_info *info)
{
    rb_u16 key;
    review_target(RB_RS_WZ_TRIAL_PENDING);
    text(8, 4, RB_RS_WZ_TRIAL_LIMIT, BRIGHT);
    if (info->staged) {
        text(16, 4, RB_RS_WZ_TRIAL_STAGED, GOLD);
    } else {
        text(16, 4, info->config_file ? "L2  RBCFG.B" : "L2  RBCFG.A", CYAN);
        number(16, 19, info->config_lba, 8, BRIGHT);
        text(16, 31, RB_RS_WZ_DRAFT_GEN, CYAN);
        number(16, 43, info->generation + 1, 0, GOLD);
    }
    text(17, 4, "L2  RBSTATE.B", CYAN);
    number(17, 19, rb_draft_state_lba(1), 8, BRIGHT);
    text(17, 31, "6 -> 8", GOLD);
    if (!confirm_hex("RB INSTALLER TRIAL RETURN", RB_RS_WZ_TRIAL_INPUT,
                     RB_RS_WZ_TRIAL_REVIEW, "RB INSTALLER TRIAL MATCH", trial_code(info), ASK_CODE)) {
        return 0;
    }
    bar(20, 4, 72, NORMAL);
    text(20, 4, RB_RS_WZ_TRIAL_ASK, GOLD);
    key_bar(RB_RS_WZ_TRIAL_KEYS);
    marker("RB INSTALLER APPROVE CONFIRM");
    do { key = rb_console_key(); } while (key != 27 && key != RB_RS_WZ_TRIAL_KEY[0]);
    return key != 27;
}

static void next_target(rb_u16 row)
{
    const rb_setup_target *t = &plan.targets[plan.order[1]];
    text(row, 40, t->fat.bits == 16 ? "FAT16" : "FAT32", CYAN);
    text(row, 48, "LBA", CYAN);
    number(row, 52, t->start, 8, BRIGHT);
    text(row, 63, "-", CYAN);
    number(row, 65, t->end, 8, BRIGHT);
}

static int next_progress(rb_u16 step, rb_u32 done, rb_u32 total)
{
    progress_bar(10 + step * 2, done, total);
    if (!done) { marker("RB INSTALLER NEXT CHECK"); }
    return (rb_key_poll() & 255) != 27;
}

/* Bracket the empty-sector check with the same installed-file evidence
   displayed at approval. The projected table is never applied here. */
static rb_u16 preview_next(const rb_installed_reference *review)
{
    rb_u16 i = plan.order[1];
    const char *error;
    page(CHECK, RB_RS_WZ_CANCEL);
    identity();
    text(7, 4, RB_RS_WZ_NEXT_SCAN, BRIGHT);
    sequence();
    error = recheck(RB_INSTALL_READY, review);
    if (!error) { error = rb_trial_check_next(&plan, next_progress); }
    if (!error) { error = recheck(RB_INSTALL_READY, review); }
    if (error) { return stopped(RB_RS_WZ_NEXT_HOLD, error); }
    page(REVIEW, RB_RS_WZ_PREP_EXIT);
    identity();
    text(6, 4, RB_RS_WZ_NEXT_DONE, GREEN);
    slot(8, 11, i, BRIGHT);
    text(8, 17, RB_INSTALL_NAME(i, plan.targets[i].os), BRIGHT);
    next_target(8);
    changes(2);
    text(21, 4, RB_RS_WZ_NEXT_LIMIT, GOLD);
    marker("RB INSTALLER NEXT CLEAR");
    while (rb_console_key() != 27) {}
    return 0;
}

static rb_u16 approved(const rb_installed_reference *review)
{
    review_target(RB_RS_WZ_TRIAL_DONE);
    mode(RB_RS_READ_ONLY);
    text(16, 4, "VBR CRC32", CYAN);
    number(16, 19, rb_crc32(boot.sector, 512), 8, BRIGHT);
    text(18, 4, RB_RS_WZ_TRIAL_STOP, NORMAL);
    if (plan.count > 1) { next_target(12); }
    key_bar(plan.count > 1 ? RB_RS_WZ_NEXT_KEYS : RB_RS_WZ_PREP_EXIT);
    marker("RB INSTALLER APPROVED");
    for (;;) {
        rb_u16 key = rb_console_key();
        if (key == 27) { break; }
        if (key == 'N' && plan.count > 1) { return preview_next(review); }
    }
    return 0;
}

static rb_u16 approve(const rb_trial_info *info, const rb_installed_reference *review)
{
    const char *error;
    if (!confirm_approval(info)) { return 0; }
    page(CHECK, "");
    mode(RB_RS_WZ_DRAFT_WRITE);
    text(9, 4, RB_RS_WZ_TRIAL_SAVE, BRIGHT);
    marker("RB INSTALLER APPROVE CHECK");
    error = recheck(RB_INSTALL_VERIFY, review);
    if (error) { return blocked(error); }
    if (!info->staged) {
        error = rb_trial_stage(&plan);
        if (error) { return blocked(RB_RS_WZ_RESTART_IO); }
        error = recheck(RB_INSTALL_VERIFY, review);
        if (error) { return blocked(error); }
    }
    error = rb_trial_advance(&plan, RB_INSTALL_READY, rb_crc32(boot.sector, 512), 0);
    if (error) { return blocked(RB_RS_WZ_RESTART_IO); }
    error = recheck(RB_INSTALL_READY, review);
    return error ? blocked(error) : approved(review);
}

static rb_u16 run(rb_u16 drive)
{
    rb_installed_reference review;
    rb_trial_info info;
    rb_u16 phase = 0, next;
    int action, changed;
    const char *error;
    rb_video_init();
    page(CHECK, "");
    text(9, 4, RB_RS_WZ_RESTART_SCAN, BRIGHT);
    plan.error_lba = RB_INSTALL_NO_LBA;
    if (rb_ide_load_pair(drive) != 1) { return blocked(RB_RS_WZ_PROFILE); }
    if (!rb_setup_single_disk()) { return blocked(RB_RS_WZ_MEDIA_DISKS); }
    error = rb_setup_scan(&plan, 0);
    if (!error) { error = rb_draft_resume(&plan, &phase); }
    if (error) { return blocked(error); }
    if (!plan.single || !plan.count ||
            (phase != RB_INSTALL_MEDIA_HANDOFF && phase != RB_INSTALL_SETUP
            && phase != RB_INSTALL_VERIFY && phase != RB_INSTALL_READY)) {
        return blocked(RB_RS_WZ_RESTART_NEED);
    }
    error = inspect(phase);
    if (error) { return blocked(error); }
    rb_trial_get(&info);
    review = evidence;
    if (phase == RB_INSTALL_READY) {
        return info.vbr_crc == rb_crc32(boot.sector, 512) ? approved(&review) : blocked(RB_RS_WZ_TRIAL_CRC);
    }
    if (phase == RB_INSTALL_VERIFY) { return approve(&info, &review); }
    changed = phase == RB_INSTALL_MEDIA_HANDOFF && plan.base.fat.bits == 16
        && observed.serial != (rb_install_disk_id ^ plan.base.start);
    action = confirm_restart(phase == RB_INSTALL_MEDIA_HANDOFF, changed);
    if (!action) { return 0; }
    if (action == 'V') {
        if (info.generation == 0xffffffffUL) { return blocked(RB_RS_WZ_TRIAL_MAX); }
        if (!confirm_trial(&info)) { return 0; }
    }
    page(CHECK, "");
    text(9, 4, RB_RS_WZ_RESTART_CHECK, BRIGHT);
    marker("RB INSTALLER RESTART CHECK");
    error = recheck(phase, &review);
    if (error) { return blocked(error); }
    if (phase == RB_INSTALL_MEDIA_HANDOFF || action == 'V') {
        next = action == 'V' ? RB_INSTALL_VERIFY : RB_INSTALL_SETUP;
        mode(RB_RS_WZ_DRAFT_WRITE);
        text(11, 4, action == 'V' ? RB_RS_WZ_TRIAL_MARK : RB_RS_WZ_RESTART_FIRST, GOLD);
        error = rb_trial_advance(&plan, next, 0, changed ? &observed : 0);
        if (error) { return blocked(RB_RS_WZ_RESTART_IO); }
        mode(RB_RS_READ_ONLY);
        bar(11, 4, 72, NORMAL);
        error = recheck(next, &review);
        if (error) { return blocked(error); }
    }
    rb_video_console();
    /* Windows 98 SE can stall in Grpconv if an emulated A: still
       references the boot CD after the original Setup CD is inserted. */
    if (!drive && RB_INSTALL_IS_WIN98_OR_ME(plan.targets[plan.order[0]].os)
            && rb_release_cd_floppy()) {
        marker("RB INSTALLER CD FLOPPY RELEASED");
    }
    marker(action == 'V' ? "RB INSTALLER TRIAL BOOT" : "RB INSTALLER RESTART BOOT");
    rb_handoff(&boot);
    return 1;
}

rb_u16 __cdecl rb_restart_run(rb_u16 drive)
{
    rb_u16 result = run(drive);
    rb_video_init();
    line(RB_RS_WZ_END);
    return result;
}
