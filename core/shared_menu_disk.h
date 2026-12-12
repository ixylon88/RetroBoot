/* Each external medium links these disk checks with its own fixed-address ATA writer. */
#ifndef RB_SHARED_MENU_DISK_H
#define RB_SHARED_MENU_DISK_H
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
#include "t15_vbr.h"
enum { MBR_L2_POINTER = 436 }; /* little-endian LBA immediately after RBM1 */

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
#if defined(RB_SHARED_SWITCH_REPAIR)
    if (!equal(disk.live, hdd_code, 440)) { return RB_RS_HM_FOREIGN; }
#elif defined(RB_T15)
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
    /* The release code and marker can also survive with only the L2 pointer
       damaged. Never use the live pointer as an address for a disk read. */
    if (!equal(disk.live, hdd_code, MBR_L2_POINTER)
            && !repair_prefix(external.mbr) && !repair_prefix(before)) {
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
#ifdef RB_T15
        /* T15 separately checks every byte of these possible repair targets. */
        if (fixed[i].lba == T15_L2_LBA || (fixed[i].lba >= BOOT_FIRST && fixed[i].lba < BOOT_FIRST + BOOT_SECTORS)) { continue; }
#endif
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

#if !defined(RB_SHARED_FAT_REPAIR) && !defined(RB_SHARED_STAGE_REPAIR) && !defined(RB_SHARED_SWITCH_REPAIR)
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

#endif

#if defined(RB_T15) || defined(RB_SHARED_FAT_REPAIR) || defined(RB_SHARED_STAGE_REPAIR) || defined(RB_SHARED_SWITCH_REPAIR)
static const char *recovery_disk(rb_u16 *drive, int first, const char *gpt_error)
{
    const rb_u8 *gpt = (const rb_u8 *)"EFI PART";
    const char *error = observe(drive, first, 1);
    if (error) { return error; }
    if (read_sector(1, live)) { return RB_RS_FP_IO; }
    if (equal(live, gpt, 8)) { return gpt_error; }
    if (read_sector(rb_install_capacity - 1, live)) {
#ifdef RB_SHARED_SWITCH_REPAIR
        if (!disk.target.disk.disk.mode) { return RB_RS_SM_SWITCH_CHS; }
#endif
        return RB_RS_FP_IO;
    }
    if (equal(live, gpt, 8)) { return gpt_error; }
    return prepared();
}

static rb_u32 review_value(const rb_u8 *field)
{
    rb_u32 value;
    rb_copy_bytes((rb_u8 *)&value, field, sizeof(value));
    return value;
}

static void show_target(void)
{
    rb_u16 i;
#ifndef RB_SHARED_SWITCH_REPAIR
    const rb_u8 *entry = disk.target.disk.tables[2] + 446;
    rb_u32 first = rb_install_table_lba(2) + review_value(entry + 8);
#endif
    print(RB_RS_SM_REPAIR_TARGET);
    for (i = 0; i < sizeof(disk.device.device.serial); ++i) { rb_putc(disk.device.device.serial[i]); }
    line("");
    print("BIOS "); rb_install_hex(disk.target.disk.disk.drive, 2); print("    ");
    print(RB_RS_DISK_ID); rb_putc(' '); rb_install_hex(review_value(reviewed_mbr + 440), 8); line("");
    print(RB_RS_CAPACITY); count(" ", disk.target.disk.disk.capacity_low);
    line(RB_RS_SM_REPAIR_BACKUP);
#ifndef RB_SHARED_SWITCH_REPAIR
    print("L2 (LBA) "); rb_install_hex(first, 8); print(" - ");
    rb_install_hex(first + review_value(entry + 12) - 1, 8); line("");
    count(RB_RS_SM_REPAIR_ACTIVE, disk.view == RB_WIN98_ACTIVE ? 3 : (disk.view == RB_DUAL_DOS ? 1 : 2));
#endif
}

static int confirm_repair(void)
{
    line(RB_RS_SM_REPAIR_CONFIRM);
    if (rb_console_key() == RB_RS_A_YES[0]) { return 1; }
    line(RB_RS_RESTORE_CANCEL);
    return 0;
}
#endif

#endif
