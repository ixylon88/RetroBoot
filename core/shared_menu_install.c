/* Publish a separate stage on L2, then expose the two prepared filesystems.
   All original stage sectors and boot references remain independently readable. */
#include "three_system.h"
#include "shared_tables.h"
#include "shared_volume.h"
#include "config.h"
#include "fingerprint.h"
#include "mbr_compare.h"
#include "mbr_console.h"
#include "rescue_file.h"
#include "rescue_text.h"
#include "dual_text.h"
#include "menu_text.h"
#include "three_text.h"
#include "shared_menu_text.h"
#include "osr2_layout.h"
#include "three_layout.h"
#include "shared_menu_release.h"
#include "menu_cache.h"

enum { FAT1 = sizeof(chunks), FAT2, ROOT, L1, L3, COUNT };
static rb_dual_disk disk;
static rb_u8 live[512], before[512], after[512], reviewed_mbr[512];
static rb_u16 variant;

static const char *read_sector(rb_u32 lba, rb_u8 *out)
{
    return rb_installed_read(lba, out, &disk.target.disk) ? RB_RS_FP_IO : 0;
}

#ifdef RB_T15
/* A complete native bootstrap or a torn prefix of this exact repair can
   be resumed. Bytes after the first difference must all match one source. */
static int repair_prefix(const rb_u8 *native)
{
    rb_u16 i = 0;
    while (i < 440 && disk.live[i] == hdd_code[i]) { ++i; }
    return equal(disk.live + i, native + i, 440 - i);
}
#endif

static const char *observe(rb_u16 *drive, int first, int check_loaders)
{
    rb_saved_start external;
    rb_install_snapshot *s = &disk.target.disk;
    int fresh;
    rb_u16 mask = 0;
    const char *error = rb_saved_medium(drive, &external, &fresh);
    if (error || fresh) { return RB_RS_DU_BACKUP; }
    if (first) { rb_copy_bytes((rb_u8 *)&disk.saved, (const rb_u8 *)&external, sizeof(external)); }
    else if (!equal((const rb_u8 *)&external, (const rb_u8 *)&disk.saved, sizeof(external))) {
        return RB_RS_DU_BACKUP;
    }
    if (rb_rescue_probe(&s->disk)) { return RB_RS_FP_DEVICE; }
    if (read_sector(lbas[L1], live)) { return RB_RS_FP_IO; }
    if (live[450] == 0x06) { mask = 1; }
    if (read_sector(lbas[L3], live)) { return RB_RS_FP_IO; }
    if (live[450] == 0x0b) { mask |= 2; }
    rb_shared_mask = mask;
    error = check_loaders ? rb_dual_open(&disk) : rb_menu_open_tables(&disk);
    if (error) { return error; }
#ifdef RB_T15
    if (disk.view == RB_DUAL_PARTIAL) { return RB_RS_HM_FOREIGN; }
#else
    if (disk.view == RB_DUAL_PARTIAL || !equal(disk.live, hdd_code, 440)) { return RB_RS_HM_FOREIGN; }
#endif
    if (first) { rb_copy_bytes(reviewed_mbr, disk.live, 512); }
    else if (!equal(reviewed_mbr, disk.live, 512)) { return RB_RS_IP_CHANGED; }
    if (read_sector(HD_SAVED_LBA, live) || !equal(live, external.mbr, 512)
            || read_sector(HD_SAVED_LBA + 1, live) || !equal(live, external.proof, 512)) {
        return RB_RS_DU_BACKUP;
    }
    if (read_sector(HD_SAVED_LBA + 2, live)) { return RB_RS_FP_IO; }
    if (!rb_menu_dos_record(live, external.proof) || !rb_menu_same_tables(live, s)) { return RB_RS_HM_DOS_CHANGED; }
    if (check_loaders) {
        error = rb_menu_dos(&disk, after);
        if (error) { return error; }
        if (!equal(live, after, 512)) { return RB_RS_HM_DOS_CHANGED; }
    }
    if (read_sector(THREE_SAVED, before) || read_sector(THREE_SAVED + 1, live)) { return RB_RS_FP_IO; }
    if (!rb_three_record(&disk, before, live) || !rb_menu_same_tables(live, s)
            || (disk.view == RB_WIN98_ACTIVE && !equal(before + 440, disk.live + 440, 72))) {
        return RB_RS_TM_CHANGED;
    }
#ifdef RB_T15
    if (!repair_prefix(external.mbr) && !repair_prefix(before)) {
        s->error_lba = 0;
        return RB_RS_HM_FOREIGN;
    }
#endif
    if (check_loaders) {
        error = rb_three_measure(&disk, before, after);
        if (error) { return error; }
        if (!equal(live, after, 512)) { return RB_RS_TM_CHANGED; }
    }
    return 0;
}

