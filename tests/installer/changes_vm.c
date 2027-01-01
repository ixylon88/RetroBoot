/* Test-only CD entry. The alternate trio has the changed P2 last.
   The linked ATA object provides IDENTIFY and reads only. */
#include "installer_changes.h"
#include "bios_ui.h"

static rb_change_report report;
static unsigned calls;

static int cancel(void) { return ++calls == 3; }

rb_u16 __cdecl rb_restart_run(rb_u16 drive)
{
    const char *marker = "RB INSTALLER OBSERVED\n";
    rb_u16 i;
    (void)drive;
    rb_installer_inspect(&report, 0, cancel);
    if (report.status != RB_INSPECT_CANCELLED || report.count) { return 1; }
    for (i = 0; i < 2; ++i) {
        rb_installer_inspect(&report, 0, 0);
        if (report.status != RB_INSPECT_COMPLETE || !report.bootstrap_changed || report.count != 3
                || report.entries[0].changes || report.entries[1].changes
                || report.entries[2].slot != 2 || report.entries[2].revision != 1
                || report.entries[2].changes != (RB_CHANGE_VBR | RB_CHANGE_CONTENT)) { return 1; }
    }
    while (*marker) { rb_debug_putc(*marker++); }
    return 0;
}
