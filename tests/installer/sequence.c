/* Host exercise of the wizard and F5, compiled once for each program.
   Only the four L2 files are writable. No raw device or guest media. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "installer_draft.c"
#include "fat_image.h"

typedef rb_u8 sector[512];
static sector disk[4], initial, ordered, approved, states[9];
static rb_install_tables original, tables;
static rb_setup_plan plan;
static rb_u16 count, slots[3], systems[3], detached, occupied;
static unsigned int writes, number;
#ifdef RB_SETUP_RESTART
#define RB_PAIR_VIEWS 1
#include "installer_follow.h"
#include "installer_second_data.h"
/* Use the production renderer for cut tests. The synthetic BIOS scan
   below still represents occupancy with just one VBR per target. */
#define rb_fat_metadata_last image_metadata_last
#include "fat_image.c"
#undef rb_fat_metadata_last
enum { CLEAN, BUSY, CANCEL, CHANGED, IO_ERROR };
static rb_u16 scan, expected_step;
static rb_u32 start, length, seen;
#endif

static void fail(int line, const char *why)
{
    rb_u16 i;
    fprintf(stderr, "Vector %u at line %d", number, line);
    for (i = 0; i < count; ++i) { fprintf(stderr, " P%d/%d", slots[i]+1, systems[i]+1); }
    fprintf(stderr, " - %s\n", why);
    exit(1);
}

#define CHECK(test) do { if (!(test)) { fail(__LINE__, #test); } } while (0)
#define OK(call) do { const char *err = (call); if (err) { fail(__LINE__, err); } } while (0)

/* Synthetic geometry, media and I/O. Only the VBR stands in for FAT
   occupancy. Span reads are simulated, actual media checks run in QEMU. */
void rb_putc(rb_u16 ch) { (void)ch; }
void rb_dos_geometry(rb_u16 *g) { g[0] = 973; g[1] = 255; g[2] = 63; }
rb_u16 rb_rescue_probe(rb_rescue_device *d)
{
    memset(d, 0, sizeof(*d));
    d->drive = 0x80; d->mode = 1; d->heads = 255; d->sectors_per_track = 63;
    d->capacity_low = rb_install_capacity;
    return 0;
}
int rb_ide_can_flush(void) { return 1; }
rb_u16 rb_setup_pair_ready(void) { return !detached; }
rb_u16 rb_media_check_devices(rb_u8 *detail) { *detail = 0; return !detached; }
const char *rb_ide_check_installer(rb_u32 lo, rb_u32 hi, int single)
{
    return lo == rb_install_capacity && !hi && single == detached ? 0 : "wrong disk pair";
}
rb_u16 rb_pair_zero_span(rb_u32 first, rb_u16 n, rb_u16 drive)
{
#ifdef RB_SETUP_RESTART
    /* Compare each request with the input vector's next primary.
       The first request covers the tail. All others advance from the start. */
    CHECK(detached && count > expected_step && drive == 0x80);
    CHECK(n && n <= 32 && seen + n <= length);
    CHECK(first == start + (seen ? seen - 32 : length - 32));
    if (scan == BUSY) { CHECK(!seen && n == 32); return n; }
    if (scan == IO_ERROR && seen) { return 0xffff; }
    seen += n;
#else
    CHECK(!detached && (drive == 0x80 || drive == 0x81) && first && n && n <= 32);
#endif
    return 0;
}
rb_u32 rb_fat_metadata_last(const rb_fat_plan *fat) { return fat->fat1 - fat->reserved; }

rb_u16 rb_ata_copy_read(rb_u16 channel, rb_u32 lba, rb_u8 *out)
{
    rb_u16 i;
    rb_u32 start;
    CHECK(channel == 0 || (channel == 1 && !detached));
    for (i = 0; i < RB_INSTALL_TABLES; ++i) {
        if (lba == rb_install_table_lba(i)) {
            memcpy(out, channel ? original[i] : tables[i], 512);
            return 0;
        }
    }
    for (i = 0; i < 4; ++i) {
        if (lba == file_lbas[i]) {
            memcpy(out, channel ? (i < 2 ? blank : empty_state) : disk[i], 512);
            return 0;
        }
    }
    if (lba >= DRAFT_START && lba < file_lbas[0]) { rb_draft_metadata(lba, out); return 0; }
    memset(out, 0, 512);
    if (lba == 1 || lba == rb_install_capacity - 1) { return 0; }
    for (i = 0; i < 3; ++i) {
        memcpy(&start, original[0] + 454 + 16 * i, 4);
        if (lba == start) { out[0] = !channel && (occupied & (1U << i)); return 0; }
    }
    return 1;
}