static const char *prepared(void)
{
    rb_u16 i, copy, flag;
    const struct shared_volume *v;
    for (i = 0; i < 2; ++i) {
        v = &volumes[i];
        flag = i ? 65 : 37;
        rb_fat_empty_sector(after, &v->fat, v->first, v->count, rb_install_disk_id,
                            disk.target.disk.geometry, v->first);
        for (copy = 0; copy <= i; ++copy) {
            if (read_sector(v->first + 6 * copy, live)) { return RB_RS_FP_IO; }
            /* Geometry, volume serial and signature identify the prepared volume.
               Flags, label, file allocation and free-space counts can change in use. */
            if (!equal(live, after, flag) || !equal(live + flag + 1, after + flag + 1, 5)
                    || !equal(live + 510, after + 510, 2)) { return RB_RS_SM_FORMAT; }
        }
    }
    return 0;
}

static const char *lookup(rb_u16 index, rb_u8 *out)
{
    rb_menu_cache_load(index, out);
    return rb_crc32(out, 512) == menu_crc[index] ? 0 : RB_RS_HM_SOURCE;
}

static const char *layout(void)
{
    rb_u16 i, v;
    rb_u32 digest[2] = {0, 0};
    if (read_sector(lbas[ROOT], live)) { return RB_RS_FP_IO; }
    for (i = 0; i < sizeof(variants) / sizeof(variants[0]); ++i) {
        if (lookup(variants[i].root, before) || lookup(variants[i].new_root, after)) { return RB_RS_HM_SOURCE; }
        if (equal(live, before, 512) || equal(live, after, 512)) { break; }
    }
    if (i == sizeof(variants) / sizeof(variants[0])) { return RB_RS_SM_LAYOUT; }
    variant = i;
    v = variants[i].version;
    for (i = 0; i < versions[v].count; ++i) {
        if (read_sector(OLD_LBA + i, live)) { return RB_RS_FP_IO; }
        rb_fingerprint_sector(digest, OLD_LBA + i, live);
    }
    if (digest[0] != versions[v].low || digest[1] != versions[v].high) { return RB_RS_SM_LAYOUT; }
    for (i = 0; i < sizeof(fixed) / sizeof(fixed[0]); ++i) {
        if (read_sector(fixed[i].lba, live)) { return RB_RS_FP_IO; }
        if (rb_crc32(live, 512) != fixed[i].crc) { return RB_RS_SM_LAYOUT; }
    }
    for (i = 0; i < sizeof(blank) / sizeof(blank[0]); ++i) {
        if (rb_dual_blank(&disk.target.disk, blank[i].lba, blank[i].count)) { return RB_RS_SM_LAYOUT; }
    }
    return 0;
}

static const char *step(rb_u16 i)
{
    const char *error = read_sector(lbas[i], live);
    if (error) { return error; }
    if (i < FAT1) {
        clear(before, 512);
        return lookup(chunks[i], after);
    }
    if (i >= L1) {
        rb_copy_bytes(before, disk.target.disk.tables[i == L1 ? 1 : 3], 512);
        rb_copy_bytes(after, before, 512);
        after[450] = i == L1 ? 0x06 : 0x0b;
        return 0;
    }
    error = lookup(i == ROOT ? variants[variant].root : variants[variant].fat, before);
    return error ? error : lookup(i == ROOT ? variants[variant].new_root : variants[variant].new_fat, after);
}

/* A power cut in either direction leaves a prefix of complete new sectors.
   The archive and all bytes outside the approved edits are checked first. */
static const char *scan(rb_u16 *completed)
{
    rb_u16 i;
    const char *error = layout();
    if (error) { return error; }
    *completed = COUNT;
    for (i = 0; i < COUNT; ++i) {
        error = step(i);
        if (error) { return error; }
        if (equal(before, after, 512) && equal(live, before, 512)) { continue; }
        if (equal(live, before, 512)) {
            if (*completed == COUNT) { *completed = i; }
        } else if (*completed != COUNT || !equal(live, after, 512)) { return RB_RS_SM_LAYOUT; }
    }
    return 0;
}

#ifdef RB_T15
static const char *repair_ready(rb_u16 *drive, int first)
{
    rb_u16 completed;
    const rb_u8 *gpt = (const rb_u8 *)"EFI PART";
    const char *error = observe(drive, first, 1);
    if (error) { return error; }
    if (read_sector(1, live)) { return RB_RS_FP_IO; }
    if (equal(live, gpt, 8)) { return RB_RS_SM_REPAIR_GPT; }
    if (read_sector(rb_install_capacity - 1, live)) { return RB_RS_FP_IO; }
    if (equal(live, gpt, 8)) { return RB_RS_SM_REPAIR_GPT; }
    error = prepared();
    if (!error) { error = scan(&completed); }
    if (error) { return error; }
    return completed == COUNT && rb_shared_mask == 3 ? 0 : RB_RS_SM_LAYOUT;
}

