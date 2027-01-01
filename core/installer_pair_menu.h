/* Only the installed two-system stage links the fixed LBA 0 writer. */
static const char *switch_view(void)
{
    const char *error;
    rb_ata_enrollment disk;
    const rb_u8 *next = views[selected];
    if (active > PAIR_SECOND && selected != active - PAIR_TO_FIRST) { return RB_RS_WZ_HD_BIND; }
    disk.device.sectors_low = rb_install_capacity;
    disk.device.sectors_high = 0;
    rb_copy_bytes(disk.device.model, (const rb_u8 *)SETUP_MODEL, 40);
    rb_copy_bytes(disk.device.serial, (const rb_u8 *)SETUP_SERIAL, 20);
    error = read_sector(0);
    if (error || !equal(MBR, live, 512)) { return error ? error : RB_RS_IP_CHANGED; }
    if (!rb_ata_target_can_flush(&disk)) { return RB_RS_FW_FLUSH; }
    mode(RB_RS_WZ_DRAFT_WRITE);
    if (rb_ata_install_write(0, next) || read_sector(0) || !equal(live, next, 512)) {
        return RB_RS_WZ_PAIR_IO;
    }
    rb_copy_bytes(MBR, next, 512);
    return check_saved(0);
}

static int choose(void)
{
    rb_u16 key;
    int resume = active > PAIR_SECOND;
    selected = resume ? active - PAIR_TO_FIRST : active;
    if (!resume) {
        for (;;) {
            review_target(RB_RS_WZ_PAIR_MENU);
            key_bar(RB_RS_WZ_PAIR_START);
            marker("RB INSTALLER PAIR MENU");
            do { key = rb_console_key(); } while (key != 13 && key != 27 && key != '1' && key != '2');
            if (key == 27) { return 0; }
            if (key == 13) { break; }
            selected = key - '1';
        }
        if (active == selected) { return 1; }
    }
    review_target(resume ? RB_RS_WZ_PAIR_RESUME : RB_RS_WZ_PAIR_CHANGE);
    mode(RB_RS_WZ_DRAFT_TITLEBAR);
    key_bar(RB_RS_WZ_PAIR_CONFIRM);
    marker("RB INSTALLER PAIR CONFIRM");
    do { key = rb_console_key(); } while (key != 27 && key != RB_RS_WZ_TRIAL_KEY[0]);
    return key != 27;
}

void __cdecl rb_menu_run(void)
{
    const char *error;
    rb_video_init();
    page(CHECK, "");
    text(7, 4, RB_RS_WZ_HD_SCAN, BRIGHT);
    error = open_ready();
    if (!error) { error = check_saved(1); }
    if (!error && !choose()) {
        key_bar(RB_RS_WZ_PAIR_STOP);
        marker("RB INSTALLER HDD STOP");
        return;
    }
    if (!error) { error = check_saved(0); }
    if (error) { warn_or_block(error); return; }
    if (active != selected) { error = switch_view(); }
    /* The final inspection must supply the live active entry, including
       DS:SI for a guest that reads its MBR entry on handoff. */
    if (!error && active != selected) { error = RB_RS_WZ_HD_BIND; }
    if (!error && selected == PAIR_FIRST) { error = recheck(RB_INSTALL_READY, &reviewed); }
    if (error) { blocked(error); return; }
    rb_video_console();
    marker("RB INSTALLER HDD BOOT");
    rb_handoff(&boot);
}
