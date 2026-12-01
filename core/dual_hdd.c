/* The installed menu can change only LBA 0. Each system boots its own VBR. */
#include "menu_system.h"
#include "mbr_compare.h"
#include "mbr_console.h"
#include "rescue_text.h"
#include "menu_text.h"
#include "osr2_layout.h"

static rb_dual_disk disk;
static rb_saved_start shown;
static rb_u8 previous[512], expected[512], dos_record[512], stored[512], enrolled[512];
static int enrolled_dos;

static const char *inspect(void)
{
    const char *error;
    rb_install_snapshot *s = &disk.target.disk;
    if (rb_rescue_probe(&s->disk)) { return RB_RS_FP_DEVICE; }
    if (rb_installed_read(HD_SAVED_LBA, disk.saved.mbr, s)
            || rb_installed_read(HD_SAVED_LBA + 1, disk.saved.proof, s)) { return RB_RS_FP_IO; }
    error = rb_menu_open_tables(&disk);
    if (error) { return error; }
    s->error_lba = 0;
    return disk.view != RB_DUAL_PARTIAL && equal(disk.live, hdd_code, 440) ? 0 : RB_RS_HM_FOREIGN;
}

static const char *target(int dos)
{
    const char *error;
    /* Each OS verifies its own enrollment and the complete partition map.
       A damaged OS volume cannot prevent a boot of the other system. */
    if (!dos) { return rb_dual_open(&disk); }
    if (rb_installed_read(HD_SAVED_LBA + 2, stored, &disk.target.disk)) { return RB_RS_FP_IO; }
    if (!enrolled_dos || !equal(enrolled, stored, 512)) { return RB_RS_HM_DOS_CHANGED; }
    if (!rb_menu_same_tables(stored, &disk.target.disk)) { return RB_RS_IP_CHANGED; }
    error = rb_menu_dos(&disk, dos_record);
    if (error) { return error; }
    disk.target.disk.error_lba = HD_SAVED_LBA + 2;
    return equal(dos_record, stored, 512) ? 0 : RB_RS_HM_DOS_CHANGED;
}

static const char *start(int dos)
{
    const char *error = inspect();
    if (error) { return error; }
    if (!equal((rb_u8 *)&shown, (rb_u8 *)&disk.saved, sizeof(shown))
            || !equal(previous, disk.live, 512)) { return RB_RS_IP_CHANGED; }
    error = target(dos);
    if (error) { return error; }
    rb_copy_bytes(expected, disk.live, 440);
    rb_copy_bytes(expected + 440, (dos ? disk.dos : disk.saved.mbr) + 440, 72);
    error = rb_dual_write(&disk, 0, 0, previous, expected);
    if (!error) { error = inspect(); }
    if (error) { return error; }
    if (!equal(disk.live, expected, 512) || !equal((rb_u8 *)&disk.saved, (rb_u8 *)&shown, sizeof(shown))) {
        return RB_RS_IP_CHANGED;
    }
    error = target(dos);
    if (!error && !equal(disk.live, expected, 512)) { return RB_RS_IP_CHANGED; }
    return error;
}

void __cdecl rb_menu_run(void)
{
    const char *error;
    int dos;
    rb_u16 key;
    rb_menu_screen();
    line(RB_RS_HM_TITLE);
    disk.target.disk.error_lba = RB_INSTALL_NO_LBA;
    error = inspect();
    if (!error) {
        rb_copy_bytes((rb_u8 *)&shown, (rb_u8 *)&disk.saved, sizeof(shown));
        rb_copy_bytes(previous, disk.live, 512);
        enrolled_dos = !rb_installed_read(HD_SAVED_LBA + 2, enrolled, &disk.target.disk)
                   && rb_menu_dos_record(enrolled, disk.saved.proof);
        dos = disk.view == RB_DUAL_DOS;
        line("");
        line(RB_RS_HM_OPTIONS);
        line(dos ? RB_RS_HM_LAST_D : RB_RS_HM_LAST_W);
        for (;;) {
            key = rb_console_key();
            if (key == 27) { line("RB HDD MENU END"); return; }
            if (key == 13) { break; }
            if (key == 'D' || key == 'W') { dos = key == 'D'; break; }
        }
        error = start(dos);
        if (!error) {
            line(dos ? "RB HDD MENU P1 HANDOFF" : "RB HDD MENU P2 HANDOFF");
            rb_handoff(&disk.target.boot);
            return;
        }
    }
    rb_install_error(error, disk.target.disk.error_lba);
    line("RB HDD MENU BLOCKED");
}
