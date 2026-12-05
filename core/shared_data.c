/* Prepare both shared filesystems while their enrolled EBRs are still hidden. */
#include "three_system.h"
#include "fat_image.h"
#include "mbr_compare.h"
#include "mbr_console.h"
#include "rescue_text.h"
#include "dual_text.h"
#include "menu_text.h"
#include "three_text.h"
#include "shared_data_text.h"
#include "osr2_layout.h"
#include "three_layout.h"

struct shared_volume {
    rb_u32 first, count;
    rb_u16 step_end;
    rb_fat_plan fat;
};
#include "shared_data_layout.h"
enum { STEP_COUNT = sizeof(steps) / sizeof(steps[0]) };

static rb_dual_disk disk;
static rb_u8 live[512], desired[512], native[512], reviewed_p3[512];
static const rb_u8 zero[512] = {0};

static const char *observe(rb_u16 *drive, int first)
{
    rb_install_snapshot *s = &disk.target.disk;
    const char *error = rb_win98_pair(&disk, drive, first);
    if (error) { return error; }
    s->error_lba = 0;
    if (disk.view == RB_DUAL_PARTIAL || !equal(disk.live, hdd_code, 440)) { return RB_RS_HM_FOREIGN; }
    if (s->tables[1][450] != 0x16 || s->tables[2][450] != 0x16 || s->tables[3][450] != 0x1b) {
        return RB_RS_IP_LAYOUT;
    }
    if (rb_installed_read(THREE_SAVED, native, s)
            || rb_installed_read(THREE_SAVED + 1, live, s)) { return RB_RS_FP_IO; }
    if (!rb_three_record(&disk, native, live)
            || (disk.view == RB_WIN98_ACTIVE && !equal(disk.live + 440, native + 440, 72))) {
        return RB_RS_TM_CHANGED;
    }
    error = rb_three_measure(&disk, native, desired);
    if (error) { return error; }
    s->error_lba = THREE_SAVED + 1;
    if (!equal(live, desired, 512) || (!first && !equal(live, reviewed_p3, 512))) { return RB_RS_TM_CHANGED; }
    if (first) { rb_copy_bytes(reviewed_p3, live, 512); }
    return 0;
}

static void render(rb_u16 step)
{
    const struct shared_volume *v = &volumes[step < volumes[0].step_end ? 0 : 1];
    rb_fat_empty_sector(desired, &v->fat, v->first, v->count,
                        rb_install_disk_id, disk.target.disk.geometry, steps[step]);
}

/* A complete prefix can span both volumes, including a stop after L1's VBR. */
static const char *completed_steps(rb_u16 *count)
{
    rb_u16 i;
    *count = 0;
    for (i = 0; i < STEP_COUNT; ++i) {
        if (rb_installed_read(steps[i], live, &disk.target.disk)) { return RB_RS_FP_IO; }
        render(i);
        if (equal(live, desired, 512)) {
            if (*count != i) { return RB_RS_SD_OCCUPIED; }
            ++*count;
        } else if (!equal(live, zero, 512)) { return RB_RS_SD_OCCUPIED; }
    }
    return 0;
}

static const char *scan_volume(const struct shared_volume *v, rb_u16 step)
{
    static const char *const progress[] = {"25%", "50%", "75%", "100%"};
    rb_u32 first = v->first, limit = first + v->count, quarter, end;
    rb_u16 i;
    const char *error;
    for (; step < v->step_end; ++step) {
        rb_u32 lba = steps[by_lba[step]];
        error = rb_dual_blank(&disk.target.disk, first, lba - first);
        if (error) { return error; }
        first = lba + 1;
    }
    quarter = (limit - first) / 4;
    for (i = 0; i < 4; ++i) {
        end = i == 3 ? limit : first + quarter;
        error = rb_dual_blank(&disk.target.disk, first, end - first);
        if (error) { return error; }
        line(progress[i]);
        first = end;
    }
    return 0;
}

static const char *recheck(rb_u16 *drive, rb_u16 shown)
{
    rb_u16 count;
    const char *error = observe(drive, 0);
    if (!error) { error = completed_steps(&count); }
    if (error) { return error; }
    return count == shown ? 0 : RB_RS_IP_CHANGED;
}

static const char *prepare(rb_u16 *drive, rb_u16 shown)
{
    rb_u16 step;
    const char *error = recheck(drive, shown);
    if (error) { return error; }
    line(RB_RS_SD_SCAN_L1);
    error = scan_volume(&volumes[0], 0);
    if (error) { return error; }
    line(RB_RS_SD_SCAN_L3);
    error = scan_volume(&volumes[1], volumes[0].step_end);
    if (!error) { error = recheck(drive, shown); }
    if (error) { return error; }
    for (step = shown; step < STEP_COUNT; ++step) {
        render(step);
        error = rb_dual_write(&disk, step, steps[step], zero, desired);
        if (error) { return error; }
    }
    return recheck(drive, STEP_COUNT);
}

rb_u16 __cdecl rb_shared_data_run(rb_u16 drive)
{
    rb_u16 shown;
    const char *error;
    line(RB_RS_SD_TITLE);
    line(RB_RS_DU_REQUEST);
    if (rb_console_key() != 13) { return 0; }
    error = observe(&drive, 1);
    if (!error) { error = completed_steps(&shown); }
    if (!error) {
        line(RB_RS_SD_FORMAT);
        if (rb_console_key() != 'F') { return 0; }
        line(RB_RS_SD_CONFIRM);
        if (rb_console_key() != 13) { return 0; }
        error = prepare(&drive, shown);
    }
    if (error) { rb_install_error(error, disk.target.disk.error_lba); return 1; }
    line(RB_RS_SD_READY);
    line("RB SHARED DATA READY");
    line(RB_RS_SD_REBOOT);
    return 0;
}
