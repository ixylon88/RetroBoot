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
| MS-DOS 6.22 | FAT16, below 2 GiB and within BIOS CHS reach | `dos622` | [P1 FAT16 via selector](T12.md#first-installation-using-the-p1-selector). [Wizard on P1](InstallerDos622.md#hdd-startup) in QEMU with a custom German CD. Setup, confirmed FAT16 serial, repeat F5, trial, approval, F6 and HDD-only DOS boot passed. [First of three, with returns from both Windows volumes](InstallerTrio.md#common-hdd-menu). [Second after 98 SE](InstallerTrioAlternate.md#p1-second). P2/P3 open |
| Windows 3.0 and 3.0a | DOS volume | Existing DOS entry plus Windows installation step | [Both German directories](WindowsIdentification.md#windows-3x-on-the-dos-cd) passed Setup on P1 FAT16 in QEMU, cold start, 386 enhanced mode and exit to DOS. P2/P3 open |
| Windows 3.1 on DOS | DOS volume | Existing DOS entry plus Windows installation step | [German Windows 3.1](WindowsIdentification.md#windows-3x-on-the-dos-cd) passed Setup on P1 FAT16 in QEMU, cold start, 386 enhanced mode and exit to DOS. P2/P3 open |
| Windows for Workgroups 3.1 | DOS volume | Existing DOS entry plus Windows installation step | [German upgrade over Windows 3.1 and English clean installation](WindowsIdentification.md#windows-3x-on-the-dos-cd) passed on P1 FAT16. Both reached Program Manager after the offline network warning and returned to DOS. Networking and P2/P3 open |
| Windows 3.11 on DOS | DOS volume | Existing DOS entry plus Windows installation step | [German Windows 3.11 on P1 FAT16](InstallerWin311.md) in QEMU. Express Setup, 386 enhanced mode, standard mode, text file readback and return to MS-DOS 6.22 passed. P2/P3 open |
| Windows for Workgroups 3.11 | DOS volume | Existing DOS entry plus Windows installation step | [German WfW 3.11 on P1 FAT16](InstallerWfw311.md) in QEMU. Express Setup, cold starts and file readback passed with 16-bit and 32-bit file access. 32-bit disk access unavailable on this IDE setup. [English WfW 3.11](WindowsIdentification.md#windows-3x-on-the-dos-cd) passed Setup, cold start and return to DOS on P1. FastDisk on compatible hardware, networking and P2/P3 open |
| Windows 95 RTM | CHS FAT16 below 2 GiB | `win95rtm` | [German OEM CD on P1](InstallerWin95RTM.md) in QEMU. Two F5 starts, trial, approval, Windows MBR and both HDD menus passed. Setup needed a CD startup floppy and instruction counting for the first restart. Both CDs installed and repaired the loader. P2/P3 and other media remain open |
| Windows 95 A (OSR1) | CHS FAT16 below 2 GiB | `win95osr1` | [German CD on P1](InstallerWin95A.md) in QEMU. Two F5 starts, trial, approval, Windows MBR and both HDD menus passed. Setup needed a CD startup floppy and `-icount shift=4,align=off,sleep=on` on restart. System Properties showed `4.00.950a`, VER showed `4.00.950`. Both CDs installed and repaired the loader. P2/P3 and other media remain open |
| Windows 95 B OSR2.0 | FAT16 or FAT32 | `win95osr2` family | [German CD on P2 FAT32 and OSR2.1 comparison](InstallerWin95B20.md) in QEMU. Two F5 restarts, trial, approval, Windows MBR boot and both HDD menus passed. The first restart needed `-icount shift=3,align=off,sleep=on`. Both CDs installed and repaired the loader. Substituting only the later `IO.SYS` invalidated the trial code. FAT16, P1/P3 and other media remain open |
| Windows 95 B OSR2.1 | FAT16 or FAT32 | `win95osr2` family | [P2 after DOS](T12.md#releasing-p2-after-ms-dos-622). [Wizard on P2 FAT32](InstallerWin95B.md) in QEMU. German Setup, two F5 restarts, trial, approval and Windows MBR boot passed. F6 on both CDs saved the stamped MBR, installed the menu and repaired an exact Windows MBR replacement. Both HDD menus booted to the desktop. [F3 after DOS and return from 98 SE](InstallerTrio.md#p1-and-p2). [F10 after 98 SE and DOS](InstallerTrioAlternate.md#p2-last). FAT16, P1/P3 and the USB supplement remain open |
| Windows 95 C OSR2.5 | FAT16 or FAT32 | `win95osr2` family | [Earlier P2 run](T12.md). [German CD on P2 FAT32](InstallerWin95C.md) in QEMU. Two F5 restarts with the adjusted clock, integrated IE 4.01, trial, approval, Windows MBR and both HDD menus passed. Both CDs installed and repaired the loader. FAT16, P1/P3, duplicate installs and USB updates remain open |
| Windows 98 first edition | FAT16 or FAT32 | `win98fe` | [German OEM CD on P3 FAT32](InstallerWin98FE.md) in QEMU. Three F5 restarts, trial, approval, Windows MBR and both HDD menus passed. Both CDs repaired an exact Windows MBR replacement. [NDIS required adjusted QEMU timing](InstallerWin98FE.md#ndis-on-the-third-start) from the third F5 start. FAT16 and P1/P2 remain open |
| Windows 98 SE | FAT16 or FAT32 | `win98se` | [P3 after DOS and 95](T12.md). [Wizard on P3 FAT32](InstallerWin98SE.md) in QEMU. German Setup, three F5 restarts, trial, approval and Windows MBR boot passed. Both CDs installed the menu and repaired an exact Windows MBR replacement. Both HDD menus booted to the desktop. [F10 after DOS and 95 B, then all six HDD switches](InstallerTrio.md#p3). [F5 before DOS and 95 B](InstallerTrioAlternate.md#p3-first). FAT16 and P1/P2 remain open |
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

### Ordered plans and first approval

The seven built-in profiles give six choices on P1 (FAT16) and four each
on P2 and P3 (FAT32). Each primary can occur once. A profile can repeat,
with a separate installation ID on each target.

| Targets | Calculation | Ordered plans |
| --- | --- | ---: |
| One | 6 + 4 + 4 | 14 |
| Two | 2 × (6 × 4 + 6 × 4 + 4 × 4) | 128 |
| Three | 6 × 6 × 4 × 4 | 576 |
| **Total** | | **718** |

The [host test](../tests/test_installer_sequence.py) in `make check`
compiles the [probe](../tests/installer/sequence.c) for both the wizard
and F5 when `cc` is available. It saves in slot order, applies the requested
order and compares the C writers with the Python record codecs through
first approval. It checks all four partition tables at each preview step,
including the final shared-volume view. Each restart reloads the selection
and checks its IDs and revisions. The probe simulates disk I/O and FAT
occupancy. It rejects a newly occupied target and a later entry marked
ready with a recomputed checksum.

The 14 single-entry plans have no next target. For all 704 multi-entry
plans the probe checks each F5 span request against the second selection's
original MBR boundaries. For all 576 three-entry plans it repeats the
checks on the third selection with the second primary active. Both scans
cover duplicate profiles, altered bounds,
cancellation, an occupied last sector and a changed state record at the
end of the scan. No case permits a write during the preview.

The [QEMU check](../tools/test_installer_verify.py) covers all six orders
of MS-DOS 6.22 on P1, Windows 95 OSR2 on P2 and Windows 98 SE on P3.
Each run starts with a synthetic first target at A5/B6. The test boots its
VBR, confirms the trial from the other language CD and reopens the plan
read-only after a cold start. Whole-image comparisons cover both pending
targets. Each order checks the proposed second partition. P3 → P1 → P2
also exercises **N** on the CD, including a complete P1 scan, the four
proposed MBR byte changes, cancellation, a nonzero final byte on P1 and
a changed system file on P3. QEMU checks for zero writes and no boot
transfer during these previews. After both rescue builds, the focused command is
`python3 tools/test_installer_verify.py --orders-only`. The regular installer
job includes these cases.

The [F7 switch](InstallationState.md#switching-to-the-second-target) uses
a separate two-sector writer. For each of the 704 multi-entry plans and
six alternate orders the host probe checks 513 cut positions per sector
for the journal and MBR. That gives 728,460 simulated interruptions,
including both endpoints of each sector. These are byte comparisons.
They require no OS media.

The [F7 QEMU test](../tools/test_installer_switch.py) uses a synthetic
approved P3 → P1 → P2 plan. It checks the remaining MBR bytes, confirmation,
full P1 scans, cancellation, occupied data, changed evidence, partial
writes, failed writes and failed flushes. An independent Python model
supplies the expected journal and MBR for whole-disk comparisons.
After both rescue builds, `python3 tools/test_installer_switch.py` runs the
campaign. The installer workflow runs it in a separate job.

The [F4 formatter](InstallationState.md#preparing-the-second-target)
checks the same 710 multi-entry plans with 513 cuts per write. The
242 FAT16 cases have five sectors each, the 468 FAT32 cases ten each,
including the hold and handoff receipt. This adds 3,021,570 simulated
interruptions. The [QEMU campaign](../tools/test_installer_second.py)
continues on the disk switched by F7 for P3 → P1 → P2. A second case
uses a repeated Windows 95 B profile on P2 → P3 → P1.
It compares the entire disk against an independent image, checks the
actual ATA writes and flushes, and exercises partial sectors, cold entry,
cancellation and changed evidence. With `--freedos`, an independent CD
checks the new `C:` serial and empty root after both handoffs.

The [F3 path](InstallationState.md#second-system-restarts-and-approval)
adds three ordered records per multi-entry plan. The host model checks
710 × 3 × 513 = 1,092,690 interruption positions, plus a separate
serial-change binding check. The [QEMU campaign](../tools/test_installer_follow.py)
uses disposable copies with independently encoded F7 and F4 history.
It checks both FAT widths, repeated Windows 95 B selections, approval
across languages, changes to either volume, torn records and write or
flush errors. With `--freedos` it also boots a real FreeDOS kernel on P2.
These tests do not qualify a second installation from Microsoft media.

The [third target preview](InstallationState.md#third-target-preview)
runs on the same F3 CD. The QEMU cases check P3 → P1 → P2 (FAT32 target)
and P2 → P3 → P1 (repeated Windows 95 B profile, FAT16 target). They
compare all four proposed MBR changes and the complete disk image,
including on cancellation and changes to a file or approval. A two-entry
control has no third choice. The focused command after both builds is
`python3 tools/test_installer_follow.py --case third`.

The [F1 switch to the third target](InstallationState.md#switching-to-the-third-target)
has a separate journal. The host model checks 582 orders × 2 sectors ×
513 prefix lengths = 597,132 interruption positions, including both
endpoints. The [QEMU campaign](../tools/test_installer_third.py) checks
both switch directions, interrupted journal and MBR writes, changes
during the scan, cancellation, write and flush failures, and cold
reopening. It compares the resulting disk with an independent image.
The focused command is `python3 tools/test_installer_third.py`.

The [two-system HDD menu](Installer.md#two-system-hdd-menu) adds two
switch directions to each of the 710 multi-entry plans. The host model
checks 710 × 2 × 513 = 728,460 interruption positions. The
[QEMU campaign](../tools/test_installer_pair.py) checks CD deployment,
cold HDD boots in both directions, repeated Windows 95 B entries,
interrupted switches, failed writes and flushes, and disks with changed
files or missing history. Whole-disk comparisons check the expected
bytes after each step. The optional FreeDOS case starts P2 from the HDD.

The [F9 and F10 campaigns](../tools/test_installer_final.py) cover
preparation, handoff, restarts and approval of the third installation.
The [three-entry HDD test](../tools/test_installer_trio.py) checks
publication and all six switch directions. It also checks journal and
MBR interruptions, changed evidence and failed writes and flushes.
These tests use generated disks and optional FreeDOS boots.

### Consecutive installations

Two German original-media runs for [#51](https://github.com/ixylon88/RetroBoot/issues/51)
kept each system on the same primary and changed its place in the plan.
The headings pair the HDD menu number with the CD restart key at each
position.

| Order | 1 · F5 | 2 · F3 | 3 · F10 |
| --- | --- | --- | --- |
| [P1 → P2 → P3](InstallerTrio.md) ([Deutsch](InstallerTrio.de.md)) | DOS 6.22 | 95 B OSR2.1 | 98 SE |
| [P3 → P1 → P2](InstallerTrioAlternate.md) ([Deutsch](InstallerTrioAlternate.de.md)) | 98 SE | DOS 6.22 | 95 B OSR2.1 |

The first run also checked a separate two-entry menu after P2 approval.
In the second, DOS Setup preserved the Windows 98 SE bootstrap before
Windows 95 replaced it. Both Windows installations completed their
[first-boot stamps](InstallationState.md#windows-stamp-on-the-first-guest-boot).
The earlier primaries retained their full hashes during the later setups.

Each run also covered all six HDD switch directions. The
[first menu](InstallerTrio.md#common-hdd-menu) opened on P3 and the
[second](InstallerTrioAlternate.md#common-hdd-menu) on P2. In both runs,
**Enter** started the active system without rewriting the MBR or journal.
Each confirmed switch used seven menu sector writes. These two measured
orders are a subset of the [718 host plans](#ordered-plans-and-first-approval).

The host test also covers the six orders with P1 and P2 exchanged on a
FAT32/FAT16/FAT32 disk. In that layout DOS uses P2. Windows for Workgroups
3.11 can be checked later inside DOS without allocating another boot entry.
These six cases are outside the 718 reference plans.

## Shared data and installation identity

L1 and L3 hold shared data. L2 holds management records. Writing files
on a shared volume leaves all installation IDs and revisions alone.
The [restart checks](../tools/test_installer_restart.py) preserve synthetic
data on both volumes and reject a changed L3 partition type or L1 length
before writing. The layout also binds each starting address. Only expected
visibility transitions are permitted.

A format inside unchanged partition boundaries can leave the partition
table intact. Layout checks alone cannot establish volume continuity.
The [read-only observer](InstallerChanges.md#shared-data) can compare L1
and L3 with separately supplied prior headers. Existing L2 records lack that
baseline. A replacement still requires explicit confirmation. An unexpected
layout must never trigger automatic table repair or installation reassignment.
These tests simulate sector changes. Windows XP installation, conversion
and startup remain untested.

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
   report. Open cells, repeated original installations and other orders
   remain tracked by #51 and #54.
5. **CI responsibilities.** [Workflow ownership](CI.md) separates disk
   layouts and setup from filesystem, boot, recovery and host checks. Keep
   the original-media evidence outside automated fixture results.
