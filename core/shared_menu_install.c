/* Publish a separate stage on L2, then expose the two prepared filesystems.
   All original stage sectors and boot references remain independently readable. */
#include "shared_menu_disk.h"

#ifdef RB_T15
static rb_u32 load_lba(const rb_u8 *field)
{
    rb_u32 lba;
    rb_copy_bytes((rb_u8 *)&lba, field, sizeof(lba));
    return lba;
}

static const char *repair_ready(rb_u16 *drive, int first)
{
    rb_u16 completed;
    const char *error = recovery_disk(drive, first, RB_RS_SM_REPAIR_GPT);
    if (error) { return error; }
    /* The verified second EBR independently locates the L2 VBR. scan()
       checks that sector and the installed bootstrap against the release. */
    if (rb_install_table_lba(2) + load_lba(disk.target.disk.tables[2] + 454)
            != load_lba(hdd_code + MBR_L2_POINTER)) { return RB_RS_SM_LAYOUT; }
    error = scan(&completed);
    if (error) { return error; }
    return completed == COUNT && rb_shared_mask == 3 ? 0 : RB_RS_SM_LAYOUT;
}

rb_u16 __cdecl rb_t15_repair(rb_u16 drive)
{
    rb_u16 shown_variant;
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
    show_target();
    if (equal(reviewed_mbr, hdd_code, MBR_L2_POINTER)) {
        line(RB_RS_SM_REPAIR_POINTER_SCOPE);
        print(RB_RS_SM_REPAIR_POINTER); rb_install_hex(load_lba(reviewed_mbr + MBR_L2_POINTER), 8);
        print(" -> "); rb_install_hex(load_lba(hdd_code + MBR_L2_POINTER), 8); line("");
    } else { line(RB_RS_SM_REPAIR_SCOPE); }
    line(RB_RS_SM_REPAIR_TAIL); line(RB_RS_SM_REPAIR_CONFIRM);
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
#elif defined(RB_SHARED_FAT_REPAIR)
static rb_u8 reviewed_fat[512];

/* The released directory and the stage payload identify its allocation without
   following either live FAT. Only the entries for that exact file may differ. */
static const char *fat_review(rb_u16 *drive, int first, rb_u16 *damaged)
{
    rb_u16 i;
    const char *error = recovery_disk(drive, first, RB_RS_SM_FAT_GPT);
    if (!error) { error = layout(); }
    if (error) { return error; }
    *damaged = COUNT;
    for (i = 0; i < COUNT; ++i) {
        error = step(i);
        if (error) { return error; }
        if (equal(live, after, 512)) { continue; }
        if (i != FAT1 && i != FAT2) { return RB_RS_SM_LAYOUT; }
        if (*damaged != COUNT || !equal(live, after, STAGE_FAT_START)
                || !equal(live + STAGE_FAT_END, after + STAGE_FAT_END, 512 - STAGE_FAT_END)) {
            return RB_RS_SM_FAT_UNSAFE;
        }
        *damaged = i;
        if (first) { rb_copy_bytes(reviewed_fat, live, 512); }
        else if (!equal(live, reviewed_fat, 512)) { return RB_RS_IP_CHANGED; }
    }
    return 0;
}

rb_u16 __cdecl rb_shared_fat_repair(rb_u16 drive)
{
    rb_u16 damaged, shown, shown_variant, source;
    const char *error;
    rb_menu_screen();
    line(RB_RS_SM_FAT_TITLE);
    disk.target.disk.error_lba = RB_INSTALL_NO_LBA;
    if (!cache_release(&drive, live)) { error = RB_RS_HM_SOURCE; goto blocked; }
    line(RB_RS_DU_REQUEST);
    if (rb_console_key() != 13) { return 0; }
    error = fat_review(&drive, 1, &shown);
    if (error) { goto blocked; }
    if (shown == COUNT) { line(RB_RS_SM_FAT_INTACT); line("RB FAT REPAIR INTACT"); return 0; }
    shown_variant = variant;
    source = shown == FAT1 ? FAT2 : FAT1;
    show_target();
    count(RB_RS_SM_FAT_SOURCE, source - FAT1 + 1);
    count(RB_RS_SM_FAT_DEST, shown - FAT1 + 1);
    print("LBA "); rb_install_hex(lbas[shown], 8); line("");
    line(RB_RS_SM_FAT_SCOPE); line(RB_RS_SM_REPAIR_CONFIRM);
    if (rb_console_key() != RB_RS_A_YES[0]) { return 0; }
    error = fat_review(&drive, 0, &damaged);
    if (error) { goto blocked; }
    if (damaged != shown || variant != shown_variant) { error = RB_RS_IP_CHANGED; goto blocked; }
    /* Read the healthy on-disk copy again and compare it with the release.
       The ATA writer has exactly two addresses, one for each mirror. */
    error = step(source);
    if (error) { goto blocked; }
    if (!equal(live, after, 512)) { error = RB_RS_IP_CHANGED; goto blocked; }
    error = rb_dual_write(&disk, shown - FAT1, lbas[shown], reviewed_fat, live);
    if (error) { goto blocked; }
    line(RB_RS_SM_FAT_DONE); line("RB FAT REPAIR PASS");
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
