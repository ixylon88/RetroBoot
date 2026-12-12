/* Verify live MBR views against the independently enrolled OSR2 map. */
#include "dual_view.h"
#ifdef RB_SHARED_MENU
#include "shared_tables.h"
#endif
#ifdef RB_WIN98_SETUP
#include "win98_disk.h"
#endif
#if defined(RB_HDD_MENU) || defined(RB_DOS_FIRST)
#include "install_device.h"
#endif
#include "mbr_compare.h"
#include "rescue_text.h"
#include "dual_text.h"
#ifdef RB_DOS_FIRST
#include "install_approval.h"
#include "dos_first.h"
#endif
#ifdef RB_SHARED_DATA
#include "shared_data_text.h"
#define SPAN_OCCUPIED RB_RS_SD_OCCUPIED
#elif defined(RB_WIN98_P3)
#include "win98_p3_text.h"
#define SPAN_OCCUPIED RB_RS_P3_OCCUPIED
#else
#define SPAN_OCCUPIED RB_RS_DU_OCCUPIED
#endif

rb_u16 __cdecl rb_ata_install_write(rb_u16 step, const rb_u8 *sector);
rb_u16 __cdecl rb_zero_span(rb_u32 first, rb_u16 count);
static rb_u8 readback[512];
static rb_dual_disk *observing;
#ifdef RB_HDD_MENU
/* Firmware calls are synchronous. The ordinary open still verifies the full
   P2 reference. The menu can also inspect just the disk and partition map. */
static int tables_only;

const char *rb_menu_open_tables(rb_dual_disk *d)
{
    const char *error;
    tables_only = 1;
    error = rb_dual_open(d);
    tables_only = 0;
    return error;
}
#endif

rb_u16 __cdecl rb_dual_table_read(rb_u32 lba, rb_u8 *out, void *opaque)
{
    rb_dual_disk *d = observing;
#ifndef RB_WIN98_SETUP
    rb_u16 i;
#endif
    (void)opaque;
    if (!d || rb_installed_read(lba, readback, &d->target.disk)) { return 1; }
    rb_copy_bytes(out, readback, 512);
    if (lba != 0) {
#ifdef RB_SHARED_MENU
        return rb_shared_table(lba, out);
#else
        return 0;
#endif
    }
    if (d->captured) {
        if (!equal(out, d->live, 512)) { d->error = RB_RS_IP_CHANGED; return 1; }
    } else {
        rb_copy_bytes(d->live, out, 512);
        d->captured = 1;
#ifdef RB_WIN98_SETUP
        d->error = rb_win98_classify(d);
        if (d->error) { return 1; }
#else
        for (i = 440; i < 512; ++i) {
            if (out[i] != d->saved.mbr[i] && out[i] != d->dos[i]) {
                d->error = RB_RS_MR_TAIL; return 1;
            }
        }
        if (equal(out + 440, d->saved.mbr + 440, 72)) { d->view = RB_DUAL_WINDOWS; }
        else if (equal(out + 440, d->dos + 440, 72)) { d->view = RB_DUAL_DOS; }
        else { d->view = RB_DUAL_PARTIAL; }
#endif
    }
    /* This is a read-only reference view for the existing P2 proof. The live
       sector is retained separately for the next compare-before-write. */
    rb_copy_bytes(out, d->saved.mbr, 512);
    return 0;
}

const char *rb_dual_observe(rb_dual_disk *d)
{
    const char *error;
    d->captured = 0;
    d->error = 0;
    observing = d;
#ifdef RB_HDD_MENU
    if (tables_only) {
        error = rb_install_single_disk(d->saved.proof + 8);
        if (!error) { error = rb_install_observe_osr2(&d->target.disk); }
    } else
#endif
    { error = rb_saved_check(&d->target, d->saved.mbr, d->saved.proof); }
    observing = 0;
    if (error) { return d->error ? d->error : error; }
    return 0;
}

