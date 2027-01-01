#ifndef RB_INSTALLER_CHANGES_H
#define RB_INSTALLER_CHANGES_H

#include "installer_draft.h"

/* The status identifies the last check, never a boot authorization.
   DEVICE, LAYOUT and HISTORY also cover unavailable input during opening.
   Only COMPLETE exposes installation records, which can contain changes. */
enum {
    RB_INSPECT_UNAVAILABLE, RB_INSPECT_DEVICE, RB_INSPECT_LAYOUT,
    RB_INSPECT_HISTORY, RB_INSPECT_SWITCH, RB_INSPECT_IO,
    RB_INSPECT_UNSTABLE, RB_INSPECT_CANCELLED, RB_INSPECT_COMPLETE
};

enum {
    RB_CHANGE_VBR = 1, RB_CHANGE_SERIAL = 2, RB_CHANGE_LENGTHS = 4,
    RB_CHANGE_CONTENT = 8, RB_CHANGE_UNVERIFIED = 16
};

typedef struct {
    rb_u8 id[8];                      /* Stored order, including the high word. */
    rb_u32 revision, start, sectors;
    rb_u16 slot, profile, changes;     /* P1..P3, saved catalog index, flags. */
    rb_setup_volume previous, current;
    /* On UNVERIFIED only the VBR CRC and raw serial field were observed.
       Lengths and content cannot be compared. The live OS is unknown. */
    const char *failure;
    rb_u32 error_lba;
} rb_entry_observation;

enum {
    RB_SHARED_UNCHECKED, RB_SHARED_UNBOUND, RB_SHARED_MATCH, RB_SHARED_CHANGED,
    RB_SHARED_INVALID, RB_SHARED_TYPE, RB_SHARED_EXTENT, RB_SHARED_TABLE
};

typedef struct {
    rb_u32 start, sectors, serial, boot_crc;
    rb_u16 bits;                       /* 0 empty, 16 or 32 BPB, 0xFFFF invalid. */
} rb_shared_header;

typedef struct {
    rb_u16 status;
    rb_shared_header current;
} rb_shared_observation;

typedef struct {
    rb_u16 status, count, bootstrap_changed;
    rb_u32 error_lba;                 /* Failing check, or RB_INSTALL_NO_LBA. */
    rb_entry_observation entries[RB_SETUP_SLOTS]; /* Saved order, approved only. */
    rb_shared_observation shared[2];             /* L1, L3. Never L2. */
} rb_change_report;

/* Build installer_hdd.c with RB_HDD_OBSERVER and the matching stage flags.
   Optional prior headers come from a separately trusted observation on this
   medium. The deployed L2 format has no saved shared-volume fingerprints.
   A nonzero cancellation callback result discards the entire review. */
typedef int (*rb_change_cancel)(void);
void rb_installer_inspect(rb_change_report *result, const rb_shared_header *prior,
                          rb_change_cancel cancel);

#endif
