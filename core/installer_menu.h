#ifndef RB_INSTALLER_MENU_H
#define RB_INSTALLER_MENU_H

#include "journal.h"

enum {
    RB_MENU_BLOCKED, RB_MENU_STABLE, RB_MENU_PREPARED, RB_MENU_INTERRUPTED,
    RB_MENU_PENDING_COMMIT
};

typedef struct {
    rb_u32 sequence;
    rb_u16 state, source, target, journal_slot;
} rb_menu_observation;

/* Three independently reconstructed, distinct 512-byte MBRs in installation
   order. Index 2 is the initial deployment. The result names positions, not
   partition numbers. No state provides write, recovery or handoff authority. */
void rb_installer_menu_observe(rb_menu_observation *result, const rb_u8 views[3][512],
                               const rb_u8 *a, const rb_u8 *b, rb_u16 readable,
                               const rb_journal_context *context, const rb_u8 *mbr);

#endif
