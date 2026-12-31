# Identifying Windows 3.0 through Me

[Deutsch](WindowsIdentification.de.md) · [Installer coverage](InstallerCompatibility.md) · [File measurements](Windows3Files.csv)

**A kernel version alone cannot identify the edition.** The German Windows 3.11
and Windows for Workgroups 3.11 installations even share a byte-identical
`KRNL386.EXE`. The same applies to the two German 3.1 installations.

Record the source medium, the installed files, the running system's answers
and any updates separately. A matching set identifies a **reference state**.
Unknown or conflicting evidence stays visible as such. For a future
[rescan][rescan], a version mismatch alone is insufficient grounds to change
a boot profile, installation ID or revision.

## Windows 3.x on the DOS CD

**29 December 2026.** All eight directories passed Setup, an HDD-only cold
start into Program Manager in 386 enhanced mode and exit back to MS-DOS 6.22.
`WINVER` ran once at the DOS prompt and again via **File → Run** in Windows.
The About column records Program Manager's **Help → About** dialog. WfW
means Windows for Workgroups. The final column is the low word returned
by the same [Win16 test program](Win16VersionProbe.md) in eight separate boots.

| CD directory | Edition | Language | DOS `WINVER` | About | Windows `WINVER` | `GetVersion` |
| --- | --- | --- | --- | --- | --- | --- |
| `WIN30` | Windows 3.0 | DE | 3.00 | 3.0 | 3.00 | `0x0003` |
| `WIN30A` | Windows 3.0a | DE | 3.00a | 3.00a | 3.00a | `0x0003` |
| `WIN31` | Windows 3.1 | DE | 3.10 | 3.1 | 3.10 | `0x0A03` |
| `WIN311` | Windows 3.11 | DE | 3.10 | 3.11 | 3.10 | `0x0A03` |
| `WFW31DA` | WfW 3.1 | DE | 3.10 | 3.1 | 3.10 | `0x0A03` |
| `WFW31E` | WfW 3.1 | EN | 3.10 | 3.1 | 3.10 | `0x0A03` |
| `WFW311D` | WfW 3.11 | DE | 3.11 | 3.11 | 3.10 | `0x0A03` |
| `WFW311E` | WfW 3.11 | EN | 3.11 | 3.11 | 3.10 | `0x0A03` |

- **3.0 vs 3.0a.** The update list in `WIN30A\SETUP.INF` explicitly names
  3.00 → 3.00a above `[win.upd.drivers]`. Of 252 shared filenames, 224
  matched byte for byte and 28 differed, including `DOSX.EXE` and both
  protected-mode kernels. Neither directory contains `MMSYSTEM`, `MPLAYER`
  or `MCI*` files. The evidence supports the [maintenance release][update].
  [Multimedia Extensions][mme] were a separate variant based on 3.0a.
- **German WfW 3.1.** The plain German directory is `WIN31` on this CD.
  `WFW31DA` detected the existing `C:\WINDOWS` on a clone of that
  installation and upgraded it in place. The English `WFW31E` installed
  directly on DOS. Both About dialogs named Windows for Workgroups.
- **3.1 vs 3.11.** All six 3.1x systems returned `0x0A03` (major 3, minor
  10). [Microsoft KB113998][kb113998] describes the compatibility decision.
  On plain German 3.11 even the Setup screens and logo say 3.1. The
  [3.11](InstallerWin311.md) and [WfW 3.11](InstallerWfw311.md) reports
  also cover standard mode and file access respectively.

### Comparing an installed directory

These are fixed **file** versions from the NE version resources. A dash
means no such resource was found. The [CSV](Windows3Files.csv) includes
the paths, lengths, file and product versions and full SHA-256 values for
five files per installation, including `GDI.EXE`.

| Source | Kernel bytes | `KRNL386.EXE` | `USER.EXE` | `WINVER.EXE` | `PROGMAN.EXE` |
| --- | ---: | --- | --- | --- | --- |
| `WIN30` | 60480 | — | — | — | — |
| `WIN30A` | 60512 | — | — | — | — |
| `WIN31` | 75634 | — | `3.10.0.103` | `3.10.0.103` | `3.10.0.103` |
| `WIN311` | 76848 | `3.11.0.300` | `3.11.0.2` | `3.10.0.103` | `3.10.0.103` |
| `WFW31DA` | 75634 | — | `3.10.2.102` | `3.10.2.102` | `3.10.0.103` |
| `WFW31E` | 75490 | — | `3.10.2.102` | `3.10.2.102` | `3.10.0.103` |
| `WFW311D` | 76848 | `3.11.0.300` | `3.11.0.300` | `3.11.0.300` | `3.10.0.103` |
| `WFW311E` | 76400 | `3.11.0.300` | `3.11.0.300` | `3.11.0.300` | `3.10.0.103` |

