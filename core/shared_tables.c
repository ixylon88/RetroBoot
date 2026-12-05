#include "shared_tables.h"

rb_u16 rb_shared_mask = 3;

rb_u16 rb_shared_table(rb_u32 lba, rb_u8 *sector)
{
    rb_u16 bit;
    rb_u8 type;
    if (lba == rb_install_table_lba(1)) { bit = 1; type = 0x06; }
    else if (lba == rb_install_table_lba(3)) { bit = 2; type = 0x0b; }
    else { return 0; }
    if (sector[450] != (rb_shared_mask & bit ? type : (type | 0x10))) { return 1; }
    /* Supply the historic byte to the three original proofs after checking
       the raw BIOS/ATA sector. Every other byte remains part of those proofs. */
    sector[450] = type | 0x10;
    return 0;
}
