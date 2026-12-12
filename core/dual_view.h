#ifndef RB_DUAL_VIEW_H
#define RB_DUAL_VIEW_H
#include "installed_saved.h"
#include "mbr_ata.h"

enum rb_dual_view { RB_DUAL_WINDOWS, RB_DUAL_DOS, RB_DUAL_PARTIAL, RB_WIN98_ACTIVE };
typedef struct {
    rb_installed_target target;
    rb_saved_start saved;
    rb_ata_enrollment device;
    rb_u8 live[512], dos[512];
    enum rb_dual_view view;
    int captured;
    const char *error;
} rb_dual_disk;

const char *rb_installed_fat16(rb_install_snapshot *s, rb_handoff_buffer *boot,
                              rb_installed_reference *ref, rb_sector_reader read);
const char *rb_dual_observe(rb_dual_disk *disk);
const char *rb_dual_open(rb_dual_disk *disk);
const char *rb_dual_write(rb_dual_disk *disk, rb_u16 step, rb_u32 lba, const rb_u8 *before, const rb_u8 *after);
const char *rb_dual_blank(rb_install_snapshot *s, rb_u32 first, rb_u32 count);
#ifdef RB_DOS_FIRST
int rb_setup_prefix(const rb_dual_disk *disk, int to_p2);
const char *rb_dos_first_observe(rb_dual_disk *disk, const rb_u8 serial[20], int after_dos);
#endif
#endif
