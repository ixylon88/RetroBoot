/* Installer RBCFG v2/v3 drafts and RBSTATE v1/v2/v3 preparation history. */
#include "installer_draft.h"
#include "config.h"
#include "ide_pair.h"
#include "mbr_compare.h"
#include "rescue_text.h"
#include "installer_draft_data.h"
#ifdef RB_SETUP_SECOND
#include "fat_image.h"
#endif

rb_install_tables rb_setup_original;

typedef struct {
    rb_u8 record[2][512];
    rb_u16 source, degraded, count, choice[RB_SETUP_SLOTS], phase;
    rb_u32 generation, vbr_crc;
    rb_setup_volume volume;
    rb_u16 staged;
} draft;

static draft shown, live;
#if !defined(RB_SETUP_HDD) && !defined(RB_SETUP_SWITCH)
static rb_u8 proposed[512];
#endif
enum { NONE, SAVE_DRAFT, SAVE_PLAN };
enum { STATE_A = 2, STATE_B = 3, WRITE_STATE_B = 2, WRITE_STATE_A = 3 };
#ifndef RB_SETUP_RESTART
static int pending;
#endif

rb_u32 rb_draft_state_lba(int second)
{
    return file_lbas[second ? STATE_B : STATE_A];
}

static rb_u32 generation(const rb_u8 *record)
{
    rb_u32 value;
    rb_copy_bytes((rb_u8 *)&value, record + 16, 4);
    return value;
}

static void seal(rb_u8 *record)
{
    rb_u32 crc = rb_crc32(record, 508);
    rb_copy_bytes(record + 508, (const rb_u8 *)&crc, 4);
}

/* F9, F10 and three-entry deployment require both prior approvals. Never rebuild a
   successor for an editable draft in these fixed-purpose programs. */
#if defined(RB_SETUP_FAT3) || defined(RB_SETUP_RUN3) || defined(RB_SETUP_TRIO)
#define RB_APPROVED_ONLY
#endif
#include "installer_identity.h"

/* A committed plan always refers to the original draft, including after
   approval. Record generations and installation revisions are independent. */
static void encode_plan(rb_u8 *record, const draft *d, rb_u16 phase)
{
    static const rb_u8 generations[] = {0, 2, 4, 5, 6, 7, 8, 3};
    const rb_u8 *cfg = d->record[d->source];
    rb_u16 i;
    /* A7 replaces an unbound A5 even when B6 has already pinned the serial. */
    int bound = d->volume.serial && (phase == RB_INSTALL_SETUP
        || phase == RB_INSTALL_VERIFY || phase == RB_INSTALL_READY);
    rb_copy_bytes(record, empty_state, 512);
    record[16] = generations[phase];
    record[36] = (rb_u8)d->count;
    if (bound || cfg[8] == CURRENT) {
        record[8] = bound ? 3 : 2;
        rb_copy_bytes(record + 38, cfg + 16, 4);
    }
    for (i = 0; i < d->count; ++i) {
        rb_u8 *entry = record + 64 + 64 * i;
        const rb_u8 *source = cfg + 64 + stride(cfg) * i;
        rb_copy_bytes(entry, source + ID, 8);
        rb_copy_bytes(entry + 8, slot_data[choices[d->choice[i]].slot].planned, 12);
        if (cfg[8] == CURRENT) {
            rb_copy_bytes(entry + 24, source + REVISION, 6);
        } else if (bound) {
            /* The original v2 draft is immutable, including its legacy ID. */
            entry[24] = 1;
            rb_copy_bytes(entry + 28, profile_code(cfg, source), 2);
        }
    }
    if (bound) { rb_copy_bytes(record + 64 + 32, (const rb_u8 *)&d->volume, sizeof(d->volume)); }
    record[64 + 19] = (rb_u8)phase;
    if (phase == RB_INSTALL_READY) {
        rb_copy_bytes(record + 64 + 20, (const rb_u8 *)&d->vbr_crc, 4);
    }
    seal(record);
}

