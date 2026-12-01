/* Boot the previously observed native MBR from A:. No hard-disk writer is linked. */
#include "installed_saved.h"
#include "mbr_compare.h"
#include "mbr_console.h"
#include "mbr_floppy.h"
#include "rescue_file.h"
#include "rescue_text.h"

enum { PAYLOAD = RB_FLOPPY_SECTORS - 2, COMMIT };
static rb_installed_target target;
static rb_saved_start medium, shown;
static const rb_u8 empty[512] = {0};

static const char *read_rescue(rb_u16 *drive, int *fresh)
{
    target.disk.error_lba = RB_INSTALL_NO_LBA;
    return rb_saved_medium(drive, &medium, fresh);
}

static rb_u16 blocked(const char *error)
{
    rb_install_error(error, target.disk.error_lba);
    return 1;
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
    target.disk.error_lba = RB_INSTALL_NO_LBA;
    line(RB_RS_MR_TITLE);
    error = read_rescue(&drive, &fresh);
    if (error) { return blocked(error); }
    if (fresh) {
        error = rb_saved_check(&target, 0, 0);
        if (error) { return blocked(error); }
        line(RB_RS_MR_REQUEST);
        if (rb_console_key() != 13) { return 0; }
        error = rb_installed_medium(&drive, shown.proof, &fresh);
        if (error || fresh) { return blocked(RB_RS_MR_PROOF); }
        if (!equal(shown.proof, target.record, 512)) { return blocked(RB_RS_IB_CHANGED); }
        line(RB_RS_MR_RETURN);
        if (rb_console_key() != 'S') { return 0; }
        error = rb_saved_check(&target, 0, shown.proof);
        if (error) { return blocked(error); }
        error = save_original(&drive);
        if (error) { return blocked(error); }
        line(RB_RS_MR_SAVED);
    }
    error = rb_saved_check(&target, medium.mbr, medium.proof);
    if (error) { return blocked(error); }
    rb_copy_bytes(shown.mbr, medium.mbr, 512);
    rb_copy_bytes(shown.proof, medium.proof, 512);
    if (!equal(shown.mbr, target.disk.tables[0], 440)) { line(RB_RS_MR_DIFFER); }
    line(RB_RS_MR_START);
    if (rb_console_key() != 13) { return 0; }
    error = read_rescue(&drive, &fresh);
    if (error || fresh || !equal(medium.mbr, shown.mbr, 512)
            || !equal(medium.proof, shown.proof, 512)) { return blocked(RB_RS_MR_MEDIUM); }
    error = rb_saved_check(&target, medium.mbr, medium.proof);
    if (error) { return blocked(error); }
    /* The handoff copies the saved 512 bytes to 0000:7C00, with DL=0x80.
       The native MBR now selects the active partition using its own code. */
    rb_copy_bytes(target.boot.sector, medium.mbr, 512);
    line("RB SAVED MBR HANDOFF");
    rb_handoff(&target.boot);
    return 1;
}
