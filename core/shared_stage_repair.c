/* Restore the enrolled file from the release cached before the floppy swap. */
#include "shared_menu_disk.h"
#include "stage_header.h"
#include "backup_format.h"

void __cdecl rb_stage_review_store(rb_u16 index, const rb_u8 *sector);
void __cdecl rb_stage_review_load(rb_u16 index, rb_u8 *sector);

static rb_u8 damaged[STAGE_FILE_SECTORS];

static rb_u16 file_bytes(rb_u16 i)
{
    return i + 1 == STAGE_FILE_SECTORS ? STAGE_FILE_BYTES - i * 512U : 512U;
}

static const char *installed_release(rb_u16 *drive, int first)
{
    rb_u16 i;
    const char *error = recovery_disk(drive, first, RB_RS_SM_STAGE_GPT);
    if (!error) { error = layout(); }
    if (error) { return error; }
    /* Both FATs, the released directory and the two shared EBRs must agree. */
    for (i = FAT1; i < COUNT; ++i) {
        error = step(i);
        if (error) { return error; }
        if (!equal(live, after, 512)) { return RB_RS_SM_LAYOUT; }
    }
    return 0;
}

static const char *review(rb_u16 *drive, int first, rb_u16 *changed)
{
    rb_u16 i, bytes, skip;
    int valid_header = 0;
    rb_u32 expected_crc = 0, crc = 0xFFFFFFFFUL;
    const char *error = installed_release(drive, first);
    if (error) { return error; }
    *changed = 0;
    for (i = 0; i < STAGE_FILE_SECTORS; ++i) {
        error = step(i);
        if (error) { return error; }
        if (first) { rb_stage_review_store(i, live); }
        else {
            rb_stage_review_load(i, before);
            if (!equal(before, live, 512)) { return RB_RS_IP_CHANGED; }
        }
        if (!i) {
            valid_header = rb_stage_header_valid(live, STAGE_FILE_BYTES);
            expected_crc = rb_le32(live + 12);
        }
        bytes = file_bytes(i);
        damaged[i] = !equal(live, after, bytes);
        if (damaged[i]) { ++*changed; }
        skip = i ? 0 : 32;
        crc = rb_backup_crc_update(crc, live + skip, bytes - skip);
    }
    if (*changed && valid_header && (crc ^ 0xFFFFFFFFUL) == expected_crc) { return RB_RS_SM_STAGE_FOREIGN; }
    return 0;
}

/* Both the review and the writer place the header last. */
static rb_u16 restore_index(rb_u16 n)
{
    return n == STAGE_FILE_SECTORS ? 0 : n;
}

static void show_changes(void)
{
    rb_u16 n, i, column = 0;
    line(RB_RS_SM_STAGE_TARGETS);
    /* Seven 10-character addresses and six spaces fit on one VGA row. */
    for (n = 1; n <= STAGE_FILE_SECTORS; ++n) {
        i = restore_index(n);
        if (!damaged[i]) { continue; }
        if (column) { rb_putc(' '); }
        rb_install_hex(lbas[i], 8);
        if (++column == 7) { line(""); column = 0; }
    }
    if (column) { line(""); }
}

static const char *restore(void)
{
    rb_u16 n, i, bytes;
    const char *error;
    /* Publish the header last. Each flushed sector is independently retryable. */
    for (n = 1; n <= STAGE_FILE_SECTORS; ++n) {
        i = restore_index(n);
        rb_stage_review_load(i, before);
        error = lookup(chunks[i], after);
        if (error) { return error; }
        bytes = file_bytes(i);
        if (equal(before, after, bytes)) { continue; }
        rb_copy_bytes(after + bytes, before + bytes, 512 - bytes);
        error = rb_dual_write(&disk, i, lbas[i], before, after);
        if (error) { return error; }
    }
    for (i = 0; i < STAGE_FILE_SECTORS; ++i) {
        error = step(i);
        if (error) { return error; }
        if (!equal(live, after, file_bytes(i))) { return RB_RS_IV_IO; }
    }
    return 0;
}

rb_u16 __cdecl rb_shared_stage_repair(rb_u16 drive)
{
    rb_u16 changed, shown, shown_variant;
    const char *error;
    rb_menu_screen();
    line(RB_RS_SM_STAGE_TITLE);
    disk.target.disk.error_lba = RB_INSTALL_NO_LBA;
    if (!cache_release(&drive, live)) { error = RB_RS_HM_SOURCE; goto blocked; }
    line(RB_RS_DU_REQUEST);
    if (rb_console_key() != 13) { return 0; }
    error = review(&drive, 1, &shown);
    if (error) { goto blocked; }
    if (!shown) { line(RB_RS_SM_STAGE_INTACT); line("RB STAGE REPAIR INTACT"); return 0; }
    shown_variant = variant;
    show_target(); line(RB_RS_SM_STAGE_SOURCE);
    print(RB_RS_SM_STAGE_RANGE); rb_install_hex(lbas[0], 8); print(" - ");
    rb_install_hex(lbas[STAGE_FILE_SECTORS - 1], 8); line("");
    count(RB_RS_SM_STAGE_COUNT, shown);
    show_changes();
    if (!confirm_repair()) { return 0; }
    error = review(&drive, 0, &changed);
    if (error) { goto blocked; }
    if (changed != shown || variant != shown_variant) { error = RB_RS_IP_CHANGED; goto blocked; }
    error = restore();
    if (error) { goto blocked; }
    line(RB_RS_SM_STAGE_DONE); line("RB STAGE REPAIR PASS");
    return 0;
blocked:
    rb_install_error(error, disk.target.disk.error_lba);
    return 1;
}
