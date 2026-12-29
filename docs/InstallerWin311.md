# Windows 3.11 on MS-DOS 6.22

[Deutsch](InstallerWin311.de.md) · [Compatibility](InstallerCompatibility.md) · [DOS installation](InstallerDos622.md#hdd-startup)

**28 December 2026.** The German Windows 3.11 installation ran from the
existing MS-DOS 6.22 entry on P1. The hard disk menu started DOS. At the
DOS prompt, `WIN` started Program Manager in 386 enhanced mode. A separate
copy also passed the standard-mode test with `WIN /S`.

## Identifying the release

The German `WIN311` directory was separate from `WIN31` and the Windows for
Workgroups directories. Three screens from a single startup gave different
answers. The same combination occurred in standard mode.

| Observation | Displayed version |
| --- | --- |
| Setup welcome and completion, then the Windows startup logo | 3.1 |
| Program Manager, **Hilfe → Info** | 3.11 |
| `WINVER` launched from Program Manager | 3.10 |

The fixed file versions in the installed executables also differ.

| Files | File version |
| --- | --- |
| `KRNL386.EXE`, `GDI.EXE` | 3.11.0.300 |
| `SETUP.EXE`, `USER.EXE`, `SHELL.DLL` | 3.11.0.2 |
| `PROGMAN.EXE`, `WINVER.EXE` | 3.10.0.103 |

Program Manager displayed 3.11 even though its own file version began with
3.10. The running shell and several core components support the 3.11
classification for this medium. A folder name, a logo, `WINVER` or a
single file version would be unreliable as the sole input to a future
[rescan](https://github.com/ixylon88/RetroBoot/issues/152). A version
discrepancy alone cannot justify changing the installation ID or revision.

## Test sequence

1. The [reference disk](../profiles/rb-8g-chs255.json) was restored from
   the powered-off DOS Setup result. The restart, trial, approval and F6
   sequence reproduced the complete VDI from [#154](https://github.com/ixylon88/RetroBoot/pull/154)
   byte for byte. The tested merge was `15095dc` on `historical`.
   QEMU 10.0.13 used TCG, `pc-i440fx-8.2`, a 486, 16 MiB, VGA, SeaBIOS
   1.16.3 and one IDE disk with logical CHS 973/255/63.
2. On a disposable copy the custom DOS CD booted with driver option 5.
   MSCDEX assigned D: to the CD. All 496 files from `D:\WIN311` were
   copied in binary mode to `C:\WIN311` and compared with the CD after
   power-off. All 8,609,476 bytes matched.
3. With the CD removed, **Enter** on P1 reached MS-DOS 6.22.
   `C:\WIN311\SETUP.EXE` installed Windows in `C:\WINDOWS` using Express
   Setup, VGA and no printer. Setup returned to DOS. After `SMARTDRV /C`
   and power-off, separate copies were used for the following checks.
4. The matching German CD's **F6** inspection recognized the complete
   loader. The trace contained zero writes and the VDI remained identical.
5. Two HDD-only cold starts reached the DOS prompt and then Windows via
   `WIN`. During the first session Notepad saved a 46-byte text file.
   DOS read it after Windows exited. The next cold boot read the same file
   in DOS and reopened it in Notepad. Its contents matched byte for byte.
6. On the separate standard-mode copy, Program Manager and `WINVER`
   confirmed the mode. Both paths returned to DOS. `CHKDSK C:` reported
   no errors after the repeat enhanced-mode session or the standard-mode
   session.

## Changes on disk

Setup added `STACKS=9,256` to `CONFIG.SYS` and prepended `C:\WINDOWS` to
the search path in `AUTOEXEC.BAT`. The two `.OLD` copies matched the input
files. The P1 boot sector and the contents and cluster chains of `IO.SYS`,
`MSDOS.SYS` and `COMMAND.COM` remained intact.

Each row compares all 8,000,000,000 guest bytes with the input to that step.
The last row starts again from the powered-off Setup result. The trace
counts repeated writes. The final comparison counts changed sectors once.

| Step | 512-byte writes | Sectors changed | Bytes changed |
| --- | ---: | ---: | ---: |
| Copy installation files from CD | 19,099 | 17,073 | 8,591,001 |
| Express Setup | 18,604 | 15,767 | 6,619,575 |
| First enhanced-mode session and text file | 98 | 7 | 984 |
| Second enhanced-mode session | 91 | 3 | 8 |
| Separate standard-mode session | 67 | 3 | 7 |

Every write stayed inside P1, beyond its boot sector. The MBR, P2, P3,
L1, L2 and L3 were unchanged. Both configuration and state records on L2
matched the approved disk. P1 kept its FAT16 serial `0x5D9B9C0F`,
installation ID `0x0000000200010001` and revision 1. The menu still named
the entry MS-DOS 6.22. No additional primary, profile reassignment or
repair was needed.

### SHA-256 measurements

The [DOS volume hashes](InstallerDos622.md#sha-256-measurements) for P2,
P3, L1 and L3 matched at every measured endpoint. The L2 reference below
includes the subsequent F5 and F6 writes.

| Volume and state | SHA-256 |
| --- | --- |
| P1 before copying the Windows files | `bbf9c6ff794585bf09b8c26b13c9459dffd6cbf8dcc8c83e91911e2c9bdde32f` |
| P1 after Express Setup | `12a834d09c41d0a6d9f249cf95f911a7a09c0139f6c5474751537ec24781d931` |
| P1 after both enhanced-mode sessions | `ee6b2dee460f19b0d8dcff3d01b44ed70211d00b539fe4f09e99656cdb525f80` |
| P1 after the independent standard-mode session | `de186e7cad7caa88e8023ad464516e267a00c12ba6f6b8d28c0bccb62e64fac3` |
| L2 before and after each branch | `402f1bbb3cc7493fecf43cd7b333e6401ff9d8479e265e59171ca70e12aeb18c` |

This result covers one German Windows 3.11 installation on the existing
`dos622` entry. [Windows for Workgroups 3.11](InstallerWfw311.md) has a
separate test on the same DOS baseline. The [DOS CD comparison](WindowsIdentification.md)
also covers German Windows 3.1. New custom profile deployments, P2/P3,
VirtualBox and physical hardware remain
separate tests under [#54](https://github.com/ixylon88/RetroBoot/issues/54)
and [#56](https://github.com/ixylon88/RetroBoot/issues/56).