rb_u16 rb_disk_read(rb_u32 lba, rb_u8 *out, void *ctx)
{
    (void)ctx;
    return rb_ata_copy_read(0, lba, out);
}

rb_u16 rb_ata_install_write(rb_u16 index, const rb_u8 *data)
{
    static const rb_u16 files[] = {0, 1, STATE_B, STATE_A};
    CHECK(index < 4 && !writes);
    ++writes;
    memcpy(disk[files[index]], data, 512);
    return 0;
}

static void written(rb_u16 file, const sector expected)
{
    CHECK(writes == 1 && !memcmp(disk[file], expected, 512));
    writes = 0;
}

static void reset_reader(void)
{
    memset(&shown, 0, sizeof(shown));
    memset(&live, 0, sizeof(live));
    memset(&plan, 0, sizeof(plan));
}

static void resume(rb_u16 expected)
{
    rb_u16 i, phase;
    reset_reader();
    OK(rb_draft_resume(&plan, &phase));
    CHECK(!writes && phase == expected && plan.count == count);
    for (i = 0; i < count; ++i) {
        CHECK(plan.order[i] == slots[i] && plan.targets[slots[i]].os == systems[i]);
    }
    OK(rb_draft_verify(&plan, expected));
}

#ifndef RB_SETUP_RESTART
static int progress(rb_u16 step, rb_u32 done, rb_u32 total)
{
    return step < count && done <= total;
}

static void wizard(void)
{
    rb_u16 i, j;
    rb_draft_review review;
    rb_install_tables view, expected;
    const char *message;
    reset_reader();
    memcpy(disk[0], blank, 512); memcpy(disk[1], blank, 512);
    memcpy(disk[2], empty_state, 512); memcpy(disk[3], empty_state, 512);
    detached = occupied = 0;
    OK(rb_setup_scan(&plan, 0));
    for (i = 0; i < 3; ++i) {
        for (j = 0; j < count; ++j) {
            if (slots[j] == i) { OK(rb_setup_assign(&plan, i, systems[j])); }
        }
    }
    OK(rb_draft_prepare(&plan, &review));
    OK(rb_draft_commit(&plan, 0));
    written(1, initial);
    for (i = 0; i < count; ++i) { OK(rb_setup_assign(&plan, slots[i], RB_INSTALL_UNASSIGNED)); }
    for (i = 0; i < count; ++i) { OK(rb_setup_assign(&plan, slots[i], systems[i])); }
    OK(rb_draft_prepare(&plan, &review));
    if (generation(ordered) == 3) {
        CHECK(!review.unchanged);
        OK(rb_draft_commit(&plan, 0));
        written(0, ordered);
    } else { CHECK(review.unchanged && !writes); }
    reset_reader();
    OK(rb_draft_load(&plan, &message));
    CHECK(plan.count == count);
    /* Compare all four sectors, including the final return of L1/L3. */
    for (i = 0; i <= count + 1; ++i) {
        rb_setup_view(&plan, i, view);
        memcpy(expected, original, sizeof(expected));
        if (i) {
            rb_u16 target = slots[i > count ? count - 1 : i - 1];
            for (j = 0; j < 3; ++j) {
                expected[0][446 + 16*j] = j == target ? 0x80 : 0;
                expected[0][450 + 16*j] &= 0xef;
                if (j != target) { expected[0][450 + 16*j] |= 0x10; }
            }
            if (i <= count) { expected[1][450] |= 0x10; expected[3][450] |= 0x10; }
        }
        CHECK(!memcmp(view, expected, sizeof(view)));
    }
    /* A target that became occupied after review must veto the whole plan,
       including when it is the last selection. */
    occupied = 1U << slots[count - 1];
    message = rb_draft_prepare_plan(&plan, &review);
    CHECK(message && !strcmp(message, RB_RS_WZ_OCCUPIED) && !writes);
    occupied = 0;
    OK(rb_draft_prepare_plan(&plan, &review));
    OK(rb_draft_commit(&plan, progress));
    written(STATE_B, states[2]);
    resume(RB_INSTALL_PLANNED);
    OK(rb_draft_advance(&plan, RB_INSTALL_RECOVERY));
    written(STATE_A, states[3]);
    rb_setup_view(&plan, 1, tables);
    occupied = 1U << slots[0];
    resume(RB_INSTALL_RECOVERY);
    OK(rb_draft_advance(&plan, RB_INSTALL_PREPARED));
    written(STATE_B, states[4]);
    detached = 1;
    resume(RB_INSTALL_PREPARED);
    OK(rb_draft_advance(&plan, RB_INSTALL_MEDIA_HANDOFF));
    written(STATE_A, states[5]);
    resume(RB_INSTALL_MEDIA_HANDOFF);
}
#else
static int next_progress(rb_u16 step, rb_u32 done, rb_u32 total)
{
    CHECK(step == expected_step && done == seen && total == length);
    if (scan == CHANGED && done == total) { disk[STATE_B][0] ^= 1; }
    return scan != CANCEL;
}

