/* Extend the FAT16 admin volume while the installed native P3 MBR still boots. */
#include "three_system.h"
#include "config.h"
#include "mbr_compare.h"
#include "mbr_console.h"
#include "rescue_file.h"
#include "rescue_text.h"
#include "dual_text.h"
#include "menu_text.h"
#include "three_text.h"
#include "osr2_layout.h"
#include "three_layout.h"
#include "three_release.h"
#include "menu_cache.h"

enum { FAT1_STEP = 2 + THREE_CHUNKS, FAT2_STEP, ROOT_STEP, MBR_STEP };
static rb_dual_disk disk;
static rb_saved_start external;
static rb_u8 reviewed[512], native[512], record[512], live[512], before[512], after[512];
static rb_u16 variant;

static const char *read_sector(rb_u32 lba, rb_u8 *out)
{
    return rb_installed_read(lba, out, &disk.target.disk) ? RB_RS_FP_IO : 0;
}

static const char *pair(rb_u16 *drive, int first, int all_systems)
{
    int fresh;
    const char *error;
    disk.target.disk.error_lba = RB_INSTALL_NO_LBA;
    error = rb_saved_medium(drive, &external, &fresh);
    if (error || fresh) { return RB_RS_DU_BACKUP; }
    if (first) { rb_copy_bytes((rb_u8 *)&disk.saved, (const rb_u8 *)&external, sizeof(external)); }
    else if (!equal((rb_u8 *)&disk.saved, (rb_u8 *)&external, sizeof(external))) { return RB_RS_DU_BACKUP; }
    error = all_systems ? rb_dual_open(&disk) : rb_menu_open_tables(&disk);
    if (error) { return error; }
    if (first) { rb_copy_bytes(reviewed, disk.live, 512); }
    else if (!equal(reviewed, disk.live, 512)) { return RB_RS_IP_CHANGED; }
    if (read_sector(HD_SAVED_LBA, live) || read_sector(HD_SAVED_LBA + 1, before)) { return RB_RS_FP_IO; }
    if (!equal(live, disk.saved.mbr, 512) || !equal(before, disk.saved.proof, 512)) { return RB_RS_DU_BACKUP; }
    if (all_systems) {
        error = rb_menu_dos(&disk, before);
        if (!error) { error = read_sector(HD_SAVED_LBA + 2, live); }
        if (error) { return error; }
        if (!equal(live, before, 512)) { return RB_RS_HM_DOS_CHANGED; }
    }
    return 0;
}

static const char *lookup(rb_u16 token, rb_u8 *out)
{
    rb_menu_cache_load(token, out);
    return rb_crc32(out, 512) == menu_crc[token] ? 0 : RB_RS_HM_SOURCE;
}

static const char *metadata(void)
{
    rb_u16 i;
    const char *error = read_sector(lbas[ROOT_STEP], live);
    if (error) { return error; }
    for (i = 0; i < sizeof(variants) / sizeof(variants[0]); ++i) {
        if (lookup(variants[i].root, before) || lookup(variants[i].new_root, after)) { return RB_RS_HM_SOURCE; }
        if (equal(live, before, 512) || equal(live, after, 512)) { variant = i; return 0; }
    }
    return RB_RS_HM_VOLUME;
}

static const char *fixed_layout(void)
{
    rb_u16 i;
    for (i = 0; i < sizeof(fixed) / sizeof(fixed[0]); ++i) {
        if (read_sector(fixed[i].lba, live)) { return RB_RS_FP_IO; }
        if (rb_crc32(live, 512) != fixed[i].crc) { return RB_RS_HM_VOLUME; }
    }
    for (i = 0; i < sizeof(blank) / sizeof(blank[0]); ++i) {
        if (rb_dual_blank(&disk.target.disk, blank[i].first, blank[i].count)) { return RB_RS_HM_VOLUME; }
    }
    return 0;
}

/* Every permissible destination has an exact before/after image. After a
   power cut, only a prefix of complete staged sectors is resumable. A foreign
   sector, a hole in the prefix, or a mixed directory prevents publication. */
static const char *step(rb_u16 i)
{
    const char *error = read_sector(lbas[i], live);
    if (error) { return error; }
    if (i < FAT1_STEP) {
        clear(before, 512);
        if (i < 2) { rb_copy_bytes(after, i ? record : native, 512); return 0; }
        return lookup(chunks[i - 2], after);
    }
    if (i == ROOT_STEP) {
        error = lookup(variants[variant].root, before);
        return error ? error : lookup(variants[variant].new_root, after);
    }
    error = lookup(variants[variant].fat, before);
    return error ? error : lookup(variants[variant].new_fat, after);
}

