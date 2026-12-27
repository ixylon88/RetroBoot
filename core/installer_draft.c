/* Pre-installation RBCFG v2 drafts and the RBSTATE v1 preparation history. */
#include "installer_draft.h"
#include "config.h"
#include "ide_pair.h"
#include "mbr_compare.h"
#include "rescue_text.h"
#include "installer_draft_data.h"

rb_install_tables rb_setup_original;

typedef struct {
    rb_u8 record[2][512];
    rb_u16 source, degraded, count, choice[RB_SETUP_SLOTS], phase;
    rb_u32 generation, vbr_crc;
    rb_u16 staged;
} draft;

static draft shown, live;
#ifndef RB_SETUP_HDD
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

/* The fixture codecs supply the fixed fields. Each distinct save reserves
   fresh IDs by putting its generation in the upper half of each ID. */
static void encode(rb_u8 *record, rb_u32 gen, const rb_u16 *items, rb_u16 count)
{
    rb_u16 i;
    rb_copy_bytes(record, blank, 512);
    rb_copy_bytes(record + 16, (const rb_u8 *)&gen, 4);
    record[36] = (rb_u8)count;
    for (i = 0; i < count; ++i) {
        rb_u8 *entry = record + 64 + 52 * i;
#ifdef RB_COMPACT_CHOICES
        rb_u16 slot = choices[items[i]].slot;
        rb_copy_bytes(entry, slot_data[slot].prefix, 18);
        rb_copy_bytes(entry + 18, name_code[choices[items[i]].os], 28);
        entry[46] = (rb_u8)(slot + 1);
#else
        rb_copy_bytes(entry, choices[items[i]].bytes, 48);
#endif
        rb_copy_bytes(entry + 48, (const rb_u8 *)&gen, 4);
    }
    seal(record);
}

