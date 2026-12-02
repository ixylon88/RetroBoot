/* Prepare the hidden P3 of the enrolled DOS/OSR2 disk. The ATA write table
   contains only FAT32 sectors inside P3. Its primary VBR is published last. */
#include "win98_disk.h"
#include "fat_image.h"
#include "mbr_compare.h"
#include "mbr_console.h"
#include "rescue_text.h"
#include "dual_text.h"
#include "menu_text.h"
#include "win98_p3_text.h"
#include "osr2_layout.h"
#include "win98_p3_layout.h"

enum { STEP_COUNT = sizeof(steps) / sizeof(steps[0]), VBR = STEP_COUNT - 1 };
static rb_dual_disk disk;
static rb_fat_plan plan;
static rb_u8 sector[512], formatted[512];
static const rb_u8 zero[512] = {0};

static const char *observe(rb_u16 *drive, int first)
{
    const char *error = rb_win98_pair(&disk, drive, first);
    if (error) { return error; }
    disk.target.disk.error_lba = 0;
    if (disk.view == RB_DUAL_PARTIAL || !equal(disk.live, hdd_code, 440)) { return RB_RS_HM_FOREIGN; }
    return rb_win98_plan_p3(&disk, &plan);
}

static const rb_u8 *original(rb_u16 step)
{
    return step == VBR ? reference_vbr : zero;
}

static void render(rb_u16 step)
{
    rb_fat_empty_sector(formatted, &plan, P3_FIRST, P3_COUNT, rb_install_disk_id,
                        disk.target.disk.geometry, steps[step]);
}

/* The same prefix describes preparation and restoration in reverse order.
   Each of the eight sectors differs between the reference and formatted states. */
static const char *completed_steps(rb_u16 *completed)
{
    rb_u16 step;
    *completed = 0;
    for (step = 0; step < STEP_COUNT; ++step) {
        if (rb_installed_read(steps[step], sector, &disk.target.disk)) { return RB_RS_FP_IO; }
        render(step);
        if (equal(sector, formatted, 512)) {
            if (*completed != step) { return RB_RS_P3_OCCUPIED; }
            ++*completed;
        } else if (!equal(sector, original(step), 512)) { return RB_RS_P3_OCCUPIED; }
    }
    return 0;
}

static const char *check_empty_space(void)
{
    static const char *const progress[] = {"25%", "50%", "75%", "100%"};
    rb_install_snapshot *s = &disk.target.disk;
    rb_u32 first = P3_FIRST, tail, end;
    rb_u16 i;
    const char *error;
    for (i = 0; i < STEP_COUNT; ++i) {
        rb_u32 lba = steps[by_lba[i]];
        error = rb_dual_blank(s, first, lba - first);
        if (error) { return error; }
        first = lba + 1;
    }
    tail = first;
    for (i = 0; i < 4; ++i) {
        end = tail + (P3_FIRST + P3_COUNT - tail) * (i + 1) / 4;
        error = rb_dual_blank(s, first, end - first);
        if (error) { return error; }
        line(progress[i]);
        first = end;
    }
    return 0;
}

static const char *apply(rb_u16 *drive, rb_u16 shown, int restore)
{
    rb_u16 current, step, goal = restore ? 0 : STEP_COUNT;
    const char *error = observe(drive, 0);
    if (!error) { error = completed_steps(&current); }
    if (error) { return error; }
    if (current != shown) { return RB_RS_IP_CHANGED; }

    line(RB_RS_P3_SCAN);
    error = check_empty_space();
    if (!error) { error = observe(drive, 0); }
    if (!error) { error = completed_steps(&current); }
    if (error) { return error; }
    if (current != shown) { return RB_RS_IP_CHANGED; }

    while (current != goal) {
        step = restore ? current - 1 : current;
        render(step);
        error = rb_dual_write(&disk, step, steps[step], restore ? formatted : original(step),
                              restore ? original(step) : formatted);
        if (error) { return error; }
        current = restore ? step : step + 1;
    }
    error = completed_steps(&current);
    if (error) { return error; }
    return current == goal ? 0 : RB_RS_IP_CHANGED;
}

rb_u16 __cdecl rb_win98_p3_run(rb_u16 drive)
{
    rb_u16 key, shown;
    const char *error;
    line(RB_RS_P3_TITLE);
    line(RB_RS_DU_REQUEST);
    if (rb_console_key() != 13) { return 0; }
    error = observe(&drive, 1);
    if (!error) { error = completed_steps(&shown); }
    if (!error) {
        line(RB_RS_P3_MENU);
        key = rb_console_key();
        if (key != 'F' && key != 'R') { return 0; }
        line(key == 'R' ? RB_RS_P3_RESTORE : RB_RS_P3_FORMAT);
        if (rb_console_key() != '3') { return 0; }
        error = apply(&drive, shown, key == 'R');
        if (!error) {
            line(key == 'R' ? RB_RS_P3_ORIGINAL : RB_RS_P3_READY);
            line(key == 'R' ? "RB WIN98 P3 RESTORED" : "RB WIN98 P3 FAT32 READY");
            line(RB_RS_P3_REBOOT);
        }
    }
    if (error) { rb_install_error(error, disk.target.disk.error_lba); return 1; }
    return 0;
}
