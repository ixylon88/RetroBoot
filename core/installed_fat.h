#ifndef RB_INSTALLED_FAT_H
#define RB_INSTALLED_FAT_H
#include "install_layout.h"
#include "handoff.h"

typedef struct {
    rb_u32 digest[2], io_size;
#ifdef RB_SETUP_RESTART
    /* Stable boot and file data, excluding unrelated FAT entries, access
       dates and the changing free-space hints of a running DOS volume. */
    rb_u32 trial[2], sizes[3];
    /* Expected FAT16 serial on input, observed serial on success.
       Only the initial DOS handoff can request discovery with zero. */
    rb_u32 serial;
#endif
} rb_installed_reference;

/* Read the released P2 FAT32 layout on the sole target. The returned VBR
   is the exact sector checked by the BPB parser and included in the digest. */
const char *rb_installed_fat(rb_install_snapshot *s, rb_handoff_buffer *boot,
                            rb_installed_reference *ref, rb_sector_reader read);
#endif
