#ifndef RB_INSTALLER_PREPARE_H
#define RB_INSTALLER_PREPARE_H
#include "installer_draft.h"

typedef struct {
    rb_u16 phase, done, total;
} rb_preparation;

/* A read-only observation. Only a separate, confirmed call may advance it. */
const char *rb_prepare_inspect(rb_setup_plan *plan, rb_preparation *review);
const char *rb_prepare_first(rb_setup_plan *plan, const rb_preparation *review, rb_setup_progress progress);
const char *rb_prepare_handoff(rb_setup_plan *plan, const rb_preparation *review, rb_setup_progress progress);
#endif
