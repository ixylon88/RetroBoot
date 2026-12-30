/* Validate the two independent approvals and their intervening history.
   No disk field selects a partition, a record address or a write address. */
#ifndef RB_INSTALLER_PAIR_H
#define RB_INSTALLER_PAIR_H
#include "installer_follow.h"

static rb_installed_reference other;
static rb_u32 approval;

#ifdef RB_HDD_STAGE
static rb_u8 views[2][512];
#endif

/* Keep the table scratch space out of the FAT reader's call chain. */
static const char *check_intent(void)
{
    rb_install_tables tables;
    rb_u8 before[512], after[512];
    const rb_u32 *digest = evidence.digest;
    const char *error = read_sector(PAIR_INTENT);
    if (error) { return error; }
    rb_install_render(tables, rb_setup_original, plan.order[0] + 1);
    rb_copy_bytes(before, live + 60, 440);
    rb_copy_bytes(before + 440, tables[0] + 440, 72);
    rb_install_render(tables, rb_setup_original, plan.order[1] + 1);
    rb_copy_bytes(after, before, 440);
    rb_copy_bytes(after + 440, tables[0] + 440, 72);
    if (!equal(saved + 440, after + 440, 72)) { return RB_RS_WZ_HD_BIND; }
#ifndef RB_HDD_STAGE
    {
        const rb_setup_target *t = &plan.targets[plan.order[0]];
        if (!fixture_code(before) && !rb_windows_mbr_known(before, t->os, t->fat.bits)) {
            return RB_RS_WZ_HD_FOREIGN;
        }
        t = &plan.targets[plan.order[1]];
        if (!equal(saved, before, 440) && !rb_windows_mbr_known(saved, t->os, t->fat.bits)) {
            return RB_RS_WZ_HD_FOREIGN;
        }
        windows = !fixture_code(saved);
    }
    active = equal(MBR + 440, after + 440, 72) ? PAIR_SECOND : PAIR_FIRST;
    if (active == PAIR_FIRST && (!equal(MBR, hdd_code, 440) || !equal(MBR + 440, before + 440, 72))) {
        return RB_RS_WZ_HD_BIND;
    }
    selected = active;
    if (equal(MBR, hdd_code, 440))
#endif
    {
        /* Once published, F7's raw FAT reads are historical. The sealed
           approval binds them. Recheck stable boot files on every start. */
        digest = (const rb_u32 *)(live + 52);
    }
    switch_record(expected, before, after, &info, &observed, digest);
    if (!equal(expected, live, 512)) { return RB_RS_WZ_SWITCH_BAD; }
#ifdef RB_HDD_STAGE
    rb_copy_bytes(views[0], hdd_code, 440);
    rb_copy_bytes(views[1], hdd_code, 440);
    rb_copy_bytes(views[0] + 440, before + 440, 72);
    rb_copy_bytes(views[1] + 440, after + 440, 72);
    active = pair_view(MBR, views[0], views[1]);
    if (active == PAIR_INVALID) { return RB_RS_WZ_HD_BIND; }
#endif
    return 0;
}

static const char *check_approvals(int first)
{
    const rb_setup_target *t = &plan.targets[plan.order[1]];
    rb_follow_mbr mbr;
    rb_u32 media, crc;
    rb_u16 i;
    const char *error = recheck(RB_INSTALL_READY, &reviewed);
    if (!error) { error = check_intent(); }
    if (error) { return error; }
    follow_bind(&mbr, saved, live + 60);
    for (i = 0; i < 2; ++i) {
        /* The two F4 receipts retain the identical F7 body. */
        second_record(expected, live, t, i);
        error = read_sector(PAIR_INTENT + 1 + i);
        if (error) { return error; }
        if (!equal(expected, live, 512)) { return RB_RS_WZ_FOLLOW_NEED; }
    }
    media = rb_crc32(expected, 508);
    error = inspect_target(RB_INSTALL_READY, 1);
    if (error) { return error; }
    for (i = 0; i < FOLLOW_DONE; ++i) {
        error = read_sector(PAIR_RUN + i);
        if (error) { return error; }
        crc = follow_expected(expected, live, 1, i, media, &mbr, t->start, &observed);
        if (!equal(expected, live, 512)) { return RB_RS_WZ_PAIR_NEED; }
    }
    if (first) { other = evidence; approval = crc; }
    if (approval != crc || !equal((const rb_u8 *)&other, (const rb_u8 *)&evidence, sizeof(other))) {
        return RB_RS_IP_CHANGED;
    }
    return 0;
}
#endif
