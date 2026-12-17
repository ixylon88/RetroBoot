/* Pre-installation RBCFG v2 drafts on the two-file FAT16 test volume. */
#include "installer_draft.h"
#include "config.h"
#include "ide_pair.h"
#include "mbr_compare.h"
#include "rescue_text.h"
#include "installer_draft_data.h"

rb_u16 __cdecl rb_ata_install_write(rb_u16 step, const rb_u8 *sector);

typedef struct {
    rb_u8 record[2][512];
    rb_u16 source, degraded, count, choice[RB_SETUP_SLOTS];
    rb_u32 generation;
} draft;

static draft shown, live;
static rb_u8 proposed[512];
static int pending;

static rb_u32 generation(const rb_u8 *record)
{
    rb_u32 value;
    rb_copy_bytes((rb_u8 *)&value, record + 16, 4);
    return value;
}

/* Every other byte, including the unapproved flags, installation IDs and
   visibility masks, comes from the shared encoder's fixed reference data. */
static void encode(rb_u8 *record, rb_u32 gen, const rb_u16 *items, rb_u16 count)
{
    rb_u16 i;
    rb_u32 crc;
    rb_copy_bytes(record, blank, 512);
    rb_copy_bytes(record + 16, (const rb_u8 *)&gen, 4);
    record[36] = (rb_u8)count;
    for (i = 0; i < count; ++i) {
        rb_copy_bytes(record + 64 + 52 * i, choices[items[i]].bytes, 52);
    }
    crc = rb_crc32(record, 508);
    rb_copy_bytes(record + 508, (const rb_u8 *)&crc, 4);
}

#define CHOICES (sizeof(choices) / sizeof(choices[0]))

static int canonical(const rb_u8 *record, rb_u16 file, rb_u16 *items)
{
    rb_u8 expected[512];
    rb_u16 count = record[36], i, j, seen = 0;
    rb_u32 gen = generation(record);
    if (gen == 1) { return equal(record, blank, 512); }
    if (!gen || !count || count > RB_SETUP_SLOTS || (gen & 1) == file) { return 0; }
    for (i = 0; i < count; ++i) {
        for (j = 0; j < CHOICES; ++j) {
            if (equal(record + 64 + 52 * i, choices[j].bytes, 52)) { break; }
        }
        if (j == CHOICES || (seen & (1U << choices[j].slot))) { return 0; }
        seen |= 1U << choices[j].slot;
        items[i] = j;
    }
    encode(expected, gen, items, count);
    return equal(record, expected, 512);
}

static const char *select_draft(draft *d)
{
    const rb_partition_scan *scan = rb_draft_scan();
    rb_config_result selected;
    rb_u16 i, items[RB_SETUP_SLOTS];
    if (scan->status || scan->count != 7 || scan->entries[5].start != DRAFT_START) {
        return RB_RS_IP_LAYOUT;
    }
    rb_config_select(&selected, d->record[0], d->record[1], 3, scan, &scan->entries[5]);
    if (selected.status) { return RB_RS_WZ_DRAFT_BAD; }
    d->source = selected.source;
    d->generation = selected.config.generation;
    d->count = selected.config.count;
    d->degraded = 0;
    for (i = 0; i < 2; ++i) {
        if (selected.copies[i] == RB_CONFIG_CRC) {
            d->degraded = 1;
        } else if (selected.copies[i] || !canonical(d->record[i], i, i == d->source ? d->choice : items)) {
            return RB_RS_WZ_DRAFT_BAD;
        }
    }
    if (!d->degraded && d->generation - generation(d->record[1 - d->source]) > 1) {
        return RB_RS_WZ_DRAFT_BAD;
    }
    return 0;
}

/* Compare the complete BPB, both FATs (including unused entries) and the
   entire root with the two-file template. Never follow a disk-provided LBA.
   Only the two allocated file sectors on the target may differ. */
