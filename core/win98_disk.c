/* The P3 formatter and setup selector use the same independent OS evidence. */
#include "win98_disk.h"
#include "mbr_compare.h"
#include "rescue_text.h"
#include "dual_text.h"
#include "menu_text.h"
#include "osr2_saved.h"
#include "win98_disk_layout.h"

static rb_saved_start external;
static rb_u8 reviewed_mbr[512], reviewed_dos[512], dos[512], sector[512];

const char *rb_win98_pair(rb_dual_disk *disk, rb_u16 *drive, int first)
{
    rb_install_snapshot *s = &disk->target.disk;
    int fresh;
    const char *error;
    s->error_lba = RB_INSTALL_NO_LBA;
    error = rb_saved_medium(drive, &external, &fresh);
    if (error || fresh) { return RB_RS_DU_BACKUP; }
    if (first) {
        rb_copy_bytes((rb_u8 *)&disk->saved, (const rb_u8 *)&external, sizeof(external));
    } else if (!equal((const rb_u8 *)&disk->saved, (const rb_u8 *)&external, sizeof(external))) {
        return RB_RS_DU_BACKUP;
    }
    error = rb_dual_open(disk);
    if (error) { return error; }
    s->error_lba = 0;
    if (!first && !equal(reviewed_mbr, disk->live, 512)) { return RB_RS_IP_CHANGED; }
    if (rb_installed_read(HD_SAVED_LBA, sector, s)) { return RB_RS_FP_IO; }
    if (!equal(sector, disk->saved.mbr, 512)) { return RB_RS_DU_BACKUP; }
    if (rb_installed_read(HD_SAVED_LBA + 1, sector, s)) { return RB_RS_FP_IO; }
    if (!equal(sector, disk->saved.proof, 512)) { return RB_RS_DU_BACKUP; }
    error = rb_menu_dos(disk, dos);
    if (error) { return error; }
    if (rb_installed_read(HD_SAVED_LBA + 2, sector, s)) { return RB_RS_FP_IO; }
    if (!equal(sector, dos, 512)) { return RB_RS_HM_DOS_CHANGED; }
    if (first) {
        rb_copy_bytes(reviewed_mbr, disk->live, 512);
        rb_copy_bytes(reviewed_dos, dos, 512);
    } else if (!equal(reviewed_dos, dos, 512)) { return RB_RS_IP_CHANGED; }
    return 0;
}

const char *rb_win98_plan_p3(rb_dual_disk *disk, rb_fat_plan *plan)
{
    rb_install_snapshot *s = &disk->target.disk;
    const rb_partition p3 = {P3_FIRST, P3_COUNT, 0, 0x1b, 0, 3, 0};
    const rb_u8 *entry = disk->saved.mbr + 478;
    s->error_lba = 0;
    if (entry[0] || entry[4] != 0x1b
            || rb_plan_primary_fat(plan, &p3, entry, &s->disk, s->geometry, 0)
            || plan->bits != 32 || plan->fat1 != P3_FAT1 || plan->fat2 != P3_FAT2) {
        return RB_RS_IP_LAYOUT;
    }
    s->start = P3_FIRST;
    s->end = P3_FIRST + P3_COUNT - 1;
    return 0;
}
