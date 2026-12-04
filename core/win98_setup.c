/* Release the empty third primary for native Setup reboots. Only LBA 0 is writable. */
#include "win98_disk.h"
#include "mbr_compare.h"
#include "mbr_console.h"
#include "rescue_text.h"
#include "dual_text.h"
#include "menu_text.h"
#include "win98_setup_text.h"
#include "osr2_layout.h"

enum { BOOT_BYTES = 440 };
static rb_dual_disk disk;
static rb_u8 desired[512];

static const char *change(rb_u16 *drive, int setup, int dos)
{
    rb_install_snapshot *s = &disk.target.disk;
    const char *error = rb_win98_pair(&disk, drive, 0);
    if (error) { return error; }
    if (setup) {
        error = rb_win98_plan_p3(&disk, &s->fat);
        if (!error) { error = rb_install_verify_fat32(s, rb_installed_read, s, RB_RS_WS_VOLUME); }
        if (!error) { error = rb_win98_pair(&disk, drive, 0); }
        if (error) { return error; }
        rb_win98_active(&disk, desired);
    } else {
        rb_copy_bytes(desired, dos ? disk.dos : disk.saved.mbr, 512);
        rb_copy_bytes(desired, hdd_code, BOOT_BYTES);
    }
    error = rb_dual_write(&disk, 0, 0, disk.live, desired);
    if (!error) { error = rb_dual_observe(&disk); }
    if (error) { return error; }
    s->error_lba = 0;
    return equal(disk.live, desired, 512) ? 0 : RB_RS_IP_CHANGED;
}

rb_u16 __cdecl rb_win98_setup_run(rb_u16 drive)
{
    rb_u16 key;
    int setup, dos = 0;
    const char *error;
    line(RB_RS_WS_TITLE);
    line(RB_RS_DU_REQUEST);
    if (rb_console_key() != 13) { return 0; }
    error = rb_win98_pair(&disk, &drive, 1);
    if (!error) {
        setup = disk.view == RB_DUAL_WINDOWS || disk.view == RB_DUAL_DOS;
        if (setup) {
            line(RB_RS_WS_OFFER);
            if (rb_console_key() != 'S') { return 0; }
            line(RB_RS_WS_CONFIRM);
            if (rb_console_key() != '3') { return 0; }
            line(RB_RS_WS_CHECK);
        } else {
            line(disk.view == RB_WIN98_ACTIVE ? RB_RS_WS_ACTIVE : RB_RS_WS_PARTIAL);
            line(RB_RS_WS_RETURN);
            if (rb_console_key() != 'R') { return 0; }
            line(RB_RS_WS_DEFAULT);
            key = rb_console_key();
            if (key != 'W' && key != 'D') { return 0; }
            dos = key == 'D';
        }
        error = change(&drive, setup, dos);
        if (!error) {
            line(setup ? RB_RS_WS_MEDIA : RB_RS_WS_REBOOT);
            line(setup ? "RB WIN98 SETUP P3 READY" : "RB WIN98 SETUP MENU RESTORED");
        }
    }
    if (error) { rb_install_error(error, disk.target.disk.error_lba); return 1; }
    return 0;
}
