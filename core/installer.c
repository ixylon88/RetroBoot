/* Separate confirmations for draft, plan, first target and media handoff. */
#include "installer_prepare.h"
#include "fat_image.h"
#include "ide_pair.h"
#include "installer_screen.h"

static int enrolled;
static int attempted;

static void inventory(rb_u16 edit, const char *message)
{
    rb_u16 i, j, row;
    int choosing = edit < RB_SETUP_SLOTS;
    page(SLOTS, choosing ? RB_RS_WZ_EDIT : RB_RS_WZ_KEYS);
    identity();
    bar(6, 3, 74, BAR);
    text(6, 5, RB_RS_WZ_COLUMNS, BAR);
    for (i = 0; i < RB_SETUP_SLOTS; ++i) {
        const rb_setup_target *t = &plan.targets[i];
        row = 8 + 2 * i;
        text(row, 3, edit == i ? ">" : " ", GOLD);
        slot(row, 5, i, edit == i ? GOLD : BRIGHT);
        text(row, 13, t->fat.bits == 16 ? "FAT16" : "FAT32", NORMAL);
        number(row, 23, (t->end - t->start + 1) / 2048UL, 0, NORMAL);
        if (t->occupied != RB_INSTALL_NO_LBA) {
            text(row, 33, RB_RS_WZ_LOCKED, GOLD);
            text(row, 56, "LBA", NORMAL);
            number(row, 60, t->occupied, 8, GOLD);
        } else if (t->os == RB_INSTALL_UNASSIGNED) {
            text(row, 33, RB_RS_WZ_NONE, NORMAL);
        } else {
            text(row, 33, RB_INSTALL_NAME(i, t->os), BRIGHT);
            for (j = 0; j < plan.count; ++j) {
                if (plan.order[j] == i) { number(row, 62, j + 1, 0, GREEN); }
            }
        }
    }
    rb_video_fill(14 * 80 + 3, 74, 0x19c4);
    text(15, 5, RB_RS_WZ_EXTENDED, CYAN);
    if (choosing) {
        slot(17, 5, edit, GOLD);
        text(17, 10, RB_RS_WZ_CHOOSE, BRIGHT);
        for (i = 0; i < RB_INSTALL_UNASSIGNED; ++i) {
#if RB_INSTALL_MENU_SIZE > 3
            row = 19 + i / 3;
            number(row, 5 + 24 * (i % 3), i + 1, 0, GOLD);
            text(row, 8 + 24 * (i % 3), rb_install_systems[i], BRIGHT);
#else
            number(19, 5 + 24 * i, i + 1, 0, GOLD);
            text(19, 8 + 24 * i, rb_install_systems[i], BRIGHT);
#endif
        }
    } else {
        text(17, 5, RB_RS_WZ_ORDER, BRIGHT);
        text(19, 5, RB_RS_WZ_LIMIT, NORMAL);
        text(20, 5, RB_RS_WZ_RAM, NORMAL);
    }
    if (message) { text(22, 4, message, GOLD); }
    marker(choosing ? "RB INSTALLER CHOOSE" : "RB INSTALLER SLOTS");
}

static void changes(rb_u16 step)
{
    rb_install_tables before, after;
    rb_u16 t, b, row = 13;
    rb_setup_view(&plan, step - 1, before);
    rb_setup_view(&plan, step, after);
    bar(11, 3, 74, BAR);
    text(11, 5, RB_RS_WZ_BYTES, BAR);
    for (t = 0; t < RB_INSTALL_TABLES; ++t) {
        for (b = 0; b < 512; ++b) {
            if (before[t][b] == after[t][b]) { continue; }
            if (t) {
                text(row, 5, "L", BRIGHT);
                number(row, 6, t, 0, BRIGHT);
            } else { slot(row, 5, (b - 446) / 16, BRIGHT); }
            number(row, 15, rb_install_table_lba(t), 8, NORMAL);
            number(row, 34, b, 4, NORMAL);
            number(row, 47, before[t][b], 2, NORMAL);
            text(row, 55, "->", CYAN);
            number(row, 61, after[t][b], 2, GOLD);
            ++row;
        }
    }
    if (row == 13) { text(13, 5, RB_RS_WZ_SAME, NORMAL); }
}

