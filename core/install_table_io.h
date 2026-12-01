#ifndef RB_INSTALL_TABLE_IO_H
#define RB_INSTALL_TABLE_IO_H
/* Only the dual-boot builds validate a pair of permitted live MBR views.
   All other callers require the exact live partition table. */
#ifdef RB_DUAL_TABLES
rb_u16 __cdecl rb_dual_table_read(rb_u32 lba, rb_u8 *out, void *opaque);
#define rb_install_bios_table rb_dual_table_read
#define rb_install_ata_table rb_dual_table_read
#else
#define rb_install_bios_table rb_disk_read
#define rb_install_ata_table rb_install_ata_read
#endif
#endif