1. Locate the active Windows directory. Compare `SYSTEM\KRNL386.EXE` and
   `WINVER.EXE` with the **same row's** reference files. Their paired
   SHA-256 values distinguish all eight samples. The kernel alone gives
   six distinct hashes. `WINVER.EXE` alone gives seven.
2. Check `SYSTEM\USER.EXE` and the product name in About. `USER.EXE`
   happened to give eight different hashes here. A replacement or another
   language can break that match. All four German 3.1x installations have
   identical `PROGMAN.EXE` bytes despite the different About dialogs.
3. For WfW, check `SYSTEM\WFWSETUP.CPL` and `WFWNET.DRV` (3.1) or
   `SYSTEM\WFWSETUP.DLL` (3.11) as supporting evidence. Both WfW 3.11
   installations had an empty `network.drv` entry with networking disabled.
   A missing network driver does not exclude WfW.

[A short Python example](Win16VersionProbe.md#comparing-files-without-starting-windows)
compares the five files on a host without starting Windows.

## Windows 95, 98 and Me

`VER` ran in a Windows DOS box. The next column records System
Properties. File versions retain all four numeric fields and display
strings keep their original suffixes.

| Release | `VER` | System Properties | `KERNEL32.DLL` | Additional observation |
| --- | --- | --- | --- | --- |
| [95 RTM](InstallerWin95RTM.md) | `4.00.950` | `4.00.950` | `4.0.0.950` | `SHELL32.DLL` `4.0.0.950` |
| [95 A / OSR1](InstallerWin95A.md) | `4.00.950` | `4.00.950a` | `4.0.0.950` | `SHELL32.DLL` `4.0.0.951` |
| [95 B / OSR2.0](InstallerWin95B20.md) | `4.00.1111` | `4.00.950 B` | `4.0.0.1111` | `RMM.PDR` `4.0.0.950` (13229 B) |
| [95 B / OSR2.1](InstallerWin95B.md) | `4.00.1111` | `4.00.950 B` | `4.0.0.1111` | `RMM.PDR` `4.0.0.1112` (13294 B) |
| [95 C / OSR2.5][c] | `4.00.1111` | `4.00.950 C` | `4.0.0.1111` | `SHELL32.DLL` `4.72.2106.4` (IE 4.01) |
| [98 FE](InstallerWin98FE.md) | `4.10.1998` | `4.10.1998` | `4.10.0.1998` | `USER.EXE` `4.10.0.1998` |
| [98 SE](InstallerWin98SE.md) | `4.10.2222` | `4.10.2222 A` | `4.10.0.2222` | `USER.EXE` `4.10.0.2222` |
| [Me on P3](InstallerWinME.md) | `4.90.3000` | `4.90.3000` | `4.90.0.3000` | Win16 `GetVersion` reported 3.95, Win32 reported 4.90 |

- **RTM and A.** The OSR1 shell's product version stayed at `4.0.0.950`.
  Its file version changed. A suffix alone cannot establish OEM provenance
  after updates. [KB158238][kb158238] also lists 950A for retail SP1.
- **B and C.** All three base installations had `VersionNumber=4.00.1111`
  under `HKLM\Software\Microsoft\Windows\CurrentVersion`. The suffix in
  `SubVersionNumber` was a space followed by `B` or `C`. The C suffix
  preceded the first Windows start. The [two B installations](InstallerWin95B20.md)
  differed in 628 bytes of their equally long `IO.SYS` and in `RMM.PDR`.
  These differences identify the tested baselines. On [C][c], IE setup
  replaced the 13294-byte `RMM.PDR` with a 13290-byte file carrying the
  same version. The shell can change independently of the OS edition.
- **98 and Me.** The tested FE and SE builds differ in both core files.
  [KB158238][kb158238] lists `4.90.3000` for Me. CD 1 supplied the measured
  versions in `WIN9X\WIN_12.CAB` (KERNEL32), `WIN_16.CAB` (KRNL386) and
  `WIN_17.CAB` (USER). The 75490-byte `KRNL386.EXE` from `MINI.CAB` matches
  English WfW 3.1 exactly. The Me payload in `WIN_16.CAB` has 127427 bytes.
  The system directory contained that exact file after copying.
  [Me Setup](InstallerWinME.md) wrote `VersionNumber=4.90.3000` before
  the first restart, even in a run that stopped at the product key prompt.
  The completed installation reached the desktop on direct HDD boot.
  In the [same session](InstallerWinME.md#registry-and-runtime-measurements)
  Win16 returned `0x5F03`, Win32 returned `0xC0005A04` and the low
  word of the Win32 `GetVersionExA` build field was `0x0BB8` (3000).

### Mixed file versions on one installation

The [three-system run](InstallerTrio.md) provides a cross-check on two
completed German installations. The table shows the **file version**
from `VS_FIXEDFILEINFO` in each installed file. Paths are relative to
`C:\WINDOWS\SYSTEM` on the respective primary. P2 had no USB supplement.

| File | P2 · 95 B OSR2.1 | P3 · 98 SE |
| --- | --- | --- |
| `KERNEL32.DLL` | `4.0.0.1111` | `4.10.0.2222` |
| `KRNL386.EXE` | `4.0.0.1111` | `4.10.0.1998` |
| `USER.EXE` | `4.0.0.950` | `4.10.0.2222` |
| `SHELL32.DLL` | `4.0.0.1111` | `4.72.3612.1700` |
| `IOSUBSYS\RMM.PDR` | `4.0.0.1112` | `4.10.0.1998` |

- On **95 B**, `USER.EXE` still reports 950. Even two fields in one file
  disagree. The 13294-byte `RMM.PDR` has file version `4.0.0.1112` and
  product version `4.0.0.1111`. The 950 alone cannot identify RTM.
- On **98 SE**, `KRNL386.EXE` and the 13242-byte `RMM.PDR` still report
  1998. `VER`, `KERNEL32.DLL` and `USER.EXE` agree on build 2222.
  A 1998 component alone cannot identify the first edition.

The other four files on P2 and all five on P3 have matching file and
product versions within each file. A useful inventory records the path,
both version fields and the observed OS version separately. Setup can
also change `MSDOS.SYS` temporarily. The [observed `DoubleBuffer` change](InstallerTrio.md#p3)
was gone after the next restart on the same release.

On both volumes, `SYSTEM\VMM32.VXD` was a W4 container (710253 bytes on
P2 and 936653 on P3). Neither volume had a standalone `VMM.VXD` in
`SYSTEM` or `SYSTEM\VMM32`. No version for an individual VMM module was
inferred from the container size or the other five files.

### When VMM32.VXD changes

In the [second three-system run](InstallerTrioAlternate.md), the first
Windows boot changed the container signature and size. The signature
below is the pair of bytes at the file offset stored in the DOS header
at `0x3C`. The W4 file retained its entire SHA-256 through approval.

| Volume | At first restart review | After first Windows boot |
| --- | --- | --- |
| 95 B, P2 | W3, 411132 bytes | W4, 710253 bytes |
| 98 SE, P3 | W3, 475084 bytes | W4, 936653 bytes |

A comparison of container hashes needs the Setup stage as well as the
release. This transition occurred without installing a USB supplement.

### Why the hash of USER.EXE can differ

In the [second run](InstallerTrioAlternate.md), the `SYSTEM\USER.EXE`
hash on each Windows volume differed from the corresponding hash in the
[first run](InstallerTrio.md#versions-on-the-installed-volumes). The other
four files matched on each volume.
Both version fields in each copy of `USER.EXE` stayed at the values above.

Comparing the installed files with fresh extractions from the German CDs
isolated every difference to three fields. The original placeholders were
identical across both CDs. Offsets below are zero-based **file offsets**
for these specific binaries. Counts compare the installed file to its CD.

| Field | Bytes examined | 95 B offset | Bytes changed | 98 SE offset | Bytes changed |
| --- | ---: | --- | ---: | --- | ---: |
| Name | 30 | `0x0006C64C` | 11 | `0x0008388C` | 11 |
| Organization | 30 | `0x0006C66B` | 19 | `0x000838AB` | 19 |
| Product ID | 23 | `0x0006C734` | 20 | `0x00083975` | 23 |
| Total changed | | | **50** | | **53** |

- **95 B** (`WIN95_04.CAB` and `WIN95_05.CAB`, 521344 bytes). By the first F10 review
  the file already contained the nine-byte test name, a blank organization and an
  OEM-format product ID.
- **98 SE** (`WIN98_44.CAB` and `WIN98_45.CAB`, 550567 bytes). The fields contained spaces
  at the first F5 review. By the next review only nine bytes had changed,
  all in the name. The other two fields still contained spaces at approval.

Comparing **two installations** is a different test. Changing just the
capitalization of the name in an in-memory copy reproduced the earlier
SHA-256 for each release. A hash mismatch alone cannot establish that an
update was installed. An inventory can report the versions and offset
ranges without disclosing names, product IDs or installed executables.

### Which USB version does VMM report?

The German OSR2.1 `OTHER\USB\USBSUPP.EXE` and the one under
`OTHER\UPDATES\USB` on [OSR2.5][c] matched byte for byte. The latter CD also
contains `USBUPD2.EXE`. These are **package contents**. Neither optional
update was installed in these tests.

| Evidence | `USBSUPP.EXE` → `WDMUSB.EXE` | `USBUPD2.EXE` |
| --- | --- | --- |
| `VMM.VXD` | `4.3.0.1212` | `4.3.0.1216` |
| `USBD.SYS` | `4.3.0.1214` | `4.3.0.1214` |
| `USBHUB.SYS` | `4.3.0.1214` | `4.3.0.1215` |
| `VersionNumber` assignment | `4.03.1214` in `DETROIT.INF` | None in `PATCH.INF` |

The first package supplies `KERNEL32.DLL` and `NTKERN.VXD` at `4.3.0.1212`.
Its install section selects `DetroitVersion_add.reg`. The registry value
ending in **1214** coexists with a VMM payload ending in **1212**.
**1216** refers to the later VMM payload. There is no single VMM number
that identifies every OSR2.x state.

On the approved OSR2.1 disk without the supplement, `SYSTEM\VMM32.VXD`
was a 710253-byte W4 container. No separate `SYSTEM\VMM.VXD`,
`SYSTEM\VMM32\VMM.VXD` or `SYSTEM\VMM32\NTKERN.VXD` was present.
[KB158238][kb158238] recommends checking the installed **USB Supplement
to OSR2** entry and `NTKERN.VXD`. [KB181661][kb181661] lists package
files. A timestamp or the mere presence of an installer on a CD cannot
establish an installed driver version.

## Reproducing the Windows 3.x tests

- QEMU 10.0.13, TCG, `pc-i440fx-8.2`, 486, 16 MiB, VGA, no NIC, one
  [8 GB reference disk](../profiles/rb-8g-chs255.json) with logical CHS
  973/255/63. Each test started from a copy of the approved
  [DOS installation on P1 FAT16](InstallerDos622.md#hdd-startup).
  The WfW upgrade used the installed German 3.1 copy.
- Each source directory was staged on FAT16 offline and verified byte for
  byte against the custom DOS CD. Setup ran from `C:\<directory>` without
  the CD. No printer or network adapter was installed. Both WfW 3.1 starts
  reported the unavailable network and continued to the desktop after
  acknowledgement. Networking and other partition slots remain untested.
- After `SMARTDRV /C` and shutdown, both the Setup and desktop disks had
  unchanged LBAs 0–63, including the MBR and P1 boot sector. Both FAT
  copies agreed. `IO.SYS`, `MSDOS.SYS` and `COMMAND.COM` matched the DOS
  baseline. The five measured Windows files per case matched before and
  after the desktop boot. The 24 IDE write traces (Setup, desktop, probe)
  stayed within P1, from LBA 66 through 170722 across all runs.
- Custom DOS CD, 67262464 bytes, SHA-256
  `2a547f04a010dbe017c1206e40ec22a5d6dbb2d57477288af4d8674b4fbba134`.

[c]: https://github.com/ixylon88/RetroBoot/blob/ec6588ad965ba666163afa037b0f00662e5928af/docs/InstallerWin95C.md
[kb113998]: https://www.betaarchive.com/wiki/index.php/Microsoft_KB_Archive/113998
[kb158238]: https://www.betaarchive.com/wiki/index.php/Microsoft_KB_Archive/158238
[kb181661]: https://jeffpar.github.io/kbarchive/kb/181/Q181661/
[update]: https://bitsavers.trailing-edge.com/pdf/microsoft/windows_3.1/Livingston_-_Windows_3.1_Secrets_1992.pdf#page=187
[mme]: https://github.com/joncampbell123/dosbox-x/wiki/Guide:Installing-Windows-3.0
[rescan]: https://github.com/ixylon88/RetroBoot/issues/152
