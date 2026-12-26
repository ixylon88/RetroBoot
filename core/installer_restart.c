/* F5 on the installer CD. Never execute Setup's MBR, select another
   partition or treat a request to restart as installation success. */
#include "installer_draft.h"
#include "installer_screen.h"
#include "dual_view.h"
#include "fingerprint.h"
#include "ide_pair.h"
#include "mbr_compare.h"

static rb_handoff_buffer boot;
static rb_installed_reference evidence;

/* Bound the installed FAT reader to the first planned primary. Pin every
   sector it uses, including the root and both copies of visited FAT links. */
static rb_u16 __cdecl checked_read(rb_u32 lba, rb_u8 *out, void *opaque)
{
    rb_install_snapshot *s = (rb_install_snapshot *)opaque;
    rb_u8 physical[512];
    s->error_lba = lba;
    if (lba < s->start || lba > s->end || rb_disk_read(lba, out, 0)
            || rb_ata_copy_read(0, lba, physical) || !equal(out, physical, 512)) { return 1; }
    rb_fingerprint_sector(evidence.digest, lba, out);
    return 0;
}

static const char *isolated(rb_u16 slot)
{
    rb_install_tables expected;
    rb_u16 i, offset;
    rb_install_render(expected, rb_setup_original, slot + 1);
    for (i = 0; i < RB_INSTALL_TABLES; ++i) {
        offset = i ? 0 : 440;
        if (!equal(plan.base.tables[i] + offset, expected[i] + offset, 512 - offset)) {
            plan.error_lba = rb_install_table_lba(i);
            return RB_RS_WZ_PREFIX;
        }
    }
    return 0;
}

static const char *inspect(rb_u16 phase)
{
    rb_u16 slot = plan.order[0];
    const rb_setup_target *t = &plan.targets[slot];
    rb_install_snapshot *s = &plan.base;
    const char *error = rb_draft_verify(&plan, phase);
    if (!error) { error = isolated(slot); }
    if (error) { return error; }
    s->start = t->start;
    s->end = t->end;
    s->fat = t->fat;
    rb_copy_bytes(boot.entry, s->tables[0] + 446 + slot * 16, 16);
    clear((rb_u8 *)&evidence, sizeof(evidence));
    error = t->fat.bits == 16 ? rb_installed_fat16(s, &boot, &evidence, checked_read)
                              : rb_installed_fat(s, &boot, &evidence, checked_read);
    if (error) { plan.error_lba = s->error_lba; return error; }
    return rb_draft_verify(&plan, phase);
}

static const char *recheck(rb_u16 phase, const rb_installed_reference *review)
{
    const char *error = inspect(phase);
    if (error) { return error; }
    if (!equal((const rb_u8 *)&evidence, (const rb_u8 *)review, sizeof(evidence))) {
        return RB_RS_IP_CHANGED;
    }
    return 0;
}

static void review_target(const char *title)
{
    const rb_setup_target *t = &plan.targets[plan.order[0]];
    page(CHECK, "");
    mode(RB_RS_WZ_DRAFT_TITLEBAR);
    identity();
    text(7, 4, title, GOLD);
    sequence();
    text(10, 40, t->fat.bits == 16 ? "FAT16" : "FAT32", CYAN);
    text(10, 48, "VBR", CYAN);
    number(10, 52, t->start, 8, BRIGHT);
}

static int confirm_restart(int first)
{
    review_target(first ? RB_RS_WZ_RESTART_FIRST : RB_RS_WZ_RESTART_NEXT);
    text(16, 4, "L2  RBSTATE.B", CYAN);
    number(16, 19, rb_draft_state_lba(1), 8, BRIGHT);
    text(16, 31, first ? "4 -> 6" : "6", GOLD);
    text(18, 4, RB_RS_WZ_RESTART_DIRECT, NORMAL);
    if (!first) { text(19, 4, RB_RS_WZ_TRIAL_OFFER, GOLD); }
    return confirm_hex("RB INSTALLER RESTART CONFIRM", RB_RS_WZ_RESTART_CONFIRM,
                       RB_RS_WZ_RESTART_READY, "RB INSTALLER RESTART READY",
                       rb_install_disk_id, first ? ASK_DISK : OFFER_TRIAL);
}