static void check_next(rb_u16 step)
{
    const char *error;
    rb_setup_target *t;
    seen = 0;
    expected_step = step;
    if (!step || count <= step) {
        CHECK(rb_trial_check_next(&plan, step, next_progress) && !seen && !writes);
        return;
    }
    memcpy(&start, original[0] + 454 + 16 * slots[step], 4);
    memcpy(&length, original[0] + 458 + 16 * slots[step], 4);
    t = &plan.targets[slots[step]];
    plan.order[step] = slots[0];
    CHECK(rb_trial_check_next(&plan, step, next_progress) && !seen && !writes);
    plan.order[step] = slots[step];
    --t->end;
    CHECK(rb_trial_check_next(&plan, step, next_progress) && !seen && !writes);
    ++t->end;
    t->fat.bits ^= 1;
    CHECK(rb_trial_check_next(&plan, step, next_progress) && !seen && !writes);
    t->fat.bits ^= 1;
    scan = CANCEL;
    error = rb_trial_check_next(&plan, step, next_progress);
    CHECK(error && !strcmp(error, RB_RS_FR_CANCEL) && !seen && !writes);
    scan = BUSY;
    error = rb_trial_check_next(&plan, step, next_progress);
    CHECK(error && !strcmp(error, RB_RS_WZ_USED) && !seen && !writes);
    CHECK(plan.error_lba == start + length - 1);
    scan = IO_ERROR;
    error = rb_trial_check_next(&plan, step, next_progress);
    CHECK(error && !strcmp(error, RB_RS_FP_IO) && seen == 32 && !writes);
    CHECK(plan.error_lba == start);
    seen = 0;
    scan = CHANGED;
    CHECK(rb_trial_check_next(&plan, step, next_progress) && seen == length && !writes);
    disk[STATE_B][0] ^= 1;
    seen = 0;
    scan = CLEAN;
    OK(rb_trial_check_next(&plan, step, next_progress));
    CHECK(seen == length && !writes);
}

/* Every byte boundary in F4/F3 and F9/F10. Even a complete later sector
   cannot advance a gap. A foreign last byte is never a torn write. */
static void append_cuts(rb_u16 i, const rb_u8 *data)
{
    rb_second_prefix p;
    rb_u16 j;
    sector live;
    memset(live, 0, 512);
    for (j = 0; j <= 512; ++j) {
        p.done = i;
        p.cut = 0;
        CHECK(second_accept(&p, i, live, data));
        CHECK(p.done == i + !memcmp(live, data, 512));
        if (p.done == i) {
            CHECK(p.cut <= j && !memcmp(live, data, p.cut));
            CHECK(!p.cut || live[p.cut - 1]);
            CHECK(!second_accept(&p, i + 1, data, data));
        }
        if (j < 512) { live[j] = data[j]; }
    }
    p.done = i;
    live[511] = data[511] == 1 ? 2 : 1;
    CHECK(!second_accept(&p, i, live, data));
}

/* Replace a synthetic bootstrap and stamp it only after the RUN write.
   This checks F3 and F10 receipts without embedding any Windows code. */
