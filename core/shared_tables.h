#ifndef RB_SHARED_TABLES_H
#define RB_SHARED_TABLES_H
#include "install_layout.h"

/* The HDD stage always requires both shares visible. The external installer
   sets the exact expected mask before each observation of a migration prefix. */
extern rb_u16 rb_shared_mask;
rb_u16 rb_shared_table(rb_u32 lba, rb_u8 *sector);
#endif
