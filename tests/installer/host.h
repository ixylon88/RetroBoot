/* Host widths for the record probe only. Watcom still checks the CD ABI. */
#include <limits.h>
#if CHAR_BIT != 8 || USHRT_MAX != 65535 || UINT_MAX != 0xffffffffU
#error Unexpected integer widths
#endif
#define RB_ABI_H
#ifndef __cdecl
#define __cdecl
#endif
typedef unsigned char rb_u8;
typedef unsigned short rb_u16;
typedef unsigned int rb_u32;
void rb_putc(rb_u16 character);