static void clock_checks(rb_u16 step, rb_u32 media, rb_u32 start, const rb_setup_volume *v)
{
    static int checked[3];
    sector before, guest, live, expected;
    rb_u32 blank, stamped;
    rb_follow_mbr binding;
    rb_u16 i;
    if (checked[step]) { return; }
    checked[step] = 1;
    memset(before, 0, sizeof(before));
    memcpy(guest, before, sizeof(guest));
    guest[0] = 1;
    blank = rb_crc32(guest, 512);
    guest[220] = 0x80;
    guest[223] = 0x12;
    stamped = rb_crc32(guest, 512);
    follow_bind(&binding, guest, before);
    CHECK(binding.initial == blank && binding.current == stamped && stamped != blank);
    for (i = 0; i < FOLLOW_DONE; ++i) {
        follow_record(live, step, i, media, blank, start, v);
        follow_expected(expected, live, step, i, media, &binding, start, v);
        CHECK(equal(expected, live, 512) == (i == FOLLOW_RUN));
        memset(live + 508, 0, 4);
        follow_expected(expected, live, step, i, media, &binding, start, v);
        CHECK(equal(expected + 12, (const rb_u8 *)&stamped, 4));
        follow_record(live, step, i, media, stamped, start, v);
        follow_expected(expected, live, step, i, media, &binding, start, v);
        CHECK(equal(expected, live, 512));
        guest[221] ^= 1;
        follow_bind(&binding, guest, before);
        follow_expected(expected, live, step, i, media, &binding, start, v);
        CHECK(!equal(expected, live, 512));
        guest[221] ^= 1;
        follow_bind(&binding, guest, before);
    }
    follow_bind(&binding, guest, guest);
    CHECK(binding.initial == stamped && binding.current == stamped);
    follow_record(live, step, FOLLOW_RUN, media, blank, start, v);
    for (i = 0; i < 512; ++i) {
        if (i >= 220 && i < 224) { continue; }
        guest[i] ^= 1;
        follow_bind(&binding, guest, before);
        follow_expected(expected, live, step, FOLLOW_RUN, media, &binding, start, v);
        CHECK(!equal(expected, live, 512));
        guest[i] ^= 1;
    }
}

static void target_cuts(rb_u16 step, const rb_u8 *intent)
{
    rb_u16 slot = slots[step], end = formats[slot].count + 1, i;
    const rb_setup_target *t = &plan.targets[slot];
    sector data;
    CHECK(write_lbas[0] == file_lbas[STATE_B] + 2 && write_lbas[MEDIA_INDEX] == file_lbas[STATE_B] + 3);
    CHECK(write_lbas[formats[slot].index + end - 2] == t->start);
    for (i = 0; i <= end; ++i) {
        if (step == 2 && (!i || i == end)) {
            rb_u32 crc = rb_crc32(intent, 508), length = t->end - t->start + 1;
            third_record(data, intent, t, i == end);
            CHECK(!memcmp(data, i ? "RBMED301" : "RBFMT301", 8));
            CHECK(!memcmp(data + 8, &crc, 4) && !memcmp(data + 12, &t->start, 4));
            CHECK(!memcmp(data + 16, &length, 4));
            crc = rb_crc32(data, 508);
            CHECK(!memcmp(data + 508, &crc, 4));
        } else if (!i || i == end) {
            second_record(data, intent, t, i == end);
            CHECK(!memcmp(data, i ? "RBMED201" : "RBFMT201", 8));
            CHECK(!memcmp(data + 8, intent + 8, 492));
        } else {
            rb_u32 lba = write_lbas[formats[slot].index + i - 1];
            CHECK(lba >= t->start && lba <= image_metadata_last(&t->fat));
            rb_fat_empty_sector(data, &t->fat, t->start, t->end - t->start + 1,
                                rb_install_disk_id, plan.base.geometry, lba);
        }
        append_cuts(i, data);
    }
    {
        rb_u32 media_crc = rb_crc32(data, 508);
        rb_setup_volume v;
        memset(&v, 0, sizeof(v));
        v.serial = rb_install_disk_id ^ t->start;
        v.boot_crc = 12345;
        v.trial[0] = 67890;
        v.sizes[0] = 243;
        clock_checks(step, media_crc, t->start, &v);
        for (i = 0; i < FOLLOW_DONE; ++i) {
            rb_u32 crc = follow_record(data, step, i, media_crc, 42, t->start, &v);
            CHECK(data[5] == (step == 2 ? '3' : '2'));
            CHECK(crc == rb_crc32(data, 508));
            CHECK(!memcmp(data + 508, &crc, 4));
            CHECK(!memcmp(data + 20, &v, i == FOLLOW_RUN ? 4 : sizeof(v)));
            append_cuts(i, data);
            /* A change of payload must affect both proof records.
               Ordinary Setup restarts may still update their files. */
            v.trial[0] ^= 1;
            CHECK((follow_record(data, step, i, media_crc, 42, t->start, &v) == crc) == (i == FOLLOW_RUN));
            v.trial[0] ^= 1;
        }
        v.serial ^= 1;
        follow_record(data, step, FOLLOW_RUN, media_crc, 42, t->start, &v);
        CHECK(!memcmp(data + 20, &v, sizeof(v)));
        append_cuts(FOLLOW_RUN, data);
    }
}