static void partition_range(const rb_setup_target *t)
{
    text(6, 4, RB_RS_WZ_PART, NORMAL);
    text(7, 4, RB_RS_WZ_METADATA, NORMAL);
    number(6, 36, t->start, 8, BRIGHT);
    number(7, 36, t->start, 8, BRIGHT);
    text(6, 47, "-", CYAN); text(7, 47, "-", CYAN);
    number(6, 49, t->end, 8, BRIGHT);
    number(7, 49, rb_fat_metadata_last(&t->fat), 8, BRIGHT);
}

static void review(rb_u16 step)
{
    int restore = step > plan.count;
    rb_u16 index = plan.order[(restore ? plan.count : step) - 1];
    const rb_setup_target *t = &plan.targets[index];
    page(REVIEW, restore ? RB_RS_WZ_FINAL_KEYS : RB_RS_WZ_NEXT);
    number(4, 4, step, 0, CYAN);
    text(4, 6, "/", NORMAL);
    number(4, 8, plan.count + 1, 0, CYAN);
    text(4, 13, restore ? RB_RS_WZ_RESTORE : RB_INSTALL_NAME(index, t->os), BRIGHT);
    slot(4, 52, index, GOLD);
    text(4, 58, t->fat.bits == 16 ? "FAT16" : "FAT32", NORMAL);
    if (restore) {
        text(6, 4, RB_RS_WZ_SHARES, BRIGHT);
        text(7, 4, RB_RS_WZ_LAST, NORMAL);
    } else {
        partition_range(t);
        text(9, 4, RB_RS_WZ_ISOLATE, GOLD);
    }
    changes(step);
    text(21, 4, step == 1 ? RB_RS_WZ_OBSERVED : RB_RS_WZ_PROJECTED, CYAN);
    text(22, 4, RB_RS_WZ_RAM, NORMAL);
    marker(restore ? "RB INSTALLER RESTORE" : "RB INSTALLER REVIEW");
}

static int show_progress(rb_u16 step, rb_u32 done, rb_u32 total, int preparing)
{
    rb_u16 row = 10 + step * 2, percent = (rb_u16)(done * 100 / total);
    if (!done) {
        bar(7, 4, 72, NORMAL);
        text(7, 4, plan.single ? RB_RS_WZ_MEDIA_CHECK :
             (preparing ? RB_RS_WZ_PREP_CHECK : RB_RS_WZ_CHECKING), BRIGHT);
        marker("RB INSTALLER SPAN");
    }
    bar(row, 37, 30, NORMAL);
    bar(row, 37, (rb_u16)(done * 30 / total), BAR);
    number(row, percent < 10 ? 71 : (percent < 100 ? 70 : 69), percent, 0, done == total ? GREEN : CYAN);
    text(row, 72, "%", NORMAL);
    if (done == total && (preparing || step + 1 == plan.count)) {
        key_bar("");
        bar(7, 4, 72, NORMAL);
        text(7, 4, plan.single ? RB_RS_WZ_MEDIA_WRITE :
             (preparing ? RB_RS_WZ_PREP_WRITE : RB_RS_WZ_RECHECK), BRIGHT);
        marker("RB INSTALLER RECHECK");
    }
    return (rb_key_poll() & 255) != 27;
}

static int progress(rb_u16 step, rb_u32 done, rb_u32 total)
{
    return show_progress(step, done, total, 0);
}

static int prepare_progress(rb_u16 step, rb_u32 done, rb_u32 total)
{
    return show_progress(step, done, total, 1);
}

static rb_u16 result(const char *error, int full)
{
    rb_u16 key;
    page(CHECK, error ? RB_RS_WZ_RETRY : (full ? RB_RS_WZ_DONE_KEYS : RB_RS_WZ_PAIR_KEYS));
    if (error) {
        text(7, 4, attempted ? RB_RS_WZ_DRAFT_STOP : RB_RS_WZ_STOP, GOLD);
        text(9, 4, error, BRIGHT);
        if (plan.error_lba != RB_INSTALL_NO_LBA) {
            text(11, 4, "LBA", NORMAL); number(11, 9, plan.error_lba, 8, GOLD);
        }
        if (full) {
            text(16, 4, RB_RS_WZ_IDE_DISKS, CYAN);
            text(18, 4, RB_RS_WZ_IDE_CD, CYAN);
        }
        if (plan.single) { text(20, 4, RB_RS_WZ_RESTART_HINT, CYAN); }
        marker("RB INSTALLER BLOCKED");
    } else {
        identity();
        text(7, 4, full ? RB_RS_WZ_PAIR_DONE : RB_RS_WZ_DONE, GREEN);
        sequence();
        text(17, 4, full ? RB_RS_WZ_MATCHED : RB_RS_WZ_LIMIT, NORMAL);
        text(19, 4, RB_RS_WZ_RAM, NORMAL);
        text(21, 4, full ? RB_RS_WZ_SCOPE : RB_RS_WZ_BACKUP, GOLD);
        marker(full ? "RB INSTALLER PAIR VERIFIED" : "RB INSTALLER VERIFIED");
    }
    do {
        key = rb_console_key();
        if (!error && (key == 'S' || (!full && key == 'B'))) { return key; }
    } while (key != 27 && key != (error ? 'R' : 13));
    return key;
}

