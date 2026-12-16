/* The CD carries the identities of two independently attached IDE masters.
   A clean result describes this observation only and never grants a write. */
#include "installer_plan.h"
#include "ide_pair.h"
#include "mbr_compare.h"
#include "rescue_text.h"

rb_u16 __cdecl rb_setup_pair_ready(void);
rb_u16 __cdecl rb_pair_zero_span(rb_u32 first, rb_u16 count, rb_u16 drive);

const char *rb_setup_check_tables(rb_setup_plan *plan)
{
    static const rb_u8 empty[512] = {0};
    const rb_install_snapshot *s = &plan->targets[0].disk;
    const char *error;
    rb_u8 sector[512];
    rb_u16 i, channel;

    plan->error_lba = RB_INSTALL_NO_LBA;
    error = rb_ide_check_pair(rb_install_capacity, 0);
    if (error) { return error; }
    if (!s->disk.mode || !rb_setup_pair_ready()) { return RB_RS_WZ_PAIR_BIOS; }

    /* The uninstalled reference has no bootstrap or private EBR code.
       Reject a foreign bootstrap even when both disks contain the same one.
       LBA 1 and the last sector must also be clear of GPT headers. */
    for (i = 0; i < RB_INSTALL_TABLES + 2; ++i) {
        const rb_u8 *expected = empty;
        if (i < RB_INSTALL_TABLES) {
            plan->error_lba = rb_install_table_lba(i);
            expected = s->tables[i];
            if (!equal(expected, empty, i ? 446 : 440) || expected[444] || expected[445]) {
                return RB_RS_WZ_FOREIGN;
            }
        } else {
            plan->error_lba = i == RB_INSTALL_TABLES ? 1 : rb_install_capacity - 1;
        }
        for (channel = 0; channel < 2; ++channel) {
            if (rb_ata_copy_read(channel, plan->error_lba, sector)) { return RB_RS_FR_IO; }
            if (!equal(expected, sector, 512)) {
                if (i >= RB_INSTALL_TABLES) { return RB_RS_WZ_FOREIGN; }
                return channel ? RB_RS_FR_DIFFERENT : RB_RS_IP_CHANGED;
            }
        }
    }
    plan->error_lba = RB_INSTALL_NO_LBA;
    return rb_ide_check_pair(rb_install_capacity, 0);
}

static const char *check_slot(rb_setup_plan *plan, rb_u16 step, rb_setup_progress progress)
{
    const rb_install_snapshot *s = &plan->targets[plan->order[step]].disk;
    rb_u32 first, done = 0, total = s->end - s->start + 1;
    rb_u16 drive, count, result;

    /* Check the far boundary first, then read the rest from the beginning.
       This catches a stale volume footer without a multi-gigabyte wait.
       Equal nonzero bytes on the two disks are still occupied. */
    while (done < total) {
        if (!(done & 2047UL) && !progress(step, done, total)) { return RB_RS_FR_CANCEL; }
        count = total - done > 32 ? 32 : (rb_u16)(total - done);
        first = done ? s->start + (done - 32) : s->end - count + 1;
        for (drive = 0x80; drive <= 0x81; ++drive) {
            result = rb_pair_zero_span(first, count, drive);
            if (result) {
                plan->error_lba = first;
                if (result > count) { return RB_RS_FR_IO; }
                plan->error_lba += result - 1;
                return drive == 0x80 ? RB_RS_WZ_USED : RB_RS_WZ_COPY_USED;
            }
        }
        done += count;
    }
    return progress(step, total, total) ? 0 : RB_RS_FR_CANCEL;
}

const char *rb_setup_check_pair(rb_setup_plan *plan, rb_setup_progress progress)
{
    const char *error;
    rb_u16 i;

    /* Repeat the observations on both sides of the long scan. A previous
       result never waives the check after an edit or a media change. */
    error = rb_setup_scan(plan, 1);
    if (!error) { error = rb_setup_check_tables(plan); }
    for (i = 0; !error && i < plan->count; ++i) {
        error = check_slot(plan, i, progress);
    }
    if (!error) { error = rb_setup_scan(plan, 1); }
    return error ? error : rb_setup_check_tables(plan);
}