static rb_u16 blocked(const char *error)
{
    page(CHECK, RB_RS_WZ_PREP_EXIT);
    text(7, 4, RB_RS_WZ_RESTART_HOLD, GOLD);
    text(9, 4, error, BRIGHT);
    if (plan.error_lba != RB_INSTALL_NO_LBA) {
        text(11, 4, "LBA", NORMAL);
        number(11, 9, plan.error_lba, 8, GOLD);
    }
    marker("RB INSTALLER BLOCKED");
    while (rb_console_key() != 27) {}
    return 0;
}

/* External, operator-held comparison across the cold boot. Exclude runtime
   metadata such as FSInfo counters. The stricter live review above still
   includes every observed byte. This code cannot prove boot success. */
static rb_u32 trial_code(const rb_trial_info *info)
{
    rb_u32 fields[8];
    fields[0] = info->config_crc;
    fields[1] = rb_crc32(plan.base.tables[0], 512);
    fields[2] = rb_crc32(boot.sector, 512);
    fields[3] = evidence.trial[0];
    fields[4] = evidence.trial[1];
    fields[5] = evidence.sizes[0];
    fields[6] = evidence.sizes[1];
    fields[7] = evidence.sizes[2];
    return rb_crc32((const rb_u8 *)fields, sizeof(fields));
}

static int confirm_trial(const rb_trial_info *info)
{
    review_target(RB_RS_WZ_TRIAL_START);
    text(8, 4, RB_RS_WZ_TRIAL_RETURN, BRIGHT);
    text(16, 4, "L2  RBSTATE.A", CYAN);
    number(16, 19, rb_draft_state_lba(0), 8, BRIGHT);
    text(16, 31, "5 -> 7", GOLD);
    text(18, 4, RB_RS_WZ_TRIAL_CODE, CYAN);
    number(18, 19, trial_code(info), 8, BRIGHT);
    return confirm_id("RB INSTALLER TRIAL CONFIRM", RB_RS_WZ_TRIAL_NOTE,
                      RB_RS_WZ_TRIAL_BOOT, "RB INSTALLER TRIAL READY");
}

static int confirm_approval(const rb_trial_info *info)
{
    rb_u16 key;
    review_target(RB_RS_WZ_TRIAL_PENDING);
    text(8, 4, RB_RS_WZ_TRIAL_LIMIT, BRIGHT);
    if (info->staged) {
        text(16, 4, RB_RS_WZ_TRIAL_STAGED, GOLD);
    } else {
        text(16, 4, info->config_file ? "L2  RBCFG.B" : "L2  RBCFG.A", CYAN);
        number(16, 19, info->config_lba, 8, BRIGHT);
        text(16, 31, RB_RS_WZ_DRAFT_GEN, CYAN);
        number(16, 43, info->generation + 1, 0, GOLD);
    }
    text(17, 4, "L2  RBSTATE.B", CYAN);
    number(17, 19, rb_draft_state_lba(1), 8, BRIGHT);
    text(17, 31, "6 -> 8", GOLD);
    if (!confirm_hex("RB INSTALLER TRIAL RETURN", RB_RS_WZ_TRIAL_INPUT,
                     RB_RS_WZ_TRIAL_REVIEW, "RB INSTALLER TRIAL MATCH", trial_code(info), ASK_CODE)) {
        return 0;
    }
    bar(20, 4, 72, NORMAL);
    text(20, 4, RB_RS_WZ_TRIAL_ASK, GOLD);
    key_bar(RB_RS_WZ_TRIAL_KEYS);
    marker("RB INSTALLER APPROVE CONFIRM");
    do { key = rb_console_key(); } while (key != 27 && key != RB_RS_WZ_TRIAL_KEY[0]);
    return key != 27;
}

static rb_u16 approved(void)
{
    review_target(RB_RS_WZ_TRIAL_DONE);
    mode(RB_RS_READ_ONLY);
    text(16, 4, "VBR CRC32", CYAN);
    number(16, 19, rb_crc32(boot.sector, 512), 8, BRIGHT);
    text(18, 4, RB_RS_WZ_TRIAL_STOP, NORMAL);
    key_bar(RB_RS_WZ_PREP_EXIT);
    marker("RB INSTALLER APPROVED");
    while (rb_console_key() != 27) {}
    return 0;
}

