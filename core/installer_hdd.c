/* F6 installs the read-only single-system stage. F2 installs a separate
   two-system stage. Key 3 publishes three entries and a switch journal. */
#include "installer_first.h"
#ifdef RB_HDD_STAGE
#include "installer_changes.h"
#elif defined(RB_HDD_OBSERVER)
#error The observer requires a completed HDD release
#endif
#include "mbr_ata.h"
#include "osr2_layout.h"
#ifdef RB_RESCAN
#include "rescan_hdd.h"
rb_u16 rb_rescan_count;
#elif defined(RB_SETUP_TRIO)
#include "trio_hdd.h"
#elif defined(RB_MULTI_ENTRIES)
#include "pair_hdd.h"
#else
#include "setup_hdd.h"
#endif

static rb_trial_info info;
static rb_u8 saved[512], live[512], expected[512];
static rb_installed_reference reviewed;

#define MBR (plan.base.tables[0])
#if defined(RB_HDD_OBSERVER) && defined(RB_MULTI_ENTRIES)
/* Only the observer can compare the current tail after loss of HDD code.
   Keep the real MBR intact for every disk recheck. */
static rb_u8 menu_sector[512];
#ifndef RB_SETUP_TRIO
static rb_u16 active;
#endif
#else
#define menu_sector MBR
#endif

/* L2 metadata is either the complete four-file template or a sector from
   this release. The CD additionally checks the exact bytes and publication order.
   The HDD stage accepts only the completed template for its entry count. */
int rb_hdd_metadata(rb_u32 lba, const rb_u8 *sector, int original)
{
    rb_u16 i;
#ifndef RB_HDD_STAGE
    if (original) { return 1; }
#endif
    for (i = 0; i < sizeof(deployed) / sizeof(deployed[0]); ++i) {
        if (deployed[i].lba == lba) {
#ifdef RB_RESCAN
            return rb_rescan_count >= 1 && rb_rescan_count <= 3
                && rb_crc32(sector, 512) == deployed[i].crc[rb_rescan_count - 1];
#else
            return rb_crc32(sector, 512) == deployed[i].crc;
#endif
        }
    }
    return original;
}

static const char *read_sector(rb_u32 lba)
{
    rb_u8 physical[512];
    plan.error_lba = lba;
    if (rb_disk_read(lba, live, 0) || rb_ata_copy_read(0, lba, physical)) { return RB_RS_FP_IO; }
    return equal(live, physical, 512) ? 0 : RB_RS_IP_CHANGED;
}

#ifndef RB_HDD_STAGE
#include "rescue_file.h"
#include "installer_mbr.h"
#ifdef RB_SETUP_TRIO
#include "trio_release.h"
#define DEPLOY_IO RB_RS_WZ_TRIO_DEPLOY_IO
#elif defined(RB_MULTI_ENTRIES)
#include "pair_release.h"
#define DEPLOY_IO RB_RS_WZ_PAIR_DEPLOY_IO
#else
#include "setup_release.h"
#define DEPLOY_IO RB_RS_WZ_HD_IO
#endif
#include "installer_unused.h"
static int windows;
#endif

/* The boot and deployment paths always use live FAT evidence. Only a
   diagnostic replay may reconstruct the historical values from receipts. */
#ifdef RB_MULTI_ENTRIES
typedef const char *(*rb_approval_reader)(rb_u16 step);
#ifndef RB_HDD_OBSERVER
static const char *live_approval(rb_u16 step)
{
    return step ? inspect_target(RB_INSTALL_READY, step) : recheck(RB_INSTALL_READY, &reviewed);
}
#endif
#endif

#ifdef RB_RESCAN
#define APPROVED_COUNT rb_rescan_count
#elif defined(RB_MULTI_ENTRIES)
#define APPROVED_COUNT RB_MULTI_ENTRIES
#else
#define APPROVED_COUNT 1
#endif

#ifdef RB_SETUP_TRIO
#include "installer_trio.h"
#elif defined(RB_MULTI_ENTRIES)
#include "installer_pair.h"
#endif

/* Bind the saved whole sector to the approved plan, VBR and stable file
   contents. Access dates and free cluster hints are allowed to change. */