static int valid_volume(const draft *d, const rb_setup_volume *v)
{
    const rb_u8 *first = d->record[d->source] + 64;
    rb_u32 start;
    rb_copy_bytes((rb_u8 *)&start, first + 4, 4);
    return first[13] == 6 && RB_INSTALL_IS_DOS(choices[d->choice[0]].os)
        && v->serial && v->serial != (rb_install_disk_id ^ start)
        && v->sizes[0] && v->sizes[1] && v->sizes[2];
}

/* Only the first bound state in the pair supplies the observation.
   A5/B6 reads it from B6. A7/B6 and A7/B8 must agree with A7 byte for byte.
   Reconstructing the sector also checks its CRC, disk, draft and all IDs. */
static int read_volume(draft *d, const rb_u8 *sector)
{
    if (sector[8] != 3) { return 1; }
    rb_copy_bytes((rb_u8 *)&d->volume, sector + 64 + 32, sizeof(d->volume));
    return valid_volume(d, &d->volume);
}

/* Preserve the entire committed draft, including every installation ID.
   The profile flags alone can never override a pending state. */
static void approved_config(rb_u8 *record, const draft *d)
{
    rb_u32 next = d->generation + 1;
    rb_copy_bytes(record, d->record[d->source], 512);
    rb_copy_bytes(record + 16, (const rb_u8 *)&next, 4);
    record[64 + 15] = 2;
    record[64 + 16] = 1;
    seal(record);
}

static int valid_crc(const rb_u8 *record)
{
    rb_u32 crc = rb_crc32(record, 508);
    return equal(record + 508, (const rb_u8 *)&crc, 4);
}

static const char *select_draft(draft *d)
{
    const rb_partition_scan *scan = rb_draft_scan();
    rb_u8 expected[512];
    const rb_u8 *current, *prior;
    rb_u16 other;
#ifndef RB_APPROVED_ONLY
    rb_u16 items[RB_SETUP_SLOTS];
#endif
    int a, b;
    rb_u32 layout;
    if (scan->status || scan->count != 7 || scan->entries[5].start != DRAFT_START
            || scan->disk_id != rb_install_disk_id) { return RB_RS_IP_LAYOUT; }
    layout = rb_layout_crc(scan);
    if (!equal(blank + 24, (const rb_u8 *)&layout, 4)) { return RB_RS_IP_LAYOUT; }
    a = valid_crc(d->record[0]);
    b = valid_crc(d->record[1]);
    if (!a && !b) { return RB_RS_WZ_DRAFT_BAD; }
    d->degraded = !a || !b;
    d->source = !a || (b && generation(d->record[1]) > generation(d->record[0]));
    current = d->record[d->source];
    d->staged = current[36] && current[64 + 16];
    if (d->staged) {
        /* The unmodified draft remains the identity anchor after approval. */
        d->source = 1 - d->source;
        current = d->record[d->source];
    }
    other = 1 - d->source;
    prior = d->record[other];
    d->generation = generation(current);
    d->count = current[36];
    if (!canonical(current, d->source, d->choice)) { return RB_RS_WZ_DRAFT_BAD; }
    if (d->staged) {
        if (d->degraded || d->generation < 2 || d->generation == 0xffffffffUL) {
            return RB_RS_WZ_DRAFT_BAD;
        }
        approved_config(expected, d);
        return equal(expected, prior, 512) ? 0 : RB_RS_WZ_DRAFT_BAD;
    }
#ifdef RB_APPROVED_ONLY
    return RB_RS_WZ_THIRD_NEED;
#else
    if (d->degraded) { return 0; } /* Only load for display. No save or plan. */
    if (!canonical(prior, other, items) || d->generation - generation(prior) > 1) {
        return RB_RS_WZ_DRAFT_BAD;
    }
    if (current[8] == LEGACY) {
        return prior[8] == LEGACY ? 0 : RB_RS_WZ_DRAFT_BAD;
    }
    if (!next_draft(expected, prior, d->choice, d->count) || !equal(expected, current, 512)) {
        return RB_RS_WZ_DRAFT_BAD;
    }
    return 0;
#endif
}

