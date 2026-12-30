/* Installed three-entry stage. Six fixed L2 sectors and LBA 0 only.
   Neither a row nor a disk field supplies a physical write address. */
static rb_menu_observation shown;
static rb_u32 pinned[2];

static const char *observe(int compare)
{
    rb_u8 slots[2][RB_JOURNAL_BYTES];
    rb_journal_context ctx;
    rb_menu_observation current;
    rb_u16 slot, i;
    rb_u32 crc;
    const char *error = read_sector(0);
    if (error || !equal(MBR, live, 512)) { return error ? error : RB_RS_IP_CHANGED; }
    for (slot = 0; slot < 2; ++slot) {
        for (i = 0; i < 3; ++i) {
            error = read_sector(TRIO_TX + 4 * slot + i);
            if (error) { return error; }
            rb_copy_bytes(slots[slot] + 512 * i, live, 512);
        }
        crc = rb_crc32(slots[slot], 508);
        if (compare && pinned[slot] != crc) { return RB_RS_IP_CHANGED; }
        pinned[slot] = crc;
    }
    clear((rb_u8 *)&ctx, sizeof(ctx));
    ctx.scan = rb_draft_scan();
    ctx.capacity_low = rb_install_capacity;
    ctx.admin_index = 5;
    ctx.io_mode = 1;
    rb_copy_bytes(ctx.media_id, txn_template + 48, 16);
    rb_installer_menu_observe(&current, views, slots[0], slots[1], 3, &ctx, MBR);
    if (current.state == RB_MENU_BLOCKED) { return RB_RS_WZ_TRIO_BAD; }
    if (compare && !equal((const rb_u8 *)&shown, (const rb_u8 *)&current, sizeof(current))) {
        return RB_RS_IP_CHANGED;
    }
    shown = current;
    return 0;
}

static const char *put(rb_u16 index, const rb_u8 *next)
{
    rb_u32 lba = index == 6 ? 0 : TRIO_TX + index + index / 3;
    plan.error_lba = lba;
    if (rb_ata_install_write(index, next) || read_sector(lba) || !equal(live, next, 512)) {
        return RB_RS_WZ_TRIO_IO;
    }
    return 0;
}

/* Publish the header last. A lost or torn journal sector blocks both
   switching and handoff, even if the remaining copy looks usable. */
static const char *publish(rb_u16 phase, rb_u32 seq, rb_u16 from)
{
    rb_u16 slot = 1 - shown.journal_slot;
    rb_u16 base = 3 * slot;
    const char *error = put(base + 1, views[from]);
    if (!error) { error = put(base + 2, views[selected]); }
    if (error) { return error; }
    txn_header(seq, phase, views[from], views[selected]);
    error = put(base, expected);
    if (!error) { error = observe(0); }
    if (error) { return error; }
    if (shown.journal_slot != slot || shown.source != from || shown.target != selected
            || shown.sequence != seq || shown.state != (phase == RB_TX_PREPARED ? RB_MENU_PREPARED : RB_MENU_STABLE)) {
        return RB_RS_WZ_TRIO_IO;
    }
    return 0;
}

static const char *switch_view(void)
{
    rb_ata_enrollment disk;
    const char *error;
    disk.device.sectors_low = rb_install_capacity;
    disk.device.sectors_high = 0;
    rb_copy_bytes(disk.device.model, (const rb_u8 *)SETUP_MODEL, 40);
    rb_copy_bytes(disk.device.serial, (const rb_u8 *)SETUP_SERIAL, 20);
    if (!rb_ata_target_can_flush(&disk)) { return RB_RS_FW_FLUSH; }
    mode(RB_RS_WZ_DRAFT_WRITE);
    if (shown.state == RB_MENU_STABLE) {
        if (shown.sequence == 0xFFFFFFFFUL) { return RB_RS_WZ_TRIO_BAD; }
        error = publish(RB_TX_PREPARED, shown.sequence + 1, shown.target);
        if (error) { return error; }
    }
    if (shown.target != selected) { return RB_RS_WZ_TRIO_BAD; }
    if (shown.state == RB_MENU_PREPARED || shown.state == RB_MENU_INTERRUPTED) {
        error = read_sector(0);
        if (error || !equal(MBR, live, 512)) { return error ? error : RB_RS_IP_CHANGED; }
        error = put(6, views[selected]);
        if (error) { return error; }
        rb_copy_bytes(MBR, views[selected], 512);
        shown.state = RB_MENU_PENDING_COMMIT;
        error = observe(1);
        if (error) { return error; }
    }
    if (shown.state != RB_MENU_PENDING_COMMIT) { return RB_RS_WZ_TRIO_BAD; }
    return publish(RB_TX_COMMITTED, shown.sequence, shown.source);
}

static int choose(void)
{
    rb_u16 key;
    const char *title = RB_RS_WZ_TRIO_CHANGE;
    active = selected = shown.target;
    if (shown.state == RB_MENU_STABLE) {
        for (;;) {
            review_target(RB_RS_WZ_TRIO_MENU);
            key_bar(RB_RS_WZ_TRIO_START);
            marker("RB INSTALLER TRIO MENU");
            do { key = rb_console_key(); } while (key != 13 && key != 27 && (key < '1' || key > '3'));
            if (key == 27) { return 0; }
            if (key == 13) { break; }
            selected = key - '1';
        }
        if (active == selected) { return 1; }
    } else if (shown.state == RB_MENU_PENDING_COMMIT) {
        title = RB_RS_WZ_TRIO_COMMIT;
    } else {
        active = shown.state == RB_MENU_INTERRUPTED ? RB_JOURNAL_NONE : shown.source;
        title = RB_RS_WZ_TRIO_RESUME;
    }
    review_target(title);
    mode(RB_RS_WZ_DRAFT_TITLEBAR);
    key_bar(RB_RS_WZ_PAIR_CONFIRM);
    marker("RB INSTALLER TRIO CONFIRM");
    do { key = rb_console_key(); } while (key != 27 && key != RB_RS_WZ_TRIAL_KEY[0]);
    return key != 27;
}

static const char *validate(int first)
{
    const char *error = check_saved(first);
    return error ? error : observe(!first);
}

void __cdecl rb_menu_run(void)
{
    const char *error;
    rb_video_init();
    page(CHECK, "");
    text(7, 4, RB_RS_WZ_HD_SCAN, BRIGHT);
    error = open_ready();
    if (!error) { error = validate(1); }
    if (!error && !choose()) {
        key_bar(RB_RS_WZ_PAIR_STOP);
        marker("RB INSTALLER HDD STOP");
        return;
    }
    if (!error) { error = validate(0); }
    if (!error && (shown.state != RB_MENU_STABLE || selected != shown.target)) {
        error = switch_view();
        if (!error) { error = validate(0); }
    }
    if (!error && (shown.state != RB_MENU_STABLE || selected != shown.target)) { error = RB_RS_WZ_TRIO_BAD; }
    if (!error && selected != 2) {
        /* Rebuild DS:SI from the live active entry, never from a hidden view. */
        error = selected ? inspect_target(RB_INSTALL_READY, 1) : recheck(RB_INSTALL_READY, &reviewed);
        if (!error && selected && !equal((const rb_u8 *)others, (const rb_u8 *)&evidence, sizeof(evidence))) {
            error = RB_RS_IP_CHANGED;
        }
    }
    if (error) { blocked(error); return; }
    rb_video_console();
    marker("RB INSTALLER HDD BOOT");
    rb_handoff(&boot);
}