static const char *observe(rb_setup_plan *plan, draft *d, int saving)
{
    static const rb_u8 zeros[512] = {0};
    rb_u8 sector[512], physical[512];
    rb_u16 i, j;
    rb_u32 lba;
    const rb_u8 *expected;
    const char *error = rb_setup_scan(plan, saving);
    if (!error) { error = rb_setup_check_tables(plan); }
    if (error) { return error; }
    for (i = 0; i < RB_INSTALL_TABLES; ++i) {
        if (rb_crc32(plan->targets[0].disk.tables[i], 512) != table_crc[i]) { return RB_RS_IP_LAYOUT; }
    }
    for (lba = DRAFT_START; lba <= file_lbas[1]; ++lba) {
        if (lba > file_lbas[0] && lba < file_lbas[1]) { continue; }
        plan->error_lba = lba;
        expected = zeros;
        for (j = 0; j < sizeof(metadata) / sizeof(metadata[0]); ++j) {
            if (lba == metadata[j].lba) { expected = metadata[j].bytes; }
        }
        if (rb_disk_read(lba, sector, 0) || rb_ata_copy_read(0, lba, physical)) { return RB_RS_FR_IO; }
        if (!equal(sector, physical, 512)) { return RB_RS_IP_CHANGED; }
        if (lba >= file_lbas[0]) {
            rb_copy_bytes(d->record[lba == file_lbas[1]], sector, 512);
            expected = blank;
        } else if (!equal(sector, expected, 512)) { return RB_RS_WZ_DRAFT_OWNER; }
        if (rb_ata_copy_read(1, lba, physical)) { return RB_RS_FR_IO; }
        if (!equal(physical, expected, 512)) { return RB_RS_WZ_DRAFT_BACKUP; }
    }
    plan->error_lba = RB_INSTALL_NO_LBA;
    error = rb_setup_check_tables(plan);
    return error ? error : select_draft(d);
}

const char *rb_draft_load(rb_setup_plan *plan, const char **message)
{
    rb_u16 i, item;
    const char *error;
    pending = 0;
    if (plan->count) { return RB_RS_WZ_DRAFT_BUSY; }
    error = observe(plan, &live, 0);
    if (error) { return error; }
    for (i = 0; i < live.count; ++i) {
        item = live.choice[i];
        error = rb_setup_assign(plan, choices[item].slot, choices[item].os);
        if (error) { return error; }
    }
    *message = live.degraded ? RB_RS_WZ_DRAFT_DAMAGED :
        (live.count ? RB_RS_WZ_DRAFT_LOADED : RB_RS_WZ_DRAFT_EMPTY);
    return 0;
}

static const char *build(const rb_setup_plan *plan, rb_u32 gen, rb_u8 *record)
{
    rb_u16 i, j, slot, items[RB_SETUP_SLOTS];
    for (i = 0; i < plan->count; ++i) {
        slot = plan->order[i];
        for (j = 0; j < CHOICES; ++j) {
            if (choices[j].slot == slot && choices[j].os == plan->targets[slot].os) { break; }
        }
        if (j == CHOICES) { return RB_RS_WZ_DRAFT_BAD; }
        items[i] = j;
    }
    encode(record, gen, items, plan->count);
    return 0;
}

const char *rb_draft_prepare(rb_setup_plan *plan, rb_draft_review *r)
{
    const char *error;
    pending = 0;
    error = observe(plan, &shown, 1);
    if (error) { return error; }
    if (shown.degraded) { return RB_RS_WZ_DRAFT_BAD; }
    if (shown.generation == 0xffffffffUL) { return RB_RS_WZ_DRAFT_MAX; }
    r->file = 1 - shown.source;
    r->lba = file_lbas[r->file];
    r->previous = generation(shown.record[r->file]);
    r->generation = shown.generation + 1;
    error = build(plan, r->generation, proposed);
    if (error) { return error; }
    r->unchanged = equal(proposed + 20, shown.record[shown.source] + 20, 488);
    if (r->unchanged) { return 0; }
    if (!rb_ide_can_flush()) { return RB_RS_FW_FLUSH; }
    pending = 1;
    return 0;
}

void rb_draft_cancel(void)
{
    pending = 0;
}

const char *rb_draft_commit(rb_setup_plan *plan)
{
    rb_u8 actual[512];
    rb_u16 file = 1 - shown.source;
    const char *error;
    if (!pending) { return RB_RS_WZ_DRAFT_BAD; }
    pending = 0;
    error = observe(plan, &live, 1);
    if (!error) { error = build(plan, shown.generation + 1, actual); }
    if (error) { return error; }
    if (!equal(actual, proposed, 512) || !equal((const rb_u8 *)live.record,
            (const rb_u8 *)shown.record, sizeof(shown.record))) { return RB_RS_IP_CHANGED; }
    if (!rb_ide_can_flush()) { return RB_RS_FW_FLUSH; }
    plan->error_lba = file_lbas[file];
    if (rb_ata_copy_read(0, plan->error_lba, actual) ||
            !equal(actual, shown.record[file], 512)) { return RB_RS_IP_CHANGED; }
    if (rb_ata_install_write(file, proposed)) { return RB_RS_WZ_DRAFT_IO; }
    error = observe(plan, &live, 1);
    if (error || live.source != file || !equal(live.record[file], proposed, 512)
            || !equal(live.record[shown.source], shown.record[shown.source], 512)) {
        return RB_RS_WZ_DRAFT_IO;
    }
    return 0;
}