/* Reconstruct the unmodified four-file volume from the CD template.
   F6 also uses these exact sectors as the before-images for its four
   metadata writes. The original A/B records never move. */
void rb_draft_metadata(rb_u32 lba, rb_u8 *expected)
{
    rb_u16 j;
    clear(expected, 512);
    for (j = 0; j < sizeof(metadata) / sizeof(metadata[0]); ++j) {
        if (lba != metadata[j].lba) { continue; }
        rb_copy_bytes(expected, metadata[j].bytes, sizeof(metadata[j].bytes));
        rb_copy_bytes(expected + 510, metadata[j].signature, 2);
    }
}

static const char *records(rb_setup_plan *plan, draft *d)
{
    rb_u8 sector[512], physical[512], expected[512];
    rb_u16 i, file = 0, a_phase = 0;
    rb_u32 lba;
    const char *error;
    for (i = 0; i < RB_INSTALL_TABLES; ++i) {
        clear(rb_setup_original[i], 440);
        rb_copy_bytes(rb_setup_original[i] + 440, initial_tail[i], 72);
    }
    error = rb_setup_check_tables(plan, rb_setup_original);
    if (error) { return error; }
    d->phase = 0;
    d->vbr_crc = 0;
    clear((rb_u8 *)&d->volume, sizeof(d->volume));
    for (lba = DRAFT_START; lba <= file_lbas[STATE_B]; ++lba) {
        if (lba >= file_lbas[0] && lba != file_lbas[file]) { continue; }
        plan->error_lba = lba;
        if (rb_disk_read(lba, sector, 0) || rb_ata_copy_read(0, lba, physical)) { return RB_RS_FR_IO; }
        if (!equal(sector, physical, 512)) { return RB_RS_IP_CHANGED; }
        if (lba < file_lbas[0]) {
            rb_draft_metadata(lba, expected);
#ifdef RB_SETUP_HDD
            if (!rb_hdd_metadata(lba, sector, equal(sector, expected, 512))) { return RB_RS_WZ_DRAFT_OWNER; }
#else
            if (!equal(sector, expected, 512)) { return RB_RS_WZ_DRAFT_OWNER; }
#endif
        } else {
            if (file < STATE_A) {
                rb_copy_bytes(d->record[file], sector, 512);
                if (file == 1 && (error = select_draft(d)) != 0) { return error; }
            } else if (!equal(sector, empty_state, 512)) {
                if (d->degraded || !d->count) { return RB_RS_WZ_PLAN_BAD; }
                if (file == STATE_A) {
                    a_phase = generation(sector) == 7 ? RB_INSTALL_VERIFY :
                              generation(sector) == 5 ? RB_INSTALL_MEDIA_HANDOFF : RB_INSTALL_RECOVERY;
                    if (a_phase == RB_INSTALL_VERIFY && !read_volume(d, sector)) { return RB_RS_WZ_PLAN_BAD; }
                    encode_plan(expected, d, a_phase);
                } else {
                    /* The only new pairs after A5/B6 are A7/B6 and A7/B8.
                       Rebuild both sectors, including every later planned entry. */
                    if (a_phase == RB_INSTALL_VERIFY) {
                        if (generation(sector) == 6) {
                            encode_plan(expected, d, RB_INSTALL_SETUP);
                            d->phase = RB_INSTALL_VERIFY;
                        } else {
                            if (!d->staged) { return RB_RS_WZ_PLAN_BAD; }
                            rb_copy_bytes((rb_u8 *)&d->vbr_crc, sector + 64 + 20, 4);
                            if (d->volume.serial && d->volume.boot_crc != d->vbr_crc) { return RB_RS_WZ_PLAN_BAD; }
                            encode_plan(expected, d, RB_INSTALL_READY);
                            d->phase = RB_INSTALL_READY;
                        }
                    } else if (a_phase == RB_INSTALL_MEDIA_HANDOFF && generation(sector) == 6) {
                        if (!read_volume(d, sector)) { return RB_RS_WZ_PLAN_BAD; }
                        encode_plan(expected, d, RB_INSTALL_SETUP);
                        d->phase = RB_INSTALL_SETUP;
                    } else if (a_phase == RB_INSTALL_MEDIA_HANDOFF || (a_phase && generation(sector) == 4)) {
                        encode_plan(expected, d, RB_INSTALL_PREPARED);
                        d->phase = a_phase == RB_INSTALL_MEDIA_HANDOFF ? a_phase : RB_INSTALL_PREPARED;
                    } else {
                        encode_plan(expected, d, RB_INSTALL_PLANNED);
                        d->phase = a_phase ? a_phase : RB_INSTALL_PLANNED;
                    }
                }
                if (!equal(sector, expected, 512)) { return RB_RS_WZ_PLAN_BAD; }
            } else if (a_phase) { return RB_RS_WZ_PLAN_BAD; }
            rb_copy_bytes(expected, file < STATE_A ? blank : empty_state, 512);
            ++file;
        }
        if (!plan->single) {
            if (rb_ata_copy_read(1, lba, physical)) { return RB_RS_FR_IO; }
            if (!equal(physical, expected, 512)) { return RB_RS_WZ_DRAFT_BACKUP; }
        }
    }
    if (d->staged && a_phase != RB_INSTALL_VERIFY) { return RB_RS_WZ_PLAN_BAD; }
    if (plan->single && d->phase != RB_INSTALL_PREPARED && d->phase != RB_INSTALL_MEDIA_HANDOFF
            && d->phase != RB_INSTALL_SETUP && d->phase != RB_INSTALL_VERIFY && d->phase != RB_INSTALL_READY) {
        return RB_RS_WZ_PAIR_BIOS;
    }
    if (!a_phase && !equal((const rb_u8 *)plan->base.tables, (const rb_u8 *)rb_setup_original,
                        sizeof(rb_setup_original))) { return RB_RS_IP_LAYOUT; }
    return rb_setup_check_tables(plan, rb_setup_original);
}

