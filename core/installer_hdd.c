/* F6 is a separate CD program. The HDD build has no floppy dependency,
   ATA writer, Setup transition, partition switch or automatic start. */
#include "installer_first.h"
#include "mbr_ata.h"
#include "osr2_layout.h"
#include "setup_hdd.h"

static rb_trial_info info;
static rb_u8 saved[512], live[512], expected[512];
static rb_installed_reference reviewed;

#define MBR (plan.base.tables[0])

/* L2 metadata is either the complete four-file template or a sector from
   this release. F6 additionally checks the exact bytes and publication order.
   The HDD stage accepts only the completed seven-file template. */
int rb_hdd_metadata(rb_u32 lba, const rb_u8 *sector, int original)
{
    rb_u16 i;
#ifndef RB_HDD_STAGE
    if (original) { return 1; }
#endif
    for (i = 0; i < sizeof(deployed) / sizeof(deployed[0]); ++i) {
        if (deployed[i].lba == lba) { return rb_crc32(sector, 512) == deployed[i].crc; }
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

/* Bind the saved whole sector to the approved plan, VBR and stable file
   contents. Access dates and free cluster hints are allowed to change. */
static void proof(void)
{
    rb_u32 fields[9];
    fields[0] = rb_crc32(saved, 512);
    fields[1] = info.config_crc;
    fields[2] = info.vbr_crc;
    fields[3] = evidence.trial[0];
    fields[4] = evidence.trial[1];
    fields[5] = evidence.sizes[0];
    fields[6] = evidence.sizes[1];
    fields[7] = evidence.sizes[2];
    fields[8] = info.generation;
    clear(expected, 512);
    rb_copy_bytes(expected, (const rb_u8 *)"RBHDD001", 8);
    rb_copy_bytes(expected + 8, (const rb_u8 *)fields, sizeof(fields));
    fields[0] = rb_crc32(expected, 508);
    rb_copy_bytes(expected + 508, (const rb_u8 *)fields, 4);
}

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
    error = rb_setup_scan(&plan, 0);
    if (!error) { error = rb_draft_resume(&plan, &phase); }
    if (error) { return error; }
    if (!plan.single || !plan.count || phase != RB_INSTALL_READY) { return RB_RS_WZ_HD_NEED; }
    error = inspect(RB_INSTALL_READY);
    if (error) { return error; }
    rb_trial_get(&info);
    if (!info.staged || info.vbr_crc != rb_crc32(boot.sector, 512)) { return RB_RS_WZ_TRIAL_CRC; }
    reviewed = evidence;
    return 0;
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

static const char *check_saved(int first)
{
    const char *error;
    plan.error_lba = 0;
    if (!equal(MBR, hdd_code, 440)) { return RB_RS_WZ_HD_FOREIGN; }
    error = read_sector(SETUP_SAVED);
    if (error) { return error; }
    if (!equal(live + 440, MBR + 440, 72) || (!first && !equal(live, saved, 512))) {
        return RB_RS_WZ_HD_BIND;
    }
    rb_copy_bytes(saved, live, 512);
    proof();
    error = read_sector(SETUP_SAVED + 1);
    if (error) { return error; }
    return equal(expected, live, 512) ? 0 : RB_RS_WZ_HD_BIND;
}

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
    if (error) { blocked(error); return; }
    rb_video_console();
    marker("RB INSTALLER HDD BOOT");
    rb_handoff(&boot);
}
#else
#include "rescue_file.h"
#include "setup_release.h"
#include "installer_mbr95.h"

static int windows;

rb_u16 __cdecl rb_pair_zero_span(rb_u32 first, rb_u16 count, rb_u16 drive);

static int empty(const rb_u8 *sector, rb_u16 size)
{
    while (size && !sector[size - 1]) { --size; }
    return !size;
}

/* Unprogrammed reference and the two owned QEMU fixtures. */
static int fixture_code(const rb_u8 *sector)
{
    return empty(sector, 440) || equal(sector, native_code, 440)
        || (sector[0] == 0xf4 && sector[1] == 0xeb && sector[2] == 0xfd && empty(sector + 3, 437));
}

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
    else if (rb_floppy_read(HDD_SOURCE + i - 2, expected, drive)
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

static const char *unused(void)
{
    rb_u32 left;
    rb_u16 i, n, result;
    for (i = 0; i < sizeof(gaps) / sizeof(gaps[0]); ++i) {
        plan.error_lba = gaps[i].first;
        left = gaps[i].count;
        while (left) {
            n = left > 32 ? 32 : (rb_u16)left;
            result = rb_pair_zero_span(plan.error_lba, n, 0x80);
            if (result > n) { return RB_RS_FP_IO; }
            if (result) { plan.error_lba += result - 1; return RB_RS_WZ_HD_USED; }
            plan.error_lba += n;
            left -= n;
        }
    }
    return 0;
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
    return recheck(RB_INSTALL_READY, &reviewed);
}

static const char *write_checked(rb_u16 i, rb_u32 lba)
{
    const char *error;
    plan.error_lba = lba;
    if (!rb_ide_can_flush()) { return RB_RS_FW_FLUSH; }
    if (rb_ata_install_write(i, expected)) { return RB_RS_WZ_HD_IO; }
    error = read_sector(lba);
    if (error) { return error; }
    return equal(live, expected, 512) ? 0 : RB_RS_WZ_HD_IO;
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
        if (error || fresh != HDD_COUNT) { return error ? error : RB_RS_WZ_HD_IO; }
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
    return fresh == HDD_COUNT ? 0 : RB_RS_WZ_HD_IO;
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
    if (!equal(saved + 440, MBR + 440, 72)) { return RB_RS_WZ_HD_FOREIGN; }
    windows = !fixture_code(saved);
    if (windows) {
        const rb_setup_target *t = &plan.targets[plan.order[0]];
        if (t->os != RB_INSTALL_WIN95OSR2 || t->fat.bits != 32 || !rb_mbr95_known(saved)) {
            return RB_RS_WZ_HD_FOREIGN;
        }
    }
    error = scan(drive, &done);
    /* Only allocating new files needs a full scan of free data sectors.
       A code-only repair never claims or touches free clusters. */
    if (!error && done < HDD_COUNT) {
        error = unused();
        if (!error) { error = recheck(RB_INSTALL_READY, &reviewed); }
    }
    if (error) { return error; }
    if (done == HDD_COUNT && equal(MBR, hdd_code, 440)) {
        review_target(RB_RS_WZ_HD_OK);
        result = "RB INSTALLER HDD INTACT";
    } else {
        review_target(done == HDD_COUNT ? RB_RS_WZ_HD_REPAIR :
                      done ? RB_RS_WZ_HD_RESUME : RB_RS_WZ_HD_INSTALL);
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