static void proof(void)
{
#ifdef RB_MULTI_ENTRIES
    const rb_installed_reference *first = &reviewed;
    rb_u32 fields[10];
    fields[9] = approval;
#else
    const rb_installed_reference *first = &evidence;
    rb_u32 fields[9];
#endif
    fields[0] = rb_crc32(saved, 512);
    fields[1] = info.config_crc;
    fields[2] = info.vbr_crc;
    fields[3] = first->trial[0];
    fields[4] = first->trial[1];
    fields[5] = first->sizes[0];
    fields[6] = first->sizes[1];
    fields[7] = first->sizes[2];
    fields[8] = info.generation;
    clear(expected, 512);
#ifdef RB_RESCAN
    rb_copy_bytes(expected, (const rb_u8 *)"RBHDD00", 7);
    expected[7] = (rb_u8)('0' + rb_rescan_count);
#elif defined(RB_SETUP_TRIO)
    rb_copy_bytes(expected, (const rb_u8 *)"RBHDD003", 8);
#elif defined(RB_MULTI_ENTRIES)
    rb_copy_bytes(expected, (const rb_u8 *)"RBHDD002", 8);
#else
    rb_copy_bytes(expected, (const rb_u8 *)"RBHDD001", 8);
#endif
    rb_copy_bytes(expected + 8, (const rb_u8 *)fields, sizeof(fields));
    fields[0] = rb_crc32(expected, 508);
    rb_copy_bytes(expected + 508, (const rb_u8 *)fields, 4);
}

#ifdef RB_HDD_STAGE
static rb_change_report report;
#endif

static const char *open_ready(void)
{
    rb_u16 phase;
    const char *error;
    rb_ata_identity device;
    plan.error_lba = RB_INSTALL_NO_LBA;
    if (!rb_setup_single_disk()) { return RB_RS_WZ_MEDIA_DISKS; }
    if (!rb_ata_identify(&device) || !equal(device.serial, (const rb_u8 *)SETUP_SERIAL, 20)
            || !equal(device.model, (const rb_u8 *)SETUP_MODEL, 40)) {
        return RB_RS_FR_SOURCE_BAD;
    }
#ifdef RB_HDD_OBSERVER
    if (device.sectors_low != rb_install_capacity || device.sectors_high) { return RB_RS_FR_SOURCE_BAD; }
    report.status = RB_INSPECT_LAYOUT;
#endif
    error = rb_setup_scan(&plan, 0);
#ifdef RB_HDD_OBSERVER
    if (!error) { report.status = RB_INSPECT_HISTORY; }
#endif
#ifdef RB_RESCAN
    /* The tag selects one compiled proof set. Never try a smaller set on
       failure. The entire sector is rebuilt and checked on every pass. */
    if (!error) {
        error = read_sector(SETUP_SAVED + 1);
        if (error) { report.status = RB_INSPECT_IO; return error; }
        if (!equal(live, (const rb_u8 *)"RBHDD00", 7) || live[7] < '1' || live[7] > '3') {
            return RB_RS_WZ_HD_BIND;
        }
        rb_rescan_count = live[7] - '0';
    }
#endif
    if (!error) { error = rb_draft_resume(&plan, &phase); }
    if (error) { return error; }
    if (!plan.single || !plan.count || phase != RB_INSTALL_READY) { return RB_RS_WZ_HD_NEED; }
#ifdef RB_RESCAN
    if (plan.count < rb_rescan_count || plan.base.disk.mode != 1) { return RB_RS_WZ_HD_BIND; }
#elif defined(RB_SETUP_TRIO)
    if (plan.count != 3 || plan.base.disk.mode != 1) { return RB_RS_WZ_TRIO_NEED; }
#elif defined(RB_MULTI_ENTRIES)
    if (plan.count < 2) { return RB_RS_WZ_PAIR_NEED; }
#endif
    rb_trial_get(&info);
#ifdef RB_HDD_OBSERVER
    if (!info.staged) { return RB_RS_WZ_HD_NEED; }
    report.status = RB_INSPECT_LAYOUT;
    return isolated(plan.order[0]);
#else
    error = inspect(RB_INSTALL_READY);
    if (error) { return error; }
    if (!info.staged || info.vbr_crc != rb_crc32(boot.sector, 512)) { return RB_RS_WZ_TRIAL_CRC; }
    reviewed = evidence;
    return 0;
#endif
}

