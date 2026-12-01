/* Cold start via the live P2 VBR. Only the reference on A: is writable. */
#include "installed_proof.h"
#include "mbr_compare.h"
#include "mbr_console.h"
#include "mbr_floppy.h"
#include "rescue_file.h"
#include "rescue_text.h"

static rb_installed_target target;
static rb_u8 sector[512], reviewed[512];

static const char *medium(rb_u16 *drive, int *fresh)
{
    const char *error;
    target.disk.error_lba = RB_INSTALL_NO_LBA;
    error = rb_installed_medium(drive, sector, fresh);
    if (error) { return error; }
    return *fresh || equal(sector, target.record, 512) ? 0 : RB_RS_IB_CHANGED;
}

static rb_u16 blocked(const char *error)
{
    rb_install_error(error, target.disk.error_lba);
    return 1;
}

rb_u16 __cdecl rb_installed_boot_run(rb_u16 drive)
{
    const char *error;
    int fresh;
    line(RB_RS_IB_TITLE);
    error = rb_installed_observe(&target, 0);
    if (error) { return blocked(error); }
    error = medium(&drive, &fresh);
    if (error) { return blocked(error); }
    rb_copy_bytes(reviewed, target.record, 512);
    if (fresh) {
        line(RB_RS_IB_WITNESS);
        line(RB_RS_IB_SAVE);
        if (rb_console_key() != '2') { return 0; }
        error = rb_installed_observe(&target, 0);
        if (error) { return blocked(error); }
        if (!equal(target.record, reviewed, 512)) { return blocked(RB_RS_IB_CHANGED); }
        error = medium(&drive, &fresh);
        if (error || !fresh) { return blocked(error ? error : RB_RS_IB_FLOPPY); }
        if (rb_fixture_floppy_write(RB_FLOPPY_SECTORS - 1, target.record, &drive)) { return blocked(RB_RS_IB_WRITE); }
        error = medium(&drive, &fresh);
        if (error || fresh) { return blocked(error ? error : RB_RS_IB_WRITE); }
        line(RB_RS_IB_SAVED);
    }
    line(RB_RS_IB_START);
    if (rb_console_key() != 13) { return 0; }
    error = rb_installed_observe(&target, 0);
    if (error) { return blocked(error); }
    if (!equal(target.record, reviewed, 512)) { return blocked(RB_RS_IB_CHANGED); }
    error = medium(&drive, &fresh);
    if (error || fresh) { return blocked(error ? error : RB_RS_IB_FLOPPY); }
    line("RB P2 HANDOFF");
    rb_handoff(&target.boot);
    return 1;
}
