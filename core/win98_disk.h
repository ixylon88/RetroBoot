#ifndef RB_WIN98_DISK_H
#define RB_WIN98_DISK_H
#include "menu_system.h"

const char *rb_win98_pair(rb_dual_disk *disk, rb_u16 *drive, int first);
const char *rb_win98_plan_p3(rb_dual_disk *disk, rb_fat_plan *plan);
void rb_win98_active(const rb_dual_disk *disk, rb_u8 *mbr);
const char *rb_win98_classify(rb_dual_disk *disk);
#endif