enum { DRAFT, PLAN, PREPARE, HANDOFF };

static int confirm_save(int action)
{
    static const char *const prompts[] = {"RB INSTALLER DRAFT CONFIRM", "RB INSTALLER PLAN CONFIRM",
                                         "RB INSTALLER PREP CONFIRM", "RB INSTALLER MEDIA CONFIRM"};
    static const char *const hints[] = {RB_RS_WZ_DRAFT_CONFIRM, RB_RS_WZ_PLAN_CONFIRM,
                                        RB_RS_WZ_PREP_CONFIRM, RB_RS_WZ_MEDIA_CONFIRM};
    static const char *const keys[] = {RB_RS_WZ_DRAFT_READY, RB_RS_WZ_PLAN_READY,
                                       RB_RS_WZ_PREP_READY, RB_RS_WZ_MEDIA_READY};
    static const char *const events[] = {"RB INSTALLER DRAFT READY", "RB INSTALLER PLAN READY",
                                        "RB INSTALLER PREP READY", "RB INSTALLER MEDIA READY"};
    return confirm_id(prompts[action], hints[action], keys[action], events[action]);
}

static int review_first(const rb_preparation *r)
{
    rb_u16 index = plan.order[0];
    const rb_setup_target *t = &plan.targets[index];
    int held = r->phase == RB_INSTALL_RECOVERY;
    int handoff = r->phase == RB_INSTALL_PREPARED;
    page(CHECK, "");
    mode(RB_RS_WZ_DRAFT_TITLEBAR);
    text(4, 4, handoff ? RB_RS_WZ_MEDIA_TITLE : (held ? RB_RS_WZ_PREP_RESUME : RB_RS_WZ_PREP_TITLE), GOLD);
    slot(4, 47, index, BRIGHT);
    text(4, 51, RB_INSTALL_NAME(index, t->os), BRIGHT);
    text(4, 70, t->fat.bits == 16 ? "FAT16" : "FAT32", GOLD);
    text(5, 4, RB_RS_WZ_ISOLATE, CYAN);
    partition_range(t);
    text(8, 4, RB_RS_WZ_PREP_COUNT, NORMAL);
    number(8, 36, r->done, 0, BRIGHT); text(8, 39, "/", CYAN); number(8, 41, r->total, 0, BRIGHT);
    text(9, 4, "L2", CYAN);
    if (!held) {
        text(9, 8, "RBSTATE.A", BRIGHT); number(9, 19, rb_draft_state_lba(0), 8, NORMAL);
        text(9, 30, handoff ? "3 -> 5" : "1 -> 3", GOLD);
    }
    if (handoff) {
        text(12, 4, RB_RS_WZ_MEDIA_LIMIT, BRIGHT);
        text(14, 4, RB_RS_WZ_MEDIA_STOP, GOLD);
        return confirm_save(HANDOFF);
    }
    text(9, 40, "RBSTATE.B", BRIGHT); number(9, 51, rb_draft_state_lba(1), 8, NORMAL);
    text(9, 62, "2 -> 4", GOLD);
    changes(1);
    return confirm_save(PREPARE);
}

