#ifndef RB_INSTALLER_DRAFT_H
#define RB_INSTALLER_DRAFT_H

#include "installer_plan.h"
#include "state.h"

#ifdef RB_SETUP_FAT3
#define RB_FORMAT_STEP 2
#elif defined(RB_SETUP_SECOND)
#define RB_FORMAT_STEP 1
#else
#define RB_FORMAT_STEP 0
#endif

/* Only a confirmed DOS Setup serial change uses this extension.
   The stable file evidence excludes access dates and unrelated FAT links. */
typedef struct {
    rb_u32 serial, boot_crc, trial[2], sizes[3];
} rb_setup_volume;
typedef char rb_check_setup_volume[(sizeof(rb_setup_volume) == 28) ? 1 : -1];

typedef struct {
    rb_u16 file, unchanged;
    rb_u32 lba, previous, generation;
} rb_draft_review;

const rb_partition_scan *rb_draft_scan(void);

/* A confirmed plan is displayed read-only. Neither record grants boot or format approval. */
const char *rb_draft_resume(rb_setup_plan *plan, rb_u16 *phase);
const char *rb_draft_load(rb_setup_plan *plan, const char **message);
const char *rb_draft_prepare(rb_setup_plan *plan, rb_draft_review *review);
const char *rb_draft_prepare_plan(rb_setup_plan *plan, rb_draft_review *review);
const char *rb_draft_commit(rb_setup_plan *plan, rb_setup_progress progress);
void rb_draft_cancel(void);
rb_u32 rb_draft_identity(rb_u16 index, rb_u8 *id);

/* Shared with the first-target writer. The CD owns the original table image.
   State changes always go to the older copy. */
extern rb_install_tables rb_setup_original;
#ifdef RB_HDD_OBSERVER
const rb_u8 *rb_draft_table_tail(rb_u16 index);
#endif
rb_u32 rb_draft_state_lba(int second);
rb_u16 __cdecl rb_ata_install_write(rb_u16 index, const rb_u8 *sector);
const char *rb_draft_verify(rb_setup_plan *plan, rb_u16 phase);
#ifdef RB_SETUP_HDD
void rb_draft_metadata(rb_u32 lba, rb_u8 *expected);
#ifdef RB_RESCAN
extern rb_u16 rb_rescan_count;
#endif
int rb_hdd_metadata(rb_u32 lba, const rb_u8 *sector, int original);
#endif
#ifdef RB_SETUP_RESTART
typedef struct {
    rb_u16 config_file, staged;
    rb_u32 config_lba, generation, config_crc, vbr_crc;
} rb_trial_info;
void rb_trial_get(rb_trial_info *info);
const rb_setup_volume *rb_trial_volume(void);
#ifndef RB_SETUP_HDD
const char *rb_trial_check_next(rb_setup_plan *plan, rb_u16 step, rb_setup_progress progress);
#endif
const char *rb_trial_stage(rb_setup_plan *plan);
const char *rb_trial_advance(rb_setup_plan *plan, rb_u16 phase, rb_u32 vbr_crc,
                             const rb_setup_volume *adopt);
#else
const char *rb_draft_advance(rb_setup_plan *plan, rb_u16 phase);
#endif
#endif
