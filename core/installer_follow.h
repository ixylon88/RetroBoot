/* Each later position advances independently of the original A/B approval.
   Reconstruct each record from the checked handoff, never from a disk
   pointer or a claimed phase. The trial CRC is the external return code. */
#ifndef RB_INSTALLER_FOLLOW_H
#define RB_INSTALLER_FOLLOW_H
#include "installer_second.h"

enum { FOLLOW_RUN, FOLLOW_TRIAL, FOLLOW_APPROVAL, FOLLOW_DONE };

/* Only the first ordinary restart may have recorded the exact sector
   before Windows supplied its drive number and clock. A later trial and
   approval always pin the complete, stamped sector. */
typedef struct {
    rb_u32 current, initial;
} rb_follow_mbr;

static void follow_bind(rb_follow_mbr *binding, const rb_u8 *sector, const rb_u8 *prior)
{
    rb_u8 initial[512];
    binding->initial = binding->current = rb_crc32(sector, 512);
    if (sector[220] == 0x80 && !equal(sector, prior, 440)) {
        rb_copy_bytes(initial, sector, 512);
        clear(initial + 220, 4);
        binding->initial = rb_crc32(initial, 512);
    }
}

static rb_u32 follow_record(rb_u8 *out, rb_u16 step, rb_u16 index, rb_u32 media_crc,
                            rb_u32 mbr_crc, rb_u32 start, const rb_setup_volume *volume)
{
    static const char *const names[] = {"RBRUN201", "RBTRY201", "RBAPP201"};
    rb_u32 crc;
    /* Setup may still update its files between ordinary restarts. Like
       F5, pin an adopted DOS volume immediately, including its files. */
    int pin = index != FOLLOW_RUN || volume->serial != (rb_install_disk_id ^ start);
    clear(out, 508);
    rb_copy_bytes(out, (const rb_u8 *)names[index], 8);
    if (step == 2) { out[5] = '3'; }
    rb_copy_bytes(out + 8, (const rb_u8 *)&media_crc, 4);
    rb_copy_bytes(out + 12, (const rb_u8 *)&mbr_crc, 4);
    rb_copy_bytes(out + 16, (const rb_u8 *)&start, 4);
    rb_copy_bytes(out + 20, (const rb_u8 *)volume, pin ? sizeof(*volume) : 4);
    crc = rb_crc32(out, 508);
    rb_copy_bytes(out + 508, (const rb_u8 *)&crc, 4);
    return crc;
}

/* Derive both possibilities from verified sectors. A torn record must
   still match the current sector since the guest has not run yet. */
static rb_u32 follow_expected(rb_u8 *out, const rb_u8 *live, rb_u16 step, rb_u16 index,
                              rb_u32 media, const rb_follow_mbr *mbr, rb_u32 start,
                              const rb_setup_volume *volume)
{
    if (index == FOLLOW_RUN && mbr->initial != mbr->current) {
        rb_u32 crc = follow_record(out, step, index, media, mbr->initial, start, volume);
        if (equal(out, live, 512)) { return crc; }
    }
    return follow_record(out, step, index, media, mbr->current, start, volume);
}
#endif
