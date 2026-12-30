/* F4 and F9 each prepare one isolated target and two dedicated L2
   sectors. No table write, boot transfer or earlier approval writer. */
#include "installer_switch_check.h"
#ifdef RB_SETUP_FAT3
#include "installer_third.h"
#include "installer_fat3_data.h"
typedef switch_review format_review;
#define FAT_TEXT(k) RB_RS_WZ_FAT3_##k
#define FORMAT_EVENT "RB INSTALLER FAT3 "
#define SCAN_TEXT RB_RS_WZ_THIRD_SCAN
#define HANDOFF_HINT RB_RS_WZ_FAT3_HINT
#else
#include "installer_second.h"
#include "installer_second_data.h"
typedef rb_installed_reference format_review;
#define FAT_TEXT(k) RB_RS_WZ_SECOND_##k
#define FORMAT_EVENT "RB INSTALLER SECOND "
#define SCAN_TEXT RB_RS_WZ_NEXT_SCAN
#define HANDOFF_HINT RB_RS_WZ_FOLLOW_HINT
#endif
#include "fat_image.h"
#include "installer_format.h"

#define SLOT (plan.order[RB_FORMAT_STEP])
#define TARGET (plan.targets[SLOT])
#define PREPARED (formats[SLOT].count + 1)

static rb_u16 index_for(rb_u16 i)
{
    if (!i) { return 0; }
    return i == PREPARED ? MEDIA_INDEX : formats[SLOT].index + i - 1;
}

static void expected_sector(rb_u8 *out, rb_u16 i)
{
    if (!i || i == PREPARED) {
#ifdef RB_SETUP_FAT3
        third_record(out, next_mbr, &TARGET, i != 0);
#else
        second_record(out, intent, &TARGET, i != 0);
#endif
    }
    else { render(out, &plan, write_lbas[index_for(i)]); }
}

static const char *observe(rb_second_prefix *p)
{
    rb_u8 live[512], expected[512];
    rb_u16 i;
    rb_u32 lba;
    const char *error = blank_gaps(&plan, formats[SLOT].index, formats[SLOT].count);
    if (error) { return error; }
    p->done = p->cut = 0;
    for (i = 0; i <= PREPARED; ++i) {
        lba = write_lbas[index_for(i)];
        if (i && i < PREPARED && (lba < TARGET.start || lba > rb_fat_metadata_last(&TARGET.fat))) {
            return RB_RS_IP_LAYOUT;
        }
        error = read_both(lba, live);
        if (error) { return error; }
        expected_sector(expected, i);
        if (!second_accept(p, i, live, expected)) { return RB_RS_WZ_PREFIX; }
    }
    plan.error_lba = RB_INSTALL_NO_LBA;
    return 0;
}

static const char *check(const format_review *review, const rb_second_prefix *p)
{
    rb_second_prefix now;
#ifdef RB_SETUP_FAT3
    const char *error = check_review(review);
#else
    const char *error = recheck(RB_INSTALL_READY, review);
    if (!error) { error = verify(SWITCH_LBA, intent); }
#endif
    if (!error) { error = observe(&now); }
    if (error) { return error; }
    return now.done == p->done && now.cut == p->cut ? 0 : RB_RS_IP_CHANGED;
}

static int progress(rb_u16 step, rb_u32 done, rb_u32 total)
{
    progress_bar(10 + step * 2, done, total);
    if (!done) { marker(FORMAT_EVENT "CHECK"); }
    return (rb_key_poll() & 255) != 27;
}

static const char *scan(const format_review *review, const rb_second_prefix *p)
{
    const char *error;
    page(CHECK, RB_RS_WZ_CANCEL);
    identity();
    sequence();
    text(7, 4, SCAN_TEXT, BRIGHT);
    error = check(review, p);
    if (!error) { error = rb_trial_check_next(&plan, RB_FORMAT_STEP, progress); }
    if (!error) { error = unused(); }
    if (!error) { error = check(review, p); }
    if (error) { return error; }
    return (rb_key_poll() & 255) == 27 ? RB_RS_FR_CANCEL : 0;
}

static const char *apply(const format_review *review, rb_second_prefix *p, rb_u16 limit)
{
    rb_u8 data[512];
    rb_u16 index;
    const char *error = scan(review, p);
    if (error) { return error; }
    key_bar("");
    mode(RB_RS_WZ_DRAFT_WRITE);
    bar(7, 4, 72, NORMAL);
    text(7, 4, RB_RS_WZ_SECOND_WRITE, GOLD);
    while (p->done < limit) {
        index = index_for(p->done);
        expected_sector(data, p->done);
        error = write_checked(index, write_lbas[index], data);
        if (error) { return error; }
        ++p->done;
        p->cut = 0;
        error = check(review, p);
        if (error) { return error; }
        marker(FORMAT_EVENT "VERIFIED");
    }
    return unused();
}