#ifdef RB_HDD_STAGE
/* The paired CD is absent. Pin the same released VDI and disk geometry. */
const char *rb_ide_check_installer(rb_u32 low, rb_u32 high, int single)
{
    rb_ata_identity device;
    if (!single || !rb_ata_identify(&device) || device.sectors_low != low || device.sectors_high != high
            || !equal(device.serial, (const rb_u8 *)SETUP_SERIAL, 20)
            || !equal(device.model, (const rb_u8 *)SETUP_MODEL, 40)) {
        return RB_RS_FR_SOURCE_BAD;
    }
    return 0;
}

#include "installer_inspect.h"
#ifdef RB_RESCAN
#include "installer_warning.h"
#include "installer_rescan.h"
#endif
#ifndef RB_HDD_OBSERVER
#include "installer_warning.h"

static const char *check_saved(int first)
{
    const char *error;
    plan.error_lba = 0;
    if (!equal(MBR, hdd_code, 440)) { return RB_RS_WZ_HD_FOREIGN; }
    error = read_sector(SETUP_SAVED);
    if (error) { return error; }
#ifdef RB_MULTI_ENTRIES
    if (!first && !equal(live, saved, 512)) { return RB_RS_WZ_HD_BIND; }
#else
    if (!equal(live + 440, MBR + 440, 72) || (!first && !equal(live, saved, 512))) {
        return RB_RS_WZ_HD_BIND;
    }
#endif
    rb_copy_bytes(saved, live, 512);
#ifdef RB_MULTI_ENTRIES
    error = check_approvals(first, live_approval);
    if (error) { return error; }
#endif
    proof();
    error = read_sector(SETUP_SAVED + 1);
    if (error) { return error; }
    return equal(expected, live, 512) ? 0 : RB_RS_WZ_HD_BIND;
}

#ifdef RB_SETUP_TRIO
#include "installer_trio_menu.h"
#elif defined(RB_MULTI_ENTRIES)
#include "installer_pair_menu.h"
#else
void __cdecl rb_menu_run(void)
{
    const char *error;
    rb_u16 key;
    rb_video_init();
    page(CHECK, "");
    text(7, 4, RB_RS_WZ_HD_SCAN, BRIGHT);
    error = open_ready();
    if (!error) { error = check_saved(1); }
    if (!error) {
        review_target(RB_RS_WZ_HD_MENU);
        key_bar(RB_RS_WZ_HD_START);
        marker("RB INSTALLER HDD MENU");
        do { key = rb_console_key(); } while (key != 13 && key != 27);
        if (key == 27) {
            key_bar(RB_RS_WZ_HD_STOP);
            marker("RB INSTALLER HDD STOP");
            return;
        }
        error = recheck(RB_INSTALL_READY, &reviewed);
        if (!error) { error = check_saved(0); }
    }
    if (error) { warn_or_block(error); return; }
    rb_video_console();
    marker("RB INSTALLER HDD BOOT");
    rb_handoff(&boot);
}
#endif
#endif /* RB_HDD_OBSERVER */
#else

static int repairable(void)
{
    rb_u16 n = 0;
    /* A second valid Windows time is still a different original. Never
       replace the saved sector or borrow a different profile for repair. */
    if (equal(MBR, saved, 440) || (!windows && fixture_code(MBR))) { return 1; }
    while (n < 440 && MBR[n] == hdd_code[n]) { ++n; }
    if (n >= 436) { return 1; } /* intact code and RBM1, only the L2 pointer differs */
    if (!n) { return 0; }
    if (equal(MBR + n, saved + n, 440 - n)) { return 1; }
    return !windows && (empty(MBR + n, 440 - n) || equal(MBR + n, native_code + n, 440 - n));
}

