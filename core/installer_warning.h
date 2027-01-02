/* Terminal HDD error path. A repeated observation can explain a refusal.
   Nothing on this screen can resume the rejected boot or switch. */
static void field(rb_u16 row, rb_u16 offset, rb_u32 old, rb_u32 now, rb_u16 width, int missing)
{
    number(row, 26 + offset, old, width, BRIGHT);
    if (missing) { text(row, 52 + offset, "-", GOLD); }
    else {
        if (old != now) { text(row, 50, "!", GOLD); }
        number(row, 52 + offset, now, width, old == now ? BRIGHT : GOLD);
    }
}

static void difference(const rb_entry_observation *e, rb_u16 index, rb_u16 total)
{
    static const char *const files[] = {"IO.SYS", "MSDOS.SYS", "COMMAND.COM"};
    const rb_setup_volume *a = &e->previous, *b = &e->current;
    rb_u16 i, missing = e->changes & RB_CHANGE_UNVERIFIED;
#ifdef RB_RESCAN
    page(CHECK, total > 1 ? RB_RS_WZ_RESCAN_KEYS : RB_RS_WZ_RESCAN_RETRY);
    text(2, 4, report.bootstrap_changed ? RB_RS_WZ_RESCAN_FOREIGN : RB_RS_WZ_RESCAN_MBR,
         report.bootstrap_changed ? GOLD : BRIGHT);
#else
    page(CHECK, total > 1 ? RB_RS_WZ_DIFF_KEYS : RB_RS_WZ_PREP_EXIT);
    text(2, 4, RB_RS_WZ_HD_HOLD, GOLD);
#endif
    number(2, 71, index, 0, BRIGHT);
    text(2, 72, "/", CYAN);
    number(2, 73, total, 0, BRIGHT);
#ifdef RB_RESCAN
    if (!e->changes) { text(4, 4, RB_RS_WZ_RESCAN_MATCH, GREEN); }
    else
#endif
    { text(4, 4, missing ? RB_RS_WZ_DIFF_UNVERIFIED : RB_RS_WZ_DIFF_CHANGED, BRIGHT); }
    text(6, 4, RB_RS_WZ_DIFF_SAVED, CYAN);
    slot(6, 16, e->slot - 1, GOLD);
    text(6, 20, RB_INSTALL_NAME(e->slot - 1, e->profile), BRIGHT);
    entry_identity(6, e->id, e->revision);
    bar(8, 3, 74, BAR);
    text(8, 26, RB_RS_WZ_DIFF_SAVED, BAR);
    text(8, 52, RB_RS_WZ_DIFF_CURRENT, BAR);
    text(9, 4, RB_RS_WZ_DIFF_BOOT, CYAN);
    field(9, 0, a->boot_crc, b->boot_crc, 8, 0);
    text(10, 4, RB_RS_WZ_DIFF_SERIAL, CYAN);
    field(10, 0, a->serial, b->serial, 8, 0);
    text(11, 4, RB_RS_WZ_DIFF_FILES, CYAN);
    for (i = 0; i < 2; ++i) { field(11, i * 11, a->trial[i], b->trial[i], 8, missing); }
    text(13, 4, RB_RS_WZ_DIFF_BYTES, CYAN);
    for (i = 0; i < 3; ++i) {
        text(14 + i, 6, files[i], NORMAL);
        field(14 + i, 0, a->sizes[i], b->sizes[i], 0, missing);
    }
    text(18, 4, missing ? e->failure : RB_RS_WZ_DIFF_SCOPE, missing ? GOLD : NORMAL);
#ifndef RB_RESCAN
    text(21, 4, RB_RS_WZ_DIFF_HELP, BRIGHT);
    marker("RB INSTALLER HDD CHANGE");
    marker("RB INSTALLER BLOCKED");
#endif
}

#ifndef RB_RESCAN
static void warn_or_block(const char *error)
{
    rb_u32 lba = plan.error_lba;
    rb_u16 i, key, index = 0, total = 0;
    /* The original read-only checks have already stopped the startup.
       Keep the exact device, layout, approvals and journal pinned. */
    if (info.staged && equal(MBR, hdd_code, 440) && !isolated(plan.order[0]) && !compare_entries()) {
        for (i = 0; i < APPROVED_COUNT; ++i) {
            if (report.entries[i].changes) { ++total; }
        }
    }
    if (!total) {
        plan.error_lba = lba;
        blocked(error);
        return;
    }
    for (;;) {
        for (i = 0; i < APPROVED_COUNT; ++i) {
            if (!report.entries[i].changes) { continue; }
            difference(&report.entries[i], ++index, total);
            do { key = rb_console_key(); } while (key != 27 && (total == 1 || key != 9));
            if (key == 27) {
                key_bar(RB_RS_WZ_DIFF_STOP);
                marker("RB INSTALLER HDD STOP");
                return;
            }
        }
        index = 0;
    }
}
#endif
