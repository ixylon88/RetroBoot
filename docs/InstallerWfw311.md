# Windows for Workgroups 3.11 on MS-DOS 6.22

[Deutsch](InstallerWfw311.de.md) · [Compatibility](InstallerCompatibility.md) · [Windows 3.11](InstallerWin311.md)

**28 December 2026.** German Windows for Workgroups (WfW) 3.11 ran on
P1 under the existing `dos622` entry. Both 16-bit and 32-bit file access
passed a write and readback test. With 32-bit file access active on C:,
Windows reported BIOS disk access. The 32-bit disk option was unavailable.

## Two settings, three observed states

In the German Control Panel, **386 erweitert → Virtueller Speicher** shows
the current status. Each observation below followed a power cycle and an
HDD-only boot. **Ändern** shows proposed settings. An enabled checkbox
alone gives no evidence that the driver loaded.

| Configuration | Swap file shown | Disk access | File access on C: |
| --- | --- | --- | --- |
| Express Setup | Temporary, 51,440 KB | Verwendet MS-DOS | 16-Bit |
| Only the swap file changed | Permanent, 20,475 KB | Verwendet BIOS | 16-Bit |
| 32-bit file access, 4,096 KB cache | Permanent, 20,475 KB | Verwendet BIOS | 32-Bit |

The dialog rejected 32-bit file access with a temporary swap file. With
a permanent file, the dialog accepted 20,480 KB and reported 20,475 KB
after the restart. The file access change added `device=vfat.386` and
`minfilecache=4096` in `SYSTEM.INI` and changed the startup command
from `SMARTDRV.EXE /X` to `SMARTDRV.EXE /X 2048 128`. The volume remained
FAT16 with 32 KiB clusters.

