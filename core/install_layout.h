#ifndef RB_INSTALL_LAYOUT_H
#define RB_INSTALL_LAYOUT_H
#include "fat_plan.h"
#include "installer_profiles.h"

#define RB_INSTALL_TABLES 4
#define RB_INSTALL_NO_LBA 0xffffffffUL
/* Shared expression keeps the released boot and recovery binaries reproducible. */
#define RB_INSTALL_DOS_UNSUPPORTED(type, sectors) (((type) & ~0x10U) != 0x06 || (sectors) >= RB_INSTALL_DOS_SECTOR_LIMIT)
#ifdef RB_REFERENCE_MENU
#define RB_INSTALL_CHS_ERROR RB_RS_IP_DOS_FAT
#else
#define RB_INSTALL_CHS_ERROR RB_RS_IP_CHS_FAT
#endif

typedef rb_u8 rb_install_tables[RB_INSTALL_TABLES][512];
typedef struct {
    rb_rescue_device disk;
    rb_u16 geometry[3];
    rb_fat_plan fat;
    rb_u32 start, end, error_lba;
    rb_install_tables tables;
} rb_install_snapshot;

/* One BIOS drive and one reviewed profile, refreshed on each observation. */
const char *rb_install_observe(rb_install_snapshot *s, rb_u16 os, rb_u16 slot);
const char *rb_install_observe_osr2(rb_install_snapshot *s);
const char *rb_install_empty_boot(rb_install_snapshot *s, rb_sector_reader read);
/* The released floppy selects its target policy at build time. The original
   empty-boot rehearsal and the freshly formatted target have distinct checks. */
const char *rb_install_empty_fat32(rb_install_snapshot *s, rb_sector_reader read);
const char *rb_install_verify_fat32(rb_install_snapshot *s, rb_sector_reader read,
                                    void *context, const char *mismatch);
#ifdef RB_INSTALL_FORMATTED
#define rb_install_check_target rb_install_empty_fat32
#else
#define rb_install_check_target rb_install_empty_boot
#endif
rb_u32 rb_install_table_lba(rb_u16 table);
void rb_install_render(rb_install_tables out, const rb_install_tables in, rb_u16 slot);
void rb_install_changes(const rb_install_tables from, const rb_install_tables to);
void rb_install_target(const rb_install_snapshot *s);
void rb_install_error(const char *message, rb_u32 lba);
void rb_install_hex(rb_u32 value, rb_u16 digits);
extern const rb_u32 rb_install_capacity;
extern const rb_u32 rb_install_disk_id;
extern const char *const rb_install_systems[RB_INSTALL_UNASSIGNED];
#ifdef RB_INSTALL_SLOT_TITLES
extern const char *const rb_install_names[3][RB_INSTALL_UNASSIGNED];
#define RB_INSTALL_NAME(index, os) rb_install_names[(index)][(os)]
#else
#define RB_INSTALL_NAME(index, os) rb_install_systems[(os)]
#endif
#endif
