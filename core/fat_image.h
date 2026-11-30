#ifndef RB_FAT_IMAGE_H
#define RB_FAT_IMAGE_H
#include "fat_plan.h"

rb_u32 rb_fat_metadata_last(const rb_fat_plan *plan);
/* Render one absolute LBA of an empty volume into a 512-byte buffer. */
void rb_fat_empty_sector(rb_u8 *out, const rb_fat_plan *plan, rb_u32 start,
                         rb_u32 length, rb_u32 disk_id, const rb_u16 *geometry, rb_u32 lba);
#endif
