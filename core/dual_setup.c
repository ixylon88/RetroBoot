/* Prepare DOS on P1, release an empty P2 or use an enrolled Windows MBR. */
#include "dual_view.h"
#include "fat_image.h"
#include "mbr_compare.h"
#include "mbr_console.h"
#include "rescue_text.h"
#include "dual_text.h"
#include "dual_layout.h"

static rb_dual_disk disk;
static const rb_u8 setup_serial[20] = DU_SERIAL " ";
static enum { ENROLLED, DOS_FIRST, AFTER_DOS } mode;
static rb_saved_start again;
static rb_fat_plan plan;
static rb_u8 before[512], image[512], reviewed_mbr[512];
static const rb_u8 zero[512] = {0};
static const rb_u8 marker[512] = "RB occupied sector";
enum { FAT1, MARKER, FAT2, VBR, MBR };

static const char *recheck(rb_u16 *drive)
{
    int fresh;
    const char *error;
    if (mode != ENROLLED) {
        error = rb_dos_first_observe(&disk, setup_serial, mode == AFTER_DOS);
    } else {
        error = rb_saved_medium(drive, &again, &fresh);
        if (error || fresh || !equal(again.mbr, disk.saved.mbr, 512)
                || !equal(again.proof, disk.saved.proof, 512)) { return RB_RS_DU_BACKUP; }
        error = rb_dual_observe(&disk);
    }
    if (error) { return error; }
    disk.target.disk.error_lba = 0;
    return equal(reviewed_mbr, disk.live, 512) ? 0 : RB_RS_IP_CHANGED;
}

static const char *plan_p1(void)
{
    rb_partition p = {DU_P1_START, DU_P1_COUNT, 0, 6, 0x80, 1, 0};
    rb_install_snapshot *s = &disk.target.disk;
    if (rb_plan_primary_fat(&plan, &p, disk.dos + 446, &s->disk, s->geometry, 0)
            || plan.bits != 16 || plan.fat1 != dual_lbas[FAT1] || plan.fat2 != dual_lbas[FAT2]) {
        return RB_RS_IP_LAYOUT;
    }
    return 0;
}

static void render(rb_u16 step)
{
    rb_fat_empty_sector(image, &plan, DU_P1_START, DU_P1_COUNT, rb_install_disk_id,
                        disk.target.disk.geometry, dual_lbas[step]);
}

static const char *read_step(rb_u16 step)
{
    return rb_installed_read(dual_lbas[step], before, &disk.target.disk) ? RB_RS_FP_IO : 0;
}

/* Check the exact rescue marker, the two mirrored FAT headers and the VBR.
   A completed prefix may be reused after loss of power. The marker may
   already be zero on a blank/reference disk, independently of the prefix. */
static const char *check_steps(int complete)
{
    rb_u16 i;
    int missing = 0, marker_present = 0;
    for (i = FAT1; i <= VBR; ++i) {
        const char *error = read_step(i);
        if (error) { return error; }
        render(i);
        if (i == MARKER) {
            marker_present = equal(before, marker, 512);
            if (marker_present && !complete) { continue; }
        }
        if (equal(before, image, 512)) {
            if (i >= FAT2 && (missing || marker_present)) { return RB_RS_DU_OCCUPIED; }
        } else if (!complete && equal(before, zero, 512)) { missing = 1; }
        else { return RB_RS_DU_OCCUPIED; }
    }
    return 0;
}

static const char *check_preparation(void)
{
    /* The MBR is written last. A partial or completed first switch can only
       follow the complete, still empty FAT16 image. */
    return check_steps(mode == DOS_FIRST && !equal(disk.live, disk.saved.mbr, 512));
}

static const char *scan_p1(void)
{
    const rb_u16 sorted[4] = {VBR, FAT1, MARKER, FAT2};
    static const char *const progress[] = {"25%", "50%", "75%", "100%"};
    rb_u16 i;
    rb_u32 first = DU_P1_START;
    const char *error = check_preparation();
    for (i = 0; !error && i < 4; ++i) {
        rb_u32 allowed = dual_lbas[sorted[i]];
        error = rb_dual_blank(&disk.target.disk, first, allowed - first);
        first = allowed + 1;
    }
    for (i = 0; !error && i < 4; ++i) {
        rb_u32 end = DU_P1_START + DU_P1_COUNT * (i + 1) / 4;
        error = rb_dual_blank(&disk.target.disk, first, end - first);
        if (!error) { line(progress[i]); }
        first = end;
    }
    return error;
}

/* These reads accept a DOS-formatted BPB, including its own volume serial. */
static const char *installed(rb_installed_reference *ref)
{
    rb_install_snapshot *s = &disk.target.disk;
    clear((rb_u8 *)ref, sizeof(*ref));
    s->start = DU_P1_START; s->end = DU_P1_START + DU_P1_COUNT - 1;
    return rb_installed_fat16(s, &disk.target.boot, ref, rb_installed_read);
}

static const char *verify_dos(const rb_installed_reference *shown)
{
    rb_installed_reference final;
    const char *error = installed(&final);
    if (error) { return error; }
    return equal((const rb_u8 *)shown, (const rb_u8 *)&final, sizeof(final)) ? 0 : RB_RS_IP_CHANGED;
}

static void show_target(const char *volume, rb_u32 first, rb_u32 last)
{
    print(RB_RS_FR_SOURCE " " DU_SERIAL "  ");
    print(volume);
    print("  LBA "); rb_install_hex(first, 8);
    print(" - "); rb_install_hex(last, 8); line("");
}

