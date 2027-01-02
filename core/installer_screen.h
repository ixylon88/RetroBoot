/* Shared by independent BIOS programs, each with a private plan. */
#ifndef RB_INSTALLER_SCREEN_H
#define RB_INSTALLER_SCREEN_H
#include "installer_plan.h"
#include "mbr_console.h"
#include "rescue_text.h"

enum { NORMAL = 0x17, BRIGHT = 0x1f, CYAN = 0x1b, GOLD = 0x1e,
       GREEN = 0x1a, BAR = 0x30, TAB = 0x70, HOT = 0x71 };
enum { SLOTS, REVIEW, CHECK };

static rb_setup_plan plan;

static void text(rb_u16 row, rb_u16 col, const char *s, rb_u16 color)
{
    rb_video_text(row * 80 + col, s, color);
}

static void bar(rb_u16 row, rb_u16 col, rb_u16 width, rb_u16 color)
{
    rb_video_fill(row * 80 + col, width, (color << 8) | ' ');
}

static void number(rb_u16 row, rb_u16 col, rb_u32 n, rb_u16 width, rb_u16 color)
{
    char buf[11];
    rb_u16 i = 10, radix = width ? 16 : 10;
    buf[i] = 0;
    do {
        buf[--i] = "0123456789ABCDEF"[n % radix];
        n /= radix;
    } while (n || 10 - i < width);
    if (width) { buf[--i] = 'x'; buf[--i] = '0'; }
    text(row, col, buf + i, color);
}

static __inline void entry_identity(rb_u16 row, const rb_u8 *id, rb_u32 revision)
{
    static const char digits[] = "0123456789ABCDEF";
    char value[19];
    rb_u16 n;
    value[0] = '0'; value[1] = 'x'; value[18] = 0;
    for (n = 0; n < 8; ++n) {
        value[16 - 2 * n] = digits[id[n] >> 4];
        value[17 - 2 * n] = digits[id[n] & 15];
    }
    text(row, 39, "ID", CYAN);
    text(row, 42, value, BRIGHT);
    text(row, 62, RB_RS_WZ_DRAFT_REV, CYAN);
    number(row, 67, revision, 0, BRIGHT);
}

static void slot(rb_u16 row, rb_u16 col, rb_u16 index, rb_u16 color)
{
    text(row, col, "P", color);
    number(row, col + 1, index + 1, 0, color);
}

static void mode(const char *label)
{
    bar(0, 63, 17, BAR);
    text(0, 65, label, BAR);
}

static void marker(const char *s)
{
    while (*s) { rb_debug_putc(*s++); }
    rb_debug_putc(10);
}

static void key_bar(const char *keys)
{
    bar(24, 0, 80, TAB);
    text(24, 3, keys, HOT);
}

static void page(rb_u16 current, const char *keys)
{
#ifndef RB_SETUP_HDD
    static const char *const titles[] = {RB_RS_WZ_SLOTS, RB_RS_WZ_REVIEW, RB_RS_WZ_CHECK};
    rb_u16 i;
#else
    (void)current;
#endif
    bar(0, 0, 2000, NORMAL);
    bar(0, 0, 80, BAR);
    bar(0, 0, 14, TAB);
    text(0, 2, "RetroBoot", HOT);
#ifdef RB_SETUP_HDD
#ifdef RB_RESCAN
    text(0, 16, RB_RS_WZ_RESCAN_TITLE, BAR);
#else
    text(0, 16, RB_RS_WZ_HD_TITLE, BAR);
#endif
    mode(RB_RS_READ_ONLY);
#else
    text(0, 16, RB_RS_WZ_TITLE, BAR);
    mode(RB_RS_READ_ONLY);
    for (i = 0; i < 3; ++i) {
        if (i == current) { bar(2, 3 + 25 * i, 24, TAB); }
        text(2, 5 + 25 * i, titles[i], i == current ? HOT : CYAN);
    }
#endif
    key_bar(keys);
}

