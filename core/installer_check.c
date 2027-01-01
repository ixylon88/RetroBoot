/* The CD carries the identities of two independently attached IDE masters.
   A clean result describes this observation only and never grants a write. */
#include "installer_plan.h"
#include "ide_pair.h"
#include "mbr_compare.h"
#include "rescue_text.h"

rb_u16 __cdecl rb_setup_pair_ready(void);
rb_u16 __cdecl rb_pair_zero_span(rb_u32 first, rb_u16 count, rb_u16 drive);
rb_u16 __cdecl rb_media_check_devices(rb_u8 *detail);

int rb_setup_single_disk(void)
{
    rb_u8 detail;
    return !rb_media_check_devices(&detail);
}

/* Never infer isolation from a failed backup comparison. Recheck the BIOS
   count, BDA and all other IDE positions on both sides of each observation. */
static const char *devices(const rb_setup_plan *plan)
{
    const char *error;
    if (plan->single && (!plan->base.disk.mode || !rb_setup_single_disk())) {
        return RB_RS_WZ_MEDIA_DISKS;
    }
    error = rb_ide_check_installer(rb_install_capacity, 0, plan->single);
#if defined(RB_SETUP_RESTART) && defined(RB_SETUP_HDD)
    /* Restart has already required the single-disk view. Keep the CD's
       second-disk and zero-span routines out of the resident menu. */
    return error;
#else
    if (error || plan->single) { return error; }
    return plan->base.disk.mode && rb_setup_pair_ready() ? 0 : RB_RS_WZ_PAIR_BIOS;
#endif
}

const char *rb_setup_check_tables(rb_setup_plan *plan, const rb_install_tables original)
{
    static const rb_u8 empty[512] = {0};
    const rb_install_snapshot *s = &plan->base;
    const char *error;
    rb_u8 sector[512];
    rb_u16 i, channel;

    plan->error_lba = RB_INSTALL_NO_LBA;
#ifdef RB_SETUP_RESTART
    if (!plan->single || !original) { return RB_RS_WZ_MEDIA_DISKS; }
#else
    if (plan->single && !original) { return RB_RS_WZ_PAIR_BIOS; }
#endif
    error = devices(plan);
    if (error) { return error; }

    /* Reject boot code on the uninstalled reference even when both disks
       contain the same bytes. F5 and F6 pin a replacement for inspection.
       LBA 1 and the last sector must also be clear of GPT headers. */
    for (i = 0; i < RB_INSTALL_TABLES + 2; ++i) {
        const rb_u8 *expected = empty;
        if (i < RB_INSTALL_TABLES) {
            rb_u16 prefix = i ? 446 : 440;
            plan->error_lba = rb_install_table_lba(i);
            expected = s->tables[i];
#ifdef RB_SETUP_RESTART
            /* Pin the complete sector below, without executing its code. */
            if (!i) { prefix = 0; }
#endif
            if ((prefix && !equal(expected, empty, prefix)) || expected[444] || expected[445]) {
                return RB_RS_WZ_FOREIGN;
            }
        } else {
            plan->error_lba = i == RB_INSTALL_TABLES ? 1 : rb_install_capacity - 1;
        }
        for (channel = 0; channel < (plan->single ? 1 : 2); ++channel) {
            if (channel && original && i < RB_INSTALL_TABLES) { expected = original[i]; }
            if (rb_ata_copy_read(channel, plan->error_lba, sector)) { return RB_RS_FR_IO; }
            if (!equal(expected, sector, 512)) {
                if (i >= RB_INSTALL_TABLES) { return RB_RS_WZ_FOREIGN; }
                return channel ? RB_RS_FR_DIFFERENT : RB_RS_IP_CHANGED;
            }
        }
    }
    plan->error_lba = RB_INSTALL_NO_LBA;
    return devices(plan);
}

#ifndef RB_SETUP_HDD
/* Preparation and F5 scan empty installation targets. The F6 CD checks
   occupied volumes and has a separate scan for unused L2 sectors. */
const char *rb_setup_check_span(rb_setup_plan *plan, rb_u16 step, rb_u32 start, rb_setup_progress progress)
{
    const rb_setup_target *s = &plan->targets[plan->order[step]];
    rb_u32 first, done = 0, total = s->end - start + 1;
    rb_u16 drive, count, result;

    if (start < s->start || start > s->end) { return RB_RS_IP_LAYOUT; }
    /* Check the far boundary first, then read the rest from the beginning.
       This catches a stale volume footer without a multi-gigabyte wait.
       Equal nonzero bytes on the two disks are still occupied. */
    while (done < total) {
        if (!(done & 2047UL) && !progress(step, done, total)) { return RB_RS_FR_CANCEL; }
        count = total - done > 32 ? 32 : (rb_u16)(total - done);
        first = done ? start + (done - 32) : s->end - count + 1;
        for (drive = 0x80; drive <= (plan->single ? 0x80 : 0x81); ++drive) {
            result = rb_pair_zero_span(first, count, drive);
            if (result) {
                plan->error_lba = first;
#ifdef RB_SETUP_PREVIEW
                if (result > count) { return RB_RS_FP_IO; }
#else
                if (result > count) { return RB_RS_FR_IO; }
#endif
                plan->error_lba += result - 1;
                return drive == 0x80 ? RB_RS_WZ_USED : RB_RS_WZ_COPY_USED;
            }
        }
        done += count;
    }
    return progress(step, total, total) ? 0 : RB_RS_FR_CANCEL;
}

#ifndef RB_SETUP_PREVIEW
const char *rb_setup_check_pair(rb_setup_plan *plan, rb_setup_progress progress)
{
    const char *error;
    rb_u16 i;

    /* Repeat the observations on both sides of the long scan. A previous
       result never waives the check after an edit or a media change. */
    error = rb_setup_scan(plan, 1);
    if (!error) { error = rb_setup_check_tables(plan, 0); }
    for (i = 0; !error && i < plan->count; ++i) {
        error = rb_setup_check_span(plan, i, plan->targets[plan->order[i]].start, progress);
    }
    if (!error) { error = rb_setup_scan(plan, 1); }
    return error ? error : rb_setup_check_tables(plan, 0);
}
#endif
#endif
