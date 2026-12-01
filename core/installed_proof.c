/* Shared disk and floppy evidence for the installed OSR2/P2 start paths. */
#include "installed_proof.h"
#include "install_table_io.h"
#include "install_device.h"
#include "config.h"
#include "fingerprint.h"
#include "mbr_compare.h"
#include "rescue_file.h"
#include "rescue_text.h"
#include "install_approval.h"
#include "installed_reference.h"

enum { P2 = 2, SLOT_ENTRY = 446 + (P2 - 1) * 16 };
static rb_install_tables desired;
static rb_u8 ata[512];

rb_u16 __cdecl rb_installed_read(rb_u32 lba, rb_u8 *out, void *opaque)
{
    rb_install_snapshot *s = (rb_install_snapshot *)opaque;
    s->error_lba = lba;
    return rb_disk_read(lba, out, 0) || rb_install_ata_read(lba, ata, 0) || !equal(out, ata, 512);
}

const char *rb_installed_observe(rb_installed_target *target, const rb_u8 *saved_mbr)
{
    rb_installed_reference ref = {{0, 0}, 0};
    rb_install_snapshot *s = &target->disk;
    rb_handoff_buffer *boot = &target->boot;
    rb_u8 *record = target->record;
    rb_u32 crc;
    rb_u16 t;
    const char *error;
    s->error_lba = RB_INSTALL_NO_LBA;
    error = rb_install_single_disk(seed + 8);
    if (error) { return error; }
    error = rb_install_observe_osr2(s);
    if (error) { return error; }
    rb_install_render(desired, approved, P2);
    for (t = 0; t < RB_INSTALL_TABLES; ++t) {
        s->error_lba = rb_install_table_lba(t);
        if (rb_install_ata_table(s->error_lba, ata, 0) || !equal(ata, s->tables[t], 512)) {
            return RB_RS_FP_IO;
        }
        /* Setup can replace bootstrap code. Only the released isolated map
           may be enrolled. Pin the entire observed sector, including code. */
        if (!equal(s->tables[t] + 446, desired[t] + 446, 66)) { return RB_RS_IM_VIEW; }
        if (t == 0 && saved_mbr && !equal(saved_mbr + 440, s->tables[0] + 440, 72)) {
            return RB_RS_MR_TAIL;
        }
        rb_fingerprint_sector(ref.digest, s->error_lba, t == 0 && saved_mbr ? saved_mbr : s->tables[t]);
    }
    rb_copy_bytes(boot->entry, s->tables[0] + SLOT_ENTRY, sizeof(boot->entry));
    error = rb_installed_fat(s, boot, &ref, rb_installed_read);
    if (error) { return error; }
    rb_copy_bytes(record, seed, 512);
    record[32] = 1;
    rb_copy_bytes(record + 36, (const rb_u8 *)ref.digest, sizeof(ref.digest));
    rb_copy_bytes(record + 44, (const rb_u8 *)&ref.io_size, sizeof(ref.io_size));
    crc = rb_crc32(record, 508);
    rb_copy_bytes(record + 508, (const rb_u8 *)&crc, sizeof(crc));
    return 0;
}

int rb_installed_bound(const rb_u8 *record)
{
    rb_u32 crc = rb_crc32(record, 508);
    return equal(record, seed, 32) && record[32] == 1 && equal(record + 33, seed + 33, 3)
        && equal(record + 48, seed + 48, 460) && equal(record + 508, (const rb_u8 *)&crc, 4);
}

const char *rb_installed_medium(rb_u16 *drive, rb_u8 *record, int *fresh)
{
    if (*drive != 0 || rb_floppy_read(0, record, drive)
            || !equal(record + 3, installed_bpb, sizeof(installed_bpb))
            || record[510] != 0x55 || record[511] != 0xaa
            || rb_floppy_read(RB_FLOPPY_SECTORS - 2, record, drive) || !equal(record, seed, 512)
            || rb_floppy_read(RB_FLOPPY_SECTORS - 1, record, drive)) { return RB_RS_IB_FLOPPY; }
    *fresh = equal(record, seed, 512);
    return *fresh || rb_installed_bound(record) ? 0 : RB_RS_IB_FLOPPY;
}