/* Exercise both sector boundaries for every multi-target plan. Compare
   against independent byte changes derived from slot positions. */
static void power_cuts(rb_u16 step)
{
    rb_install_tables projected;
    rb_trial_info info;
    rb_setup_volume volume;
    rb_u32 digest[2] = {23, 42}, history[2] = {0x12345678, 0xabcdefab};
    sector after, mixed, reverse, record, journal, bad;
    const rb_u8 *before = tables[0];
    rb_u16 first = 446 + 16 * slots[step - 1], second = 446 + 16 * slots[step], i;
    int status;
    rb_setup_view(&plan, step + 1, projected);
    memcpy(after, before, 512);
    CHECK(after[first] == 0x80 && !after[second] && !(after[first+4] & 16) && (after[second+4] & 16));
    after[first] = 0;
    after[first+4] |= 16;
    after[second] = 0x80;
    after[second+4] &= 0xef;
    CHECK(!memcmp(projected[0], after, 512));
    CHECK(!memcmp(projected[1], tables[1], sizeof(tables) - 512));
    rb_trial_get(&info);
    memset(&volume, 0, sizeof(volume));
    volume.boot_crc = info.vbr_crc;
    if (step == 1) {
        switch_record(record, before, after, &info, &volume, digest);
    } else {
        switch_build(record, before, after, &info, &volume, digest, history);
        CHECK(!memcmp(record, "RBNEXT02", 8) && !memcmp(record + 500, history, 8));
        for (i = 0; i < 2; ++i) {
            history[i] ^= 1;
            switch_build(bad, before, after, &info, &volume, digest, history);
            CHECK(!switch_status(after, record, bad, before, after));
            history[i] ^= 1;
        }
    }
    target_cuts(step, record);
    memcpy(reverse, after, 512);
    memcpy(mixed, before, 512);
    memset(journal, 0, 512);
    for (i = 0; i <= 512; ++i) {
        status = switch_status(before, journal, record, before, after);
        CHECK(status == (!i ? SWITCH_NEW : !memcmp(journal, record, 512) ? SWITCH_INTENT : SWITCH_PARTIAL));
        if (status != SWITCH_INTENT) {
            CHECK(!switch_status(after, journal, record, before, after));
        }
        status = switch_status(mixed, record, record, before, after);
        CHECK(status == (!memcmp(mixed, after, 512) ? SWITCH_DONE : SWITCH_INTENT));
        if (memcmp(mixed, before, 512) && memcmp(mixed, after, 512)) {
            CHECK(!switch_status(reverse, record, record, before, after));
            CHECK(!switch_status(mixed, record, record, after, before));
        }
        CHECK(pair_view(mixed, before, after) == (!memcmp(mixed, before, 512) ? PAIR_FIRST :
              !memcmp(mixed, after, 512) ? PAIR_SECOND : PAIR_TO_SECOND));
        CHECK(pair_view(reverse, before, after) == (!memcmp(reverse, after, 512) ? PAIR_SECOND :
              !memcmp(reverse, before, 512) ? PAIR_FIRST : PAIR_TO_FIRST));
        if (i < 512) {
            reverse[i] = before[i];
            journal[i] = record[i];
            mixed[i] = after[i];
        }
    }
    /* Every byte of a published journal is pinned. Reordered or foreign
       changes in the MBR do not match a prefix, even with a valid record. */
    for (i = 0; i < 512; ++i) {
        journal[i] ^= 1;
        CHECK(!switch_status(after, journal, record, before, after));
        journal[i] ^= 1;
    }
    memcpy(mixed, before, 512);
    mixed[second+4] = after[second+4];
    CHECK(!switch_status(mixed, journal, record, before, after));
    memcpy(mixed, before, 512);
    mixed[first] = after[first];
    mixed[second+4] = after[second+4];
    CHECK(pair_view(mixed, before, after) == PAIR_INVALID);
    memcpy(mixed, before, 512);
    mixed[440] ^= 1;
    CHECK(pair_view(mixed, before, after) == PAIR_INVALID);
    CHECK(!switch_status(mixed, journal, record, before, after));
    ++volume.sizes[0];
    switch_build(bad, before, after, &info, &volume, digest, step == 1 ? NULL : history);
    CHECK(!switch_status(before, journal, bad, before, after));
    CHECK(!writes);
}