static const char *scan(int complete)
{
    int pending = 0;
    rb_u16 i;
    const char *error = metadata();
    if (!error) { error = fixed_layout(); }
    if (error) { return error; }
    for (i = 0; i < MBR_STEP; ++i) {
        error = step(i);
        if (error) { return error; }
        if (equal(live, after, 512)) {
            if (pending && !equal(before, after, 512)) { return RB_RS_HM_VOLUME; }
        } else {
            if (complete || !equal(live, before, 512)) { return RB_RS_HM_VOLUME; }
            pending = 1;
        }
    }
    return 0;
}

static const char *recheck(rb_u16 *drive)
{
    const char *error = pair(drive, 0, 1);
    if (!error) { error = rb_three_measure(&disk, native, live); }
    if (error) { return error; }
    return equal(live, record, 512) ? 0 : RB_RS_TM_CHANGED;
}

static const char *install(rb_u16 *drive)
{
    rb_u16 i;
    const char *error = recheck(drive);
    if (!error) { error = scan(equal(reviewed, hdd_code, 440)); }
    if (error) { return error; }
    for (i = 0; i < MBR_STEP; ++i) {
        error = step(i);
        if (error) { return error; }
        if (equal(live, after, 512)) { continue; }
        if (!equal(live, before, 512)) { return RB_RS_HM_VOLUME; }
        error = rb_dual_write(&disk, i, lbas[i], before, after);
        if (error) { return error; }
    }
    error = scan(1);
    if (!error) { error = recheck(drive); }
    if (error) { return error; }
    rb_copy_bytes(after, hdd_code, 440);
    rb_copy_bytes(after + 440, reviewed + 440, 72);
    return rb_dual_write(&disk, MBR_STEP, 0, reviewed, after);
}

static const char *restore(rb_u16 *drive)
{
    const char *error = pair(drive, 0, 0);
    if (!error) { error = read_sector(THREE_SAVED, live); }
    if (!error) { error = read_sector(THREE_SAVED + 1, before); }
    if (error) { return error; }
    if (!equal(native, live, 512) || !equal(record, before, 512) || !rb_three_record(&disk, native, record)) {
        return RB_RS_TM_CHANGED;
    }
    if (!rb_menu_same_tables(record, &disk.target.disk)) { return RB_RS_IP_CHANGED; }
    return rb_dual_write(&disk, MBR_STEP, 0, reviewed, native);
}

rb_u16 __cdecl rb_three_install_run(rb_u16 drive)
{
    rb_u16 key;
    int cached, enrolled, direct, can_install;
    const char *error;
    rb_menu_screen();
    line(RB_RS_TM_TITLE);
    cached = cache_release(&drive, live);
    line(RB_RS_DU_REQUEST);
    if (rb_console_key() != 13) { return 0; }
    error = pair(&drive, 1, 0);
    if (!error) { error = read_sector(THREE_SAVED, native); }
    if (!error) { error = read_sector(THREE_SAVED + 1, record); }
    if (error) { goto blocked; }
    enrolled = rb_three_record(&disk, native, record);
    if (enrolled && !rb_menu_same_tables(record, &disk.target.disk)) { error = RB_RS_IP_CHANGED; goto blocked; }
    direct = disk.view == RB_WIN98_ACTIVE && rb_three_native(&disk, reviewed);
    can_install = (direct && (!enrolled || equal(native, reviewed, 512)))
               || (enrolled && equal(reviewed, hdd_code, 440) && disk.view != RB_DUAL_PARTIAL);
    if (can_install) { line(RB_RS_TM_INSTALL); }
    if (enrolled) { line(RB_RS_TM_REMOVE); }
    if (!can_install && !enrolled) { error = RB_RS_TM_VIEW; goto blocked; }
    key = rb_console_key();
    if (key == 'I' && can_install) {
        if (!cached) { error = RB_RS_HM_SOURCE; goto blocked; }
        if (!enrolled) { rb_copy_bytes(native, reviewed, 512); }
        error = rb_three_measure(&disk, native, live);
        if (error) { goto blocked; }
        if (enrolled && !equal(live, record, 512)) { error = RB_RS_TM_CHANGED; goto blocked; }
        rb_copy_bytes(record, live, 512);
        line(RB_RS_TM_CONFIRM);
        if (rb_console_key() != '3') { return 0; }
        error = install(&drive);
        if (error) { goto blocked; }
        line(RB_RS_TM_READY);
        line("RB THREE MENU READY");
    } else if (key == 'R' && enrolled) {
        line(RB_RS_TM_UNDO);
        if (rb_console_key() != '3') { return 0; }
        error = restore(&drive);
        if (error) { goto blocked; }
        line(RB_RS_TM_NATIVE);
        line("RB THREE MENU NATIVE");
    }
    return 0;
blocked:
    rb_install_error(error, disk.target.disk.error_lba);
    return 1;
}
