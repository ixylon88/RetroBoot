/* External recovery of the first two sectors in the installed boot path. */
#include "shared_menu_disk.h"

enum { T15_MBR, T15_VBR, T15_INTACT };
enum { VBR_TAG = 62, BOOT_LBA = 66, BOOT_COUNT = 70, VBR_CODE = 74, SIGNATURE = 510 };
static rb_u8 reviewed_vbr[512];

static rb_u32 load_lba(const rb_u8 *field)
{
    rb_u32 lba;
    rb_copy_bytes((rb_u8 *)&lba, field, sizeof(lba));
    return lba;
}

static int repairable_vbr(const rb_u8 *sector)
{
    rb_u16 first = 0, i;
    /* An erased sector or a power cut while restoring it. */
    while (first < 512 && sector[first] == t15_vbr[first]) { ++first; }
    i = first;
    while (i < 512 && sector[i] == 0) { ++i; }
    if (i == 512) { return 1; }

    /* Exact BPB, marker and instructions. Only the bootstrap address/count,
       checksum or trailing boot signature may differ. */
    if (equal(sector, t15_vbr, BOOT_LBA)
            && equal(sector + VBR_CODE, t15_vbr + VBR_CODE, SIGNATURE - VBR_CODE)) { return 1; }

    /* One damaged byte in the jump, marker or code is also recognizable.
       Preserve a different filesystem header, including its volume identity. */
    if (first >= 3 && first < VBR_TAG) { return 0; }
    return equal(sector + first + 1, t15_vbr + first + 1, 511 - first);
}

static const char *review(rb_u16 *drive, int first, rb_u16 *target)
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
    if (first) { rb_copy_bytes(reviewed_vbr, live, 512); }
    else if (!equal(live, reviewed_vbr, 512)) { return RB_RS_IP_CHANGED; }

    if (equal(live, t15_vbr, 512)) {
        *target = equal(reviewed_mbr, hdd_code, 440) ? T15_INTACT : T15_MBR;
        return 0;
    }
    if (!equal(reviewed_mbr, hdd_code, 440)) { return RB_RS_SM_REPAIR_BOTH; }
    if (!repairable_vbr(live)) { return RB_RS_SM_REPAIR_VBR_FOREIGN; }
    *target = T15_VBR;
    return 0;
}

static void show_lbas(const char *label, const rb_u8 *observed, const rb_u8 *expected)
{
    print(label); rb_install_hex(load_lba(observed), 8); print(" -> ");
    rb_install_hex(load_lba(expected), 8); line("");
}

static rb_u16 bootstrap_sectors(const rb_u8 *vbr)
{
    return vbr[BOOT_COUNT] | ((rb_u16)vbr[BOOT_COUNT + 1] << 8);
}

static void show_repair(rb_u16 target)
{
    show_target();
    if (target == T15_VBR) {
        print(RB_RS_SM_REPAIR_VBR_SCOPE); rb_install_hex(T15_L2_LBA, 8); line("");
        show_lbas(RB_RS_SM_REPAIR_VBR_POINTER, reviewed_vbr + BOOT_LBA, t15_vbr + BOOT_LBA);
        count(RB_RS_SM_REPAIR_VBR_OLD_COUNT, bootstrap_sectors(reviewed_vbr));
        count(RB_RS_SM_REPAIR_VBR_NEW_COUNT, bootstrap_sectors(t15_vbr));
    } else {
        if (equal(reviewed_mbr, hdd_code, MBR_L2_POINTER)) {
            line(RB_RS_SM_REPAIR_POINTER_SCOPE);
            show_lbas(RB_RS_SM_REPAIR_POINTER, reviewed_mbr + MBR_L2_POINTER, hdd_code + MBR_L2_POINTER);
        } else { line(RB_RS_SM_REPAIR_SCOPE); }
        line(RB_RS_SM_REPAIR_TAIL);
    }
    line(RB_RS_SM_REPAIR_CONFIRM);
}

rb_u16 __cdecl rb_t15_repair(rb_u16 drive)
{
    rb_u16 shown, fresh, shown_variant;
    const char *error;
    rb_menu_screen(); line(RB_RS_SM_REPAIR_TITLE);
    disk.target.disk.error_lba = RB_INSTALL_NO_LBA;
    if (!cache_release(&drive, live)) { error = RB_RS_HM_SOURCE; goto blocked; }
    line(RB_RS_DU_REQUEST);
    if (rb_console_key() != 13) { return 0; }
    error = review(&drive, 1, &shown);
    if (error) { goto blocked; }
    if (shown == T15_INTACT) { line(RB_RS_SM_REPAIR_INTACT); line("RB T15 INTACT"); return 0; }
    shown_variant = variant;
    show_repair(shown);
    if (rb_console_key() != RB_RS_A_YES[0]) { return 0; }
    error = review(&drive, 0, &fresh);
    if (error) { goto blocked; }
    if (fresh != shown || variant != shown_variant) { error = RB_RS_IP_CHANGED; goto blocked; }
    if (fresh == T15_VBR) {
        error = rb_dual_write(&disk, T15_VBR, T15_L2_LBA, reviewed_vbr, t15_vbr);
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