#ifndef RB_RESCAN
static void identity(void)
{
    const rb_install_snapshot *s = &plan.base;
    text(4, 4, "BIOS 0x80", CYAN);
    text(4, 15, s->disk.mode ? "EDD" : "CHS", BRIGHT);
    text(4, 21, "ID", CYAN);
    number(4, 24, rb_install_disk_id, 8, BRIGHT);
    number(4, 37, s->disk.capacity_low, 0, BRIGHT);
    text(4, 46, RB_RS_WZ_SECTORS, NORMAL);
    text(4, 57, "CHS", CYAN);
    number(4, s->geometry[0] < 1000 ? 62 : 61, s->geometry[0], 0, BRIGHT);
    text(4, 65, "/", NORMAL); number(4, 66, s->geometry[1], 0, BRIGHT);
    text(4, 69, "/", NORMAL); number(4, 70, s->geometry[2], 0, BRIGHT);
}

#ifdef RB_MULTI_ENTRIES
static rb_u16 selected, active;
#endif

static void sequence(void)
{
    rb_u16 step;
    for (step = 0; step < plan.count; ++step) {
        rb_u16 i = plan.order[step], row = 10 + step * 2;
#ifdef RB_MULTI_ENTRIES
        if (step < RB_MULTI_ENTRIES) {
            const rb_setup_target *t = &plan.targets[i];
            rb_u16 color = step == selected ? HOT : BRIGHT;
            if (step == selected) { bar(row, 4, 72, TAB); }
            number(row, 6, step + 1, 0, color);
            slot(row, 11, i, color);
            text(row, 17, RB_INSTALL_NAME(i, t->os), color);
            text(row, 40, t->fat.bits == 16 ? "FAT16" : "FAT32", color);
            text(row, 48, "VBR", color);
            number(row, 52, t->start, 8, color);
            if (step == active) { text(row, 65, RB_RS_WZ_PAIR_CURRENT, color); }
            continue;
        }
        text(row, 40, RB_RS_WZ_HD_PLANNED, CYAN);
#elif defined(RB_SETUP_HDD)
        if (!step) {
            bar(row, 4, 33, TAB);
            text(row, 6, ">", HOT);
            slot(row, 11, i, HOT);
            text(row, 17, RB_INSTALL_NAME(i, plan.targets[i].os), HOT);
            continue;
        }
        text(row, 40, RB_RS_WZ_HD_PLANNED, CYAN);
#else
        number(row, 6, step + 1, 0, CYAN);
#endif
        slot(row, 11, i, BRIGHT);
        text(row, 17, RB_INSTALL_NAME(i, plan.targets[i].os), BRIGHT);
    }
}
#endif

#if !defined(RB_SETUP_HDD) && !defined(RB_SETUP_FAT3) && !defined(RB_SETUP_RUN3) \
        && (!defined(RB_SETUP_SECOND) || defined(RB_SETUP_FOLLOW))
static void changes(rb_u16 step)
{
    rb_install_tables after;
    rb_u16 t, b, row = 13;
#ifdef RB_SETUP_SWITCH
    /* Compare with the pinned live tables, including on F7 recovery. */
    const rb_u8 (*before)[512] = plan.base.tables;
#else
    rb_install_tables before;
    rb_setup_view(&plan, step - 1, before);
#endif
    rb_setup_view(&plan, step, after);
    bar(11, 3, 74, BAR);
    text(11, 5, RB_RS_WZ_BYTES, BAR);
    for (t = 0; t < RB_INSTALL_TABLES; ++t) {
        for (b = 0; b < 512; ++b) {
            if (before[t][b] == after[t][b]) { continue; }
            if (t) {
                text(row, 5, "L", BRIGHT);
                number(row, 6, t, 0, BRIGHT);
            } else { slot(row, 5, (b - 446) / 16, BRIGHT); }
            number(row, 15, rb_install_table_lba(t), 8, NORMAL);
            number(row, 34, b, 4, NORMAL);
            number(row, 47, before[t][b], 2, NORMAL);
            text(row, 55, "->", CYAN);
            number(row, 61, after[t][b], 2, GOLD);
            ++row;
        }
    }
    if (row == 13) { text(13, 5, RB_RS_WZ_SAME, NORMAL); }
}
#endif

