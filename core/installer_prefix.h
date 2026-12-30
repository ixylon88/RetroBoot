#ifndef RB_INSTALLER_PREFIX_H
#define RB_INSTALLER_PREFIX_H

/* An absent old image denotes a blank sector. */
static int switch_prefix(const rb_u8 *live, const rb_u8 *next, const rb_u8 *old)
{
    rb_u16 i = 0;
    while (i < 512 && live[i] == next[i]) { ++i; }
    for (; i < 512; ++i) {
        if (live[i] != (old ? old[i] : 0)) { return 0; }
    }
    return 1;
}

#endif
