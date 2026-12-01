#ifndef RB_INSTALLED_SAVED_H
#define RB_INSTALLED_SAVED_H
#include "installed_proof.h"

typedef struct { rb_u8 mbr[512], proof[512]; } rb_saved_start;
const char *rb_saved_medium(rb_u16 *drive, rb_saved_start *medium, int *fresh);
const char *rb_saved_check(rb_installed_target *target, const rb_u8 *saved, const rb_u8 *proof);
#endif
