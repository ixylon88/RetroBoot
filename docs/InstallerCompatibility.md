# Installer compatibility and remaining work

The [installer task](https://github.com/ixylon88/RetroBoot/issues/51) covers
the path from a blank disk to Setup and restart. The
[compatibility task](https://github.com/ixylon88/RetroBoot/issues/54)
tracks evidence for individual releases, alternate slots and repeated editions.
The [reference results](Baseline.md) remain specific to the tested media.
The [Windows identification matrix](WindowsIdentification.md)
([Deutsch](WindowsIdentification.de.md)) compares installed files, live
version reports and optional packages for Windows 3.0 through Me.

## What determines a valid target?

| Input | Determines | Independent of |
| --- | --- | --- |
| [Disk geometry](../profiles/rb-8g-chs255.json) | Reachable sectors, primary boundaries, P4 and the logical volumes | OS name and installation order |
| [Filesystem selection](../tools/installer_layout.py) | Per-primary type, cluster geometry, FAT locations and exact allowed format writes | Number of installations of a release |
| [OS template](InstallerProfiles.md) | Allowed widths and preferred width, with CHS FAT16 limits for DOS, Windows 95 RTM and OSR1 | Primary number |
| Installation record | Target, distinct installation ID, revision, profile code, state and order | Other copies of the same OS template |
| Approval and live checks | Matching disk pair, ownership, empty target, unchanged tables and records | Display labels and preferences |

P1 starts active. This initial visibility has no bearing on the first choice.
P1–P3 each hold at most one independently bootable installation. The same
template can fill all compatible slots. Windows 3.x runs inside the selected
DOS installation. Two isolated DOS/Windows environments use two primaries.
An independent Windows directory on a shared DOS volume would still share
the same boot files.

Only FAT widths vary in this increment. For the 8 GB disk, FAT16 uses
type `0x06` (hidden `0x16`) and FAT32 uses `0x0B` (hidden `0x1B`).
All three extents fit the DOS size limit. Geometry and BIOS reachability
remain mandatory. The FAT16 shared drive L1, hidden RetroBoot volume L2
and FAT32 shared drive L3 keep their original locations. The legacy P2/P3
rehearsals use the original disk. Each alternate CD is compiled for its
own tables, record binding, write addresses and pair of VDI identities.

## OS and test matrix

The target filesystems follow the
[phase 1 specification](spec/RetroBoot_Phase1_Technische_Spezifikation_v0.2.md).
A family template gives a menu choice. Only an observed original-media test
counts as installation evidence. A blank entry in the evidence record stays
open even when a related edition passed.

| Release | Target filesystem in phase 1 | Wizard selection | Original-media evidence |
| --- | --- | --- | --- |
| MS-DOS 6.22 | FAT16, below 2 GiB and within BIOS CHS reach | `dos622` | [P1 FAT16 via selector](T12.md#first-installation-using-the-p1-selector). [Wizard on P1](InstallerDos622.md#hdd-startup) in QEMU with a custom German CD. Setup, confirmed FAT16 serial, repeat F5, trial, approval, F6 and HDD-only DOS boot passed. P2/P3 open |
| Windows 3.0 and 3.0a | DOS volume | Existing DOS entry plus Windows installation step | [Both German directories](WindowsIdentification.md#windows-3x-on-the-dos-cd) passed Setup on P1 FAT16 in QEMU, cold start, 386 enhanced mode and exit to DOS. P2/P3 open |
| Windows 3.1 on DOS | DOS volume | Existing DOS entry plus Windows installation step | [German Windows 3.1](WindowsIdentification.md#windows-3x-on-the-dos-cd) passed Setup on P1 FAT16 in QEMU, cold start, 386 enhanced mode and exit to DOS. P2/P3 open |
| Windows for Workgroups 3.1 | DOS volume | Existing DOS entry plus Windows installation step | [German upgrade over Windows 3.1 and English clean installation](WindowsIdentification.md#windows-3x-on-the-dos-cd) passed on P1 FAT16. Both reached Program Manager after the offline network warning and returned to DOS. Networking and P2/P3 open |
| Windows 3.11 on DOS | DOS volume | Existing DOS entry plus Windows installation step | [German Windows 3.11 on P1 FAT16](InstallerWin311.md) in QEMU. Express Setup, 386 enhanced mode, standard mode, text file readback and return to MS-DOS 6.22 passed. P2/P3 open |
| Windows for Workgroups 3.11 | DOS volume | Existing DOS entry plus Windows installation step | [German WfW 3.11 on P1 FAT16](InstallerWfw311.md) in QEMU. Express Setup, cold starts and file readback passed with 16-bit and 32-bit file access. 32-bit disk access unavailable on this IDE setup. [English WfW 3.11](WindowsIdentification.md#windows-3x-on-the-dos-cd) passed Setup, cold start and return to DOS on P1. FastDisk on compatible hardware, networking and P2/P3 open |
| Windows 95 RTM | CHS FAT16 below 2 GiB | `win95rtm` | [German OEM CD on P1](InstallerWin95RTM.md) in QEMU. Two F5 starts, trial, approval, Windows MBR and both HDD menus passed. Setup needed a CD startup floppy and instruction counting for the first restart. Both CDs installed and repaired the loader. P2/P3 and other media remain open |
| Windows 95 A (OSR1) | CHS FAT16 below 2 GiB | `win95osr1` | [German CD on P1](InstallerWin95A.md) in QEMU. Two F5 starts, trial, approval, Windows MBR and both HDD menus passed. Setup needed a CD startup floppy and `-icount shift=4,align=off,sleep=on` on restart. System Properties showed `4.00.950a`, VER showed `4.00.950`. Both CDs installed and repaired the loader. P2/P3 and other media remain open |
| Windows 95 B OSR2.0 | FAT16 or FAT32 | `win95osr2` family | [German CD on P2 FAT32 and OSR2.1 comparison](InstallerWin95B20.md) in QEMU. Two F5 restarts, trial, approval, Windows MBR boot and both HDD menus passed. The first restart needed `-icount shift=3,align=off,sleep=on`. Both CDs installed and repaired the loader. Substituting only the later `IO.SYS` invalidated the trial code. FAT16, P1/P3 and other media remain open |
| Windows 95 B OSR2.1 | FAT16 or FAT32 | `win95osr2` family | [P2 after DOS](T12.md#releasing-p2-after-ms-dos-622). [Wizard on P2 FAT32](InstallerWin95B.md) in QEMU. German Setup, two F5 restarts, trial, approval and Windows MBR boot passed. F6 on both CDs saved the stamped MBR, installed the menu and repaired an exact Windows MBR replacement. Both HDD menus booted to the desktop. FAT16, P1/P3 and the USB supplement remain open |
| Windows 95 C OSR2.5 | FAT16 or FAT32 | `win95osr2` family | [Earlier P2 run](T12.md). [German CD on P2 FAT32](InstallerWin95C.md) in QEMU. Two F5 restarts with the adjusted clock, integrated IE 4.01, trial, approval, Windows MBR and both HDD menus passed. Both CDs installed and repaired the loader. FAT16, P1/P3, duplicate installs and USB updates remain open |
| Windows 98 first edition | FAT16 or FAT32 | `win98fe` | [German OEM CD on P3 FAT32](InstallerWin98FE.md) in QEMU. Three F5 restarts, trial, approval, Windows MBR and both HDD menus passed. Both CDs repaired an exact Windows MBR replacement. [NDIS required adjusted QEMU timing](InstallerWin98FE.md#ndis-on-the-third-start) from the third F5 start. FAT16 and P1/P2 remain open |
| Windows 98 SE | FAT16 or FAT32 | `win98se` | [P3 after DOS and 95](T12.md). [Wizard on P3 FAT32](InstallerWin98SE.md) in QEMU. German Setup, three F5 restarts, trial, approval and Windows MBR boot passed. Both CDs installed the menu and repaired an exact Windows MBR replacement. Both HDD menus booted to the desktop. FAT16 and P1/P2 remain open |
| Windows Me | FAT32 reference target | `winme` (key 7) | [German Setup on P3](InstallerWinME.md#built-in-profile) in QEMU. Three F5 restarts, trial, approval, Windows MBR boot and both HDD menus passed. Both CDs installed and repaired the loader. [Device warnings and missing CD-ROM in My Computer](InstallerWinME.md#boot-result-and-limits) also occurred before F6. P2 and other media remain open |

The Windows 95 disk-size restriction applies to the whole medium. NT
boot delegation has a [separate scope](https://github.com/ixylon88/RetroBoot/issues/55).
Hardware qualification remains [open](https://github.com/ixylon88/RetroBoot/issues/56).

## Independent checks

| Coverage | Check | Evidence boundary |
| --- | --- | --- |
| All eight assignments of FAT16/FAT32 | [Host tests](../tests/test_installer_layout.py) | Geometry, eligible choices, hidden types, per-layout identities, layout checksums and sector lists |
| P1 FAT16, P2/P3 FAT32 | [Reference wizard](../tools/test_installer.py) and [111 cold plans](https://github.com/ixylon88/RetroBoot/pull/147) | Includes three copies of OSR2, visibility and order |
| Three FAT16 primaries | [Alternate wizard](../tools/test_installer_layout.py) | Mismatched disk rejection, all six orders, save and bilingual cold load. CI also prepares P2 and P3 separately and checks the resulting filesystems |
| First-target preparation, transfer and recovery | [Reference installer](Installer.md) | Includes independent FreeDOS checks. Completed Microsoft installations are listed separately above |

For each new release, start with one isolated target per applicable filesystem.
Record the media revision, emulator or hardware, observed BIOS geometry, setup
reboots, drive letters, cold boot and before/after hashes of foreign volumes.
Repeat slot tests when the layout, visibility or boot path changes. A separate
duplicate-edition test checks that writing to one system leaves the other
unchanged. This avoids repeating every cross-product of neighboring systems.

## Shared data and installation identity

L1 and L3 hold shared data. L2 holds management records. Writing files
on a shared volume leaves all installation IDs and revisions alone.
The [restart checks](../tools/test_installer_restart.py) preserve synthetic
data on both volumes and reject a changed L3 partition type or L1 length
before writing. The layout also binds each starting address. Only expected
visibility transitions are permitted.

A format inside unchanged partition boundaries can leave the partition
table intact. Layout checks alone cannot establish volume continuity.
Future shared-volume support needs independent checks of the filesystem,
boot sector and serial before reuse, with explicit confirmation of a
replacement. An unexpected layout must never trigger automatic table repair
or installation reassignment. These tests simulate sector changes. Windows
XP installation, conversion and startup remain untested.

## Five work items

1. **Dependencies.** The rules and the eight filesystem assignments are
   covered above. Arbitrary partition sizes, other translations and live
   repartitioning remain outside the current 8 GB fixtures.
2. **Profile format.** [Version 1](InstallerProfiles.md) separates the
   stored profile code and identity from names and menu positions. Existing
   drafts retain their original bytes. A new boot family still needs an
   implementation and its own qualification.
3. **Supplied and custom profiles.** An optional [JSON catalog](InstallerProfiles.md#file-format)
   supplies overrides, private copies and installation aliases. Version 1
   keeps key 4 available for private profiles. Version 2 adds Windows 98
   first edition on key 4 and keeps key 5 available for private profiles.
   Version 3 adds Windows 95 RTM on key 5 and keeps key 6 private.
   Version 4 adds Windows 95 OSR1 on key 6 and keeps key 7 private.
   Version 5 adds Windows Me on key 7. All keep Windows 98 SE on key 3. The
   [host editor](../tools/profile_editor.py) and the installer build share
   one validator. Profile selection remains a build-time operation.
4. **Qualification.** Update the matrix with a link to each exact setup
   report. Open cells, repeated original installations and setup beyond the
   first target remain tracked by #51 and #54.
5. **CI responsibilities.** [Workflow ownership](CI.md) separates disk
   layouts and setup from filesystem, boot, recovery and host checks. Keep
   the original-media evidence outside automated fixture results.
