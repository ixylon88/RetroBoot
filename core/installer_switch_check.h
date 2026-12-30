/* CD switch and second preparation share the same reconstruction of
   the two views, first-system proof and verified single-sector writes. */
#ifndef RB_INSTALLER_SWITCH_CHECK_H
#define RB_INSTALLER_SWITCH_CHECK_H
#include "installer_first.h"
#include "installer_mbr.h"
#include "installer_transition.h"
#ifdef RB_SETUP_FAT3
#include "setup_fat3.h"
#elif defined(RB_SETUP_RUN3)
#include "setup_run3.h"
#elif defined(RB_SETUP_THIRD)
#include "setup_third.h"
#elif defined(RB_SETUP_FOLLOW)
#include "setup_follow.h"
#elif defined(RB_SETUP_SECOND)
#include "setup_target.h"
#else
#include "setup_switch.h"
#endif
#include "installer_unused.h"

#define MBR (plan.base.tables[0])
static rb_u8 intent[512], next_mbr[512];

static const char *read_both(rb_u32 lba, rb_u8 *sector)
{
    rb_u8 physical[512];
    plan.error_lba = lba;
    if (rb_disk_read(lba, sector, 0) || rb_ata_copy_read(0, lba, physical)) { return RB_RS_FP_IO; }
    return equal(sector, physical, 512) ? 0 : RB_RS_IP_CHANGED;
}

static const char *verify(rb_u32 lba, const rb_u8 *expected)
{
    rb_u8 sector[512];
    const char *error = read_both(lba, sector);
    if (error) { return error; }
    return equal(sector, expected, 512) ? 0 : RB_RS_IP_CHANGED;
}

static int classify(const rb_u8 *journal, const rb_trial_info *info)
{
    rb_install_tables view;
    rb_u8 before[512];
#ifdef RB_SETUP_FOLLOW
    const rb_u8 *code = journal + 60;
#else
    const rb_u8 *code = MBR;
#endif
    rb_install_render(view, rb_setup_original, plan.order[0] + 1);
    rb_copy_bytes(before, code, 440);
    rb_copy_bytes(before + 440, view[0] + 440, 72);
    rb_install_render(view, rb_setup_original, plan.order[1] + 1);
    rb_copy_bytes(next_mbr, code, 440);
    rb_copy_bytes(next_mbr + 440, view[0] + 440, 72);
    switch_record(intent, before, next_mbr, info, &observed, evidence.digest);
#ifdef RB_SETUP_FOLLOW
    /* Only a completed switch qualifies. Setup may have replaced the
       bootstrap. Never let it redefine the two original F7 views. */
    if (!equal(journal, intent, 512)) { return SWITCH_INVALID; }
#ifdef RB_SETUP_THIRD
    /* F1 validates the complete live sector against its own journal
       after proving the second approval against this reconstructed MBR. */
    rb_copy_bytes(next_mbr, MBR, 440);
#else
    if (!equal(MBR + 440, next_mbr + 440, 72)) { return SWITCH_INVALID; }
#endif
    return SWITCH_DONE;
#else
    return switch_status(MBR, journal, intent, before, next_mbr);
#endif
}

static const char *open_switch(rb_u16 drive, rb_u8 *journal, int *status)
{
    rb_trial_info info;
    rb_u16 phase;
    const rb_setup_target *t;
    const char *error;
    plan.error_lba = RB_INSTALL_NO_LBA;
    if (rb_ide_load_pair(drive) != 1) { return RB_RS_WZ_PROFILE; }
    if (!rb_setup_single_disk()) { return RB_RS_WZ_MEDIA_DISKS; }
    error = rb_setup_scan(&plan, 0);
    if (!error) { error = rb_draft_resume(&plan, &phase); }
    if (error) { return error; }
#ifdef RB_SETUP_THIRD
    if (!plan.single || plan.count != 3 || phase != RB_INSTALL_READY) { return RB_RS_WZ_THIRD_NEED; }
#else
    if (!plan.single || plan.count < 2 || phase != RB_INSTALL_READY) { return RB_RS_WZ_SWITCH_NEED; }
#endif
    error = inspect(RB_INSTALL_READY);
    if (error) { return error; }
    rb_trial_get(&info);
    if (!info.staged || info.vbr_crc != observed.boot_crc) { return RB_RS_WZ_TRIAL_CRC; }
    t = &plan.targets[plan.order[0]];
#ifndef RB_SETUP_FOLLOW
    plan.error_lba = 0;
    if (!fixture_code(MBR) && !rb_windows_mbr_known(MBR, t->os, t->fat.bits)) {
        return RB_RS_WZ_HD_FOREIGN;
    }
#endif
    error = read_both(SWITCH_LBA, journal);
    if (error) { return error; }
    *status = classify(journal, &info);
    if (!*status) { return RB_RS_WZ_SWITCH_BAD; }
#ifdef RB_SETUP_FOLLOW
    if (!fixture_code(journal + 60) && !rb_windows_mbr_known(journal + 60, t->os, t->fat.bits)) {
        return RB_RS_WZ_HD_FOREIGN;
    }
    t = &plan.targets[plan.order[1]];
    plan.error_lba = 0;
#ifdef RB_SETUP_RUN3
    /* The third Setup may have replaced the bootstrap. Recover the exact
       second bootstrap from F1. F3 and F1 independently bind it below. */
    error = read_both(THIRD_LBA, journal);
    if (error) { return error; }
    rb_copy_bytes(next_mbr, journal + 60, 440);
    if (!equal(next_mbr, intent + 60, 440) && !rb_windows_mbr_known(next_mbr, t->os, t->fat.bits)) {
        return RB_RS_WZ_HD_FOREIGN;
    }
    t = &plan.targets[plan.order[2]];
    plan.error_lba = 0;
#endif
    if (!equal(MBR, journal + 60, 440) && !rb_windows_mbr_known(MBR, t->os, t->fat.bits)) {
#ifdef RB_FOLLOW_RESTART
        /* F3/F10 only, for the current target. Earlier approvals, F1
           and all deployment paths still require a stamped replacement. */
        if (!rb_windows_mbr_pending(MBR, t->os, t->fat.bits)) { return RB_RS_WZ_HD_FOREIGN; }
        stamp_pending = 1;
#else
        return RB_RS_WZ_HD_FOREIGN;
#endif
    }
#endif
    return unused();
}

static const char *write_checked(rb_u16 index, rb_u32 lba, const rb_u8 *data)
{
    plan.error_lba = lba;
    if (!rb_ide_can_flush()) { return RB_RS_FW_FLUSH; }
    if (rb_ata_install_write(index, data) || verify(lba, data)) { return RB_RS_WZ_SWITCH_IO; }
    return 0;
}

#endif
