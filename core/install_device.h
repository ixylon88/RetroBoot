#ifndef RB_INSTALL_DEVICE_H
#define RB_INSTALL_DEVICE_H
#include "rescue.h"

const char *rb_install_single_disk(const rb_u8 serial[20]);
rb_u16 __cdecl rb_install_ata_read(rb_u32 lba, rb_u8 *out, void *opaque);
#endif