const char *rb_dual_open(rb_dual_disk *d)
{
    const char *error;
    if (!rb_installed_bound(d->saved.proof)) { return RB_RS_DU_BACKUP; }
    rb_copy_bytes(d->dos, d->saved.mbr, 512);
    d->dos[446] = 0x80; d->dos[450] = 0x06;
    d->dos[462] = 0; d->dos[466] = 0x1b;
    error = rb_dual_observe(d);
    if (error) { return error; }
    if (!rb_ata_identify(&d->device.device)
            || !equal(d->device.device.serial, d->saved.proof + 8, 20)
            || !rb_ata_target_can_flush(&d->device)) { return RB_RS_FW_FLUSH; }
    return 0;
}

const char *rb_dual_write(rb_dual_disk *d, rb_u16 step, rb_u32 lba, const rb_u8 *before, const rb_u8 *after)
{
    if (!rb_ata_target_can_flush(&d->device)) { return RB_RS_FW_FLUSH; }
    if (rb_installed_read(lba, readback, &d->target.disk)) { return RB_RS_FP_IO; }
    if (!equal(readback, before, 512)) { return RB_RS_IP_CHANGED; }
    if (equal(before, after, 512)) { return 0; }
    if (rb_ata_install_write(step, after) || rb_installed_read(lba, readback, &d->target.disk)
            || !equal(readback, after, 512)) { return RB_RS_IV_IO; }
    return 0;
}

const char *rb_dual_blank(rb_install_snapshot *s, rb_u32 first, rb_u32 count)
{
    while (count) {
        rb_u16 n = count > 32 ? 32 : (rb_u16)count, result;
        if (!s->disk.mode) {
            rb_u16 track = s->disk.sectors_per_track;
            track -= (rb_u16)(first % track);
            if (n > track) { n = track; }
        }
        s->error_lba = first;
        result = rb_zero_span(first, n);
        if (result == 0xffff) { return RB_RS_FP_IO; }
        if (result) { s->error_lba += result - 1; return SPAN_OCCUPIED; }
        first += n; count -= n;
    }
    return 0;
}

#ifdef RB_DOS_FIRST
/* Only a leading part of one switch may have reached disk. A torn switch
   must finish in its original direction before another switch is possible. */
int rb_setup_prefix(const rb_dual_disk *d, int to_p2)
{
    const rb_u8 *after = to_p2 ? d->saved.mbr : d->dos;
    const rb_u8 *before = to_p2 ? d->dos : d->saved.mbr;
    rb_u16 i = 0;
    while (i < 512 && d->live[i] == after[i]) { ++i; }
    return equal(d->live + i, before + i, 512 - i);
}

const char *rb_dos_first_observe(rb_dual_disk *d, const rb_u8 serial[20], int after_dos)
{
    static rb_install_tables original;
    rb_install_snapshot *s = &d->target.disk;
    rb_u16 i;
    const char *error;

    s->error_lba = RB_INSTALL_NO_LBA;
    error = rb_install_single_disk(serial);
    if (error) { return error; }
    if (!rb_ata_identify(&d->device.device) || !equal(d->device.device.serial, serial, 20)
            || !rb_ata_target_can_flush(&d->device)) { return RB_RS_FW_FLUSH; }

    /* Use the same isolated P2 and P1 views as the installer. The table
       reader retains the actual MBR in live, even during an interrupted switch. */
    rb_install_render(original, approved, 2);
    rb_copy_bytes(d->saved.mbr, original[0], 512);
    rb_install_render(s->tables, approved, 1);
    rb_copy_bytes(d->dos, s->tables[0], 512);
    rb_copy_bytes(d->dos, dos_code, sizeof(dos_code));
    d->captured = 0;
    d->error = 0;
    observing = d;
    error = rb_install_observe(s, 1, 2);
    observing = 0;
    if (error) { return d->error ? d->error : error; }
    s->error_lba = 0;
    if (!d->captured || (!rb_setup_prefix(d, 0) && !(after_dos && rb_setup_prefix(d, 1)))) {
        return RB_RS_DU_FIRST_DISK;
    }
    for (i = 1; i < RB_INSTALL_TABLES; ++i) {
        s->error_lba = rb_install_table_lba(i);
        if (!equal(s->tables[i], original[i], 512)) { return RB_RS_DU_FIRST_DISK; }
    }
    return rb_install_verify_fat32(s, rb_installed_read, s, RB_RS_IT_FOREIGN);
}
#endif
