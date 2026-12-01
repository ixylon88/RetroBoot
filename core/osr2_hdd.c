/* HDD stage 2 for the installed P2. This image links read-only disk services. */
#include "installed_saved.h"
#include "mbr_compare.h"
#include "mbr_console.h"
#include "rescue_text.h"
#include "osr2_layout.h"
#include "osr2_text.h"

static rb_installed_target target;
static rb_saved_start saved, shown;

static const char *inspect(void)
{
    const char *error;
    if (rb_rescue_probe(&target.disk.disk)) { return RB_RS_FP_DEVICE; }
    if (rb_installed_read(HD_SAVED_LBA, saved.mbr, &target.disk)
            || rb_installed_read(HD_SAVED_LBA + 1, saved.proof, &target.disk)) { return RB_RS_FP_IO; }
    if (!rb_installed_bound(saved.proof)) { return RB_RS_MR_MEDIUM; }
    error = rb_saved_check(&target, saved.mbr, saved.proof);
    if (error) { return error; }
    target.disk.error_lba = 0;
    return equal(target.disk.tables[0], hdd_code, 440) ? 0 : RB_RS_HD_FOREIGN;
}

void __cdecl rb_menu_run(void)
{
    const char *error;
    target.disk.error_lba = RB_INSTALL_NO_LBA;
    line(RB_RS_HD_MENU);
    error = inspect();
    if (!error) {
        rb_copy_bytes(shown.mbr, saved.mbr, 512);
        rb_copy_bytes(shown.proof, saved.proof, 512);
        line(RB_RS_HD_START);
        if (rb_console_key() != 13) { line("RB HDD P2 END"); return; }
        error = inspect();
        if (!error && (!equal(saved.mbr, shown.mbr, 512) || !equal(saved.proof, shown.proof, 512))) {
            error = RB_RS_IB_CHANGED;
        }
    }
    if (error) {
        rb_install_error(error, target.disk.error_lba);
        line("RB HDD P2 BLOCKED");
        return;
    }
    line("RB HDD P2 HANDOFF");
    rb_handoff(&target.boot);
}
