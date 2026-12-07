/* External recovery of the installed MBR, L2 volume boot sector or RBBOOT.SYS. */
#include "shared_menu_disk.h"

enum { T15_MBR, T15_VBR, T15_BOOT, T15_INTACT };
enum { VBR_TAG = 62, BOOT_LBA = 66, BOOT_COUNT = 70, VBR_CODE = 74, SIGNATURE = 510 };
/* Release sectors and snapshots occupy disjoint slots in the checked floppy cache. */
#define VBR_SNAPSHOT (MENU_POOL + BOOT_SECTORS)

static rb_u32 load_lba(const rb_u8 *field)
{
    rb_u32 lba;
    rb_copy_bytes((rb_u8 *)&lba, field, sizeof(lba));
    return lba;
}

static rb_u16 word_at(const rb_u8 *field)
{
    return field[0] | ((rb_u16)field[1] << 8);
}

static rb_u16 first_difference(const rb_u8 *observed, const rb_u8 *expected)
{
    rb_u16 i = 0;
    while (i < 512 && observed[i] == expected[i]) { ++i; }
    return i;
}

/* An erased sector, including a prefix already restored from the release. */
static int erased_tail(const rb_u8 *observed, rb_u16 first)
{
    while (first < 512 && !observed[first]) { ++first; }
    return first == 512;
}

static int one_byte(const rb_u8 *observed, const rb_u8 *expected, rb_u16 first)
{
    return equal(observed + first + 1, expected + first + 1, 511 - first);
}

static int repairable_vbr(const rb_u8 *sector)
{
    rb_u16 first = first_difference(sector, t15_vbr);
    if (erased_tail(sector, first)) { return 1; }
    if (equal(sector, t15_vbr, BOOT_LBA)
            && equal(sector + VBR_CODE, t15_vbr + VBR_CODE, SIGNATURE - VBR_CODE)) { return 1; }
    if (first >= 3 && first < VBR_TAG) { return 0; }
    return one_byte(sector, t15_vbr, first);
}

/* Publish the header sector last. Preview and writer use the same order. */
static rb_u16 bootstrap_index(rb_u16 n)
{
    return n == BOOT_SECTORS ? 0 : n;
}

static const char *check_interrupted_writes(rb_u16 mask, rb_u16 sum, rb_u16 remaining, rb_u16 header_errors)
{
    rb_u16 n, i, pos, delta;
    for (n = 1; n <= BOOT_SECTORS; ++n) {
        i = bootstrap_index(n);
        if (!(mask & (1U << i))) { continue; }
        rb_menu_cache_load(MENU_POOL + i, before);
        rb_menu_cache_load(BOOT_SLOT + i, after);
        for (pos = 0; pos < 512; ++pos) {
            if (before[pos] == after[pos]) { continue; }
            delta = (rb_u16)after[pos] - before[pos];
            sum += (pos & 1) ? (rb_u16)(delta << 8) : delta;
            --remaining;
            if (!i && pos >= 2 && pos < 8) { --header_errors; }
            /* At this byte boundary the HDD VBR would execute an incomplete file. */
            if (remaining && !header_errors && !sum) { return RB_RS_SM_BOOT_PARTIAL; }
        }
    }
    return 0;
}

static const char *review_bootstrap(int first, rb_u16 *changed)
{
    rb_u16 i, n, pos, sum = 0, remaining = 0, header_errors = 0;
    const char *error;
    *changed = 0;
    for (i = 0; i < BOOT_SECTORS; ++i) {
        if (read_sector(BOOT_FIRST + i, live)) { return RB_RS_FP_IO; }
        if (first) { rb_menu_cache_store(MENU_POOL + i, live); }
        else {
            rb_menu_cache_load(MENU_POOL + i, before);
            if (!equal(live, before, 512)) { return RB_RS_IP_CHANGED; }
        }
        error = lookup(BOOT_SLOT + i, after);
        if (error) { return error; }
        for (n = 0; n < 512; n += 2) { sum += word_at(live + n); }
        pos = first_difference(live, after);
        if (pos == 512) { continue; }
        if (!erased_tail(live, pos) && !one_byte(live, after, pos)) { return RB_RS_SM_BOOT_FOREIGN; }
        *changed |= 1U << i;
        for (n = pos; n < 512; ++n) {
            if (live[n] == after[n]) { continue; }
            ++remaining;
            if (!i && n >= 2 && n < 8) { ++header_errors; } /* RBB1 and the sealed length */
        }
    }
    if (*changed && !header_errors && !sum) { return RB_RS_SM_BOOT_FOREIGN; }
    return check_interrupted_writes(*changed, sum, remaining, header_errors);
}

static const char *review(rb_u16 *drive, int first, rb_u16 *target, rb_u16 *changed)
{
    rb_u16 completed;
    const char *error = recovery_disk(drive, first, RB_RS_SM_REPAIR_GPT);
    if (error) { return error; }
    /* Use the independently verified EBR and release address for every L2 read. */
    if (rb_install_table_lba(2) + load_lba(disk.target.disk.tables[2] + 454) != T15_L2_LBA
            || load_lba(hdd_code + MBR_L2_POINTER) != T15_L2_LBA) { return RB_RS_SM_LAYOUT; }
    error = scan(&completed);
    if (error) { return error; }
    if (completed != COUNT || rb_shared_mask != 3) { return RB_RS_SM_LAYOUT; }
    if (read_sector(T15_L2_LBA, live)) { return RB_RS_FP_IO; }
    if (first) { rb_menu_cache_store(VBR_SNAPSHOT, live); }
    else {
        rb_menu_cache_load(VBR_SNAPSHOT, before);
        if (!equal(live, before, 512)) { return RB_RS_IP_CHANGED; }
    }

    *target = equal(reviewed_mbr, hdd_code, 440) ? T15_INTACT : T15_MBR;
    if (!equal(live, t15_vbr, 512)) {
        if (*target == T15_MBR) { return RB_RS_SM_REPAIR_BOTH; }
        if (!repairable_vbr(live)) { return RB_RS_SM_REPAIR_VBR_FOREIGN; }
        *target = T15_VBR;
    }
    error = review_bootstrap(first, changed);
    if (error) { return error; }
    if (*changed) {
        if (*target != T15_INTACT) { return RB_RS_SM_BOOT_COMBINED; }
        *target = T15_BOOT;
    }
    return 0;
}

