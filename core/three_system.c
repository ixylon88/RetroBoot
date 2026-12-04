#include "three_system.h"
#include "config.h"
#include "mbr_compare.h"
#include "menu_text.h"
#include "win98_disk_layout.h"
#include "osr2_layout.h"

static const rb_u8 tag[8] = {'R','B','9','8','P','0','0','1'};
enum { TABLE_HASH = 12 + sizeof(rb_installed_reference), NATIVE_CRC = TABLE_HASH + 8 };

int rb_three_native(const rb_dual_disk *d, const rb_u8 *native)
{
    rb_u8 active[512];
    static const rb_u8 zero[6] = {0}, dummy[] = {0xcd, 0x18, 0xeb, 0xfe};
    rb_win98_active(d, active);
    return native[0] && !equal(native, dummy, sizeof(dummy))
        && !equal(native + 432, (const rb_u8 *)"RBM1", 4) && !equal(native, hdd_code, 440) && equal(native + 446, active + 446, 66)
        && (equal(native + 440, active + 440, 6) || equal(native + 440, zero, 6));
}

int rb_three_record(const rb_dual_disk *d, const rb_u8 *native, const rb_u8 *record)
{
    rb_u32 crc = rb_crc32(native, 512), check = rb_crc32(record, 508);
    rb_u16 i;
    if (!rb_three_native(d, native) || !equal(record, tag, 8)
            || !equal(record + 8, d->saved.proof + 508, 4)
            || !equal(record + NATIVE_CRC, (const rb_u8 *)&crc, 4)
            || !equal(record + 508, (const rb_u8 *)&check, 4)) { return 0; }
    for (i = NATIVE_CRC + 4; i < 508; ++i) { if (record[i]) { return 0; } }
    return 1;
}

const char *rb_three_measure(rb_dual_disk *d, const rb_u8 *native, rb_u8 record[512])
{
    rb_installed_reference ref = {{0, 0}, 0};
    rb_install_snapshot *s = &d->target.disk;
    rb_u32 crc, digest[2];
    const char *error;
    if (!rb_three_native(d, native)) { return RB_RS_HM_FOREIGN; }
    s->start = P3_FIRST;
    s->end = P3_FIRST + P3_COUNT - 1;
    rb_copy_bytes(d->target.boot.entry, native + 478, 16);
    error = rb_installed_win98(s, &d->target.boot, &ref, rb_installed_read);
    if (error) { return error; }
    clear(record, 512);
    rb_copy_bytes(record, tag, 8);
    rb_copy_bytes(record + 8, d->saved.proof + 508, 4);
    rb_copy_bytes(record + 12, (const rb_u8 *)&ref, sizeof(ref));
    rb_menu_table_hash(s, digest);
    rb_copy_bytes(record + TABLE_HASH, (const rb_u8 *)digest, sizeof(digest));
    crc = rb_crc32(native, 512);
    rb_copy_bytes(record + NATIVE_CRC, (const rb_u8 *)&crc, 4);
    crc = rb_crc32(record, 508);
    rb_copy_bytes(record + 508, (const rb_u8 *)&crc, 4);
    return 0;
}
