/* The CD restart, CD deployment and read-only HDD programs have separate
   address spaces. They share the same first-target and handoff checks. */
#ifndef RB_INSTALLER_FIRST_H
#define RB_INSTALLER_FIRST_H
#include "installer_draft.h"
#if defined(RB_HDD_OBSERVER) && !defined(RB_RESCAN)
#include "rescue_text.h"
static rb_setup_plan plan;
#else
#include "installer_screen.h"
#endif
#ifdef RB_HDD_STAGE
static int read_failed;
#endif
#include "dos_boot.h"
#include "dual_view.h"
#include "fingerprint.h"
#include "ide_pair.h"
#include "mbr_compare.h"

static rb_handoff_buffer boot;
static rb_installed_reference evidence;
static rb_setup_volume observed;

/* Bound the installed FAT reader to the selected primary. Pin every
   sector it uses, including the root and both copies of visited FAT links. */
static rb_u16 __cdecl checked_read(rb_u32 lba, rb_u8 *out, void *opaque)
{
    rb_install_snapshot *s = (rb_install_snapshot *)opaque;
    rb_u8 physical[512];
    s->error_lba = lba;
    if (lba < s->start || lba > s->end || rb_disk_read(lba, out, 0)
            || rb_ata_copy_read(0, lba, physical) || !equal(out, physical, 512)) {
#ifdef RB_HDD_STAGE
        read_failed = 1;
#endif
        return 1;
    }
    rb_fingerprint_sector(evidence.digest, lba, out);
    return 0;
}

static const char *isolated(rb_u16 slot)
{
    rb_install_tables expected;
    rb_u16 i, offset;
    rb_install_render(expected, rb_setup_original, slot + 1);
    for (i = 0; i < RB_INSTALL_TABLES; ++i) {
#ifdef RB_RESCAN
        if (!i && rb_rescan_count > 1) { continue; }
#elif defined(RB_SETUP_SWITCH)
        /* Each switch verifies the full MBR against both ordered views
           and the journal. All EBRs must still match the isolated view. */
        if (!i) { continue; }
#endif
        offset = i ? 0 : 440;
        if (!equal(plan.base.tables[i] + offset, expected[i] + offset, 512 - offset)) {
            plan.error_lba = rb_install_table_lba(i);
            return RB_RS_WZ_PREFIX;
        }
    }
    return 0;
}

/* The normal gate and its read-only diagnostic must see exactly the
   same sectors, even for an entry hidden by the current menu view. */
static const char *read_target(rb_u16 slot, rb_u32 serial)
{
    rb_install_snapshot *s = &plan.base;
    const rb_setup_target *t = &plan.targets[slot];
    s->start = t->start;
    s->end = t->end;
    s->fat = t->fat;
    rb_copy_bytes(boot.entry, s->tables[0] + 446 + slot * 16, 16);
#ifdef RB_SETUP_SWITCH
    boot.entry[4] &= 0xef;
#endif
    clear((rb_u8 *)&evidence, sizeof(evidence));
    evidence.serial = serial;
    return t->fat.bits == 16 ? rb_installed_fat16(s, &boot, &evidence, checked_read)
                              : rb_installed_fat(s, &boot, &evidence, checked_read);
}

#ifndef RB_HDD_OBSERVER
#ifdef RB_SETUP_FOLLOW
static const char *inspect_target(rb_u16 phase, rb_u16 step)
{
    static const rb_setup_volume no_volume = {0};
#else
static const char *inspect(rb_u16 phase)
{
    enum { step = 0 };
#endif
    rb_u16 slot = plan.order[step];
    const rb_setup_target *t = &plan.targets[slot];
    rb_u32 serial;
    /* The original A/B proof only describes position one. F3 validates
       position two against its own ordered records after the FAT read. */
    const rb_setup_volume *saved = rb_trial_volume();
    const char *error = rb_draft_verify(&plan, phase);
#ifdef RB_SETUP_FOLLOW
    if (step) { saved = &no_volume; }
#endif
    if (!error) { error = isolated(slot); }
    if (error) { return error; }
    serial = saved->serial ? saved->serial : rb_install_disk_id ^ t->start;
#if !defined(RB_SETUP_HDD) || defined(RB_MULTI_ENTRIES)
    if ((step || phase == RB_INSTALL_MEDIA_HANDOFF) && t->fat.bits == 16 && RB_INSTALL_IS_DOS(t->os)) {
        serial = 0;
    }
#endif
    error = read_target(slot, serial);
    if (error) { plan.error_lba = plan.base.error_lba; return error; }
    observed.serial = evidence.serial;
    observed.boot_crc = rb_crc32(boot.sector, 512);
    rb_copy_bytes((rb_u8 *)observed.trial, (const rb_u8 *)evidence.trial, sizeof(observed.trial));
    rb_copy_bytes((rb_u8 *)observed.sizes, (const rb_u8 *)evidence.sizes, sizeof(observed.sizes));
    if (saved->serial && !equal((const rb_u8 *)saved, (const rb_u8 *)&observed, sizeof(observed))) {
        plan.error_lba = saved->boot_crc != observed.boot_crc ? t->start : RB_INSTALL_NO_LBA;
        return RB_RS_WZ_VOLUME_CHANGED;
    }
    return rb_draft_verify(&plan, phase);
}

#ifdef RB_SETUP_FOLLOW
static const char *inspect(rb_u16 phase)
{
    return inspect_target(phase, 0);
}
#endif

static const char *recheck(rb_u16 phase, const rb_installed_reference *review)
{
    const char *error = inspect(phase);
    if (error) { return error; }
    if (!equal((const rb_u8 *)&evidence, (const rb_u8 *)review, sizeof(evidence))) {
        return RB_RS_IP_CHANGED;
    }
    return 0;
}

#if !defined(RB_SETUP_SWITCH) || defined(RB_MULTI_ENTRIES)
static void review_target(const char *title)
{
#ifndef RB_MULTI_ENTRIES
    const rb_setup_target *t = &plan.targets[plan.order[0]];
#endif
    page(CHECK, "");
#ifndef RB_SETUP_HDD
    mode(RB_RS_WZ_DRAFT_TITLEBAR);
#endif
    identity();
    text(7, 4, title, GOLD);
    sequence();
#ifndef RB_MULTI_ENTRIES
    text(10, 40, t->fat.bits == 16 ? "FAT16" : "FAT32", CYAN);
    text(10, 48, "VBR", CYAN);
    number(10, 52, t->start, 8, BRIGHT);
#endif
}

#endif

#ifdef RB_SETUP_HDD
static rb_u16 blocked(const char *error)
#else
static rb_u16 stopped(const char *title, const char *error)
#endif
{
    page(CHECK, RB_RS_WZ_PREP_EXIT);
#ifdef RB_SETUP_HDD
    text(7, 4, RB_RS_WZ_HD_HOLD, GOLD);
#else
    text(7, 4, title, GOLD);
#endif
    text(9, 4, error, BRIGHT);
    if (plan.error_lba != RB_INSTALL_NO_LBA) {
        text(11, 4, "LBA", NORMAL);
        number(11, 9, plan.error_lba, 8, GOLD);
    }
    marker("RB INSTALLER BLOCKED");
    while (rb_console_key() != 27) {}
    return 0;
}

#if !defined(RB_SETUP_HDD) && !defined(RB_SETUP_SWITCH)
static rb_u16 blocked(const char *error)
{
    return stopped(RB_RS_WZ_RESTART_HOLD, error);
}
#endif

#endif /* !RB_HDD_OBSERVER */
#endif
