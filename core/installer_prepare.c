/* One installation on the supplied empty disk pair. The persistent hold
   precedes every FAT or visibility write. Only a complete, verified prefix
   of this specific installation can be continued after a new review. */
#include "installer_prepare.h"
#include "installer_prepare_data.h"
#include "fat_image.h"
#include "ide_pair.h"
#include "mbr_compare.h"
#include "rescue_text.h"

static rb_install_tables isolated;
static const rb_u8 zero[512] = {0};
static const rb_u16 tables[] = {1, 3, 0};

rb_u16 __cdecl rb_pair_zero_span(rb_u32 first, rb_u16 count, rb_u16 drive);

static int prefix(rb_preparation *r, const rb_u8 *actual, const rb_u8 *old, const rb_u8 *next)
{
    if (equal(old, next, 512)) { return 0; }
    if (r->done == r->total && equal(actual, next, 512)) { ++r->done; }
    else if (!equal(actual, old, 512)) { return 0; }
    ++r->total;
    return 1;
}

static void render(rb_u8 *out, const rb_setup_plan *plan, rb_u32 lba)
{
    const rb_setup_target *t = &plan->targets[plan->order[0]];
    rb_fat_empty_sector(out, &t->fat, t->start, t->end - t->start + 1,
                        rb_install_disk_id, plan->base.geometry, lba);
}

/* Reserved space, remaining FAT sectors and the complete empty root must be
   zero. Every nonzero metadata sector is checked separately in write order. */
static const char *blank_gaps(rb_setup_plan *plan, rb_u16 first, rb_u16 count)
{
    const rb_setup_target *t = &plan->targets[plan->order[0]];
    rb_u32 at = t->start, last = rb_fat_metadata_last(&t->fat), stop;
    rb_u16 i, n, channel, result;
    if (last < at || last >= t->end) { return RB_RS_IP_LAYOUT; }
    while (at <= last) {
        stop = last + 1;
        for (i = first; i < first + count; ++i) {
            if (write_lbas[i] >= at && write_lbas[i] < stop) { stop = write_lbas[i]; }
        }
        while (at < stop) {
            n = stop - at > 32 ? 32 : (rb_u16)(stop - at);
            for (channel = 0; channel < (plan->single ? 1 : 2); ++channel) {
                result = rb_pair_zero_span(at, n, 0x80 + channel);
                if (result) {
                    plan->error_lba = at;
                    if (result > n) { return RB_RS_FR_IO; }
                    plan->error_lba += result - 1;
                    return channel ? RB_RS_WZ_COPY_USED : RB_RS_WZ_USED;
                }
            }
            at += n;
        }
        ++at;
    }
    return 0;
}

const char *rb_prepare_inspect(rb_setup_plan *plan, rb_preparation *r)
{
    rb_u16 slot, n, i, first;
    rb_u32 lba;
    const rb_setup_target *t;
    rb_u8 live[512], expected[512];
    const char *error = rb_draft_verify(plan, r->phase);
    if (error) { return error; }
    slot = plan->order[0];
    t = &plan->targets[slot];
    first = formats[slot].index;
    n = formats[slot].count;
    r->done = r->total = 0;
    error = blank_gaps(plan, first, n);
    if (error) { return error; }
    for (i = first; i < first + n; ++i) {
        plan->error_lba = lba = write_lbas[i];
        if (lba < t->start || lba > rb_fat_metadata_last(&t->fat)) { return RB_RS_IP_LAYOUT; }
        if (!plan->single) {
            if (rb_ata_copy_read(1, lba, live)) { return RB_RS_FR_IO; }
            if (!equal(live, zero, 512)) { return RB_RS_WZ_COPY_USED; }
        }
        if (rb_ata_copy_read(0, lba, live) || rb_disk_read(lba, expected, 0)) { return RB_RS_FR_IO; }
        if (!equal(live, expected, 512)) { return RB_RS_IP_CHANGED; }
        render(expected, plan, lba);
        if (!prefix(r, live, zero, expected)) { return RB_RS_WZ_PREFIX; }
    }
    rb_install_render(isolated, rb_setup_original, slot + 1);
    /* L2 never changes. P1 is initially active, so its MBR needs no write. */
    for (i = 0; i < RB_INSTALL_TABLES; ++i) {
        if (equal(rb_setup_original[i], isolated[i], 512)
                && !equal(plan->base.tables[i], isolated[i], 512)) {
            plan->error_lba = rb_install_table_lba(i);
            return RB_RS_WZ_PREFIX;
        }
    }
    for (i = 0; i < (slot ? 3 : 2); ++i) {
        rb_u16 table = tables[i];
        plan->error_lba = rb_install_table_lba(table);
        if (plan->error_lba != write_lbas[VIEW_INDEX + i]
                || !prefix(r, plan->base.tables[table], rb_setup_original[table], isolated[table])) {
            return RB_RS_WZ_PREFIX;
        }
    }
    plan->error_lba = RB_INSTALL_NO_LBA;
    if ((r->phase == RB_INSTALL_PLANNED && r->done)
            || ((r->phase == RB_INSTALL_PREPARED || r->phase == RB_INSTALL_MEDIA_HANDOFF)
                && r->done != r->total)) { return RB_RS_WZ_PREFIX; }
    return rb_draft_verify(plan, r->phase);
}

