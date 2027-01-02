/* One in-memory installation sequence. No disk writer or saved approval. */
#include "installer_plan.h"
#include "fat_image.h"
#include "mbr_compare.h"
#include "rescue_text.h"

/* Prove only what the formatter would replace. A zero header alone misses
   existing FAT copies and directory entries. Data clusters remain unexamined. */
static const char *inspect_metadata(const rb_install_snapshot *s, rb_u32 *occupied)
{
    rb_u8 sector[512];
    rb_u32 lba, last = rb_fat_metadata_last(&s->fat);
    rb_u16 i;
    *occupied = RB_INSTALL_NO_LBA;
    if (last < s->start || last > s->end) { return RB_RS_IP_LAYOUT; }
    for (lba = s->start; lba <= last; ++lba) {
#ifdef RB_RESCAN
        /* An unused slot can require thousands of reads before the first
           approved file is reached. Poll even within an empty FAT. */
        if (lba != s->start && !(lba & 63U) && rb_rescan_cancelled()) {
            return RB_RS_WZ_RESCAN_CANCELLED;
        }
#endif
        if (rb_disk_read(lba, sector, 0)) { *occupied = lba; return RB_RS_FP_IO; }
        for (i = 0; i < sizeof(sector); ++i) {
            if (sector[i]) { *occupied = lba; return 0; }
        }
    }
    return 0;
}

static int same_layout(const rb_install_snapshot *a, const rb_install_snapshot *b)
{
    return equal((const rb_u8 *)&a->disk, (const rb_u8 *)&b->disk, sizeof(a->disk))
        && equal((const rb_u8 *)a->geometry, (const rb_u8 *)b->geometry, sizeof(a->geometry))
        && equal((const rb_u8 *)a->tables, (const rb_u8 *)b->tables, sizeof(a->tables));
}

/* A review must cover exactly the assigned slots, each once. */
static int valid_order(const rb_setup_plan *plan)
{
    rb_u16 i, seen = 0;
    if (plan->count > RB_SETUP_SLOTS) { return 0; }
    for (i = 0; i < plan->count; ++i) {
        rb_u16 slot = plan->order[i];
        if (slot >= RB_SETUP_SLOTS || (seen & (1U << slot))) { return 0; }
        seen |= 1U << slot;
    }
    for (i = 0; i < RB_SETUP_SLOTS; ++i) {
        rb_u16 os = plan->targets[i].os;
        if ((seen & (1U << i)) ? os >= RB_INSTALL_UNASSIGNED : os != RB_INSTALL_UNASSIGNED) { return 0; }
    }
    return 1;
}

const char *rb_setup_scan(rb_setup_plan *plan, int verify)
{
    rb_install_snapshot fresh;
    rb_u16 i;
    rb_u32 occupied;
    const char *error;
    rb_setup_target *target;
    rb_install_snapshot *s;
    const rb_install_snapshot *base = &plan->base;

    plan->error_lba = RB_INSTALL_NO_LBA;
    if (!verify) { plan->count = 0; }
    else if (!plan->count) { return RB_RS_WZ_EMPTY; }
    else if (!valid_order(plan)) { return RB_RS_IP_CHANGED; }
    for (i = 0; i < RB_SETUP_SLOTS; ++i) {
        target = &plan->targets[i];
        if (!verify) { target->os = RB_INSTALL_UNASSIGNED; }
        else if (target->os == RB_INSTALL_UNASSIGNED) { continue; }
        s = !verify && !i ? &plan->base : &fresh;
        error = rb_install_observe(s, target->os, i + 1);
        if (error) { plan->error_lba = s->error_lba; return error; }
        if (!same_layout(base, s) || (verify && (s->start != target->start
                || s->end != target->end || s->fat.bits != target->fat.bits
                || rb_fat_metadata_last(&s->fat) != rb_fat_metadata_last(&target->fat)))) {
            return RB_RS_IP_CHANGED;
        }
        if (!verify) {
            target->start = s->start;
            target->end = s->end;
            target->fat = s->fat;
        }
        error = inspect_metadata(s, &occupied);
        if (error || (verify && occupied != RB_INSTALL_NO_LBA)) {
            plan->error_lba = occupied;
            return error ? error : RB_RS_WZ_OCCUPIED;
        }
        target->occupied = occupied;
    }
    /* Bookend the scan with a fresh probe and the entire MBR and EBR sectors. */
    error = rb_install_observe(&fresh, RB_INSTALL_UNASSIGNED, 1);
    if (error) { plan->error_lba = fresh.error_lba; return error; }
    return same_layout(base, &fresh) ? 0 : RB_RS_IP_CHANGED;
}

