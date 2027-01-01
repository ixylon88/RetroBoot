/* The installed menu and the independent observer require the same
   intact journal pair. No write path belongs to this check. */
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
    rb_installer_menu_observe(&current, views, slots[0], slots[1], 3, &ctx, menu_sector);
    if (current.state == RB_MENU_BLOCKED) { return RB_RS_WZ_TRIO_BAD; }
    if (compare && !equal((const rb_u8 *)&shown, (const rb_u8 *)&current, sizeof(current))) {
        return RB_RS_IP_CHANGED;
    }
    shown = current;
    return 0;
}
