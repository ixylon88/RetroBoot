/* Canonical empty FAT metadata shared by the formatter and installer check. */
#include "fat_image.h"

rb_u32 rb_fat_metadata_last(const rb_fat_plan *plan)
{
    return plan->bits == 16 ? plan->data - 1 : plan->root + (plan->spc - 1);
}

#ifndef RB_FAT_METADATA_ONLY
static void put16(rb_u8 *out, rb_u16 v)
{
    out[0] = (rb_u8)v; out[1] = (rb_u8)(v >> 8);
}

static void put32(rb_u8 *out, rb_u32 v)
{
    put16(out, (rb_u16)v); put16(out + 2, (rb_u16)(v >> 16));
}

static void field(rb_u8 *out, const char *s)
{
    while (*s) { *out++ = (rb_u8)*s++; }
}

static void boot_sector(rb_u8 *desired, const rb_fat_plan *plan, rb_u32 start,
                        rb_u32 length, rb_u32 disk_id, const rb_u16 *geometry)
{
    rb_u16 drive_field, stub;
    desired[0] = 0xeb; desired[2] = 0x90;
    field(desired + 3, "RETROBT1"); put16(desired + 11, 512);
    desired[13] = (rb_u8)plan->spc; put16(desired + 14, plan->reserved);
    desired[16] = 2; desired[21] = 0xf8;
    put16(desired + 24, geometry[2]); put16(desired + 26, geometry[1]);
    put32(desired + 28, start);
    if (plan->bits == 16) {
        put16(desired + 17, 512);
        if (length <= 65535UL) { put16(desired + 19, (rb_u16)length); }
        else { put32(desired + 32, length); }
        put16(desired + 22, (rb_u16)plan->sectors_per_fat);
        drive_field = 36;
    } else {
        put32(desired + 32, length); put32(desired + 36, plan->sectors_per_fat);
        put32(desired + 44, 2); /* root cluster */
        put16(desired + 48, 1); put16(desired + 50, 6);
        drive_field = 64;
    }
    desired[drive_field] = 0x80; desired[drive_field + 2] = 0x29;
    put32(desired + drive_field + 3, disk_id ^ start);
    field(desired + drive_field + 7, "NO NAME    ");
    field(desired + drive_field + 18, plan->bits == 16 ? "FAT16   " : "FAT32   ");
    stub = drive_field + 26;
    desired[1] = (rb_u8)(stub - 2);
    desired[stub] = 0xcd; desired[stub + 1] = 0x18; /* BIOS next boot device */
    desired[stub + 2] = 0xeb; desired[stub + 3] = 0xfe;
    put16(desired + 510, 0xaa55);
}

void rb_fat_empty_sector(rb_u8 *desired, const rb_fat_plan *plan, rb_u32 start,
                         rb_u32 length, rb_u32 disk_id, const rb_u16 *geometry, rb_u32 lba)
{
    rb_u32 offset = lba - start;
    rb_u16 i;
    for (i = 0; i < 512; ++i) { desired[i] = 0; }
    if (!offset || (plan->bits == 32 && offset == 6)) {
        boot_sector(desired, plan, start, length, disk_id, geometry);
    } else if (lba == plan->fat1 || lba == plan->fat2) {
        if (plan->bits == 16) { put32(desired, 0xfffffff8UL); }
        else {
            put32(desired, 0x0ffffff8UL); put32(desired + 4, 0x0fffffffUL);
            put32(desired + 8, 0x0fffffffUL); /* cluster 2 belongs to the empty root */
        }
    } else if (plan->bits == 32 && (offset == 1 || offset == 7)) {
        put32(desired, 0x41615252UL); put32(desired + 484, 0x61417272UL);
        put32(desired + 488, plan->clusters - 1); put32(desired + 492, 3);
        put32(desired + 508, 0xaa550000UL);
    } else if (plan->bits == 32 && (offset == 2 || offset == 8)) {
        put16(desired + 510, 0xaa55); /* third sector of each FAT32 boot record */
    }
}
#endif