static rb_u16 media_page(rb_u16 phase)
{
    int pending = phase == RB_INSTALL_MEDIA_HANDOFF;
    int offer = !pending && plan.single;
    rb_u16 key;
    page(CHECK, offer ? RB_RS_WZ_MEDIA_KEYS : RB_RS_WZ_PREP_EXIT);
    identity();
    sequence();
    text(7, 4, pending ? RB_RS_WZ_MEDIA_PENDING : RB_RS_WZ_PREP_DONE, GREEN);
    text(10, 40, RB_RS_WZ_PREP_FIRST, CYAN);
    if (!plan.single) {
        text(17, 4, RB_RS_WZ_PREP_STOP, GOLD);
        text(19, 4, RB_RS_WZ_MEDIA_RESTART, BRIGHT);
    } else if (pending) {
        text(16, 4, RB_RS_WZ_MEDIA_BOOT, BRIGHT);
        text(18, 4, RB_RS_WZ_MEDIA_FLOPPY, NORMAL);
        text(20, 4, RB_RS_WZ_MEDIA_STOP, GOLD);
        text(22, 4, RB_RS_WZ_MEDIA_VOL, CYAN);
        number(22, 55, rb_install_disk_id ^ plan.targets[plan.order[0]].start, 8, BRIGHT);
    } else {
        text(17, 4, RB_RS_WZ_MEDIA_LIMIT, BRIGHT);
        text(19, 4, RB_RS_WZ_MEDIA_STOP, GOLD);
    }
    marker(pending ? "RB INSTALLER MEDIA HANDOFF" :
           (offer ? "RB INSTALLER MEDIA OFFER" : "RB INSTALLER PREPARED"));
    do { key = rb_console_key(); } while (key != 27 && !(offer && key == 'H'));
    return key;
}

static rb_u16 planned_page(int resumed, rb_u16 phase)
{
    rb_preparation r;
    rb_u16 key;
    const char *error;
    if (phase == RB_INSTALL_SETUP || phase == RB_INSTALL_VERIFY || phase == RB_INSTALL_READY) {
        page(CHECK, RB_RS_WZ_PREP_EXIT);
        identity();
        text(7, 4, phase == RB_INSTALL_SETUP ? RB_RS_WZ_RESTART_PENDING :
                   phase == RB_INSTALL_VERIFY ? RB_RS_WZ_TRIAL_PENDING : RB_RS_WZ_TRIAL_RECORDED, GOLD);
        sequence();
        text(18, 4, RB_RS_WZ_MEDIA_RESTART, NORMAL);
        text(20, 4, phase == RB_INSTALL_SETUP ? RB_RS_WZ_RESTART_HINT : RB_RS_WZ_TRIAL_HINT, CYAN);
        marker("RB INSTALLER RESTART PENDING");
        while (rb_console_key() != 27) {}
        return 27;
    }
    r.phase = phase;
    if (phase != RB_INSTALL_PLANNED) {
        error = rb_prepare_inspect(&plan, &r);
        if (error) { return result(error, 0); }
    }
    for (;;) {
        if (r.phase == RB_INSTALL_PREPARED || r.phase == RB_INSTALL_MEDIA_HANDOFF) {
            key = media_page(r.phase);
        } else {
            page(CHECK, phase == RB_INSTALL_RECOVERY ? RB_RS_WZ_PREP_KEYS : RB_RS_WZ_PLAN_EXIT);
            identity();
            sequence();
            text(10, 40, RB_RS_WZ_PLAN_FIRST, CYAN);
            text(18, 4, RB_RS_WZ_PLAN_LIMIT, NORMAL);
            text(20, 4, RB_RS_WZ_PLAN_VERIFY, GOLD);
            if (phase == RB_INSTALL_RECOVERY) {
                text(7, 4, RB_RS_WZ_PREP_HOLD, GOLD);
                marker("RB INSTALLER PREP HOLD");
            } else {
                text(7, 4, resumed ? RB_RS_WZ_PLAN_FOUND : RB_RS_WZ_PLAN_SAVED, GREEN);
                marker(resumed ? "RB INSTALLER PLAN FOUND" : "RB INSTALLER PLAN SAVED");
            }
            do { key = rb_console_key(); } while (key != 27 && key != 'F');
        }
        if (key == 27) { return key; }
        attempted = 0;
        page(CHECK, "");
        text(9, 4, RB_RS_WZ_DRAFT_SCAN, BRIGHT);
        error = rb_prepare_inspect(&plan, &r);
        if (error) { return result(error, 0); }
        if (!review_first(&r)) { continue; }
        page(CHECK, RB_RS_WZ_CANCEL);
        mode(plan.single ? RB_RS_WZ_MEDIA_MODE : RB_RS_WZ_PREP_MODE);
        identity();
        sequence();
        text(7, 4, plan.single ? RB_RS_WZ_MEDIA_CHECK : RB_RS_WZ_IDENTIFY, BRIGHT);
        marker(plan.single ? "RB INSTALLER MEDIA CHECK" : "RB INSTALLER PREP CHECK");
        attempted = 1;
        error = key == 'H' ? rb_prepare_handoff(&plan, &r, prepare_progress) :
                            rb_prepare_first(&plan, &r, prepare_progress);
        if (error) { return result(error, 0); }
        r.phase = key == 'H' ? RB_INSTALL_MEDIA_HANDOFF : RB_INSTALL_PREPARED;
    }
}