static void show_lbas(const char *label, const rb_u8 *observed, const rb_u8 *expected)
{
    print(label); rb_install_hex(load_lba(observed), 8); print(" -> ");
    rb_install_hex(load_lba(expected), 8); line("");
}

static void show_repair(rb_u16 target, rb_u16 changed)
{
    rb_u16 i;
    show_target();
    if (target == T15_BOOT) {
        line(RB_RS_SM_BOOT_SCOPE);
        for (i = 0; i < BOOT_SECTORS; ++i) {
            if (changed & (1U << i)) {
                print(RB_RS_SM_BOOT_TARGET); rb_install_hex(BOOT_FIRST + i, 8); line("");
            }
        }
    } else if (target == T15_VBR) {
        rb_menu_cache_load(VBR_SNAPSHOT, before);
        print(RB_RS_SM_REPAIR_VBR_SCOPE); rb_install_hex(T15_L2_LBA, 8); line("");
        show_lbas(RB_RS_SM_REPAIR_VBR_POINTER, before + BOOT_LBA, t15_vbr + BOOT_LBA);
        count(RB_RS_SM_REPAIR_VBR_OLD_COUNT, word_at(before + BOOT_COUNT));
        count(RB_RS_SM_REPAIR_VBR_NEW_COUNT, word_at(t15_vbr + BOOT_COUNT));
    } else {
        if (equal(reviewed_mbr, hdd_code, MBR_L2_POINTER)) {
            line(RB_RS_SM_REPAIR_POINTER_SCOPE);
            show_lbas(RB_RS_SM_REPAIR_POINTER, reviewed_mbr + MBR_L2_POINTER, hdd_code + MBR_L2_POINTER);
        } else { line(RB_RS_SM_REPAIR_SCOPE); }
        line(RB_RS_SM_REPAIR_TAIL);
    }
    line(RB_RS_SM_REPAIR_CONFIRM);
}

static const char *restore_bootstrap(rb_u16 changed)
{
    rb_u16 n, i;
    const char *error;
    for (n = 1; n <= BOOT_SECTORS; ++n) {
        i = bootstrap_index(n);
        if (!(changed & (1U << i))) { continue; }
        rb_menu_cache_load(MENU_POOL + i, before);
        error = lookup(BOOT_SLOT + i, after);
        if (error) { return error; }
        error = rb_dual_write(&disk, T15_BOOT + i, BOOT_FIRST + i, before, after);
        if (error) { return error; }
    }
    for (i = 0; i < BOOT_SECTORS; ++i) {
        if (read_sector(BOOT_FIRST + i, live)) { return RB_RS_FP_IO; }
        error = lookup(BOOT_SLOT + i, after);
        if (error) { return error; }
        if (!equal(live, after, 512)) { return RB_RS_IV_IO; }
    }
    return 0;
}

rb_u16 __cdecl rb_t15_repair(rb_u16 drive)
{
    rb_u16 shown, fresh, shown_variant, shown_mask, fresh_mask;
    const char *error;
    rb_menu_screen(); line(RB_RS_SM_REPAIR_TITLE);
    disk.target.disk.error_lba = RB_INSTALL_NO_LBA;
    if (!cache_release(&drive, live)) { error = RB_RS_HM_SOURCE; goto blocked; }
    line(RB_RS_DU_REQUEST);
    if (rb_console_key() != 13) { return 0; }
    error = review(&drive, 1, &shown, &shown_mask);
    if (error) { goto blocked; }
    if (shown == T15_INTACT) { line(RB_RS_SM_REPAIR_INTACT); line("RB T15 INTACT"); return 0; }
    shown_variant = variant;
    show_repair(shown, shown_mask);
    if (rb_console_key() != RB_RS_A_YES[0]) { return 0; }
    error = review(&drive, 0, &fresh, &fresh_mask);
    if (error) { goto blocked; }
    if (fresh != shown || fresh_mask != shown_mask || variant != shown_variant) { error = RB_RS_IP_CHANGED; goto blocked; }
    if (fresh == T15_BOOT) {
        error = restore_bootstrap(fresh_mask);
    } else if (fresh == T15_VBR) {
        rb_menu_cache_load(VBR_SNAPSHOT, before);
        error = rb_dual_write(&disk, T15_VBR, T15_L2_LBA, before, t15_vbr);
    } else {
        rb_copy_bytes(after, reviewed_mbr, 512);
        rb_copy_bytes(after, hdd_code, 440);
        error = rb_dual_write(&disk, T15_MBR, 0, reviewed_mbr, after);
    }
    if (error) { goto blocked; }
    line(RB_RS_SM_REPAIR_DONE); line("RB T15 PASS");
    return 0;
blocked:
    rb_install_error(error, disk.target.disk.error_lba);
    return 1;
}