/* During preparation the expected tables advance by one verified sector at
   a time. Never adopt an unreviewed live table or a changed FAT plan. */
const char *rb_setup_reprobe(rb_setup_plan *plan)
{
    rb_install_snapshot fresh;
    const rb_setup_target *t;
    const char *error;
    if (!plan->count || !valid_order(plan)) { return RB_RS_IP_CHANGED; }
    t = &plan->targets[plan->order[0]];
    error = rb_install_observe(&fresh, t->os, plan->order[0] + 1);
    plan->error_lba = fresh.error_lba;
    if (error) { return error; }
    if (!same_layout(&plan->base, &fresh) || t->start != fresh.start || t->end != fresh.end
            || !equal((const rb_u8 *)&t->fat, (const rb_u8 *)&fresh.fat, sizeof(t->fat))) {
        return RB_RS_IP_CHANGED;
    }
    return 0;
}

const char *rb_setup_assign(rb_setup_plan *plan, rb_u16 index, rb_u16 os)
{
    rb_setup_target *target;
    rb_u16 i;
    if (index >= RB_SETUP_SLOTS || os > RB_INSTALL_UNASSIGNED) { return RB_RS_IP_SYSTEM_SLOT; }
    target = &plan->targets[index];
    if (os == RB_INSTALL_UNASSIGNED) {
        for (i = 0; i < plan->count && plan->order[i] != index; ++i) {}
        if (i < plan->count) {
            --plan->count;
            for (; i < plan->count; ++i) { plan->order[i] = plan->order[i + 1]; }
        }
    } else {
        if (target->occupied != RB_INSTALL_NO_LBA) { return RB_RS_WZ_OCCUPIED; }
#ifdef RB_INSTALL_EXCLUDES_FAT
        if (RB_INSTALL_EXCLUDES_FAT(os, target->fat.bits)) {
            return target->fat.bits == 16 ? RB_RS_IP_ONLY_FAT32 : RB_RS_IP_ONLY_FAT16;
        }
#endif
        if (RB_INSTALL_NEEDS_CHS16(os) && RB_INSTALL_DOS_UNSUPPORTED(plan->base.tables[0][450 + index * 16],
                target->end - target->start + 1)) { return RB_INSTALL_CHS_ERROR; }
        if (target->os == RB_INSTALL_UNASSIGNED) { plan->order[plan->count++] = index; }
    }
    target->os = os;
    return 0;
}

/* Step zero is the observed layout. Every later step is projected from
   that same observation. The last page restores just the shared drives. */
void rb_setup_view(const rb_setup_plan *plan, rb_u16 step, rb_install_tables tables)
{
    const rb_install_snapshot *source = &plan->base;
    rb_u16 i;
    if (!step || !plan->count) {
        rb_copy_bytes((rb_u8 *)tables, (const rb_u8 *)source->tables, sizeof(source->tables));
        return;
    }
    i = step > plan->count ? plan->count : step;
    rb_install_render(tables, source->tables, plan->order[i - 1] + 1);
    if (step > plan->count) {
        for (i = 1; i < RB_INSTALL_TABLES; ++i) {
            rb_copy_bytes(tables[i], source->tables[i], 512);
        }
    }
}