static const char *recheck(rb_setup_plan *plan, const rb_preparation *expected)
{
    rb_preparation live;
    const char *error;
    live.phase = expected->phase;
    error = rb_prepare_inspect(plan, &live);
    if (error) { return error; }
    if (live.done != expected->done || live.total != expected->total) { return RB_RS_IP_CHANGED; }
    return 0;
}

/* Index resolves through the same generated address list in C and ATA.
   A failed write, flush or readback ends this attempt, without a retry. */
static const char *write_next(rb_setup_plan *plan, rb_u16 done)
{
    rb_u16 slot = plan->order[0], n = formats[slot].count, index, table = 0;
    rb_u8 data[512], sector[512];
    const rb_u8 *before = zero;
    rb_u32 lba;
    if (done < n) {
        index = formats[slot].index + done;
        render(data, plan, write_lbas[index]);
    } else {
        if (done - n >= (slot ? 3 : 2)) { return RB_RS_IP_LAYOUT; }
        table = tables[done - n];
        index = VIEW_INDEX + done - n;
        before = rb_setup_original[table];
        rb_copy_bytes(data, isolated[table], 512);
    }
    if (!rb_ide_can_flush()) { return RB_RS_FW_FLUSH; }
    plan->error_lba = lba = write_lbas[index];
    if (rb_ata_copy_read(1, lba, sector) || !equal(sector, before, 512)
            || rb_ata_copy_read(0, lba, sector) || !equal(sector, before, 512)) { return RB_RS_IP_CHANGED; }
    if (rb_ata_install_write(index, data) || rb_ata_copy_read(0, lba, sector)
            || !equal(sector, data, 512) || rb_disk_read(lba, sector, 0)
            || !equal(sector, data, 512)) { return RB_RS_WZ_PREP_IO; }
    if (done >= n) { rb_copy_bytes(plan->base.tables[table], data, 512); }
    return 0;
}

/* The long check is shared. Approval and the two write paths stay separate. */
static const char *verify_target(rb_setup_plan *plan, const rb_preparation *review, rb_setup_progress progress)
{
    const char *error = recheck(plan, review);
    if (!error) {
        /* All metadata was compared above. Check every remaining sector of
           this installation on every attached disk, even after a restart. */
        const rb_setup_target *t = &plan->targets[plan->order[0]];
        error = rb_setup_check_span(plan, 0, rb_fat_metadata_last(&t->fat) + 1, progress);
    }
    return error ? error : recheck(plan, review);
}

const char *rb_prepare_handoff(rb_setup_plan *plan, const rb_preparation *review, rb_setup_progress progress)
{
    rb_preparation current = *review;
    const char *error;
    if (!plan->single || !progress || current.phase != RB_INSTALL_PREPARED) { return RB_RS_WZ_PLAN_BAD; }
    error = verify_target(plan, review, progress);
    if (error) { return error; }
    current.phase = RB_INSTALL_MEDIA_HANDOFF;
    error = rb_draft_advance(plan, current.phase);
    return error ? error : recheck(plan, &current);
}

const char *rb_prepare_first(rb_setup_plan *plan, const rb_preparation *review, rb_setup_progress progress)
{
    rb_preparation current = *review;
    const char *error;
    if (plan->single || !progress ||
            (current.phase != RB_INSTALL_PLANNED && current.phase != RB_INSTALL_RECOVERY)) {
        return RB_RS_WZ_PLAN_BAD;
    }
    error = verify_target(plan, review, progress);
    if (error) { return error; }
    if (current.phase == RB_INSTALL_PLANNED) {
        error = rb_draft_advance(plan, RB_INSTALL_RECOVERY);
        if (error) { return error; }
        current.phase = RB_INSTALL_RECOVERY;
    }
    for (;;) {
        error = recheck(plan, &current);
        if (error || current.done == current.total) { break; }
        error = write_next(plan, current.done);
        if (error) { return error; }
        ++current.done;
    }
    if (error) { return error; }
    current.phase = RB_INSTALL_PREPARED;
    error = rb_draft_advance(plan, current.phase);
    return error ? error : recheck(plan, &current);
}
