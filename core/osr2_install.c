/* Install the released HDD chain on an empty L2, then switch the MBR last. */
#include "installed_saved.h"
#include "config.h"
#include "mbr_ata.h"
#include "mbr_compare.h"
#include "mbr_console.h"
#include "rescue_file.h"
#include "rescue_text.h"
#include "osr2_layout.h"
#include "osr2_text.h"
#include "osr2_release.h"

rb_u16 __cdecl rb_ata_install_write(rb_u16 step, const rb_u8 *sector);
rb_u16 __cdecl rb_zero_span(rb_u32 lba, rb_u16 sectors);

static rb_installed_target target;
static rb_saved_start saved, again;
static rb_ata_enrollment device;
static rb_u8 expected[512], observed[512];
static const rb_u8 zero[512] = {0};

static const char *check_source(rb_u16 *drive)
{
    target.disk.error_lba = RB_INSTALL_NO_LBA;
    if (*drive || rb_floppy_read(0, observed, drive)
            || !equal(observed + 3, install_bpb, sizeof(install_bpb))
            || observed[510] != 0x55 || observed[511] != 0xaa) { return RB_RS_HD_SOURCE; }
    return 0;
}

/* Steps 0 and 1 copy the installation-specific records. Only the remaining
   bytes come from the immutable release. The MBR is a separate final step. */
static const char *load_step(rb_u16 step, rb_u16 *drive)
{
    if (step < 2) {
        rb_copy_bytes(expected, step == 0 ? saved.mbr : saved.proof, 512);
    } else if (rb_floppy_read(HD_SOURCE_LBA + step - 2, expected, drive)
            || rb_crc32(expected, 512) != steps[step].crc) {
        target.disk.error_lba = RB_INSTALL_NO_LBA;
        return RB_RS_HD_SOURCE;
    }
    return 0;
}

static const char *read_live(rb_u32 lba)
{
    return rb_installed_read(lba, observed, &target.disk) ? RB_RS_FP_IO : 0;
}

static const char *write_checked(rb_u16 step, rb_u32 lba)
{
    target.disk.error_lba = lba;
    if (!rb_ata_target_can_flush(&device)) { return RB_RS_FW_FLUSH; }
    if (rb_ata_install_write(step, expected) || read_live(lba)
            || !equal(observed, expected, 512)) { return RB_RS_IV_IO; }
    return 0;
}

enum boot_state { NATIVE, INSTALLED, INTERRUPTED };

/* A short sector write can leave one consecutive prefix of either known code
   followed by the other. Only external rollback may touch this state. */
static int split_code(const rb_u8 *live, const rb_u8 *first, const rb_u8 *second)
{
    rb_u16 i = 0;
    while (i < 440 && live[i] == first[i]) { ++i; }
    return i && i < 440 && equal(live + i, second + i, 440 - i);
}

static const char *inspect_target(enum boot_state *state)
{
    const char *error = rb_saved_check(&target, saved.mbr, saved.proof);
    if (error) { return error; }
    target.disk.error_lba = 0;
    if (equal(target.disk.tables[0], saved.mbr, 512)) { *state = NATIVE; }
    else if (equal(target.disk.tables[0], hdd_code, sizeof(hdd_code))) { *state = INSTALLED; }
    else if (split_code(target.disk.tables[0], hdd_code, saved.mbr)
            || split_code(target.disk.tables[0], saved.mbr, hdd_code)) { *state = INTERRUPTED; }
    else { return RB_RS_HD_FOREIGN; }
    if (!rb_ata_target_can_flush(&device)) { return RB_RS_FW_FLUSH; }
    return 0;
}

/* Gaps and the write list partition all of L2. Scan gaps even on a resumed
   install. In CHS mode every individual transfer stays on the current track. */
static const char *check_gaps(void)
{
    rb_u16 i, n, result, track;
    rb_u32 lba, left;
    for (i = 0; i < sizeof(gaps)/sizeof(gaps[0]); ++i) {
        lba = gaps[i].first;
        left = gaps[i].count;
        while (left) {
            n = left > 32 ? 32 : (rb_u16)left;
            if (!target.disk.disk.mode) {
                track = target.disk.disk.sectors_per_track;
                track -= (rb_u16)(lba % track);
                if (n > track) { n = track; }
            }
            target.disk.error_lba = lba;
            result = rb_zero_span(lba, n);
            if (result == 0xffff) { return RB_RS_FP_IO; }
            if (result) { target.disk.error_lba += result - 1; return RB_RS_HD_OCCUPIED; }
            lba += n;
            left -= n;
        }
    }
    return 0;
}

