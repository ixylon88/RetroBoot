/* Release the empty third primary for native Setup reboots. Only LBA 0 is writable. */
#include "win98_disk.h"
#include "mbr_compare.h"
#include "mbr_console.h"
#include "rescue_text.h"
#include "dual_text.h"
#include "menu_text.h"
#include "win98_setup_text.h"
#include "osr2_layout.h"

enum { BOOT_BYTES = 440, TABLE = 446, P2 = 462, P3 = 478 };
static rb_dual_disk disk;
static rb_u8 active[512], desired[512];

static void setup_mbr(const rb_dual_disk *d)
{
    /* The enrolled native Windows MBR loads the active partition on reboot. */
    rb_copy_bytes(active, d->saved.mbr, 512);
    active[P2] = 0;
    active[P2 + 4] = 0x1b;
    active[P3] = 0x80;
    active[P3 + 4] = 0x0b;
}

static int bootstrap_prefix(const rb_u8 *live, const rb_u8 *new_code, const rb_u8 *old_code)
{
    rb_u16 i = 0;
    while (i < BOOT_BYTES && live[i] == new_code[i]) { ++i; }
    return equal(live + i, old_code + i, BOOT_BYTES - i);
}

const char *rb_win98_classify(rb_dual_disk *d)
{
    const rb_u8 *mbr = d->live;
    static const rb_u8 zero[6] = {0};
    rb_u16 i;
    setup_mbr(d);
    if (equal(mbr, hdd_code, BOOT_BYTES)) {
        if (equal(mbr + BOOT_BYTES, d->dos + BOOT_BYTES, 72)) { d->view = RB_DUAL_DOS; return 0; }
        if (equal(mbr + BOOT_BYTES, d->saved.mbr + BOOT_BYTES, 72)) { d->view = RB_DUAL_WINDOWS; return 0; }
    }
    /* Setup may replace the bootstrap and clear the six disk-ID/reserved bytes.
       The external rescue, ATA serial and both on-disk OS proofs still bind this disk. */
    if (equal(mbr + TABLE, active + TABLE, 512 - TABLE)
            && (equal(mbr + BOOT_BYTES, active + BOOT_BYTES, 6) || equal(mbr + BOOT_BYTES, zero, 6))) {
        d->view = RB_WIN98_ACTIVE;
        return 0;
    }
    if (!bootstrap_prefix(mbr, active, hdd_code) && !bootstrap_prefix(mbr, hdd_code, active)) {
        return RB_RS_HM_FOREIGN;
    }
    /* A torn switch is eligible only for explicit menu recovery. All geometry,
       EBR data and the MBR signature are checked even in this state. */
    for (i = BOOT_BYTES; i < 512; ++i) {
        if (mbr[i] != active[i] && mbr[i] != d->dos[i] && mbr[i] != d->saved.mbr[i]
                && !(i < TABLE && mbr[i] == 0)) { return RB_RS_MR_TAIL; }
    }
    d->view = RB_DUAL_PARTIAL;
    return 0;
}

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
        rb_copy_bytes(desired, active, 512);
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
