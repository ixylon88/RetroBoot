#ifndef RB_INSTALLED_FAT_H
#define RB_INSTALLED_FAT_H
#include "install_layout.h"
#include "handoff.h"

typedef struct {
    rb_u32 digest[2], io_size;
} rb_installed_reference;

/* Read the released P2 FAT32 layout on the sole target. The returned VBR
   is the exact sector checked by the BPB parser and included in the digest. */
const char *rb_installed_fat(rb_install_snapshot *s, rb_handoff_buffer *boot,
                            rb_installed_reference *ref, rb_sector_reader read);
#endif
