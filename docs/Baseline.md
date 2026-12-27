# Support matrix for the 8 GB reference disk

The verified installation uses a classic BIOS, one IDE disk of 8,000,000,000
bytes, three primary system partitions and an extended partition. Each HDD
menu entry starts its own installed operating system. Enter starts the
displayed default. [Boot path and partition layout](../README.md#the-mbr-layout-in-a-nutshell)

| HDD menu | Verified installation | System drive | Shared drives when enabled | Shared file check |
| --- | --- | --- | --- | --- |
| D | MS-DOS 6.22 | C: on P1 (FAT16) | D: on L1 (FAT16) | Creates or verifies `D:\RB13DOS.TXT` |
| W | Windows 95 C, OSR2 (4.00.1111) | C: on P2 (FAT32) | D: on L1 and E: on L3 (FAT32) | Reads the DOS file and creates or verifies `E:\RB13WIN.TXT` |
| 8 | Windows 98 SE (4.10.2222) | C: on P3 (FAT32) | D: on L1 and E: on L3 (FAT32) | Reads and verifies both existing files |

The other two system partitions and the RetroBoot management volume (L2)
have no guest drive letters. The original hidden-data menu and the upgraded
shared-data menu were both tested in VirtualBox. [Drive checks and file exchange](https://github.com/ixylon88/RetroBoot/issues/53#shared-drive-acceptance-on-the-installed-hdd-menu)

| Operation | Evidence on this layout |
| --- | --- |
| Install DOS, Windows 95 B OSR 2.1 and Windows 98 SE in sequence (T12) | All six foreign partition hashes matched. The three EBRs stayed byte-identical. The [Windows 95 B run](T12.md#windows-98-se-after-windows-95-b) also passed [all three RBVIEW checks](T12.md#three-system-menu-after-t12) with shared data hidden. |
| Install DOS, Windows 95 C and Windows 98 SE in sequence (T12) | All three cold-booted from the HDD. All six full-partition comparisons for the two foreign primaries passed. [DOS-first measurements](T12.md#dos-first-installation-on-the-reference-disk) |
| Write to each system drive (T14) | Each installed guest wrote to its own C:. SHA-256 over each of the two inactive partitions matched before and after every write. [Installed guest report](https://github.com/ixylon88/RetroBoot/pull/115) |
| Restore the installed boot path (T15) | A confirmed external repair restored overwritten MBR boot code, the L2 pointer, the L2 VBR or `RBBOOT.SYS`. Cold boots reached the DOS prompt and both Windows desktops. [T15 recovery guide](T15.md) |
| Diagnose management files and start external media (T16/T17) | The floppy identified healthy and damaged FAT/Stage 2 paths. Separate floppy and ISO boots reached diagnosis with the HDD disconnected or its MBR damaged. [Recovery evidence](https://github.com/ixylon88/RetroBoot/issues/52) |
| Review a repair before writing | All nine confirmed repairs on a copy of the T13 Windows 95 C disk matched the displayed sector order and restored the complete 8 GB image. Cancellations and intact retries issued zero writes. [Per-fault measurements](Recovery.md#qualification-on-12-december-2026) |
| Recover an interrupted menu selection | Depending on the persisted bytes, recovery can finish the switch, restore the previous system or ask for an explicit new selection. The confirmed repair writes one MBR sector. [Recovery procedure](SwitchRecovery.md) · [Installed-system acceptance](https://github.com/ixylon88/RetroBoot/issues/53) |

The [installer compatibility matrix](InstallerCompatibility.md) distinguishes
profile choices, alternate disk tests and installation evidence per edition.

## Remaining qualification

- **Emulation and hardware.** The Windows 95 B installation run used QEMU
  10.0.13 with `-icount shift=3,align=off,sleep=on` for Windows 95 HDD boots.
  The earlier Windows 95 C isolation and recovery tests used QEMU 8.2.2
  with `-icount shift=4` for unpatched Windows 95 C. Both configurations used SeaBIOS
  1.16.3, 64 MiB and an emulated Pentium. Physical BIOS and hardware
  qualification is pending.
  [T14 environment](https://github.com/ixylon88/RetroBoot/pull/115) · [Hardware trials](https://github.com/ixylon88/RetroBoot/issues/56)
- **Other installations.** Additional DOS/Windows versions and slot orders,
  and delegated boot through an existing Windows NT loader, have separate
  qualification tasks. [Other DOS/Windows layouts](https://github.com/ixylon88/RetroBoot/issues/54) · [NT loader qualification](https://github.com/ixylon88/RetroBoot/issues/55)