/* Only entry zero can leave planned. Only READY may carry a VBR claim. */
static void encode_plan(rb_u8 *record, const draft *d, rb_u16 phase)
{
    static const rb_u8 generations[] = {0, 2, 4, 5, 6, 7, 8, 3};
    rb_u16 i;
    rb_copy_bytes(record, empty_state, 512);
    record[16] = generations[phase];
    record[36] = (rb_u8)d->count;
    for (i = 0; i < d->count; ++i) {
        rb_u8 *entry = record + 64 + 64 * i;
#ifdef RB_COMPACT_CHOICES
        rb_u16 item = d->choice[i];
        rb_copy_bytes(entry, slot_data[choices[item].slot].planned, 20);
        rb_copy_bytes(entry, name_code[choices[item].os] + 26, 2);
#else
        rb_copy_bytes(entry, choices[d->choice[i]].planned, 20);
#endif
        rb_copy_bytes(entry + 4, (const rb_u8 *)&d->generation, 4);
    }
    record[64 + 19] = (rb_u8)phase;
    if (phase == RB_INSTALL_READY) {
        rb_copy_bytes(record + 64 + 20, (const rb_u8 *)&d->vbr_crc, 4);
    }
    seal(record);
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
#ifdef RB_COMPACT_CHOICES
            /* Locate by slot and code. The comparison below still checks
               the entire regenerated sector including the immutable name. */
            const rb_u8 *id = record + 64 + 52 * i + 44;
            if (id[2] == choices[j].slot + 1 && equal(id, name_code[choices[j].os] + 26, 2)) { break; }
#else
            if (equal(record + 64 + 52 * i, choices[j].bytes, 48)) { break; }
#endif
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
    d->staged = selected.config.count && selected.config.entries[0].approved;
    if (d->staged) {
        rb_u8 expected[512];
        /* The unmodified draft remains the identity anchor after approval. */
        d->source = 1 - d->source;
        d->generation = generation(d->record[d->source]);
        if (selected.copies[0] || selected.copies[1] || d->generation < 2
                || d->generation == 0xffffffffUL
                || !canonical(d->record[d->source], d->source, d->choice)) {
            return RB_RS_WZ_DRAFT_BAD;
        }
        approved_config(expected, d);
        return equal(expected, d->record[1 - d->source], 512) ? 0 : RB_RS_WZ_DRAFT_BAD;
    }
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
                            encode_plan(expected, d, RB_INSTALL_READY);
                            d->phase = RB_INSTALL_READY;
                        }
                    } else if (a_phase == RB_INSTALL_MEDIA_HANDOFF && generation(sector) == 6) {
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
        /* Only the first slot of a held plan may already have FAT bytes.
           The preparation reader proves every one of them before display. */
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

#ifndef RB_SETUP_RESTART
const char *rb_draft_prepare(rb_setup_plan *plan, rb_draft_review *r)
{
    const char *error;
    pending = NONE;
    error = observe(plan, &shown, 1);
    if (error) { return error; }
    if (shown.phase) { return RB_RS_WZ_PLAN_LOCKED; }
    if (shown.degraded) { return RB_RS_WZ_DRAFT_BAD; }
    error = build(plan, shown.generation, proposed);
    if (error) { return error; }
    r->generation = shown.generation;
    r->unchanged = equal(proposed, shown.record[shown.source], 512);
    if (r->unchanged) { return 0; }
    if (shown.generation == 0xffffffffUL) { return RB_RS_WZ_DRAFT_MAX; }
    r->file = 1 - shown.source;
    r->lba = file_lbas[r->file];
    r->previous = generation(shown.record[r->file]);
    r->generation = shown.generation + 1;
    error = build(plan, r->generation, proposed);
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

void rb_draft_cancel(void)
{
    pending = NONE;
}

static const char *revalidate(rb_setup_plan *plan, int planning)
{
    rb_u8 actual[512];
    const char *error = observe(plan, &live, 1);
    if (!error) { error = build(plan, planning ? shown.generation : shown.generation + 1, actual); }
    if (error) { return error; }
    if (live.phase || !equal(actual, planning ? shown.record[shown.source] : proposed, 512)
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
    return 0;
}

#endif

/* Pin both configuration copies and the ordered selection across the review,
   data scan and every individual write. The original L2 files on the other
   master remain immutable, including throughout a resumed preparation. */
const char *rb_draft_verify(rb_setup_plan *plan, rb_u16 phase)
{
    rb_u8 actual[512];
    const char *error = rb_setup_reprobe(plan);
    if (!error) { error = records(plan, &live); }
    if (!error) { error = build(plan, shown.generation, actual); }
    if (error) { return error; }
    if (!phase || live.phase != phase || live.vbr_crc != shown.vbr_crc
            || !equal(actual, shown.record[shown.source], 512)
            || !equal((const rb_u8 *)shown.record, (const rb_u8 *)live.record, sizeof(shown.record))) {
        return RB_RS_IP_CHANGED;
    }
    return 0;
}

#ifdef RB_SETUP_RESTART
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

#ifndef RB_SETUP_HDD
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

const char *rb_trial_advance(rb_setup_plan *plan, rb_u16 phase, rb_u32 vbr_crc)
#else
const char *rb_draft_advance(rb_setup_plan *plan, rb_u16 phase)
#endif
{
    rb_u8 sector[512];
    const char *error;
#ifdef RB_SETUP_RESTART
    int write_a = phase == RB_INSTALL_VERIFY, hold = 0;
    rb_u16 previous, replaced;
    if (!plan->single) { return RB_RS_WZ_PLAN_BAD; }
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
    if (phase == RB_INSTALL_READY) { shown.vbr_crc = vbr_crc; }
#endif
    encode_plan(proposed, &shown, phase);
    if (rb_ata_install_write(write_a ? WRITE_STATE_A : WRITE_STATE_B, proposed)
            || rb_ata_copy_read(0, plan->error_lba, sector)
            || !equal(sector, proposed, 512)) { return RB_RS_WZ_DRAFT_IO; }
    return rb_draft_verify(plan, phase);
}
#endif
