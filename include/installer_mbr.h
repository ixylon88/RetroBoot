#ifndef RB_INSTALLER_MBR_H
#define RB_INSTALLER_MBR_H

#include "abi.h"

/* CD deployment and switch checks. Bytes 440..511 are checked separately against the plan. */
int rb_windows_mbr_known(const rb_u8 *sector, rb_u16 os, rb_u16 bits);

/* Only an ordinary Setup restart may precede the Windows drive and clock stamp. */
int rb_windows_mbr_pending(const rb_u8 *sector, rb_u16 os, rb_u16 bits);

#endif
