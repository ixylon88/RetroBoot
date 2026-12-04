#ifndef RB_MENU_CACHE_H
#define RB_MENU_CACHE_H
rb_u16 __cdecl rb_menu_cache_ready(void);
void __cdecl rb_menu_cache_store(rb_u16 slot, const rb_u8 *sector);
void __cdecl rb_menu_cache_load(rb_u16 slot, rb_u8 *sector);

/* Read the release before prompting for the single floppy change. The source
   and the independent rescue stay read-only. Recovery needs only the latter. */
static int cache_release(rb_u16 *drive, rb_u8 *observed)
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
#endif