rb_u16 __cdecl rb_t15_repair(rb_u16 drive)
{
    rb_u16 selected, shown_variant, i;
    const char *error;
    rb_menu_screen();
    line(RB_RS_SM_REPAIR_TITLE);
    disk.target.disk.error_lba = RB_INSTALL_NO_LBA;
    if (!cache_release(&drive, live)) { error = RB_RS_HM_SOURCE; goto blocked; }
    line(RB_RS_DU_REQUEST);
    if (rb_console_key() != 13) { return 0; }
    error = repair_ready(&drive, 1);
    if (error) { goto blocked; }
    if (equal(reviewed_mbr, hdd_code, 440)) {
        line(RB_RS_SM_REPAIR_INTACT); line("RB T15 INTACT"); return 0;
    }
    shown_variant = variant;
    selected = disk.view == RB_WIN98_ACTIVE ? 3 : (disk.view == RB_DUAL_DOS ? 1 : 2);
    print(RB_RS_SM_REPAIR_TARGET);
    for (i = 0; i < sizeof(disk.device.device.serial); ++i) { rb_putc(disk.device.device.serial[i]); }
    count(" P", selected);
    line(RB_RS_SM_REPAIR_SCOPE); line(RB_RS_SM_REPAIR_TAIL); line(RB_RS_SM_REPAIR_CONFIRM);
    if (rb_console_key() != RB_RS_A_YES[0]) { return 0; }
    error = repair_ready(&drive, 0);
    if (error) { goto blocked; }
    if (variant != shown_variant) { error = RB_RS_IP_CHANGED; goto blocked; }
    rb_copy_bytes(after, reviewed_mbr, 512);
    rb_copy_bytes(after, hdd_code, 440);
    /* This diskette links the existing ATA writer whose only address is LBA 0. */
    error = rb_dual_write(&disk, 0, 0, reviewed_mbr, after);
    if (error) { goto blocked; }
    line(RB_RS_SM_REPAIR_DONE); line("RB T15 PASS");
    return 0;
blocked:
    rb_install_error(error, disk.target.disk.error_lba);
    return 1;
}
#else
static const char *change(rb_u16 *drive, int enable, rb_u16 shown, rb_u16 shown_variant)
{
    rb_u16 n, i, completed;
    const char *error = observe(drive, 0, enable);
    if (!error && enable) { error = prepared(); }
    if (!error) { error = scan(&completed); }
    if (error) { return error; }
    if (completed != shown || variant != shown_variant) { return RB_RS_IP_CHANGED; }
    for (n = 0; n < COUNT; ++n) {
        i = enable ? n : COUNT - 1 - n;
        error = step(i);
        if (error) { return error; }
        if (equal(live, enable ? after : before, 512)) { continue; }
        error = rb_dual_write(&disk, i, lbas[i], enable ? before : after, enable ? after : before);
        if (error) { return error; }
    }
    error = observe(drive, 0, enable);
    if (!error) { error = scan(&completed); }
    if (error) { return error; }
    return completed == (enable ? COUNT : 0) && variant == shown_variant ? 0 : RB_RS_SM_LAYOUT;
}

rb_u16 __cdecl rb_shared_menu_install(rb_u16 drive)
{
    rb_u16 shown, key;
    const char *error;
    rb_menu_screen();
    line(RB_RS_SM_TITLE);
    disk.target.disk.error_lba = RB_INSTALL_NO_LBA;
    if (!cache_release(&drive, live)) { error = RB_RS_HM_SOURCE; goto blocked; }
    line(RB_RS_DU_REQUEST);
    if (rb_console_key() != 13) { return 0; }
    error = observe(&drive, 1, 0);
    if (!error) { error = scan(&shown); }
    if (error) { goto blocked; }
    line(RB_RS_SM_OPTIONS);
    key = rb_console_key();
    if (key != 'A' && key != 'R') { return 0; }
    line(RB_RS_SM_CONFIRM);
    if (rb_console_key() != 13) { return 0; }
    error = change(&drive, key == 'A', shown, variant);
    if (error) { goto blocked; }
    line(key == 'A' ? RB_RS_SM_READY : RB_RS_SM_HIDDEN);
    line(key == 'A' ? "RB SHARED MENU READY" : "RB SHARED MENU RESTORED");
    return 0;
blocked:
    rb_install_error(error, disk.target.disk.error_lba);
    return 1;
}
#endif
