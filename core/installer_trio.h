/* Rebuild the two switches and all receipts from the approved installation
   order. No recorded partition number or address is used as a destination. */
#ifndef RB_INSTALLER_TRIO_H
#define RB_INSTALLER_TRIO_H
#include "installer_follow.h"
#include "installer_menu.h"

static rb_installed_reference others[2];
static rb_u32 approval;
#ifdef RB_HDD_STAGE
static rb_u8 views[3][512];
#endif

#ifndef RB_HDD_OBSERVER
/* Deployment uses expected itself for both baseline snapshots. */
static void txn_header(rb_u32 sequence, rb_u16 phase, const rb_u8 *before, const rb_u8 *after)
{
    rb_u32 crc[2];
    crc[0] = rb_crc32(before, 512);
    crc[1] = rb_crc32(after, 512);
    clear(expected, 512);
    rb_copy_bytes(expected, txn_template, 64);
    rb_copy_bytes(expected + 16, (const rb_u8 *)&sequence, 4);
    expected[36] = (rb_u8)phase;
    rb_copy_bytes(expected + 64, (const rb_u8 *)crc, 8);
    crc[0] = rb_crc32(expected, 508);
    rb_copy_bytes(expected + 508, (const rb_u8 *)crc, 4);
}
#endif

/* Separate table scratch from FAT inspection. F1 preserves the exact
   post-setup code for position two. RBSTART preserves it for position three. */
static const char *check_move(rb_u16 step, rb_u32 *history, rb_follow_mbr *mbr)
{
    rb_install_tables tables;
    rb_u8 before[512], after[512];
    const rb_u32 *digest = (const rb_u32 *)(live + 52);
    const char *error = read_sector(step == 1 ? PAIR_INTENT : TRIO_INTENT);
    if (error) { return error; }
    rb_install_render(tables, rb_setup_original, plan.order[step - 1] + 1);
    rb_copy_bytes(before, live + 60, 440);
    rb_copy_bytes(before + 440, tables[0] + 440, 72);
    rb_install_render(tables, rb_setup_original, plan.order[step] + 1);
    rb_copy_bytes(after, before, 440);
    rb_copy_bytes(after + 440, tables[0] + 440, 72);
#ifndef RB_HDD_STAGE
    /* Published digests are historical. Guest access dates can change. */
    if (!equal(MBR, hdd_code, 440)) { digest = evidence.digest; }
#endif
    switch_build(expected, before, after, &info, &observed, digest, step == 1 ? 0 : history);
    if (!equal(expected, live, 512)) { return RB_RS_WZ_TRIO_NEED; }
    if (step == 1 && APPROVED_COUNT == 3) {
        history[0] = rb_crc32(expected, 508);
        error = read_sector(TRIO_INTENT);
        if (error) { return error; }
        rb_copy_bytes(after, live + 60, 440);
    } else {
        if ((APPROVED_COUNT == 3 && mbr->current != rb_crc32(before, 512))
                || !equal(after + 440, saved + 440, 72)) {
            return RB_RS_WZ_HD_BIND;
        }
        rb_copy_bytes(after, saved, 440);
    }
    follow_bind(mbr, after, before);
#ifdef RB_HDD_STAGE
    rb_copy_bytes(views[step - 1], hdd_code, 440);
    rb_copy_bytes(views[step - 1] + 440, before + 440, 72);
    rb_copy_bytes(views[step], hdd_code, 440);
    rb_copy_bytes(views[step] + 440, after + 440, 72);
#else
    {
        const rb_setup_target *t = &plan.targets[plan.order[0]];
        if (step == 1 && !fixture_code(before) && !rb_windows_mbr_known(before, t->os, t->fat.bits)) {
            return RB_RS_WZ_HD_FOREIGN;
        }
        t = &plan.targets[plan.order[step]];
        if (!equal(after, before, 440) && !rb_windows_mbr_known(after, t->os, t->fat.bits)) {
            return RB_RS_WZ_HD_FOREIGN;
        }
    }
#endif
    return 0;
}

static const char *check_media(rb_u16 step, const rb_setup_target *t)
{
    rb_u8 intent[512];
    rb_u16 i;
    const char *error;
    rb_copy_bytes(intent, expected, 512);
    for (i = 0; i < 2; ++i) {
        if (step == 1) { second_record(expected, intent, t, i); }
        else { third_record(expected, intent, t, i); }
        error = read_sector((step == 1 ? PAIR_INTENT : TRIO_INTENT) + 1 + i);
        if (error) { return error; }
        if (!equal(live, expected, 512)) { return RB_RS_WZ_TRIO_NEED; }
    }
    return 0;
}

static const char *check_approvals(int first, rb_approval_reader source)
{
    rb_follow_mbr mbr;
    rb_u32 history[2], media, crc = 0;
    rb_u16 step, i;
    const char *error = source(0);
#ifndef RB_HDD_STAGE
    if (!equal(saved + 440, MBR + 440, 72)) { return RB_RS_WZ_HD_BIND; }
    windows = !fixture_code(saved);
    active = selected = 2;
#endif
#ifdef RB_RESCAN
    if (error) { return error; } /* A single entry has no switch record. */
#endif
    for (step = 1; step <= APPROVED_COUNT - 1; ++step) {
        const rb_setup_target *t = &plan.targets[plan.order[step]];
        rb_installed_reference *reference = &others[step - 1];
        if (!error) { error = check_move(step, history, &mbr); }
        if (!error) { error = check_media(step, t); }
        if (error) { return error; }
        media = rb_crc32(expected, 508);
        error = source(step);
        if (error) { return error; }
        for (i = 0; i < FOLLOW_DONE; ++i) {
            error = read_sector((step == 1 ? PAIR_RUN : TRIO_RUN) + i);
            if (error) { return error; }
            crc = follow_expected(expected, live, step, i, media, &mbr, t->start, &observed);
            if (!equal(live, expected, 512)) { return RB_RS_WZ_TRIO_NEED; }
        }
        if (first) { *reference = evidence; }
        if (!equal((const rb_u8 *)reference, (const rb_u8 *)&evidence, sizeof(evidence))) {
            return RB_RS_IP_CHANGED;
        }
        history[1] = crc;
    }
    if (first) { approval = crc; }
    return approval == crc ? 0 : RB_RS_IP_CHANGED;
}
#endif