/* Both exact MBRs are known until Windows Setup changes P2. Keep the
   transition reversible in that interval, without formatting either volume. */
static const char *after_dos(rb_u16 *drive)
{
    rb_installed_reference shown;
    rb_install_snapshot *s = &disk.target.disk;
    int to_p2 = !equal(disk.live, disk.saved.mbr, 512) && rb_setup_prefix(&disk, 1);
    rb_u32 first = s->start, last = s->end;
    const char *error = installed(&shown);
    if (error) { return error; }
    show_target("P2  FAT32", first, last);
    line(RB_RS_DU_P2_SCOPE);
    line(to_p2 ? RB_RS_DU_P2_CONFIRM : RB_RS_DU_P2_UNDO);
    if (rb_console_key() != (to_p2 ? '2' : '1')) { return 0; }
    error = recheck(drive);
    if (!error) { error = verify_dos(&shown); }
    if (error) { return error; }
    s->error_lba = 0;
    error = rb_dual_write(&disk, MBR, 0, reviewed_mbr, to_p2 ? disk.saved.mbr : disk.dos);
    if (!error) { line(to_p2 ? RB_RS_DU_P2_READY : RB_RS_DU_READY); }
    return error;
}

static const char *choose_dos(rb_u16 *drive)
{
    rb_u16 i;
    int existing = 0;
    rb_installed_reference shown;
    const char *error = plan_p1();
    if (error) { return error; }
    if (mode == DOS_FIRST) {
        error = check_preparation();
        if (error) { return error; }
        show_target("P1  FAT16", DU_P1_START, DU_P1_START + DU_P1_COUNT - 1);
        line(RB_RS_DU_FIRST_SCOPE);
        line(RB_RS_DU_FIRST_CONFIRM);
    } else {
        error = read_step(VBR);
        if (error) { return error; }
        render(VBR);
        existing = !equal(before, zero, 512) && !equal(before, image, 512);
        if (existing) {
            error = installed(&shown);
            if (error) { return error; }
        }
        line(existing ? RB_RS_DU_RESELECT : RB_RS_DU_CONFIRM);
    }
    if (rb_console_key() != '1') { return 0; }
    error = recheck(drive);
    if (error) { return error; }
    if (existing) {
        error = verify_dos(&shown);
        if (error) { return error; }
    } else {
        line(RB_RS_DU_SCAN);
        error = scan_p1();
        if (!error) { error = recheck(drive); }
        if (!error) { error = check_preparation(); }
        if (error) { return error; }
        for (i = FAT1; i <= VBR; ++i) {
            error = read_step(i);
            if (error) { return error; }
            render(i);
            if (!equal(before, image, 512) && !equal(before, zero, 512)
                    && !(i == MARKER && equal(before, marker, 512))) { return RB_RS_DU_OCCUPIED; }
            error = rb_dual_write(&disk, i, dual_lbas[i], before, image);
            if (error) { return error; }
        }
        error = check_steps(1);
        if (error) { return error; }
    }
    error = recheck(drive);
    if (!error) { error = rb_dual_write(&disk, MBR, 0, reviewed_mbr, disk.dos); }
    if (!error) {
        if (mode == DOS_FIRST) { line(RB_RS_DU_FIRST_READY); }
        else { line(existing ? RB_RS_DU_READY : RB_RS_DU_SETUP); }
    }
    return error;
}

rb_u16 __cdecl rb_dual_setup_run(rb_u16 drive)
{
    int fresh;
    rb_u16 key;
    const char *error;
    disk.target.disk.error_lba = RB_INSTALL_NO_LBA;
    line(RB_RS_DU_TITLE);
    line(RB_RS_DU_FIRST);
    line(RB_RS_DU_AFTER_DOS);
    line(RB_RS_DU_ENROLLED);
    key = rb_console_key();
    if (key == 'D' || key == 'W') {
        mode = key == 'D' ? DOS_FIRST : AFTER_DOS;
        line(RB_RS_DU_FIRST_CHECK);
        error = rb_dos_first_observe(&disk, setup_serial, mode == AFTER_DOS);
    } else {
        if (key != 13) { return 0; }
        mode = ENROLLED;
        error = rb_saved_medium(&drive, &disk.saved, &fresh);
        if (error || fresh) { error = RB_RS_DU_BACKUP; }
        else { error = rb_dual_open(&disk); }
    }
    if (!error) {
        rb_copy_bytes(reviewed_mbr, disk.live, 512);
        if (mode == AFTER_DOS) {
            error = after_dos(&drive);
        } else if (mode == DOS_FIRST) {
            error = choose_dos(&drive);
        } else if (disk.view == RB_DUAL_WINDOWS) {
            if (!equal(disk.live, disk.saved.mbr, 512)) { disk.target.disk.error_lba = 0; error = RB_RS_DU_NATIVE; }
            else {
                line(RB_RS_DU_DOS);
                if (rb_console_key() != 'D') { return 0; }
                error = choose_dos(&drive);
            }
        } else {
            if (disk.view == RB_DUAL_PARTIAL) { line(RB_RS_DU_PARTIAL); }
            line(RB_RS_DU_WINDOWS);
            if (rb_console_key() != 'W') { return 0; }
            line(RB_RS_DU_UNDO);
            if (rb_console_key() != '2') { return 0; }
            error = recheck(&drive);
            if (!error) { error = rb_dual_write(&disk, MBR, 0, reviewed_mbr, disk.saved.mbr); }
            if (!error) { line(RB_RS_DU_RESTORED); }
        }
    }
    if (error) { rb_install_error(error, disk.target.disk.error_lba); return 1; }
    return 0;
}
