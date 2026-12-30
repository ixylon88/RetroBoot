/* Shared CD controls for all Setup positions. Each caller supplies its
   own verified destination, record addresses and cold-boot proof. */
#ifndef RB_INSTALLER_RESTART_UI_H
#define RB_INSTALLER_RESTART_UI_H
extern rb_u16 __cdecl rb_release_cd_floppy(void);

static int restart_input(int first, int changed)
{
    rb_u16 key;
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

static int trial_input(rb_u32 code)
{
    text(18, 4, RB_RS_WZ_TRIAL_CODE, CYAN);
    number(18, 19, code, 8, BRIGHT);
    return confirm_id("RB INSTALLER TRIAL CONFIRM", RB_RS_WZ_TRIAL_NOTE,
                      RB_RS_WZ_TRIAL_BOOT, "RB INSTALLER TRIAL READY");
}

static int approval_input(rb_u32 code, const char *keys)
{
    rb_u16 key;
    if (!confirm_hex("RB INSTALLER TRIAL RETURN", RB_RS_WZ_TRIAL_INPUT,
                     RB_RS_WZ_TRIAL_REVIEW, "RB INSTALLER TRIAL MATCH", code, ASK_CODE)) {
        return 0;
    }
    bar(20, 4, 72, NORMAL);
    text(20, 4, RB_RS_WZ_TRIAL_ASK, GOLD);
    key_bar(keys);
    marker("RB INSTALLER APPROVE CONFIRM");
    do { key = rb_console_key(); } while (key != 27 && key != RB_RS_WZ_TRIAL_KEY[0]);
    return key != 27;
}

#ifndef RB_SETUP_RUN3
#ifdef RB_SETUP_FOLLOW
enum { PREVIEW_STEP = 2 };
#else
enum { PREVIEW_STEP = 1 };
#endif

static void next_target(rb_u16 row)
{
    const rb_setup_target *t = &plan.targets[plan.order[PREVIEW_STEP]];
    text(row, 40, t->fat.bits == 16 ? "FAT16" : "FAT32", CYAN);
    text(row, 48, "LBA", CYAN);
    number(row, 52, t->start, 8, BRIGHT);
    text(row, 63, "-", CYAN);
    number(row, 65, t->end, 8, BRIGHT);
}

static int next_progress(rb_u16 step, rb_u32 done, rb_u32 total)
{
    progress_bar(10 + step * 2, done, total);
    if (!done) { marker(PREVIEW_STEP == 1 ? "RB INSTALLER NEXT CHECK" : "RB INSTALLER THIRD CHECK"); }
    return (rb_key_poll() & 255) != 27;
}

/* Only a later position in the saved order can be previewed. */
static int request_preview(const char *event, const char *scan)
{
    rb_u16 key;
    if (plan.count > PREVIEW_STEP) { next_target(10 + PREVIEW_STEP * 2); }
    key_bar(plan.count > PREVIEW_STEP ? RB_RS_WZ_NEXT_KEYS : RB_RS_WZ_PREP_EXIT);
    marker(event);
    for (;;) {
        key = rb_console_key();
        if (key == 27) { return 0; }
        if (key == 'N' && plan.count > PREVIEW_STEP) { break; }
    }
    page(CHECK, RB_RS_WZ_CANCEL);
    identity();
    text(7, 4, scan, BRIGHT);
    sequence();
    return 1;
}

static rb_u16 show_preview(const char *done, const char *limit)
{
    rb_u16 i = plan.order[PREVIEW_STEP];
    page(REVIEW, RB_RS_WZ_PREP_EXIT);
    identity();
    text(6, 4, done, GREEN);
    slot(8, 11, i, BRIGHT);
    text(8, 17, RB_INSTALL_NAME(i, plan.targets[i].os), BRIGHT);
    next_target(8);
    changes(PREVIEW_STEP + 1);
    text(21, 4, limit, GOLD);
    marker(PREVIEW_STEP == 1 ? "RB INSTALLER NEXT CLEAR" : "RB INSTALLER THIRD CLEAR");
    while (rb_console_key() != 27) {}
    return 0;
}

#endif

static rb_u16 transfer(rb_u16 drive, rb_u16 slot, int action)
{
    rb_video_console();
    /* Windows 98 SE can stall in Grpconv if an emulated A: still
       references the boot CD after the original Setup CD is inserted. */
    if (!drive && RB_INSTALL_IS_WIN98_OR_ME(plan.targets[slot].os)
            && rb_release_cd_floppy()) {
        marker("RB INSTALLER CD FLOPPY RELEASED");
    }
    marker(action == 'V' ? "RB INSTALLER TRIAL BOOT" : "RB INSTALLER RESTART BOOT");
    rb_handoff(&boot);
    return 1;
}

#endif
