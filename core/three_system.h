#ifndef RB_THREE_SYSTEM_H
#define RB_THREE_SYSTEM_H
#include "win98_disk.h"

void rb_menu_table_hash(const rb_install_snapshot *s, rb_u32 digest[2]);
const char *rb_installed_win98(rb_install_snapshot *s, rb_handoff_buffer *boot,
                              rb_installed_reference *ref, rb_sector_reader read);

/* The record binds the measured P3 loader to the external P2 evidence,
   the normalized partition tables, and the exact native P3 MBR. */
int rb_three_native(const rb_dual_disk *disk, const rb_u8 *native);
int rb_three_record(const rb_dual_disk *disk, const rb_u8 *native, const rb_u8 *record);
const char *rb_three_measure(rb_dual_disk *disk, const rb_u8 *native, rb_u8 record[512]);
#endif
