/* Shared CD controls for both Setup positions. Each caller supplies its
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
