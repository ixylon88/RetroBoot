/* The installed menu can change only LBA 0. Each system boots its own VBR. */
#include "menu_system.h"
#include "mbr_compare.h"
#include "mbr_console.h"
#include "rescue_text.h"
#include "menu_text.h"
#include "osr2_layout.h"
#ifdef RB_SHARED_MENU
#include "shared_menu_text.h"
#endif

#ifdef RB_THREE_MENU
#include "three_system.h"
#include "three_layout.h"
#include "three_text.h"
static rb_u8 native_p3[512], enrolled_p3[512];
static int have_p3;
#endif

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

static const char *target(int selected)
{
    const char *error;
    /* Each OS verifies its own enrollment and the complete partition map.
       A damaged OS volume cannot prevent a boot of the other system. */
#ifdef RB_THREE_MENU
    if (selected == RB_WIN98_ACTIVE) {
        if (rb_installed_read(THREE_SAVED, stored, &disk.target.disk)) { return RB_RS_FP_IO; }
        if (!have_p3 || !equal(stored, native_p3, 512)) { return RB_RS_TM_CHANGED; }
        if (rb_installed_read(THREE_SAVED + 1, stored, &disk.target.disk)) { return RB_RS_FP_IO; }
        if (!equal(stored, enrolled_p3, 512) || !rb_three_record(&disk, native_p3, stored)) {
            return RB_RS_TM_CHANGED;
        }
        if (!rb_menu_same_tables(stored, &disk.target.disk)) { return RB_RS_IP_CHANGED; }
        error = rb_three_measure(&disk, native_p3, dos_record);
        if (error) { return error; }
        disk.target.disk.error_lba = THREE_SAVED + 1;
        return equal(stored, dos_record, 512) ? 0 : RB_RS_TM_CHANGED;
    }
#endif
    if (!selected) { return rb_dual_open(&disk); }
    if (rb_installed_read(HD_SAVED_LBA + 2, stored, &disk.target.disk)) { return RB_RS_FP_IO; }
    if (!enrolled_dos || !equal(enrolled, stored, 512)) { return RB_RS_HM_DOS_CHANGED; }
    if (!rb_menu_same_tables(stored, &disk.target.disk)) { return RB_RS_IP_CHANGED; }
    error = rb_menu_dos(&disk, dos_record);
    if (error) { return error; }
    disk.target.disk.error_lba = HD_SAVED_LBA + 2;
    return equal(dos_record, stored, 512) ? 0 : RB_RS_HM_DOS_CHANGED;
}

static const char *start(int selected)
{
    const char *error = inspect();
    if (error) { return error; }
    if (!equal((rb_u8 *)&shown, (rb_u8 *)&disk.saved, sizeof(shown))
            || !equal(previous, disk.live, 512)) { return RB_RS_IP_CHANGED; }
    error = target(selected);
    if (error) { return error; }
    rb_copy_bytes(expected, disk.live, 440);
#ifdef RB_THREE_MENU
    if (selected == RB_WIN98_ACTIVE) { rb_copy_bytes(expected + 440, native_p3 + 440, 72); }
    else
#endif
    { rb_copy_bytes(expected + 440, (selected ? disk.dos : disk.saved.mbr) + 440, 72); }
    error = rb_dual_write(&disk, 0, 0, previous, expected);
    if (!error) { error = inspect(); }
    if (error) { return error; }
    if (!equal(disk.live, expected, 512) || !equal((rb_u8 *)&disk.saved, (rb_u8 *)&shown, sizeof(shown))) {
        return RB_RS_IP_CHANGED;
    }
    error = target(selected);
    if (!error && !equal(disk.live, expected, 512)) { return RB_RS_IP_CHANGED; }
    return error;
}

void __cdecl rb_menu_run(void)
{
    const char *error;
    int selected;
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
#ifdef RB_THREE_MENU
        have_p3 = !rb_installed_read(THREE_SAVED, native_p3, &disk.target.disk)
               && !rb_installed_read(THREE_SAVED + 1, enrolled_p3, &disk.target.disk)
               && rb_three_record(&disk, native_p3, enrolled_p3);
        selected = disk.view;
#else
        selected = disk.view == RB_DUAL_DOS;
#endif
        line("");
        line(RB_RS_HM_OPTIONS);
#ifdef RB_THREE_MENU
        line(RB_RS_TM_OPTION);
#ifdef RB_SHARED_MENU
        line(RB_RS_SM_ACTIVE);
#endif
        if (selected == RB_WIN98_ACTIVE) { line(RB_RS_TM_LAST); }
        else
#endif
        { line(selected ? RB_RS_HM_LAST_D : RB_RS_HM_LAST_W); }
        for (;;) {
            key = rb_console_key();
            if (key == 27) { line("RB HDD MENU END"); return; }
            if (key == 13) { break; }
#ifdef RB_THREE_MENU
            if (key == '8') { selected = RB_WIN98_ACTIVE; break; }
#endif
            if (key == 'D' || key == 'W') { selected = key == 'D'; break; }
        }
        error = start(selected);
        if (!error) {
#ifdef RB_THREE_MENU
            if (selected == RB_WIN98_ACTIVE) { line("RB HDD MENU P3 HANDOFF"); }
            else
#endif
            { line(selected ? "RB HDD MENU P1 HANDOFF" : "RB HDD MENU P2 HANDOFF"); }
            rb_handoff(&disk.target.boot);
            return;
        }
    }
    rb_install_error(error, disk.target.disk.error_lba);
    line("RB HDD MENU BLOCKED");
}