#if !defined(RB_SETUP_HDD) && !defined(RB_SETUP_RUN3)
static void progress_bar(rb_u16 row, rb_u32 done, rb_u32 total)
{
    rb_u16 percent = (rb_u16)(done * 100 / total);
    bar(row, 37, 30, NORMAL);
    bar(row, 37, (rb_u16)(done * 30 / total), BAR);
    number(row, percent < 10 ? 71 : (percent < 100 ? 70 : 69), percent, 0, done == total ? GREEN : CYAN);
    text(row, 72, "%", NORMAL);
}
#endif

#ifndef RB_HDD_STAGE
enum { ASK_DISK, OFFER_TRIAL, ASK_CODE };

static int confirm_hex(const char *event, const char *hint, const char *keys,
                       const char *ready_event, rb_u32 expected, rb_u16 action)
{
    rb_u32 value = 0;
    rb_u16 key, used = 0;
    const char *error = 0;
    if (action == ASK_CODE) {
        text(22, 4, RB_RS_WZ_TRIAL_CODE, CYAN);
    } else {
        text(22, 4, RB_RS_WZ_DRAFT_ID, CYAN);
        number(22, 16, rb_install_disk_id, 8, GOLD);
        text(22, 16, "0x", NORMAL);
    }
    text(22, 34, RB_RS_WZ_DRAFT_INPUT, CYAN);
    text(22, 44, "0x", NORMAL);
    bar(22, 46, 8, TAB);
    for (;;) {
        int ready = used == 8 && value == expected && !error;
        bar(20, 4, 72, NORMAL);
        text(20, 4, error ? (action == ASK_CODE ? RB_RS_WZ_TRIAL_WRONG : error) : hint,
             error ? GOLD : BRIGHT);
        key_bar(ready ? keys : RB_RS_WZ_DRAFT_CANCEL);
        marker(event);
        if (ready) { marker(ready_event); }

        key = rb_console_key();
        if (key == 27) { return 0; }
        if (key == 'V' && action == OFFER_TRIAL && !used && !error) { return 'V'; }
        if (key == 13 && ready) { return 1; }

        event = "RB INSTALLER DRAFT INVALID";
        if (key == 8) {
            if (used) {
                --used;
                value >>= 4;
                bar(22, 46 + used, 1, TAB);
            }
            error = 0;
            event = "RB INSTALLER DRAFT BACKSPACE";
        } else if (key == 13) {
            if (used < 8) { error = RB_RS_WZ_DRAFT_SHORT; }
        } else if (used == 8) {
            /* Never silently truncate a longer ID and accept its first eight digits. */
            error = RB_RS_WZ_DRAFT_FULL;
        } else if ((key >= '0' && key <= '9') || (key >= 'A' && key <= 'F')) {
            value = (value << 4) | (key <= '9' ? key - '0' : key - 'A' + 10);
            rb_video_fill(22 * 80 + 46 + used, 1, (HOT << 8) | key);
            ++used;
            error = used == 8 && value != expected ? RB_RS_WZ_DRAFT_WRONG : 0;
            event = "RB INSTALLER DRAFT DIGIT";
        } else {
            error = RB_RS_WZ_DRAFT_HEX;
        }
    }
}

static int confirm_id(const char *event, const char *hint, const char *keys, const char *ready_event)
{
    return confirm_hex(event, hint, keys, ready_event, rb_install_disk_id, ASK_DISK);
}

#endif
#endif