static rb_u16 approve(const rb_trial_info *info, const rb_installed_reference *review)
{
    const char *error;
    if (!confirm_approval(info)) { return 0; }
    page(CHECK, "");
    mode(RB_RS_WZ_DRAFT_WRITE);
    text(9, 4, RB_RS_WZ_TRIAL_SAVE, BRIGHT);
    marker("RB INSTALLER APPROVE CHECK");
    error = recheck(RB_INSTALL_VERIFY, review);
    if (error) { return blocked(error); }
    if (!info->staged) {
        error = rb_trial_stage(&plan);
        if (error) { return blocked(RB_RS_WZ_RESTART_IO); }
        error = recheck(RB_INSTALL_VERIFY, review);
        if (error) { return blocked(error); }
    }
    error = rb_trial_advance(&plan, RB_INSTALL_READY, rb_crc32(boot.sector, 512));
    if (error) { return blocked(RB_RS_WZ_RESTART_IO); }
    error = recheck(RB_INSTALL_READY, review);
    return error ? blocked(error) : approved();
}

static rb_u16 run(rb_u16 drive)
{
    rb_installed_reference review;
    rb_trial_info info;
    rb_u16 phase = 0, next;
    int action;
    const char *error;
    rb_video_init();
    page(CHECK, "");
    text(9, 4, RB_RS_WZ_RESTART_SCAN, BRIGHT);
    plan.error_lba = RB_INSTALL_NO_LBA;
    if (rb_ide_load_pair(drive) != 1) { return blocked(RB_RS_WZ_PROFILE); }
    if (!rb_setup_single_disk()) { return blocked(RB_RS_WZ_MEDIA_DISKS); }
    error = rb_setup_scan(&plan, 0);
    if (!error) { error = rb_draft_resume(&plan, &phase); }
    if (error) { return blocked(error); }
    if (!plan.single || !plan.count ||
            (phase != RB_INSTALL_MEDIA_HANDOFF && phase != RB_INSTALL_SETUP
            && phase != RB_INSTALL_VERIFY && phase != RB_INSTALL_READY)) {
        return blocked(RB_RS_WZ_RESTART_NEED);
    }
    error = inspect(phase);
    if (error) { return blocked(error); }
    rb_trial_get(&info);
    if (phase == RB_INSTALL_READY) {
        return info.vbr_crc == rb_crc32(boot.sector, 512) ? approved() : blocked(RB_RS_WZ_TRIAL_CRC);
    }
    review = evidence;
    if (phase == RB_INSTALL_VERIFY) { return approve(&info, &review); }
    action = confirm_restart(phase == RB_INSTALL_MEDIA_HANDOFF);
    if (!action) { return 0; }
    if (action == 'V') {
        if (info.generation == 0xffffffffUL) { return blocked(RB_RS_WZ_TRIAL_MAX); }
        if (!confirm_trial(&info)) { return 0; }
    }
    page(CHECK, "");
    text(9, 4, RB_RS_WZ_RESTART_CHECK, BRIGHT);
    marker("RB INSTALLER RESTART CHECK");
    error = recheck(phase, &review);
    if (error) { return blocked(error); }
    if (phase == RB_INSTALL_MEDIA_HANDOFF || action == 'V') {
        next = action == 'V' ? RB_INSTALL_VERIFY : RB_INSTALL_SETUP;
        mode(RB_RS_WZ_DRAFT_WRITE);
        text(11, 4, action == 'V' ? RB_RS_WZ_TRIAL_MARK : RB_RS_WZ_RESTART_FIRST, GOLD);
        error = rb_trial_advance(&plan, next, 0);
        if (error) { return blocked(RB_RS_WZ_RESTART_IO); }
        mode(RB_RS_READ_ONLY);
        bar(11, 4, 72, NORMAL);
        error = recheck(next, &review);
        if (error) { return blocked(error); }
    }
    rb_video_init();
    marker(action == 'V' ? "RB INSTALLER TRIAL BOOT" : "RB INSTALLER RESTART BOOT");
    rb_handoff(&boot);
    return 1;
}

rb_u16 __cdecl rb_restart_run(rb_u16 drive)
{
    rb_u16 result = run(drive);
    rb_video_init();
    line(RB_RS_WZ_END);
    return result;
}
