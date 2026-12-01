#ifndef RB_INSTALLED_PROOF_H
#define RB_INSTALLED_PROOF_H
#include "installed_fat.h"

typedef struct {
    rb_install_snapshot disk;
    rb_handoff_buffer boot;
    rb_u8 record[512];
} rb_installed_target;

rb_u16 __cdecl rb_installed_read(rb_u32 lba, rb_u8 *out, void *snapshot);

/* A saved MBR may supply only the bootstrap bytes for a read-only rescue.
   Its disk signature, reserved bytes, entries and sector signature must
   still match the live primary master byte for byte. */
const char *rb_installed_observe(rb_installed_target *target, const rb_u8 *saved_mbr);
/* Read the original P2 start floppy. A fresh template has no enrolled boot. */
const char *rb_installed_medium(rb_u16 *drive, rb_u8 *record, int *fresh);
int rb_installed_bound(const rb_u8 *record);
#endif
