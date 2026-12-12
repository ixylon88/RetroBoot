/* Read-only checks shared by independently booted, enrolled repairs. */
#ifndef RB_RESTORE_TARGET_H
#define RB_RESTORE_TARGET_H

#include "backup_store.h"
#include "mbr_compare.h"
#include "mbr_console.h"
#include "rescue_text.h"

static int same_source(void)
{
    rb_mbr_target id;
    return !rb_store.source.identify(&id, (void *)0);
}

static int read_live(rb_u32 lba, rb_u8 *out)
{
    return rb_store.source.read(lba, out, (void *)0) == 0;
}

static int mbr_only(const rb_backup *saved, rb_u8 *scratch)
{
    return !saved->capacity_high && saved->capacity_low >= 3 && saved->capacity_low <= 0x10000000UL
        && read_live(1, scratch) && !equal(scratch, (const rb_u8 *)"EFI PART", 8)
        && read_live(saved->capacity_low - 1, scratch) && !equal(scratch, (const rb_u8 *)"EFI PART", 8);
}

static void hex_digits(rb_u32 value, rb_u16 digits)
{
    static const char hex[] = "0123456789ABCDEF";
    while (digits) { --digits; rb_putc(hex[(value >> (digits * 4)) & 15]); }
}

static void show_source(const rb_ata_enrollment *profile, const rb_u8 *live)
{
    rb_u16 i, n = sizeof(profile->device.serial);
    while (n && profile->device.serial[n - 1] == ' ') { --n; }
    print(RB_RS_D_SERIAL); rb_putc(' ');
    for (i = 0; i < n; ++i) { rb_putc(profile->device.serial[i]); }
    line("");
    print("BIOS 0x"); hex_digits(rb_store.source.device.drive, 2); print("    ");
    print(RB_RS_DISK_ID); print(" 0x"); hex_digits(rb_store_get32(live + 440), 8); line("");
    print(RB_RS_CAPACITY); count(" ", profile->device.sectors_low);
    count(RB_RS_STORE_REV, rb_store.witness.commit.approved);
}

/* Journal repair keeps the verified extents of the current table. */
static __inline void show_boot_profile(const rb_u8 *mbr, rb_u16 slot)
{
    const rb_u8 *entry = mbr + 446 + 16 * slot;
    rb_u32 start = rb_store_get32(entry + 8);
    print(RB_RS_PR_PROFILE); rb_putc('1' + slot); line("");
    print(RB_RS_FP_VOLUME); print(" 0x"); hex_digits(start, 8); print(" - 0x");
    hex_digits(start + rb_store_get32(entry + 12) - 1, 8); line("");
}

#endif
