#ifndef RB_INSTALL_TABLE_IO_H
#define RB_INSTALL_TABLE_IO_H
/* The installed-disk tools validate their permitted live MBR views before
   supplying the enrolled P2 map to the original OS proof. */
#ifdef RB_DUAL_TABLES
rb_u16 __cdecl rb_dual_table_read(rb_u32 lba, rb_u8 *out, void *opaque);
#define rb_install_bios_table rb_dual_table_read
#define rb_install_ata_table rb_dual_table_read
#else
#define rb_install_bios_table rb_disk_read
#define rb_install_ata_table rb_install_ata_read
#endif
#endif