static void draft_sequence(void)
{
    static const char digits[] = "0123456789ABCDEF";
    char value[19];
    rb_u8 id[8];
    rb_u16 i, n, row;
    rb_u32 revision;
    sequence();
    value[0] = '0'; value[1] = 'x'; value[18] = 0;
    for (i = 0; i < plan.count; ++i) {
        row = 10 + i * 2;
        revision = rb_draft_identity(i, id);
        for (n = 0; n < 8; ++n) {
            value[16 - 2 * n] = digits[id[n] >> 4];
            value[17 - 2 * n] = digits[id[n] & 15];
        }
        text(row, 39, "ID", CYAN);
        text(row, 42, value, BRIGHT);
        text(row, 62, RB_RS_WZ_DRAFT_REV, CYAN);
        number(row, 67, revision, 0, BRIGHT);
    }
}

static int review_save(const rb_draft_review *r, int planning)
{
    page(CHECK, "");
    mode(RB_RS_WZ_DRAFT_TITLEBAR);
    identity();
    text(6, 4, planning ? RB_RS_WZ_PLAN_TITLE : RB_RS_WZ_DRAFT_TITLE, GOLD);
    text(8, 4, planning ? "L2  RBSTATE.B" : (r->file ? "L2  RBCFG.B" : "L2  RBCFG.A"), BRIGHT);
    text(8, 18, "LBA", NORMAL);
    number(8, 22, r->lba, 8, BRIGHT);
    text(8, 36, RB_RS_WZ_DRAFT_SIZE, NORMAL);
    draft_sequence();
    text(16, 4, RB_RS_WZ_DRAFT_GEN, NORMAL);
    number(16, 16, r->previous, 0, BRIGHT);
    text(16, 28, "->", CYAN);
    number(16, 32, r->generation, 0, GOLD);
    text(18, 4, planning ? RB_RS_WZ_PLAN_LIMIT : RB_RS_WZ_DRAFT_LIMIT, NORMAL);
    if (confirm_save(planning ? PLAN : DRAFT)) { return 1; }
    rb_draft_cancel();
    return 0;
}

static rb_u16 save_draft(void)
{
    rb_draft_review review;
    const char *error;
    rb_u16 key;
    page(CHECK, "");
    text(9, 4, RB_RS_WZ_DRAFT_SCAN, BRIGHT);
    error = enrolled ? rb_draft_prepare(&plan, &review) : RB_RS_WZ_PROFILE;
    if (error) { return result(error, 1); }
    if (!review.unchanged) {
        if (!review_save(&review, 0)) { return 13; }
        page(CHECK, "");
        mode(RB_RS_WZ_DRAFT_WRITE);
        text(9, 4, RB_RS_WZ_DRAFT_SAVING, BRIGHT);
        attempted = 1;
        error = rb_draft_commit(&plan, 0);
        if (error) { return result(error, 0); }
    }
    page(CHECK, RB_RS_WZ_DRAFT_KEYS);
    identity();
    text(7, 4, review.unchanged ? RB_RS_WZ_DRAFT_SAME : RB_RS_WZ_DRAFT_SAVED, GREEN);
    draft_sequence();
    text(18, 4, RB_RS_WZ_DRAFT_LIMIT, NORMAL);
    text(20, 4, RB_RS_WZ_PLAN_OFFER, CYAN);
    marker(review.unchanged ? "RB INSTALLER DRAFT SAME" : "RB INSTALLER DRAFT SAVED");
    do { key = rb_console_key(); } while (key != 27 && key != 13 && key != 'P');
    if (key != 'P') { return key; }

    attempted = 0;
    page(CHECK, "");
    text(9, 4, RB_RS_WZ_DRAFT_SCAN, BRIGHT);
    error = rb_draft_prepare_plan(&plan, &review);
    if (error) { return result(error, 1); }
    if (!review_save(&review, 1)) { return 13; }
    page(CHECK, RB_RS_WZ_CANCEL);
    mode(RB_RS_WZ_DRAFT_WRITE);
    identity();
    text(7, 4, RB_RS_WZ_IDENTIFY, BRIGHT);
    draft_sequence();
    text(18, 4, RB_RS_WZ_PLAN_TITLE, GOLD);
    marker("RB INSTALLER PLAN CHECK");
    attempted = 1;
    error = rb_draft_commit(&plan, progress);
    return error ? result(error, 1) : planned_page(0, RB_INSTALL_PLANNED);
}

