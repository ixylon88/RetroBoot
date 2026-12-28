#ifndef RB_INSTALLER_MBR95_H
#define RB_INSTALLER_MBR95_H

#include "abi.h"

/* CD F6 only. Bytes 440..511 are checked separately against the plan. */
int rb_mbr95_known(const rb_u8 *sector);

#endif