static const char *load(rb_u16 i, rb_u16 *drive)
{
    if (!i) { rb_copy_bytes(expected, saved, 512); }
    else if (i == 1) { proof(); }
#ifdef RB_SETUP_TRIO
    else if (i < HDD_DYNAMIC) {
        rb_copy_bytes(expected, hdd_code, 440);
        rb_copy_bytes(expected + 440, saved + 440, 72);
        if (i == 4 || i == 7) { txn_header(1, RB_TX_EMPTY, expected, expected); }
    }
#endif
    else if (rb_floppy_read(HDD_SOURCE + i - HDD_DYNAMIC, expected, drive)
            || rb_crc32(expected, 512) != steps[i].crc) { return RB_RS_WZ_HD_SOURCE; }
    return 0;
}

static int before(rb_u16 i)
{
    rb_u8 sector[512];
    if (i < HDD_META) { return empty(live, 512); }
    rb_draft_metadata(steps[i].lba, sector);
    return equal(sector, live, 512);
}

/* Accept only an exact prefix of previously completed sector writes.
   Never use a disk-supplied pointer or accept an existing loader as blank. */
static const char *scan(rb_u16 *drive, rb_u16 *done)
{
    rb_u16 i;
    const char *error;
    *done = 0;
    for (i = 0; i < HDD_COUNT; ++i) {
        error = load(i, drive);
        if (!error) { error = read_sector(steps[i].lba); }
        if (error) { return error; }
        if (equal(live, expected, 512)) {
            if (*done != i) { return RB_RS_WZ_HD_USED; }
            ++*done;
        } else if (!before(i)) { return i == 1 ? RB_RS_WZ_HD_BIND : RB_RS_WZ_HD_USED; }
    }
    plan.error_lba = 0;
    if (*done < HDD_COUNT ? !equal(saved, MBR, 512) : !repairable()) { return RB_RS_WZ_HD_FOREIGN; }
#ifdef RB_MULTI_ENTRIES
    return check_approvals(0, live_approval);
#else
    return recheck(RB_INSTALL_READY, &reviewed);
#endif
}

static const char *write_checked(rb_u16 i, rb_u32 lba)
{
    const char *error;
    plan.error_lba = lba;
    if (!rb_ide_can_flush()) { return RB_RS_FW_FLUSH; }
    if (rb_ata_install_write(i, expected)) { return DEPLOY_IO; }
    error = read_sector(lba);
    if (error) { return error; }
    return equal(live, expected, 512) ? 0 : DEPLOY_IO;
}

static const char *install(rb_u16 *drive, rb_u16 done)
{
    const char *error;
    rb_u16 i, fresh;
    error = done < HDD_COUNT ? unused() : 0;
    if (!error) { error = scan(drive, &fresh); }
    if (error || fresh != done) { return error ? error : RB_RS_IP_CHANGED; }
    for (i = done; i < HDD_COUNT; ++i) {
        error = load(i, drive);
        if (!error) { error = read_sector(steps[i].lba); }
        if (error || !before(i)) { return error ? error : RB_RS_IP_CHANGED; }
        error = write_checked(i, steps[i].lba);
        if (error) { return error; }
    }
    if (done < HDD_COUNT) {
        error = scan(drive, &fresh);
        if (error || fresh != HDD_COUNT) { return error ? error : DEPLOY_IO; }
    }
    /* No other LBA can follow publication. Preserve every reviewed tail byte. */
    error = read_sector(0);
    if (error || !equal(live, MBR, 512)) { return error ? error : RB_RS_IP_CHANGED; }
    rb_copy_bytes(expected, hdd_code, 440);
    rb_copy_bytes(expected + 440, live + 440, 72);
    error = write_checked(HDD_COUNT, 0);
    if (error) { return error; }
    rb_copy_bytes(MBR, expected, 512);
    error = scan(drive, &fresh);
    if (error) { return error; }
    return fresh == HDD_COUNT ? 0 : DEPLOY_IO;
}