Windows 3.1 already supported direct controller access through FastDisk.
WfW 3.11 added protected-mode FAT file operations and caching. The German
**Laufwerkszugriff** and **Dateizugriff** fields describe separate layers.
Microsoft documents these in the [WfW 3.11 Resource Kit, chapter 1](https://ftpmirror.your.org/pub/misc/bitsavers/pdf/microsoft/resource_kits/0030-54303_Windows_for_Workgroups_3.11_Resource_Kit_1993.pdf#page=35)
and describes geometry translation in [KB 126855](https://www.betaarchive.com/wiki/index.php?title=Microsoft_KB_Archive%2F126855).

The 32-bit disk checkbox stayed disabled on the translated 8 GB disk.
For a separate diagnostic, a fresh WfW setup used a single 472.5 MiB
IDE disk with matching physical and logical CHS 960/16/63 and no
RetroBoot loader. The same checkbox was disabled there too. That test
does not isolate a single cause. No controller driver was forced.
A positive FastDisk result still needs a compatible configuration.

## Version evidence

The WfW welcome and completion screens, startup logo and Program Manager
all showed 3.11. The result from `WINVER.EXE` depended on its caller.
Each edition was retested in its own `C:\WINDOWS` directory with consecutive
`WINVER.EXE` and `WIN WINVER.EXE` commands. The Windows result also matched
the dialog launched through Program Manager.

| German installation | Startup logo | Program Manager info | WINVER in DOS | WINVER in Windows | WINVER file version |
| --- | --- | --- | --- | --- | --- |
| [Windows 3.11](InstallerWin311.md) | 3.1 | 3.11 | 3.10 | 3.10 | 3.10.0.103 |
| Windows for Workgroups 3.11 | 3.11 | 3.11 | 3.11 | 3.10 | 3.11.0.300 |

The WfW Windows dialog identified the Workgroups edition in its title.
`PROGMAN.EXE` (3.10.0.103), `KRNL386.EXE` and `GDI.EXE` (both 3.11.0.300)
were byte-identical across the two installations. The two `WINVER.EXE`
files differed. A future [rescan](https://github.com/ixylon88/RetroBoot/issues/152)
needs to distinguish edition, file version and runtime display. An
individual number or a change to the cache settings cannot establish
that the OS was replaced.

## Reproduction and isolation

1. The input was the powered-off [approved DOS installation](InstallerDos622.md#hdd-startup)
   on the [8 GB reference disk](../profiles/rb-8g-chs255.json), also used
   for [#155](https://github.com/ixylon88/RetroBoot/pull/155).
   The `historical` baseline was `4222208`. The boot binaries were unchanged
   from `15095dc`. QEMU 10.0.13 used TCG, `pc-i440fx-8.2`, a 486, 16 MiB,
   VGA, SeaBIOS 1.16.3 and one IDE disk configured for logical CHS 973/255/63.
   The F6 screen displayed 972/255/63. The VM had no network adapter.
2. On a working copy, option 5 on the custom DOS CD mounted the CD as D:.
   The binary copy from `D:\WFW311D` to `C:\WFW311D` matched all 613 files
   and 12,311,157 bytes after power-off. The CD was removed. **Enter** on
   P1 started DOS. Express Setup installed WfW in `C:\WINDOWS` with VGA,
   no printer and no network. Setup returned to DOS before the cold boot.
3. Setup selected `C:\WINDOWS\HIMEM.SYS`, added `C:\WINDOWS\IFSHLP.SYS`
   and `STACKS=9,256` in `CONFIG.SYS` and prepended `C:\WINDOWS` to the
   search path. Both `.OLD` backups matched the two DOS input files.
4. Three independent copies started from completed Setup. **A** retained
   the defaults. **B** changed both settings together. **C** changed the
   swap file first, then enabled 32-bit file access in a separate session.
   Opening the 386 panel produced a port initialization warning in this VM
   without serial or parallel ports. The memory dialog remained available.
5. On A and B, Notepad saved a 48-byte text file. DOS read each file after
   Windows exited. On B a further cold boot read the file in DOS and
   reopened it in Notepad. Both files matched their expected bytes.
   `SMARTDRV /C` flushed pending writes before power-off. `CHKDSK C:`
   reported no errors on the tested endpoints of A, B and C.
6. On separate copies after Setup, after B and after C, the matching
   German RetroBoot CD's **F6** check reported a complete installation.
   All three inspections recorded zero target writes and identical
   before/after VDI files.

Each row compares all 8,000,000,000 guest bytes to the preceding state
on that branch. The trace counts repeat writes. The final comparison
counts each changed sector once.

| Step | 512-byte writes | Sectors changed | Bytes changed |
| --- | ---: | ---: | ---: |
| Copy from CD | 26,858 | 24,380 | 12,331,293 |
| Express Setup | 31,685 | 27,622 | 11,692,242 |
| A · Default session and text file | 133 | 11 | 952 |
| B · Configure permanent swap and 32-bit file access | 164 | 15 | 2,084 |
| B · Cold boot and text file | 463 | 20 | 3,709 |
| B · Repeat cold boot and readback | 63 | 7 | 274 |
| C · Configure permanent swap only | 142 | 11 | 1,163 |
| C · Verify 16-bit file access and enable 32-bit file access | 502 | 26 | 6,523 |
| C · Verify 32-bit file access after another cold boot | 63 | 7 | 265 |

All observed writes stayed within P1 after its boot sector. The MBR,
P1 boot sector, both copies of the RetroBoot configuration and state,
and the contents and cluster chains of `IO.SYS`, `MSDOS.SYS` and
`COMMAND.COM` remained intact. The approved MS-DOS 6.22 entry retained
serial `0x5D9B9C0F`, installation ID `0x0000000200010001` and revision 1.

## SHA-256 measurements

P2, P3, L1, L2 and L3 matched the [DOS baseline](InstallerWin311.md#sha-256-measurements)
at every endpoint below.

| State | P1 SHA-256 |
| --- | --- |
| DOS input | `bbf9c6ff794585bf09b8c26b13c9459dffd6cbf8dcc8c83e91911e2c9bdde32f` |
| Express Setup | `81ec3abec22cb3b61850e0d1dae270482dab40a1c9f713537488c38cf6e4d7d1` |
| A · Defaults | `742899ea2c84a25b583853206b184954fc7f77680c1b53c77f77f7870acf12ea` |
| B · 32-bit file access after readback | `f910f5f1604984f31fa8dd1b64b1ed7b83d3ff8235c10e35771cd1c15c0a9f8c` |
| C · 32-bit file access after staged configuration | `e76ad6dd9b791c5b96027233b24ebc2b642647e6973b7cab07a733efff4642ef` |

The evidence covers one German release on P1. Networking, FastDisk on a
compatible controller, P2/P3, VirtualBox and physical hardware remain open
under [#54](https://github.com/ixylon88/RetroBoot/issues/54) and
[#56](https://github.com/ixylon88/RetroBoot/issues/56).
