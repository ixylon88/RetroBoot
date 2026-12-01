/* Post-install cold start for the released OSR2/P2 target. This launcher has
   no hard-disk writer. Only a fresh, matching floppy can enroll a reference. */
#include "installed_fat.h"
#include "install_device.h"
#include "config.h"
#include "fingerprint.h"
#include "mbr_compare.h"
#include "mbr_console.h"
#include "mbr_floppy.h"
#include "rescue_file.h"
#include "rescue_text.h"
#include "install_approval.h"
#include "installed_reference.h"

enum { P2 = 2, SLOT_ENTRY = 462, RECORD_B = RB_FLOPPY_SECTORS - 1 };
static rb_install_snapshot disk;
static rb_install_tables desired;
static rb_handoff_buffer boot;
static rb_u8 sector[512], ata[512], record[512], reviewed[512];

static void copy_bytes(rb_u8 *dst, const rb_u8 *src, rb_u16 length)
{
    while (length--) { *dst++ = *src++; }
}

static rb_u16 __cdecl read_both(rb_u32 lba, rb_u8 *out, void *opaque)
{
    rb_install_snapshot *s = (rb_install_snapshot *)opaque;
    s->error_lba = lba;
    return rb_disk_read(lba, out, 0) || rb_install_ata_read(lba, ata, 0) || !equal(out, ata, 512);
}

static const char *observe(void)
{
    rb_installed_reference ref = {{0, 0}, 0};
    rb_u32 crc;
    rb_u16 t;
    const char *error;
    disk.error_lba = RB_INSTALL_NO_LBA;
    error = rb_install_single_disk(seed + 8);
    if (error) { return error; }
    error = rb_install_observe_osr2(&disk);
    if (error) { return error; }
    rb_install_render(desired, approved, P2);
    for (t = 0; t < RB_INSTALL_TABLES; ++t) {
        disk.error_lba = rb_install_table_lba(t);
        if (rb_install_ata_read(disk.error_lba, ata, 0) || !equal(ata, disk.tables[t], 512)) {
            return RB_RS_FP_IO;
        }
        /* Setup can replace bootstrap code. Only the released isolated map
           may be enrolled. Pin the entire observed sector, including code. */
        if (!equal(disk.tables[t] + 446, desired[t] + 446, 66)) { return RB_RS_IM_VIEW; }
        rb_fingerprint_sector(ref.digest, disk.error_lba, disk.tables[t]);
    }
    copy_bytes(boot.entry, disk.tables[0] + SLOT_ENTRY, sizeof(boot.entry));
    error = rb_installed_fat(&disk, &boot, &ref, read_both);
    if (error) { return error; }
    copy_bytes(record, seed, 512);
    record[32] = 1;
    copy_bytes(record + 36, (const rb_u8 *)ref.digest, sizeof(ref.digest));
    copy_bytes(record + 44, (const rb_u8 *)&ref.io_size, sizeof(ref.io_size));
    crc = rb_crc32(record, 508);
    copy_bytes(record + 508, (const rb_u8 *)&crc, sizeof(crc));
    return 0;
}

/* Re-identify A: at every decision, including after a write. Never overwrite
   an unrecognized or torn second record. The BIOS writer is confined to B. */
static const char *medium(rb_u16 *drive, int *fresh)
{
    rb_u32 crc;
    disk.error_lba = RB_INSTALL_NO_LBA;
    if (*drive != 0 || rb_floppy_read(0, sector, drive)
            || !equal(sector + 3, installed_bpb, sizeof(installed_bpb))
            || sector[510] != 0x55 || sector[511] != 0xaa
            || rb_floppy_read(RECORD_B - 1, sector, drive) || !equal(sector, seed, 512)
            || rb_floppy_read(RECORD_B, sector, drive)) { return RB_RS_IB_FLOPPY; }
    *fresh = equal(sector, seed, 512);
    if (*fresh) { return 0; }
    crc = rb_crc32(sector, 508);
    if (!equal(sector, seed, 32) || sector[32] != 1 || !equal(sector + 33, seed + 33, 3)
            || !equal(sector + 48, seed + 48, 460)
            || !equal(sector + 508, (const rb_u8 *)&crc, 4)) { return RB_RS_IB_FLOPPY; }
    return equal(sector, record, 512) ? 0 : RB_RS_IB_CHANGED;
}

static rb_u16 blocked(const char *error)
{
    rb_install_error(error, disk.error_lba);
    return 1;
}

rb_u16 __cdecl rb_installed_boot_run(rb_u16 drive)
{
    const char *error;
    int fresh;
    line(RB_RS_IB_TITLE);
    error = observe();
    if (error) { return blocked(error); }
    error = medium(&drive, &fresh);
    if (error) { return blocked(error); }
    copy_bytes(reviewed, record, 512);
    if (fresh) {
        line(RB_RS_IB_WITNESS);
        line(RB_RS_IB_SAVE);
        if (rb_console_key() != '2') { return 0; }
        error = observe();
        if (error) { return blocked(error); }
        if (!equal(record, reviewed, 512)) { return blocked(RB_RS_IB_CHANGED); }
        error = medium(&drive, &fresh);
        if (error || !fresh) { return blocked(error ? error : RB_RS_IB_FLOPPY); }
        if (rb_fixture_floppy_write(RECORD_B, record, &drive)) { return blocked(RB_RS_IB_WRITE); }
        error = medium(&drive, &fresh);
        if (error || fresh) { return blocked(error ? error : RB_RS_IB_WRITE); }
        line(RB_RS_IB_SAVED);
    }
    line(RB_RS_IB_START);
    if (rb_console_key() != 13) { return 0; }
    error = observe();
    if (error) { return blocked(error); }
    if (!equal(record, reviewed, 512)) { return blocked(RB_RS_IB_CHANGED); }
    error = medium(&drive, &fresh);
    if (error || fresh) { return blocked(error ? error : RB_RS_IB_FLOPPY); }
    line("RB P2 HANDOFF");
    rb_handoff(&boot);
    return 1;
}
