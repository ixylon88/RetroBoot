/* The P1 reference binds the checked VBR and DOS system files to the P2 rescue. */
#include "menu_system.h"
#include "config.h"
#include "mbr_compare.h"
#include "fingerprint.h"
#include "menu_layout.h"

static const rb_u8 tag[8] = {'R','B','D','O','S','0','0','1'};

enum { TABLE_HASH = 12 + sizeof(rb_installed_reference) };

static void table_hash(const rb_install_snapshot *s, rb_u32 digest[2])
{
    rb_u16 i;
    digest[0] = digest[1] = 0;
    for (i = 0; i < RB_INSTALL_TABLES; ++i) {
        rb_fingerprint_sector(digest, rb_install_table_lba(i), s->tables[i]);
    }
}

#ifdef RB_THREE_MENU
void rb_menu_table_hash(const rb_install_snapshot *s, rb_u32 digest[2])
{
    table_hash(s, digest);
}
#endif

int rb_menu_same_tables(const rb_u8 *record, const rb_install_snapshot *s)
{
    rb_u32 digest[2];
    table_hash(s, digest);
    return equal(record + TABLE_HASH, (const rb_u8 *)digest, sizeof(digest));
}

int rb_menu_dos_record(const rb_u8 *record, const rb_u8 *proof)
{
    rb_u32 crc = rb_crc32(record, 508);
    rb_u16 i;
    if (!equal(record, tag, 8) || !equal(record + 8, proof + 508, 4)
            || !equal(record + 508, (const rb_u8 *)&crc, 4)) { return 0; }
    for (i = TABLE_HASH + 8; i < 508; ++i) {
        if (record[i]) { return 0; }
    }
    return 1;
}

const char *rb_menu_dos(rb_dual_disk *d, rb_u8 record[512])
{
    rb_installed_reference ref = {{0, 0}, 0};
    rb_u32 crc, digest[2];
    rb_install_snapshot *s = &d->target.disk;
    const char *error;
    s->start = MENU_P1_START;
    s->end = MENU_P1_START + MENU_P1_COUNT - 1;
    rb_copy_bytes(d->target.boot.entry, d->dos + 446, 16);
    error = rb_installed_fat16(s, &d->target.boot, &ref, rb_installed_read);
    if (error) { return error; }
    clear(record, 512);
    rb_copy_bytes(record, tag, 8);
    rb_copy_bytes(record + 8, d->saved.proof + 508, 4);
    rb_copy_bytes(record + 12, (const rb_u8 *)&ref, sizeof(ref));
    table_hash(s, digest);
    rb_copy_bytes(record + TABLE_HASH, (const rb_u8 *)digest, sizeof(digest));
    crc = rb_crc32(record, 508);
    rb_copy_bytes(record + 508, (const rb_u8 *)&crc, 4);
    return 0;
}
