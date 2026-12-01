/* Identify the one enrolled IDE hard disk independently of BIOS drive order. */
#include "install_device.h"
#include "install_layout.h"
#include "ide_pair.h"
#include "mbr_ata.h"
#include "mbr_compare.h"
#include "mbr_console.h"
#include "rescue_text.h"

rb_u16 __cdecl rb_media_check_devices(rb_u8 *detail);

static const char *check_isolation(void)
{
    /* In the order of the checks in bios/install_media.asm. */
    static const char *const labels[] = {0, RB_RS_IM_BIOS_ERROR, RB_RS_IM_BIOS_COUNT, RB_RS_IM_BDA_COUNT,
        RB_RS_IM_PRIMARY_SLAVE, RB_RS_IM_SECONDARY_MASTER, RB_RS_IM_SECONDARY_SLAVE};
    enum { BIOS_COUNT = 2, BDA_COUNT = 3 };
    rb_u8 detail;
    rb_u16 reason = rb_media_check_devices(&detail);
    if (!reason) { return 0; }
    if (reason < sizeof(labels) / sizeof(labels[0])) {
        print(labels[reason]); rb_putc(' ');
        if (reason == BIOS_COUNT || reason == BDA_COUNT) { count("", detail); }
        else { rb_install_hex(detail, 2); line(""); }
    }
    return RB_RS_IM_ISOLATE;
}

rb_u16 __cdecl rb_install_ata_read(rb_u32 lba, rb_u8 *out, void *opaque)
{
    (void)opaque;
    return rb_ata_copy_read(0, lba, out);
}

const char *rb_install_single_disk(const rb_u8 serial[20])
{
    static const rb_u8 model[40] = "VBOX HARDDISK                           ";
    rb_ata_identity live;
    const char *error;
    error = check_isolation();
    if (error) { return error; }
    if (!rb_ata_identify(&live) || !equal(live.serial, serial, sizeof(live.serial))
            || !equal(live.model, model, sizeof(model)) || live.sectors_high
            || live.sectors_low != rb_install_capacity) { return RB_RS_FR_SOURCE_BAD; }
    return 0;
}