static rb_u16 rescan(int verify)
{
    const char *error;
    rb_u16 key;
    rb_u16 phase = 0;
    attempted = 0;
    plan.single = 0;
    page(verify ? CHECK : SLOTS, "");
    text(9, 4, RB_RS_WZ_SCAN, BRIGHT);
    error = rb_setup_scan(&plan, verify);
    if (!error && !verify) {
        if (enrolled) { error = rb_draft_resume(&plan, &phase); }
        if (error) { return result(error, !plan.single); }
        return phase ? planned_page(1, phase) : 0;
    }
    key = result(error, 0);
    if (key == 'S') { return save_draft(); }
    if (key != 'B') { return key; }

    page(CHECK, RB_RS_WZ_CANCEL);
    identity();
    text(7, 4, RB_RS_WZ_IDENTIFY, BRIGHT);
    sequence();
    text(17, 4, RB_RS_WZ_SCOPE, NORMAL);
    text(19, 4, RB_RS_WZ_RAM, NORMAL);
    marker("RB INSTALLER PAIR");
    error = enrolled ? rb_setup_check_pair(&plan, progress) : RB_RS_WZ_PROFILE;
    key = result(error, 1);
    return key == 'S' ? save_draft() : key;
}

static rb_u16 review_sequence(void)
{
    rb_u16 step = 1, key;
    for (;;) {
        review(step);
        key = rb_console_key();
        if (key == 27) { return 13; } /* Resume editing. */
        if (key == 8 && step > 1) { --step; }
        if (key == 13 && step <= plan.count) { ++step; }
        if (key == 'R' && step > plan.count) { return rescan(1); }
    }
}

static rb_u16 edit_sequence(void)
{
    const char *message = 0;
    rb_u16 key, edit = RB_SETUP_SLOTS;
    for (;;) {
        inventory(edit, message);
        message = 0;
        key = rb_console_key();
        if (edit < RB_SETUP_SLOTS) {
            if (key == 27) { edit = RB_SETUP_SLOTS; }
            else if (key >= '0' && key <= '0' + RB_INSTALL_UNASSIGNED) {
                message = rb_setup_assign(&plan, edit, key == '0' ? RB_INSTALL_UNASSIGNED : key - '1');
                if (!message) { edit = RB_SETUP_SLOTS; }
            }
        } else if (key == 'L') {
            const char *error;
            if (plan.count) { message = RB_RS_WZ_DRAFT_BUSY; continue; }
            page(SLOTS, "");
            text(9, 4, RB_RS_WZ_DRAFT_SCAN, BRIGHT);
            attempted = 0;
            error = enrolled ? rb_draft_load(&plan, &message) : RB_RS_WZ_PROFILE;
            if (error) { return result(error, 1); }
        } else if (key >= '1' && key <= '3') {
            edit = key - '1';
            if (plan.targets[edit].occupied != RB_INSTALL_NO_LBA) {
                edit = RB_SETUP_SLOTS;
                message = RB_RS_WZ_OCCUPIED;
            }
        } else if (key == 13) {
            if (!plan.count) { message = RB_RS_WZ_EMPTY; continue; }
            key = review_sequence();
            if (key != 13) { return key; }
        } else if (key == 27) { return key; }
    }
}

rb_u16 __cdecl rb_installer_run(rb_u16 drive)
{
    rb_u16 key;
    enrolled = rb_ide_load_pair(drive) == 1;
    rb_video_init();
    do {
        key = rescan(0);
        if (!key) { key = edit_sequence(); }
    } while (key == 'R');
    rb_video_init();
    line(RB_RS_WZ_END);
    return 0;
}
