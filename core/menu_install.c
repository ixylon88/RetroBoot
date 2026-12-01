/* Stage the dual menu in L2 while the checked native MBR remains bootable. */
#include "menu_system.h"
#include "config.h"
#include "fingerprint.h"
#include "mbr_compare.h"
#include "mbr_console.h"
#include "rescue_file.h"
#include "rescue_text.h"
#include "menu_text.h"
#include "dual_text.h"
#include "menu_layout.h"
#include "menu_release.h"
#include "osr2_layout.h"

rb_u16 __cdecl rb_menu_cache_ready(void);
void __cdecl rb_menu_cache_store(rb_u16 slot, const rb_u8 *sector);
void __cdecl rb_menu_cache_load(rb_u16 slot, rb_u8 *sector);

static rb_dual_disk disk;
static rb_saved_start reread;
static rb_u8 reviewed[512], dos[512], observed[512], base[512], desired[512];
static rb_u16 archive_kind;

/* Read the release before prompting for the single floppy change. The source
   and the independent rescue stay read-only. Recovery needs only the latter. */
static int cache_release(rb_u16 *drive)
{
    rb_u16 i;
    if (*drive || !rb_menu_cache_ready() || rb_floppy_read(0, observed, drive)
            || !equal(observed + 3, menu_bpb, sizeof(menu_bpb))
            || observed[510] != 0x55 || observed[511] != 0xaa) { return 0; }
    for (i = 0; i < MENU_POOL; ++i) {
        if (rb_floppy_read(MENU_SOURCE + i, observed, drive) || rb_crc32(observed, 512) != menu_crc[i]) { return 0; }
        rb_menu_cache_store(i, observed);
    }
    return 1;
}

static const char *lookup(rb_u16 token, rb_u8 *out)
{
    if (token == MENU_ZERO) { clear(out, 512); }
    else if (token == MENU_ORIGINAL) { rb_copy_bytes(out, disk.saved.mbr, 512); }
    else if (token == MENU_P2) { rb_copy_bytes(out, disk.saved.proof, 512); }
    else if (token == MENU_DOS) { rb_copy_bytes(out, dos, 512); }
    else {
        if (token >= MENU_POOL) { return RB_RS_HM_SOURCE; }
        rb_menu_cache_load(token, out);
        if (rb_crc32(out, 512) != menu_crc[token]) { return RB_RS_HM_SOURCE; }
    }
    return 0;
}

static const char *recheck(rb_u16 *drive, int check_dos)
{
    int fresh;
    const char *error = rb_saved_medium(drive, &reread, &fresh);
    if (error || fresh || !equal((rb_u8 *)&disk.saved, (rb_u8 *)&reread, sizeof(reread))) { return RB_RS_DU_BACKUP; }
    error = rb_dual_open(&disk);
    if (error) { return error; }
    if (!equal(reviewed, disk.live, 512)) { disk.target.disk.error_lba = 0; return RB_RS_IP_CHANGED; }
    if (check_dos) {
        error = rb_menu_dos(&disk, observed);
        if (error) { return error; }
        if (!equal(dos, observed, 512)) { return RB_RS_HM_DOS_CHANGED; }
    }
    return 0;
}

static int split(const rb_u8 *a, const rb_u8 *b)
{
    rb_u16 i = 0;
    while (i < 440 && reviewed[i] == a[i]) { ++i; }
    return i && i < 440 && equal(reviewed + i, b + i, 440 - i);
}

static const char *archive_type(void)
{
    rb_u32 digest[2] = {0, 0}, lba;
    rb_u16 i;
    for (i = 0; i < MENU_ARCH_COUNT; ++i) {
        lba = MENU_ARCH_FIRST + i;
        if (rb_installed_read(lba, observed, &disk.target.disk)) { return RB_RS_FP_IO; }
        rb_fingerprint_sector(digest, lba, observed);
    }
    for (i = 0; i < sizeof(archive_hash) / sizeof(archive_hash[0]); ++i) {
        if (equal((rb_u8 *)digest, (const rb_u8 *)archive_hash[i], sizeof(digest))) {
            archive_kind = i;
            return 0;
        }
    }
    disk.target.disk.error_lba = MENU_ARCH_FIRST;
    return RB_RS_HM_VOLUME;
}

static const char *step_data(rb_u16 i)
{
    const char *error = lookup(steps[i].before[archive_kind], base);
    if (!error) { error = lookup(steps[i].after[archive_kind], desired); }
    if (error) { return error; }
    return rb_installed_read(steps[i].lba, observed, &disk.target.disk) ? RB_RS_FP_IO : 0;
}

static int matches_prior(rb_u16 i)
{
    /* Allow an explicit reinstall to refresh a previous intact DOS enrollment
       for the same P2 rescue. Its slot is last in the publication order. */
    return equal(observed, base, 512) || (steps[i].lba == HD_SAVED_LBA + 2
           && rb_menu_dos_record(observed, disk.saved.proof));
}

