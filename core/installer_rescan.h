/* Separate CD program. Neither leaving a page nor completing the scan
   returns to an installer, a repair or the disk boot path. */
static rb_change_report result;
static rb_shared_header initial[2];

static int interrupted(void)
{
    rb_u16 key;
    while ((key = rb_key_poll()) != 0xffffU) {
        if ((key & 255) == 27) { return 1; }
    }
    return 0;
}

static void shared_rows(void)
{
    static const char *const states[] = {
        "", RB_RS_WZ_RESCAN_BASE, RB_RS_WZ_RESCAN_SAME, RB_RS_WZ_RESCAN_CHANGED,
        RB_RS_WZ_RESCAN_INVALID, RB_RS_WZ_RESCAN_TYPE, RB_RS_WZ_RESCAN_EXTENT, RB_RS_WZ_RESCAN_TABLE
    };
    rb_u16 i;
    for (i = 0; i < 2; ++i) {
        rb_u16 row = 21 + i, status = result.shared[i].status;
        const rb_shared_header *h = &result.shared[i].current;
        if (!status) { continue; }
        text(20, 4, RB_RS_WZ_RESCAN_HEADERS, CYAN);
        text(row, 4, i ? "L3" : "L1", BRIGHT);
        if (status <= RB_SHARED_INVALID) {
            if (h->bits == 16 || h->bits == 32) {
                number(row, 11, h->bits, 0, BRIGHT);
                number(row, 18, h->serial, 8, BRIGHT);
            } else { text(row, 11, h->bits ? "?" : "-", GOLD); }
            number(row, 30, h->boot_crc, 8, BRIGHT);
        }
        text(row, 42, states[status], status > RB_SHARED_MATCH ? GOLD : NORMAL);
    }
}

static void stopped(void)
{
    static const char *const reasons[] = {
        "", RB_RS_WZ_RESCAN_DEVICE, RB_RS_WZ_RESCAN_LAYOUT, RB_RS_WZ_RESCAN_HISTORY,
        RB_RS_WZ_RESCAN_SWITCH, RB_RS_WZ_RESCAN_IO, RB_RS_WZ_RESCAN_UNSTABLE, RB_RS_WZ_RESCAN_CANCELLED
    };
    page(CHECK, RB_RS_WZ_RESCAN_RETRY);
    text(4, 4, reasons[result.status], GOLD);
    if (result.error_lba != RB_INSTALL_NO_LBA) {
        text(6, 4, "LBA", CYAN);
        number(6, 9, result.error_lba, 8, BRIGHT);
    }
    shared_rows();
    marker("RB INSTALLER RESCAN STOP");
}

rb_u16 __cdecl rb_restart_run(rb_u16 drive)
{
    rb_u16 index, key;
    const rb_shared_header *prior = 0;
    (void)drive;
    rb_video_init();
    for (;;) {
        page(CHECK, RB_RS_WZ_CANCEL);
        text(4, 4, RB_RS_WZ_HD_SCAN, BRIGHT);
        marker("RB INSTALLER RESCAN BEGIN");
        rb_installer_inspect(&result, prior, interrupted);
        if (interrupted()) {
            clear((rb_u8 *)&result, sizeof(result));
            result.status = RB_INSPECT_CANCELLED;
            result.error_lba = RB_INSTALL_NO_LBA;
        }
        if (!prior && result.status == RB_INSPECT_COMPLETE) {
            initial[0] = result.shared[0].current;
            initial[1] = result.shared[1].current;
            prior = initial;
        }
        index = 0;
        do {
            if (result.count) {
                difference(&result.entries[index], index + 1, result.count);
                shared_rows();
                marker("RB INSTALLER RESCAN ENTRY");
                if (++index == result.count) { index = 0; }
            } else { stopped(); }
            do { key = rb_console_key(); }
            while (key != 27 && key != 'R' && (key != 9 || result.count < 2));
        } while (key == 9);
        if (key == 27) { break; }
    }
    rb_video_init();
    line(RB_RS_WZ_END);
    return 0;
}