static const char *deploy(rb_u16 *drive)
{
    const char *error;
    rb_u16 done, key;
    const char *result;
    if (rb_ide_load_pair(*drive) != 1) { return RB_RS_WZ_PROFILE; }
    error = open_ready();
    if (!error) { error = read_sector(SETUP_SAVED); }
    if (error) { return error; }
    rb_copy_bytes(saved, empty(live, 512) ? MBR : live, 512);
#ifdef RB_MULTI_ENTRIES
    error = check_approvals(1, live_approval);
    if (error) { return error; }
#else
    if (!equal(saved + 440, MBR + 440, 72)) { return RB_RS_WZ_HD_FOREIGN; }
    windows = !fixture_code(saved);
    if (windows) {
        const rb_setup_target *t = &plan.targets[plan.order[0]];
        if (!rb_windows_mbr_known(saved, t->os, t->fat.bits)) {
            return RB_RS_WZ_HD_FOREIGN;
        }
    }
#endif
    error = scan(drive, &done);
    /* Only allocating new files needs a full scan of free data sectors.
       A code-only repair never claims or touches free clusters. */
    if (!error && done < HDD_COUNT) {
        error = unused();
#ifdef RB_MULTI_ENTRIES
        if (!error) { error = check_approvals(0, live_approval); }
#else
        if (!error) { error = recheck(RB_INSTALL_READY, &reviewed); }
#endif
    }
    if (error) { return error; }
    if (done == HDD_COUNT && equal(MBR, hdd_code, 440)) {
        review_target(RB_RS_WZ_HD_OK);
        result = "RB INSTALLER HDD INTACT";
    } else {
#ifdef RB_SETUP_TRIO
        const char *title = RB_RS_WZ_TRIO_INSTALL;
#elif defined(RB_MULTI_ENTRIES)
        const char *title = RB_RS_WZ_PAIR_INSTALL;
#else
        const char *title = RB_RS_WZ_HD_INSTALL;
#endif
        review_target(done == HDD_COUNT ? RB_RS_WZ_HD_REPAIR : done ? RB_RS_WZ_HD_RESUME : title);
        if (windows) { text(15, 4, RB_RS_WZ_HD_WINDOWS, BRIGHT); }
        if (done < HDD_COUNT) {
            text(16, 4, RB_RS_WZ_HD_RANGE, CYAN);
            number(16, 65, HDD_COUNT - done, 0, BRIGHT);
        }
        text(17, 4, "L2 LBA", CYAN);
        number(17, 12, deployed[3].lba, 8, BRIGHT);
        text(17, 26, "MBR CRC32", CYAN);
        number(17, 37, rb_crc32(MBR, 440), 8, BRIGHT);
        text(17, 48, "->", GOLD);
        number(17, 51, rb_crc32(hdd_code, 440), 8, BRIGHT);
        text(18, 4, RB_RS_WZ_HD_TAIL, GOLD);
        if (!confirm_id("RB INSTALLER HDD REVIEW", RB_RS_WZ_HD_CONFIRM,
                        RB_RS_WZ_HD_KEYS, "RB INSTALLER HDD READY")) { return 0; }
        bar(20, 4, 72, NORMAL);
        text(20, 4, RB_RS_WZ_HD_ASK, GOLD);
        key_bar(RB_RS_WZ_HD_YES);
        marker("RB INSTALLER HDD CONFIRM");
        do { key = rb_console_key(); } while (key != 27 && key != RB_RS_WZ_TRIAL_KEY[0]);
        if (key == 27) { return 0; }
        page(CHECK, "");
        mode(RB_RS_WZ_DRAFT_WRITE);
        text(7, 4, RB_RS_WZ_HD_SAVE, GOLD);
        error = install(drive, done);
        if (error) { return error; }
        review_target(RB_RS_WZ_HD_DONE);
        mode(RB_RS_READ_ONLY);
        result = "RB INSTALLER HDD DONE";
    }
    text(18, 4, RB_RS_WZ_HD_NEXT, BRIGHT);
    key_bar(RB_RS_WZ_PREP_EXIT);
    marker(result);
    while (rb_console_key() != 27) {}
    return 0;
}

rb_u16 __cdecl rb_restart_run(rb_u16 drive)
{
    const char *error;
    rb_video_init();
    page(CHECK, "");
    text(7, 4, RB_RS_WZ_HD_SCAN, BRIGHT);
    plan.error_lba = RB_INSTALL_NO_LBA;
    error = deploy(&drive);
    if (error) { blocked(error); }
    rb_video_init();
    line(RB_RS_WZ_END);
    return 0;
}
#endif