static const char *check_steps(int complete, int *pending)
{
    rb_u16 i;
    *pending = 0;
    for (i = 0; i < MENU_STEPS; ++i) {
        const char *error = step_data(i);
        if (error) { return error; }
        if (equal(observed, desired, 512)) {
            if (*pending && !equal(base, desired, 512)) { return RB_RS_HM_VOLUME; }
        } else if (complete || !matches_prior(i)) { return RB_RS_HM_VOLUME; }
        else { *pending = 1; }
    }
    return 0;
}

static const char *scan_volume(int *pending)
{
    rb_u16 i;
    const char *error = archive_type();
    if (!error) { error = check_steps(0, pending); }
    if (error) { return error; }
    for (i = 0; i < sizeof(gaps) / sizeof(gaps[0]); ++i) {
        if (rb_dual_blank(&disk.target.disk, gaps[i].first, gaps[i].count)) { return RB_RS_HM_VOLUME; }
    }
    return 0;
}

static const char *set_bootstrap(const rb_u8 *code)
{
    const char *error;
    rb_copy_bytes(desired, code, 440);
    rb_copy_bytes(desired + 440, reviewed + 440, 72);
    error = rb_dual_write(&disk, MENU_STEPS, 0, reviewed, desired);
    if (!error) { rb_copy_bytes(reviewed, desired, 512); }
    return error;
}

static const char *install(rb_u16 *drive)
{
    rb_u16 i, archive;
    int pending;
    const char *error = recheck(drive, 1);
    if (error) { return error; }
    line(RB_RS_HM_SCAN);
    error = scan_volume(&pending);
    if (error) { return error; }
    archive = archive_kind;
    error = recheck(drive, 1);
    if (error) { return error; }
    if (pending && equal(reviewed, hdd_code, 440)) {
        /* An active previous menu must remain recoverable even if staging
           stops. Keep the current OS view and temporarily boot it natively. */
        error = set_bootstrap(disk.saved.mbr);
        if (error) { return error; }
    }
    for (i = 0; i < MENU_STEPS; ++i) {
        error = step_data(i);
        if (error) { return error; }
        if (equal(observed, desired, 512)) { continue; }
        if (!matches_prior(i)) { return RB_RS_HM_VOLUME; }
        error = rb_dual_write(&disk, i, steps[i].lba, observed, desired);
        if (error) { return error; }
    }
    error = archive_type();
    if (!error && archive_kind != archive) { error = RB_RS_IP_CHANGED; }
    if (!error) { error = check_steps(1, &pending); }
    if (!error) { error = recheck(drive, 1); }
    if (!error) { error = set_bootstrap(hdd_code); }
    return error;
}

rb_u16 __cdecl rb_menu_install_run(rb_u16 drive)
{
    int fresh, source, native, menu, can_install, can_restore;
    rb_u16 key;
    const char *error;
    rb_menu_screen();
    line(RB_RS_HM_INSTALLER);
    disk.target.disk.error_lba = RB_INSTALL_NO_LBA;
    source = cache_release(&drive);
    line(RB_RS_HM_REQUEST);
    if (rb_console_key() != 13) { return 0; }
    error = rb_saved_medium(&drive, &disk.saved, &fresh);
    if (error || fresh) { error = RB_RS_DU_BACKUP; }
    else { error = rb_dual_open(&disk); }
    if (!error) {
        rb_copy_bytes(reviewed, disk.live, 512);
        native = equal(reviewed, disk.saved.mbr, 440);
        menu = equal(reviewed, hdd_code, 440);
        can_install = (native || menu) && disk.view != RB_DUAL_PARTIAL;
        can_restore = menu || disk.view != RB_DUAL_WINDOWS || split(hdd_code, disk.saved.mbr)
                    || split(disk.saved.mbr, hdd_code);
        if (can_install) { line(RB_RS_HM_INSTALL); }
        if (can_restore) { line(RB_RS_HM_REMOVE); }
        if (!can_install && !can_restore) { disk.target.disk.error_lba = 0; error = RB_RS_HM_FOREIGN; }
        else {
            key = rb_console_key();
            if (key == 'I' && can_install) {
                error = source ? rb_menu_dos(&disk, dos) : RB_RS_HM_SOURCE;
                if (!error) {
                    line(RB_RS_HM_CONFIRM);
                    if (rb_console_key() != '2') { return 0; }
                    error = install(&drive);
                    if (!error) { line(RB_RS_HM_DONE); }
                }
            } else if (key == 'R' && can_restore) {
                line(RB_RS_HM_UNDO);
                if (rb_console_key() != '2') { return 0; }
                error = recheck(&drive, 0);
                if (!error) { error = rb_dual_write(&disk, MENU_STEPS, 0, reviewed, disk.saved.mbr); }
                if (!error) { line(RB_RS_HM_RESTORED); }
            }
        }
    }
    if (error) { rb_install_error(error, disk.target.disk.error_lba); return 1; }
    return 0;
}