static void restart(void)
{
    rb_u16 phase, older = generation(ordered) & 1;
    memcpy(disk[0], older ? ordered : blank, 512); memcpy(disk[1], initial, 512);
    memcpy(disk[STATE_A], states[5], 512); memcpy(disk[STATE_B], states[4], 512);
    detached = 1;
    occupied = 1U << slots[0];
    rb_install_render(tables, original, slots[0] + 1);
    resume(RB_INSTALL_MEDIA_HANDOFF);
    OK(rb_trial_advance(&plan, RB_INSTALL_SETUP, 0, 0));
    written(STATE_B, states[6]);
    resume(RB_INSTALL_SETUP);
    OK(rb_trial_advance(&plan, RB_INSTALL_VERIFY, 0, 0));
    written(STATE_A, states[7]);
    resume(RB_INSTALL_VERIFY);
    CHECK(rb_trial_advance(&plan, RB_INSTALL_READY, 1, 0) && !writes);
    OK(rb_trial_stage(&plan));
    written(older, approved);
    resume(RB_INSTALL_VERIFY);
    seen = 0;
    CHECK(rb_trial_check_next(&plan, 1, next_progress) && !seen && !writes);
    OK(rb_trial_advance(&plan, RB_INSTALL_READY, 0x1234abcdUL, 0));
    written(STATE_B, states[8]);
    resume(RB_INSTALL_READY);
    CHECK(!memcmp(disk[1-older], ordered, 512));
    CHECK(rb_trial_stage(&plan) && !writes);
    check_next(0);
    check_next(1);
    check_next(3);
    if (count > 1) {
        power_cuts(1);
        /* Reproduce the second isolated view. QEMU separately checks
           actual F4/F3 receipts and both installed volumes. */
        rb_install_render(tables, original, slots[1] + 1);
        memcpy(plan.base.tables, tables, sizeof(tables));
        occupied |= 1U << slots[1];
        check_next(2);
        if (count == 3) { power_cuts(2); }
        occupied = 1U << slots[0];
        rb_install_render(tables, original, slots[0] + 1);
        /* A later entry cannot grant itself approval, even with a valid CRC. */
        disk[STATE_B][64 + 64*(count-1) + 19] = RB_INSTALL_READY;
        seal(disk[STATE_B]);
        reset_reader();
        CHECK(rb_draft_resume(&plan, &phase) && !phase && !writes);
        memcpy(disk[STATE_B], states[8], 512);
        /* Unexpected new FAT data on a later target blocks even readback. */
        occupied |= 1U << slots[count - 1];
        reset_reader();
        CHECK(rb_draft_resume(&plan, &phase) && !writes);
    }
}
#endif

int main(int argc, char **argv)
{
    FILE *input;
    rb_u16 i;
    int n;
    CHECK(argc == 2);
    input = fopen(argv[1], "rb");
    CHECK(input != NULL);
    for (i = 0; i < RB_INSTALL_TABLES; ++i) { memcpy(original[i]+440, initial_tail[i], 72); }
    while ((n = fgetc(input)) != EOF) {
        ++number;
        CHECK(n >= 1 && n <= 3);
        count = n;
        for (i = 0; i < count; ++i) {
            slots[i] = fgetc(input) - 1;
            systems[i] = fgetc(input) - 1;
            CHECK(slots[i] < 3 && systems[i] < RB_INSTALL_UNASSIGNED);
        }
        CHECK(fread(initial, 512, 1, input) == 1 && fread(ordered, 512, 1, input) == 1);
        CHECK(fread(states[2], 512, 7, input) == 7 && fread(approved, 512, 1, input) == 1);
        memcpy(tables, original, sizeof(tables));
#ifdef RB_SETUP_RESTART
        restart();
#else
        wizard();
#endif
    }
    CHECK(!ferror(input) && !fclose(input));
    printf("%u\n", number);
    return 0;
}