static const char *check_steps(rb_u16 *drive, rb_u16 *done)
{
    rb_u16 i;
    const char *error;
    *done = 0;
    for (i = 0; i < HD_STEPS; ++i) {
        error = load_step(i, drive);
        if (error) { return error; }
        error = read_live(steps[i].lba);
        if (error) { return error; }
        if (equal(observed, expected, 512)) {
            if (i != *done) { return RB_RS_HD_OCCUPIED; }
            ++*done;
        } else if (!equal(observed, zero, 512)) { return RB_RS_HD_OCCUPIED; }
    }
    return 0;
}

static const char *install(rb_u16 *drive)
{
    rb_u16 i, done;
    enum boot_state state;
    const char *error = check_source(drive);
    if (error) { return error; }
    error = inspect_target(&state);
    if (error || state != NATIVE) { return error ? error : RB_RS_IP_CHANGED; }
    line(RB_RS_HD_SCAN);
    error = check_steps(drive, &done);
    if (!error) { error = check_gaps(); }
    if (error) { return error; }
    error = inspect_target(&state);
    if (error || state != NATIVE) { return error ? error : RB_RS_IP_CHANGED; }
    line(RB_RS_HD_WRITING);
    for (i = done; i < HD_STEPS; ++i) {
        error = load_step(i, drive);
        if (!error) { error = read_live(steps[i].lba); }
        if (error) { return error; }
        if (!equal(observed, zero, 512)) { return RB_RS_HD_OCCUPIED; }
        error = write_checked(i, steps[i].lba);
        if (error) { return error; }
    }
    error = check_source(drive);
    if (!error) { error = check_steps(drive, &done); }
    if (error || done != HD_STEPS) { return error ? error : RB_RS_IV_IO; }
    error = inspect_target(&state);
    if (error || state != NATIVE) { return error ? error : RB_RS_IP_CHANGED; }
    rb_copy_bytes(expected, hdd_code, sizeof(hdd_code));
    rb_copy_bytes(expected + 440, target.disk.tables[0] + 440, 72);
    return write_checked(HD_STEPS, 0);
}

static const char *restore(rb_u16 *drive)
{
    int fresh;
    enum boot_state state;
    const char *error = rb_saved_medium(drive, &again, &fresh);
    if (error || fresh || !equal(again.mbr, saved.mbr, 512)
            || !equal(again.proof, saved.proof, 512)) { return RB_RS_HD_BACKUP; }
    error = inspect_target(&state);
    if (error || state == NATIVE) { return error ? error : RB_RS_IP_CHANGED; }
    rb_copy_bytes(expected, saved.mbr, 512);
    return write_checked(HD_STEPS, 0);
}

rb_u16 __cdecl rb_osr2_install_run(rb_u16 drive)
{
    int fresh;
    enum boot_state state;
    const char *error;
    line(RB_RS_HD_TITLE);
    error = check_source(&drive);
    if (!error) {
        line(RB_RS_HD_REQUEST);
        if (rb_console_key() != 13) { return 0; }
        error = rb_saved_medium(&drive, &saved, &fresh);
        if (error || fresh) { error = RB_RS_HD_BACKUP; }
    }
    if (!error) {
        if (!rb_ata_identify(&device.device)) { error = RB_RS_FR_SOURCE_BAD; }
        else { error = inspect_target(&state); }
    }
    if (!error && state != NATIVE) {
        if (state == INTERRUPTED) { line(RB_RS_HD_INTERRUPTED); }
        line(RB_RS_HD_ROLLBACK);
        if (rb_console_key() != 'R') { return 0; }
        line(RB_RS_HD_UNDO);
        if (rb_console_key() != '2') { return 0; }
        error = restore(&drive);
        if (!error) { line(RB_RS_HD_UNDONE); }
    } else if (!error) {
        line(RB_RS_HD_RETURN);
        if (rb_console_key() != 'I') { return 0; }
        error = check_source(&drive);
        if (!error) {
            line(RB_RS_HD_CONFIRM);
            if (rb_console_key() != '2') { return 0; }
            error = install(&drive);
            if (!error) { line(RB_RS_HD_DONE); }
        }
    }
    if (error) { rb_install_error(error, target.disk.error_lba); return 1; }
    return 0;
}
