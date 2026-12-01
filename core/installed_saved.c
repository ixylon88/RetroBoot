/* Original MBR and boot evidence shared by the rescue, installer and HDD menu. */
#include "installed_saved.h"
#include "mbr_compare.h"
#include "rescue_file.h"
#include "rescue_text.h"
#include "mbr_rescue_reference.h"

enum { LABEL = RB_FLOPPY_SECTORS - 3, PAYLOAD, COMMIT };
static const rb_u8 empty[512] = {0};

/* The last three physical sectors are outside the FAT12 volume. An identical
   new template may be used for capture. A committed copy is never rewritten. */
const char *rb_saved_medium(rb_u16 *drive, rb_saved_start *medium, int *fresh)
{
    rb_u8 sector[512];
    if (*drive != 0 || rb_floppy_read(0, sector, drive)
            || !equal(sector + 3, rescue_bpb, sizeof(rescue_bpb))
            || sector[510] != 0x55 || sector[511] != 0xaa
            || rb_floppy_read(LABEL, sector, drive) || !equal(sector, rescue_label, 512)
            || rb_floppy_read(PAYLOAD, medium->mbr, drive)
            || rb_floppy_read(COMMIT, medium->proof, drive)) { return RB_RS_MR_MEDIUM; }
    *fresh = equal(medium->proof, rescue_label, 512);
    return *fresh || rb_installed_bound(medium->proof) ? 0 : RB_RS_MR_MEDIUM;
}

static int native_code(const rb_u8 *mbr)
{
    static const rb_u8 uninstalled[] = {0xcd, 0x18, 0xeb, 0xfe};
    return !equal(mbr, empty, 440) && !equal(mbr, uninstalled, sizeof(uninstalled))
        && !equal(mbr + 432, (const rb_u8 *)"RBM1", 4);
}

const char *rb_saved_check(rb_installed_target *target, const rb_u8 *saved, const rb_u8 *proof)
{
    const char *error = rb_installed_observe(target, saved);
    if (error) { return error; }
    if (!native_code(saved ? saved : target->disk.tables[0])) {
        target->disk.error_lba = 0;
        return RB_RS_MR_NATIVE;
    }
    return !proof || equal(proof, target->record, 512) ? 0 : RB_RS_IB_CHANGED;
}
