/* Boot the previously observed native MBR from A:. No hard-disk writer is linked. */
#include "installed_proof.h"
#include "mbr_compare.h"
#include "mbr_console.h"
#include "mbr_floppy.h"
#include "rescue_file.h"
#include "rescue_text.h"
#include "mbr_rescue_reference.h"

enum { LABEL = RB_FLOPPY_SECTORS - 3, PAYLOAD, COMMIT };
typedef struct { rb_u8 mbr[512], proof[512]; } saved_start;
static rb_installed_target target;
static saved_start medium, shown;
static rb_u8 sector[512];
static const rb_u8 empty[512] = {0};

static rb_u16 blocked(const char *error)
{
    rb_install_error(error, target.disk.error_lba);
    return 1;
}

/* The last three physical sectors are outside the FAT12 volume. An identical
   new template may be used for capture. A committed copy is never rewritten. */
static const char *read_rescue(rb_u16 *drive, int *fresh)
{
    target.disk.error_lba = RB_INSTALL_NO_LBA;
    if (*drive != 0 || rb_floppy_read(0, sector, drive)
            || !equal(sector + 3, rescue_bpb, sizeof(rescue_bpb))
            || sector[510] != 0x55 || sector[511] != 0xaa
            || rb_floppy_read(LABEL, sector, drive) || !equal(sector, rescue_label, 512)
            || rb_floppy_read(PAYLOAD, medium.mbr, drive)
            || rb_floppy_read(COMMIT, medium.proof, drive)) { return RB_RS_MR_MEDIUM; }
    *fresh = equal(medium.proof, rescue_label, 512);
    return *fresh || rb_installed_bound(medium.proof) ? 0 : RB_RS_MR_MEDIUM;
}

static int native_code(const rb_u8 *mbr)
{
    static const rb_u8 uninstalled[] = {0xcd, 0x18, 0xeb, 0xfe};
    return !equal(mbr, empty, 440) && !equal(mbr, uninstalled, sizeof(uninstalled))
        && !equal(mbr + 432, (const rb_u8 *)"RBM1", 4);
}

static const char *check_disk(const rb_u8 *saved, const rb_u8 *proof)
{
    const char *error = rb_installed_observe(&target, saved);
    if (error) { return error; }
    if (!native_code(saved ? saved : target.disk.tables[0])) {
        target.disk.error_lba = 0;
        return RB_RS_MR_NATIVE;
    }
    return !proof || equal(proof, target.record, 512) ? 0 : RB_RS_IB_CHANGED;
}

/* Write the exact observed sector first and read it back before committing
   the imported reference. A power cut in between can resume only from an
   exact payload. A torn or different payload requires a fresh floppy. */
static const char *save_original(rb_u16 *drive)
{
    const rb_u8 *original = target.disk.tables[0];
    int fresh;
    const char *error = read_rescue(drive, &fresh);
    if (error || !fresh) { return RB_RS_MR_MEDIUM; }
    if (!equal(medium.mbr, original, 512)) {
        if (!equal(medium.mbr, empty, 512)) { return RB_RS_MR_PARTIAL; }
        if (rb_fixture_floppy_write(PAYLOAD, original, drive)) { return RB_RS_MR_WRITE; }
        error = read_rescue(drive, &fresh);
        if (error || !fresh || !equal(medium.mbr, original, 512)) { return RB_RS_MR_WRITE; }
    }
    if (rb_fixture_floppy_write(COMMIT, target.record, drive)) { return RB_RS_MR_WRITE; }
    error = read_rescue(drive, &fresh);
    if (error || fresh || !equal(medium.mbr, original, 512)
            || !equal(medium.proof, target.record, 512)) { return RB_RS_MR_WRITE; }
    return 0;
}

rb_u16 __cdecl rb_installed_mbr_run(rb_u16 drive)
{
    const char *error;
    int fresh;
    line(RB_RS_MR_TITLE);
    error = read_rescue(&drive, &fresh);
    if (error) { return blocked(error); }
    if (fresh) {
        error = check_disk(0, 0);
        if (error) { return blocked(error); }
        line(RB_RS_MR_REQUEST);
        if (rb_console_key() != 13) { return 0; }
        error = rb_installed_medium(&drive, shown.proof, &fresh);
        if (error || fresh) { return blocked(RB_RS_MR_PROOF); }
        if (!equal(shown.proof, target.record, 512)) { return blocked(RB_RS_IB_CHANGED); }
        line(RB_RS_MR_RETURN);
        if (rb_console_key() != 'S') { return 0; }
        error = check_disk(0, shown.proof);
        if (error) { return blocked(error); }
        error = save_original(&drive);
        if (error) { return blocked(error); }
        line(RB_RS_MR_SAVED);
    }
    error = check_disk(medium.mbr, medium.proof);
    if (error) { return blocked(error); }
    rb_copy_bytes(shown.mbr, medium.mbr, 512);
    rb_copy_bytes(shown.proof, medium.proof, 512);
    if (!equal(shown.mbr, target.disk.tables[0], 440)) { line(RB_RS_MR_DIFFER); }
    line(RB_RS_MR_START);
    if (rb_console_key() != 13) { return 0; }
    error = read_rescue(&drive, &fresh);
    if (error || fresh || !equal(medium.mbr, shown.mbr, 512)
            || !equal(medium.proof, shown.proof, 512)) { return blocked(RB_RS_MR_MEDIUM); }
    error = check_disk(medium.mbr, medium.proof);
    if (error) { return blocked(error); }
    /* The handoff copies the saved 512 bytes to 0000:7C00, with DL=0x80.
       The native MBR now selects the active partition using its own code. */
    rb_copy_bytes(target.boot.sector, medium.mbr, 512);
    line("RB SAVED MBR HANDOFF");
    rb_handoff(&target.boot);
    return 1;
}
