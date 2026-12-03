/* The installer accepts exactly the empty FAT32 image published by RetroBoot.
   Boot signatures alone cannot distinguish a fresh target from a used volume.
   The unused data clusters are outside the metadata and are never scanned. */
#include "install_layout.h"
#include "fat_image.h"
#include "mbr_compare.h"
#include "rescue_text.h"

const char *rb_install_verify_fat32(rb_install_snapshot *s, rb_sector_reader read,
                                    void *context, const char *mismatch)
{
    rb_u8 expected[512], actual[512];
    rb_u32 lba, last = rb_fat_metadata_last(&s->fat);
    if (s->fat.bits != 32 || last < s->start || last > s->end) { return RB_RS_IP_LAYOUT; }
    for (lba = s->start; lba <= last; ++lba) {
        s->error_lba = lba;
        if (read(lba, actual, context)) { return RB_RS_FP_IO; }
        rb_fat_empty_sector(expected, &s->fat, s->start, s->end - s->start + 1,
                            rb_install_disk_id, s->geometry, lba);
        if (!equal(actual, expected, 512)) { return mismatch; }
    }
    s->error_lba = RB_INSTALL_NO_LBA;
    return 0;
}

const char *rb_install_empty_fat32(rb_install_snapshot *s, rb_sector_reader read)
{
    return rb_install_verify_fat32(s, read, 0, RB_RS_IT_FOREIGN);
}