static void targets(const char *title, const char *keys)
{
    rb_u16 i, s;
    page(REVIEW, keys);
    identity();
    text(6, 4, title, GOLD);
    for (i = 0; i < 2; ++i) {
        s = plan.order[RB_FORMAT_STEP - 1 + i];
        slot(8 + i, 11, s, BRIGHT);
        text(8 + i, 17, RB_INSTALL_NAME(s, plan.targets[s].os), BRIGHT);
    }
    text(9, 6, "->", GOLD);
    text(11, 4, TARGET.fat.bits == 16 ? "FAT16" : "FAT32", CYAN);
    text(11, 13, "LBA", NORMAL);
    number(11, 17, TARGET.start, 8, BRIGHT);
    text(11, 28, "-", NORMAL);
    number(11, 30, TARGET.end, 8, BRIGHT);
    text(13, 4, RB_RS_WZ_MEDIA_VOL, CYAN);
    number(13, 62, rb_install_disk_id ^ TARGET.start, 8, BRIGHT);
}

static int approve(const rb_second_prefix *p, rb_u16 limit)
{
    rb_u16 i, key, n;
    int media = limit > PREPARED;
    targets(media ? RB_RS_WZ_MEDIA_TITLE : FAT_TEXT(TITLE), "");
    mode(media ? RB_RS_WZ_MEDIA_MODE : RB_RS_WZ_PREP_MODE);
    text(15, 4, media ? FAT_TEXT(MEDIA) : RB_RS_WZ_SECOND_LIMIT, GOLD);
    for (i = p->done; i < limit; ++i) {
        n = i - p->done;
        if (!(n % 5)) { text(16 + n / 5, 4, "LBA", CYAN); }
        number(16 + n / 5, 10 + 13 * (n % 5), write_lbas[index_for(i)], 8, BRIGHT);
    }
    if (!confirm_id(FORMAT_EVENT "REVIEW", RB_RS_WZ_HD_CONFIRM,
                    RB_RS_WZ_HD_KEYS, FORMAT_EVENT "READY")) { return 0; }
    bar(20, 4, 72, NORMAL);
    text(20, 4, RB_RS_WZ_HD_ASK, GOLD);
    key_bar(RB_RS_WZ_HD_YES);
    marker(FORMAT_EVENT "CONFIRM");
    do { key = rb_console_key(); } while (key != 27 && key != RB_RS_WZ_TRIAL_KEY[0]);
    return key != 27;
}

static const char *run(rb_u16 drive)
{
    format_review review;
    rb_second_prefix p;
    rb_u8 journal[512];
    rb_u16 key;
    int status;
    const char *error;
    page(CHECK, "");
    text(7, 4, RB_RS_WZ_SWITCH_SCAN, BRIGHT);
#ifdef RB_SETUP_FAT3
    error = open_review(drive, journal, &status, &review);
#else
    error = open_switch(drive, journal, &status);
#endif
    if (error) { return error; }
    if (status != SWITCH_DONE) { return FAT_TEXT(NEED); }
#ifdef RB_SETUP_FAT3
    /* Reuse the now redundant MBR scratch sector for the pinned journal. */
    rb_copy_bytes(next_mbr, review.record, 512);
#else
    review = evidence;
#endif
    error = observe(&p);
    if (!error) { error = check(&review, &p); }
    if (error) { return error; }
    if (p.done < PREPARED) {
        if (!approve(&p, PREPARED)) { return 0; }
        error = apply(&review, &p, PREPARED);
        if (error) { return error; }
    }
    if (p.done == PREPARED) {
        targets(FAT_TEXT(DONE), RB_RS_WZ_MEDIA_KEYS);
        text(16, 4, FAT_TEXT(MEDIA), BRIGHT);
        marker(FORMAT_EVENT "PREPARED");
        do { key = rb_console_key(); } while (key != 'H' && key != 27);
        if (key == 27 || !approve(&p, PREPARED + 1)) { return 0; }
        error = apply(&review, &p, PREPARED + 1);
    } else {
        /* Reopening a receipt never grants another format or write. */
        error = scan(&review, &p);
    }
    if (error) { return error; }
    targets(RB_RS_WZ_MEDIA_PENDING, RB_RS_WZ_PREP_EXIT);
    text(16, 4, RB_RS_WZ_MEDIA_BOOT, BRIGHT);
    text(18, 4, RB_RS_WZ_MEDIA_FLOPPY, NORMAL);
    text(20, 4, HANDOFF_HINT, GOLD);
    marker(FORMAT_EVENT "MEDIA");
    while (rb_console_key() != 27) {}
    return 0;
}

rb_u16 __cdecl rb_restart_run(rb_u16 drive)
{
    const char *error;
    rb_video_init();
    error = run(drive);
    if (error) { stopped(FAT_TEXT(HOLD), error); }
    rb_video_init();
    line(RB_RS_WZ_END);
    return 0;
}
