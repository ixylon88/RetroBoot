/* One cold handoff to external media for the released OSR2/P2 rehearsal. */
#include "install_layout.h"
#include "install_device.h"
#include "mbr_compare.h"
#include "mbr_console.h"
#include "mbr_floppy.h"
#include "rescue_file.h"
#include "rescue_text.h"
#include "install_approval.h"
#include "install_media.h"

enum { P2 = 2 };
static rb_install_snapshot disk;
static rb_install_tables desired;
static rb_u8 sector[512];

static const char *inspect_target(void)
{
    static const rb_u8 serial[20] = MEDIA_SERIAL " ";
    rb_u16 t;
    const char *error;
    disk.error_lba = RB_INSTALL_NO_LBA;
    error = rb_install_single_disk(serial);
    if (error) { return error; }
    error = rb_install_observe(&disk, RB_INSTALL_WIN95OSR2, P2);
    if (error) { return error; }
    rb_install_render(desired, approved, P2);
    for (t = 0; t < RB_INSTALL_TABLES; ++t) {
        disk.error_lba = rb_install_table_lba(t);
        if (rb_install_ata_read(disk.error_lba, sector, 0)) { return RB_RS_FR_IO; }
        if (!equal(sector, desired[t], 512) || !equal(disk.tables[t], desired[t], 512)) {
            return RB_RS_IM_VIEW;
        }
    }
    error = rb_install_check_target(&disk, rb_disk_read);
    return error ? error : rb_install_check_target(&disk, rb_install_ata_read);
}

/* The private A/B sectors are outside the declared FAT12 volume. A is the
   immutable prepared record. B can only advance once to the sealed phase 3. */
static const char *phase(rb_u16 *drive, int *pending)
{
    if (rb_floppy_read(0, sector, drive) || !equal(sector + 3, control_bpb, sizeof(control_bpb))
            || sector[510] != 0x55 || sector[511] != 0xaa
            || rb_floppy_read(MEDIA_STATE_A, sector, drive) || !equal(sector, prepared, 512)
            || rb_floppy_read(MEDIA_STATE_A + 1, sector, drive)) { return RB_RS_IM_STATE; }
    *pending = equal(sector, handoff, 512);
    return *pending || equal(sector, prepared, 512) ? 0 : RB_RS_IM_STATE;
}

static rb_u16 blocked(const char *error)
{
    rb_install_error(error, disk.error_lba);
    return 1;
}

rb_u16 __cdecl rb_install_media_run(rb_u16 drive)
{
    rb_rescue_device device;
    rb_u16 geometry[3], i;
    int pending;
    const char *error;
    disk.error_lba = RB_INSTALL_NO_LBA;
#ifdef RB_INSTALL_FORMATTED
    line(RB_RS_IT_TITLE);
#else
    line(RB_RS_IM_TITLE);
#endif
    print(rb_install_systems[RB_INSTALL_WIN95OSR2]); line("  P2");
    error = phase(&drive, &pending);
    if (error) { return blocked(error); }
    if (pending) { line("RB MEDIA HANDOFF PENDING"); }
#ifdef RB_INSTALL_FORMATTED
    line(RB_RS_IT_CHECK);
#endif
    error = inspect_target();
    if (error) { return blocked(error); }
#ifdef RB_INSTALL_FORMATTED
    line(RB_RS_IT_READY);
#else
    line(RB_RS_FR_SOURCE " " MEDIA_SERIAL);
    rb_install_target(&disk);
    line(RB_RS_IM_ACTIVE);
#endif
    if (pending) { line(RB_RS_IM_PENDING); return 0; }
    device = disk.disk;
    for (i = 0; i < 3; ++i) { geometry[i] = disk.geometry[i]; }
    line(RB_RS_IM_OFFER);
    if (rb_console_key() != 'H') { return 0; }
    line(RB_RS_IM_CONFIRM);
    if (rb_console_key() != '2') { return 0; }
    error = inspect_target();
    if (error) { return blocked(error); }
    if (!equal((const rb_u8 *)&device, (const rb_u8 *)&disk.disk, sizeof(device))
            || !equal((const rb_u8 *)geometry, (const rb_u8 *)disk.geometry, sizeof(geometry))) {
        return blocked(RB_RS_IP_CHANGED);
    }
    error = phase(&drive, &pending);
    if (error || pending) { return blocked(RB_RS_IM_STATE); }
    if (rb_fixture_floppy_write(MEDIA_STATE_A + 1, handoff, &drive)
            || phase(&drive, &pending) || !pending) { return blocked(RB_RS_IM_WRITE); }
    line("RB MEDIA HANDOFF ARMED");
    line(RB_RS_IM_REBOOT);
#ifdef RB_INSTALL_FORMATTED
    line(RB_RS_IT_STOP);
#else
    line(RB_RS_IM_STOP);
#endif
    return 0;
}
