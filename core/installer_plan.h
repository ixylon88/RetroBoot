#ifndef RB_INSTALLER_PLAN_H
#define RB_INSTALLER_PLAN_H

#include "install_layout.h"

#define RB_SETUP_SLOTS 3

typedef struct {
    rb_fat_plan fat;
    rb_u32 start, end, occupied;
    rb_u16 os;
} rb_setup_target;

/* Slot indices are zero based here. The disk layout uses primary numbers 1..3. */
typedef struct {
    rb_install_snapshot base; /* One common device, geometry and table view. */
    rb_setup_target targets[RB_SETUP_SLOTS];
    rb_u16 order[RB_SETUP_SLOTS], count;
    rb_u16 single; /* Cold observation only. Never persisted as an approval. */
    rb_u32 error_lba;
} rb_setup_plan;

#ifdef RB_RESCAN
int rb_rescan_cancelled(void);
#endif
const char *rb_setup_scan(rb_setup_plan *plan, int verify);
const char *rb_setup_assign(rb_setup_plan *plan, rb_u16 index, rb_u16 os);
void rb_setup_view(const rb_setup_plan *plan, rb_u16 step, rb_install_tables tables);

/* The full check is a read-only observation. No approval survives the call. */
typedef int (*rb_setup_progress)(rb_u16 step, rb_u32 done, rb_u32 total);
const char *rb_setup_check_pair(rb_setup_plan *plan, rb_setup_progress progress);
int rb_setup_single_disk(void);
const char *rb_setup_check_tables(rb_setup_plan *plan, const rb_install_tables original);
const char *rb_setup_reprobe(rb_setup_plan *plan);
const char *rb_setup_check_span(rb_setup_plan *plan, rb_u16 step, rb_u32 start, rb_setup_progress progress);

#endif
