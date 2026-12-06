/* Exact DOS, Windows 95 and Windows 98 partition views on the enrolled disk. */
#include "win98_disk.h"
#include "mbr_compare.h"
#include "rescue_text.h"
#include "menu_text.h"
#include "osr2_layout.h"

enum { BOOT_BYTES = 440, TABLE = 446, P2 = 462, P3 = 478 };

void rb_win98_active(const rb_dual_disk *d, rb_u8 *active)
{
    /* The enrolled native Windows MBR loads the active partition on reboot. */
    rb_copy_bytes(active, d->saved.mbr, 512);
    active[P2] = 0;
    active[P2 + 4] = 0x1b;
    active[P3] = 0x80;
    active[P3 + 4] = 0x0b;
}

static int bootstrap_prefix(const rb_u8 *live, const rb_u8 *new_code, const rb_u8 *old_code)
{
    rb_u16 i = 0;
    while (i < BOOT_BYTES && live[i] == new_code[i]) { ++i; }
    return equal(live + i, old_code + i, BOOT_BYTES - i);
}

const char *rb_win98_classify(rb_dual_disk *d)
{
    rb_u8 active[512];
    const rb_u8 *mbr = d->live;
    static const rb_u8 zero[6] = {0};
    rb_u16 i;
    rb_win98_active(d, active);
#ifndef RB_T15
    if (equal(mbr, hdd_code, BOOT_BYTES))
#endif
    {
        /* External T15 checks the bootstrap against both enrolled native
           records separately. A setup MBR can carry any complete slot view. */
        if (equal(mbr + BOOT_BYTES, d->dos + BOOT_BYTES, 72)) { d->view = RB_DUAL_DOS; return 0; }
        if (equal(mbr + BOOT_BYTES, d->saved.mbr + BOOT_BYTES, 72)) { d->view = RB_DUAL_WINDOWS; return 0; }
    }
    /* Setup may replace the bootstrap and clear the six disk-ID/reserved bytes.
       The external rescue, ATA serial and both on-disk OS proofs still bind this disk. */
    if (equal(mbr + TABLE, active + TABLE, 512 - TABLE)
            && (equal(mbr + BOOT_BYTES, active + BOOT_BYTES, 6) || equal(mbr + BOOT_BYTES, zero, 6))) {
        d->view = RB_WIN98_ACTIVE;
        return 0;
    }
    if (!bootstrap_prefix(mbr, active, hdd_code) && !bootstrap_prefix(mbr, hdd_code, active)) {
        return RB_RS_HM_FOREIGN;
    }
    /* A torn switch is eligible only for explicit menu recovery. All geometry,
       EBR data and the MBR signature are checked even in this state. */
    for (i = BOOT_BYTES; i < 512; ++i) {
        if (mbr[i] != active[i] && mbr[i] != d->dos[i] && mbr[i] != d->saved.mbr[i]
                && !(i < TABLE && mbr[i] == 0)) { return RB_RS_MR_TAIL; }
    }
    d->view = RB_DUAL_PARTIAL;
    return 0;
}
