#ifndef RB_MENU_SYSTEM_H
#define RB_MENU_SYSTEM_H
#include "dual_view.h"
const char *rb_menu_open_tables(rb_dual_disk *d);
int rb_menu_same_tables(const rb_u8 *record, const rb_install_snapshot *s);
const char *rb_menu_dos(rb_dual_disk *d, rb_u8 record[512]);
int rb_menu_dos_record(const rb_u8 *record, const rb_u8 *proof);
void __cdecl rb_menu_screen(void);
#endif
