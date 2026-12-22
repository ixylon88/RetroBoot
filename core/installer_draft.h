#ifndef RB_INSTALLER_DRAFT_H
#define RB_INSTALLER_DRAFT_H

#include "installer_plan.h"

typedef struct {
    rb_u16 file, unchanged;
    rb_u32 lba, previous, generation;
} rb_draft_review;

const rb_partition_scan *rb_draft_scan(void);

/* A confirmed plan is displayed read-only. Neither record grants boot or format approval. */
const char *rb_draft_resume(rb_setup_plan *plan, int *planned);
const char *rb_draft_load(rb_setup_plan *plan, const char **message);
const char *rb_draft_prepare(rb_setup_plan *plan, rb_draft_review *review);
const char *rb_draft_prepare_plan(rb_setup_plan *plan, rb_draft_review *review);
const char *rb_draft_commit(rb_setup_plan *plan, rb_setup_progress progress);
void rb_draft_cancel(void);

#endif