static const char *observe(rb_setup_plan *plan, draft *d, int saving)
{
    const char *error = rb_setup_scan(plan, saving);
    return error ? error : records(plan, d);
}

static const char *restore_order(rb_setup_plan *plan)
{
    rb_u16 i, item;
    const char *error;
    for (i = 0; i < live.count; ++i) {
        item = live.choice[i];
#ifdef RB_SETUP_SECOND
        /* Only programs checking the approved position may accept
           its nonempty FAT. F1 still requires a blank third target. */
#ifdef RB_RESCAN
        if (i && i < rb_rescan_count && live.phase == RB_INSTALL_READY && live.staged && plan->single) {
#elif defined(RB_SETUP_FAT3) || defined(RB_SETUP_RUN3) || defined(RB_SETUP_TRIO)
        if ((i == 1 || i == 2) && live.phase == RB_INSTALL_READY && live.staged && plan->single) {
#else
        if (i == 1 && live.phase == RB_INSTALL_READY && live.staged && plan->single) {
#endif
            plan->targets[choices[item].slot].occupied = RB_INSTALL_NO_LBA;
        }
#endif
        /* The first target has its own preparation or installation proof. */
        if (!i && live.phase && live.phase != RB_INSTALL_PLANNED) {
            plan->order[plan->count++] = choices[item].slot;
            plan->targets[choices[item].slot].os = choices[item].os;
            continue;
        }
        error = rb_setup_assign(plan, choices[item].slot, choices[item].os);
        if (error) { return error; }
    }
    return 0;
}

/* After the initial layout scan, two fixed reads distinguish a fresh pair
   from a possible plan. Only the complete observation may expose a plan. */
const char *rb_draft_resume(rb_setup_plan *plan, rb_u16 *phase)
{
    rb_u8 sector[512];
    rb_u16 i;
    const char *error;
    *phase = 0;
#ifndef RB_SETUP_RESTART
    pending = NONE;
#endif
    for (i = STATE_A; i <= STATE_B; ++i) {
        plan->error_lba = file_lbas[i];
        if (rb_disk_read(file_lbas[i], sector, 0)) { return RB_RS_FR_IO; }
        if (!equal(sector, empty_state, 512)) {
            /* A nonempty A is only a hint to probe for a detached backup.
               No single-disk operation is available until B is also proven. */
            plan->single = i == STATE_A && rb_setup_single_disk();
            error = observe(plan, &live, 0);
            if (error) { return error; }
            if (!live.phase) { return RB_RS_IP_CHANGED; }
            *phase = live.phase;
            shown = live;
            return restore_order(plan);
        }
    }
    plan->error_lba = RB_INSTALL_NO_LBA;
    return 0;
}

#ifndef RB_SETUP_RESTART
const char *rb_draft_load(rb_setup_plan *plan, const char **message)
{
    const char *error;
    pending = NONE;
    if (plan->count) { return RB_RS_WZ_DRAFT_BUSY; }
    error = observe(plan, &live, 0);
    if (error) { return error; }
    if (live.phase) { return RB_RS_WZ_PLAN_LOCKED; }
    *message = live.degraded ? RB_RS_WZ_DRAFT_DAMAGED :
        (live.count ? RB_RS_WZ_DRAFT_LOADED : RB_RS_WZ_DRAFT_EMPTY);
    return restore_order(plan);
}
#endif

static int matches(const rb_setup_plan *plan, const draft *d)
{
    rb_u16 i, item;
    if (plan->count != d->count) { return 0; }
    for (i = 0; i < d->count; ++i) {
        item = d->choice[i];
        if (choices[item].slot != plan->order[i] ||
                choices[item].os != plan->targets[plan->order[i]].os) { return 0; }
    }
    return 1;
}

#ifndef RB_SETUP_RESTART
static const char *build(const rb_setup_plan *plan, rb_u8 *record)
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
    return next_draft(record, shown.record[shown.source], items, plan->count) ? 0 : RB_RS_WZ_DRAFT_MAX;
}

const char *rb_draft_prepare(rb_setup_plan *plan, rb_draft_review *r)
{
    const char *error;
    pending = NONE;
    error = observe(plan, &shown, 1);
    if (error) { return error; }
    if (shown.phase) { return RB_RS_WZ_PLAN_LOCKED; }
    if (shown.degraded) { return RB_RS_WZ_DRAFT_BAD; }
    r->generation = shown.generation;
    r->unchanged = matches(plan, &shown);
    if (r->unchanged) { return 0; }
    if (shown.generation == 0xffffffffUL) { return RB_RS_WZ_DRAFT_MAX; }
    r->file = 1 - shown.source;
    r->lba = file_lbas[r->file];
    r->previous = generation(shown.record[r->file]);
    r->generation = shown.generation + 1;
    error = build(plan, proposed);
    if (error) { return error; }
    if (!rb_ide_can_flush()) { return RB_RS_FW_FLUSH; }
    pending = SAVE_DRAFT;
    return 0;
}

const char *rb_draft_prepare_plan(rb_setup_plan *plan, rb_draft_review *r)
{
    rb_u32 saved = r->generation;
    const char *error = rb_draft_prepare(plan, r);
    pending = NONE;
    if (error) { return error; }
    if (!r->unchanged || r->generation != saved) { return RB_RS_IP_CHANGED; }
    if (!rb_ide_can_flush()) { return RB_RS_FW_FLUSH; }
    r->previous = 1;
    r->generation = 2;
    r->lba = file_lbas[STATE_B];
    encode_plan(proposed, &shown, RB_INSTALL_PLANNED);
    pending = SAVE_PLAN;
    return 0;
}

#endif

#if !defined(RB_SETUP_RESTART) || defined(RB_SETUP_HDD)
/* Display the exact proposed or observed bytes. Legacy drafts implicitly
   start at revision one. The plan confirmation reuses the saved selection. */
rb_u32 rb_draft_identity(rb_u16 index, rb_u8 *id)
{
#ifdef RB_SETUP_RESTART
    const rb_u8 *record = shown.record[shown.source];
#else
    const rb_u8 *record = pending == SAVE_DRAFT ? proposed : shown.record[shown.source];
#endif
    const rb_u8 *entry = record + 64 + stride(record) * index;
    rb_u32 revision = 1;
    rb_copy_bytes(id, entry + ID, 8);
    if (record[8] == CURRENT) { rb_copy_bytes((rb_u8 *)&revision, entry + REVISION, 4); }
    return revision;
}
#endif

#ifndef RB_SETUP_RESTART
void rb_draft_cancel(void)
{
    pending = NONE;
}

static const char *revalidate(rb_setup_plan *plan, int planning)
{
    rb_u8 actual[512];
    const char *error = observe(plan, &live, 1);
    if (!error && !planning) { error = build(plan, actual); }
    if (error) { return error; }
    if (live.phase || (planning ? !matches(plan, &shown) : !equal(actual, proposed, 512))
            || !equal((const rb_u8 *)live.record,
            (const rb_u8 *)shown.record, sizeof(shown.record))) { return RB_RS_IP_CHANGED; }
    if (planning) {
        encode_plan(actual, &live, RB_INSTALL_PLANNED);
        if (!equal(actual, proposed, 512)) { return RB_RS_IP_CHANGED; }
    }
    return 0;
}

const char *rb_draft_commit(rb_setup_plan *plan, rb_setup_progress progress)
{
    rb_u8 actual[512];
    int planning = pending == SAVE_PLAN;
    rb_u16 file = 1 - shown.source;
    const char *error;
    if (!pending || plan->single) { return RB_RS_WZ_DRAFT_BAD; }
    pending = NONE;
    if (planning && !progress) { return RB_RS_WZ_PLAN_BAD; }
    error = revalidate(plan, planning);
    if (!error && planning) {
        error = rb_setup_check_pair(plan, progress);
        if (!error) { error = revalidate(plan, 1); }
    }
    if (error) { return error; }
    if (!rb_ide_can_flush()) { return RB_RS_FW_FLUSH; }
    plan->error_lba = file_lbas[planning ? STATE_B : file];
    if (rb_ata_copy_read(0, plan->error_lba, actual) ||
            !equal(actual, planning ? empty_state : shown.record[file], 512)) { return RB_RS_IP_CHANGED; }
    if (rb_ata_install_write(planning ? WRITE_STATE_B : file, proposed)) { return RB_RS_WZ_DRAFT_IO; }
    error = observe(plan, &live, 1);
    if (planning) {
        if (error || live.phase != RB_INSTALL_PLANNED || !equal((const rb_u8 *)live.record,
                (const rb_u8 *)shown.record, sizeof(shown.record))) { return RB_RS_WZ_DRAFT_IO; }
        return 0;
    }
    if (error || live.phase || live.source != file || !equal(live.record[file], proposed, 512)
            || !equal(live.record[shown.source], shown.record[shown.source], 512)) {
        return RB_RS_WZ_DRAFT_IO;
    }
    shown = live; /* The saved review displays the verified on-disk identities. */
    return 0;
}

#endif

#ifdef RB_HDD_OBSERVER
const rb_u8 *rb_draft_table_tail(rb_u16 index)
{
    return initial_tail[index];
}
#endif

/* Pin both configuration copies and the ordered selection across the review,
   data scan and every individual write. The original L2 files on the other
   master remain immutable, including throughout a resumed preparation. */
const char *rb_draft_verify(rb_setup_plan *plan, rb_u16 phase)
{
    const char *error = rb_setup_reprobe(plan);
    if (!error) { error = records(plan, &live); }
    if (error) { return error; }
    if (!phase || live.phase != phase || live.vbr_crc != shown.vbr_crc
            || !equal((const rb_u8 *)&live.volume, (const rb_u8 *)&shown.volume, sizeof(live.volume))
            || !matches(plan, &shown)
            || !equal((const rb_u8 *)shown.record, (const rb_u8 *)live.record, sizeof(shown.record))) {
        return RB_RS_IP_CHANGED;
    }
    return 0;
}

#ifdef RB_SETUP_RESTART
const rb_setup_volume *rb_trial_volume(void)
{
    return &shown.volume;
}

void rb_trial_get(rb_trial_info *info)
{
    info->config_file = 1 - shown.source;
    info->config_lba = file_lbas[info->config_file];
    info->generation = shown.generation;
    info->staged = shown.staged;
    info->config_crc = rb_crc32(shown.record[shown.source], 508);
    info->vbr_crc = shown.vbr_crc;
}

#endif

#if defined(RB_SETUP_RESTART) && !defined(RB_SETUP_HDD) && !defined(RB_SETUP_RUN3)
/* A/B proves the first approval and the order. The caller checks any
   additional installed volume and its separate receipts on both sides
   of this scan. A clean span alone cannot authorize a transition. */
static const char *next_plan(rb_setup_plan *plan, rb_u16 step)
{
    rb_u16 slot;
    const rb_partition *p;
    const rb_setup_target *t;
    rb_fat_plan fat;
    const char *error = rb_draft_verify(plan, RB_INSTALL_READY);
    if (error) { return error; }
    /* Verification just refreshed the partition scan and matched the full
       table set, disk identity, geometry and ordered configuration. */
    slot = plan->order[step];
    p = &rb_draft_scan()->entries[slot];
    t = &plan->targets[slot];
    if (p->start != t->start || p->sectors != t->end - t->start + 1
            || rb_plan_primary_fat(&fat, p, plan->base.tables[0] + 446 + 16 * slot,
                                   &plan->base.disk, plan->base.geometry, 0)
            || !equal((const rb_u8 *)&t->fat, (const rb_u8 *)&fat, sizeof(fat))) {
        return RB_RS_IP_CHANGED;
    }
    return 0;
}

const char *rb_trial_check_next(rb_setup_plan *plan, rb_u16 step, rb_setup_progress progress)
{
    const rb_setup_target *t;
    rb_u32 start;
    const char *error;
    if (!plan->single || !step || step >= plan->count || !shown.staged || !progress) {
        return RB_RS_WZ_PLAN_BAD;
    }
    error = next_plan(plan, step);
    if (error) { return error; }
    t = &plan->targets[plan->order[step]];
#if (defined(RB_SETUP_SECOND) && !defined(RB_SETUP_FOLLOW)) || defined(RB_SETUP_FAT3)
    /* Only F4 and F9 check a recoverable metadata prefix separately. */
    if (step != RB_FORMAT_STEP) { return RB_RS_WZ_PLAN_BAD; }
    start = rb_fat_metadata_last(&t->fat);
    if (start < t->start || start >= t->end) { return RB_RS_IP_LAYOUT; }
    ++start;
#else
    start = t->start;
#endif
    error = rb_setup_check_span(plan, step, start, progress);
    return error ? error : next_plan(plan, step);
}
#endif

#if !defined(RB_SETUP_HDD) && !defined(RB_SETUP_SWITCH)
#ifdef RB_SETUP_RESTART
/* Publish the flags in the older configuration sector while A7 still
   blocks all boots. Recheck both copies before B8 can be considered. */
const char *rb_trial_stage(rb_setup_plan *plan)
{
    rb_u8 sector[512];
    rb_u16 file = 1 - shown.source;
    const char *error;
    if (!plan->single || shown.staged || shown.generation == 0xffffffffUL) {
        return RB_RS_WZ_PLAN_BAD;
    }
    error = rb_draft_verify(plan, RB_INSTALL_VERIFY);
    if (error) { return error; }
    if (!rb_ide_can_flush()) { return RB_RS_FW_FLUSH; }
    plan->error_lba = file_lbas[file];
    if (rb_ata_copy_read(0, plan->error_lba, sector) || !equal(sector, shown.record[file], 512)) {
        return RB_RS_IP_CHANGED;
    }
    approved_config(proposed, &shown);
    if (rb_ata_install_write(file, proposed) || rb_ata_copy_read(0, plan->error_lba, sector)
            || !equal(sector, proposed, 512)) { return RB_RS_WZ_DRAFT_IO; }
    rb_copy_bytes(shown.record[file], proposed, 512);
    shown.staged = 1;
    return rb_draft_verify(plan, RB_INSTALL_VERIFY);
}

const char *rb_trial_advance(rb_setup_plan *plan, rb_u16 phase, rb_u32 vbr_crc,
                             const rb_setup_volume *adopt)
#else
const char *rb_draft_advance(rb_setup_plan *plan, rb_u16 phase)
#endif
{
    rb_u8 sector[512];
    const char *error;
#ifdef RB_SETUP_RESTART
    int write_a = phase == RB_INSTALL_VERIFY, hold = 0;
    rb_u16 previous, replaced;
    if (!plan->single || (adopt && (phase != RB_INSTALL_SETUP || !shown.count
            || shown.volume.serial || !valid_volume(&shown, adopt)))) {
        return RB_RS_WZ_PLAN_BAD;
    }
    if (phase == RB_INSTALL_SETUP) {
        previous = RB_INSTALL_MEDIA_HANDOFF; replaced = RB_INSTALL_PREPARED;
    } else if (write_a && shown.generation != 0xffffffffUL) {
        previous = RB_INSTALL_SETUP; replaced = RB_INSTALL_MEDIA_HANDOFF;
    } else if (phase == RB_INSTALL_READY && shown.staged) {
        previous = RB_INSTALL_VERIFY; replaced = RB_INSTALL_SETUP;
    } else { return RB_RS_WZ_PLAN_BAD; }
    error = rb_draft_verify(plan, previous);
    if (!error) { encode_plan(proposed, &shown, replaced); }
#else
    int hold = phase == RB_INSTALL_RECOVERY;
    int handoff = phase == RB_INSTALL_MEDIA_HANDOFF;
    int write_a = hold || handoff;
    if (plan->single != handoff || (!hold && !handoff && phase != RB_INSTALL_PREPARED)) {
        return RB_RS_WZ_PLAN_BAD;
    }
    error = rb_draft_verify(plan, handoff ? RB_INSTALL_PREPARED :
                           (hold ? RB_INSTALL_PLANNED : RB_INSTALL_RECOVERY));
    if (!error && !hold) { encode_plan(proposed, &shown, handoff ? RB_INSTALL_RECOVERY : RB_INSTALL_PLANNED); }
#endif
    if (error) { return error; }
    if (!rb_ide_can_flush()) { return RB_RS_FW_FLUSH; }
    plan->error_lba = file_lbas[write_a ? STATE_A : STATE_B];
    if (rb_ata_copy_read(0, plan->error_lba, sector)
            || !equal(sector, hold ? empty_state : proposed, 512)) { return RB_RS_IP_CHANGED; }
#ifdef RB_SETUP_RESTART
    if (adopt) { shown.volume = *adopt; }
    if (phase == RB_INSTALL_READY) { shown.vbr_crc = vbr_crc; }
#endif
    encode_plan(proposed, &shown, phase);
    if (rb_ata_install_write(write_a ? WRITE_STATE_A : WRITE_STATE_B, proposed)
            || rb_ata_copy_read(0, plan->error_lba, sector)
            || !equal(sector, proposed, 512)) { return RB_RS_WZ_DRAFT_IO; }
    return rb_draft_verify(plan, phase);
}
#endif
