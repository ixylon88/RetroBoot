# Windows Me on P3

[Deutsch](InstallerWinME.de.md) · [Identification matrix](WindowsIdentification.md) · [Installer coverage](InstallerCompatibility.md)

**29 December 2026.** The [supplied Me profile](../profiles/os/winme.json)
uses key **7** and code 7. The [qualification run](#built-in-profile)
used a fresh P3 and the same German CD as the earlier version study.
The two tests have separate disks and installation records.

## Private profile experiment

The first run used a [private profile](InstallerProfiles.md#saved-identities-and-compatibility)
to measure Setup and version signals. It predates the built-in profile.

### Reference disk and profile

QEMU 10.0.13 used TCG, `pc-i440fx-8.2`, SeaBIOS, standard VGA, an IDE
disk and no network adapter. The wizard ran with a 486 and 16 MiB.
Windows ran with a Pentium II and 64 MiB. On the [8 GB reference
layout](../profiles/rb-8g-chs255.json), P3 spans LBAs 6,297,480 through
10,474,379 inclusive. It uses FAT32, type `0x0B` and 4 KiB clusters.
P1, P2 and the three logical drives were hidden during Setup.

The following commands refer to revision `0804422`, whose editor
created version 4 catalogs. The current editor reserves `winme` in
new catalogs. In this experiment **3**, **7** selected the private copy.

```sh
python3 tools/profile_editor.py init
python3 tools/profile_editor.py copy win98se winme --code 490 --title "Windows Me"
python3 tools/profile_editor.py set winme --allow 32 --prefer 32
python3 tools/build_profile_kit.py --file build/PROFILES.JSN
```

The stored identity was `win98se/winme` with profile code 490. The
display name was `Windows Me`. The private code identifies a choice in
this catalog. It does not derive from a detected kernel version.

#### Comparing the disk before Setup

The wizard and an independent reconstruction of the expected sectors
ran in parallel. The reconstruction used the saved `base/id` spelling.
Windows Setup started from a copy of that reconstructed handoff disk.
The wizard disk and the reconstructed disk agreed at all 8,000,000,000
byte positions after each of the following steps. Counts include
repeated reads and writes. The comparison used logical disk contents.

| Wizard step | Language | Sectors read | Write commands |
| --- | --- | ---: | ---: |
| Save draft and plan | DE | 8,456,948 | 2 |
| Prepare P3 | DE | 8,662,675 | 13 |
| Hand off to the installation CD | EN | 4,230,705 | 1 |

### CD Setup

CD 1 had 392,679,424 bytes and SHA-256
`358fd40c7e3c14a2a5fca0ac4d66d2cf2a76624315debe62ca13f84c4df22937`.

**2 → 1** started Setup from the CD. Text Setup reported files from
another operating system and preselected **Dateien entfernen** even on
the empty volume, as in the [Windows 98 test](InstallerWin98FE.md#starting-setup).
**F3** twice returned to `D:\WIN9X`. There were no disk writes up to
this point. The following commands checked the target and started Setup
from that directory.

```dos
DIR C:
DIR SETUP.EXE
SETUP /IE
```

The root was empty, with serial `5222-5EB9` and 2,134,372,352 bytes free.
Setup ran ScanDisk, then the graphical wizard. The selected options were
`C:\WINDOWS`, Standard, standard components and Germany. No deletion,
partitioning or formatting prompt was accepted.

### First restart boundary

QEMU stopped on the requested reset. The IDE trace contained 914,383
write commands. Ten fell outside P3. The same sequence of five writes ran
twice. Each sequence started at LBA 0, continued through the EBRs at
LBAs 10,474,380, 11,518,605 and 11,647,125 and ended at LBA 0.

Comparison with the handoff disk found 859,434 changed sectors. Only
**LBA 0** differed outside P3. All three EBRs matched. The MBR differed
at 348 byte positions, all before offset 440. The disk ID, reserved
bytes, partition entries and signature were intact. Bytes 218–223 still
read `00 00 00 00 00 00`.

| Sector after copying | SHA-256 over 512 bytes |
| --- | --- |
| MBR | `8d78d132c9e11f06b025dbe9e7de89d0286f3315e4049632aa6bafaae4626413` |
| P3 boot sector | `b963d661282d195d817ac7964e7c18d6bada10a36b007afa0974e4443640ee13` |

The MBR matches the post-copy values from both [98 FE](InstallerWin98FE.md#sha-256)
and [98 SE](InstallerWin98SE.md#sha-256). Their documented P3 boot
sector has a different hash, even though all three read `MSWIN4.1`.
The MBR alone cannot identify any of these three releases.

On P3 the reserved sectors that changed were 0, 1, 2, 6, 7 and 8.
BPB bytes 11–64 and the serial survived. The two FATs agreed. Both
boot sector copies and both continuation sectors matched. The two
FSInfo sectors had different free-space hints.

### Comparing CD and installed files

These four files in `WIN9X` had fixed file and product versions
`4.90.0.3000`, both in the cabinets and on disk before the first
restart. Paths on disk are relative to `C:\WINDOWS`.

| Source | Installed path | Bytes | SHA-256 of the decompressed CD file |
| --- | --- | ---: | --- |
| `WIN_12.CAB` | `SYSTEM\KERNEL32.DLL` | 552960 | `7d713a0624699420d1b4ba3d4e952f1efd3d1a13447708b25b1f51627ba4d8c9` |
| `WIN_16.CAB` | `SYSTEM\KRNL386.EXE` | 127427 | `415f1694ff6ea0644d2ca00b80c0492d387ca17d1edb6e048c9858b448018e96` |
| `WIN_17.CAB` | `SYSTEM\USER.EXE` | 558447 | `d67c3c28941e2fb1897220be0f3ad89b485c52a3834c31c3de573b1af7c28be9` |
| `WIN_17.CAB` | `WINVER.EXE` | 3747 | `67355f55fe15e5d123baf13074916593f704ffbe3f5840426b739335d2c4fe50` |

Both kernels and `WINVER.EXE` matched their source files byte for byte.
`USER.EXE` differed at 53 positions in three strings (IDs 514, 515 and
518) in NE string table 33. The version resource was unchanged. This
is a concrete case where an exact hash of the source file would miss
an installed file from the same CD.

Another `KRNL386.EXE` in `MINI.CAB` matched the 75,490-byte file from
[English WfW 3.1](WindowsIdentification.md#comparing-an-installed-directory).
The installed kernel came from `WIN_16.CAB`. A recursive search by
filename alone can select the wrong kernel even on a single CD.

### First F5 restart

The German installer CD showed `P3  Windows Me  FAT32`, VBR LBA
`0x00601788` and disk ID `0x52424931`. F5 advanced `RBSTATE.B` on
L2 at LBA 11,518,965 from generation 4 to 6. The trace reached
`RB INSTALLER RESTART BOOT`. CD 1 replaced the installer CD one
second later. Windows updated its configuration files, initialized the
driver database and ran Plug and Play detection.

An initial attempt stopped at product key entry. Two complete comparisons
with unchanged I/O counters confirmed the copy of the idle disk. This
provided a control before the wizard completed. The three registry values
below and the W4 container were already present at that point.

A fresh copy of the disk from before the first restart went through
the same German F5 handoff. Setup accepted a matching product key,
completed the wizard and requested a second restart. The right column
records this second restart boundary.

| Observation | Before the first restart | After the first F5 |
| --- | --- | --- |
| MBR bytes 218–223 | `00 00 00 00 00 00` | `00 00 80 05 29 01` |
| `SYSTEM\VMM32.VXD` | W3, 464878 bytes | W4, 1044620 bytes |
| `SYSTEM\VMM32\NTKERN.VXD` | `4.90.0.3000`, 203994 bytes | No separate file |
| Standalone `VMM.VXD` in `SYSTEM` or `SYSTEM\VMM32` | Absent | Absent |

Of the 31,724 IDE write commands after the reset, only two were outside
P3. The first changed `RBSTATE.B`. Command 7,934 wrote LBA 0. Of 10,890
sectors that differed from the previous checkpoint, these were the only
two outside P3. Only offsets 220–223 changed in the MBR. They match
the [drive and clock pattern](InstallerWin98SE.md#when-the-clock-appeared).
The VBR, both kernels and `WINVER.EXE` matched the post-copy state.
In `USER.EXE` another 32 bytes changed in strings 514 and 518. The file
version stayed the same. A hash of this file can therefore depend on
the stage of Setup.

### Second F5 restart

The English RetroBoot CD showed generation 6. The Windows CD replaced
it again after the P3 handoff. The private profile did not trigger the
[floppy emulation release](InstallerWin98SE.md#why-the-second-cd-boot-stalled)
for the built-in Windows 98 profiles. Setup completed the Start menu
shortcuts, updated system settings and requested another restart.

All 199,781 IDE write commands stayed within P3. The full disk
comparison found 68,711 changed sectors, all on P3. The MBR and P3
boot sector stayed unchanged. Both kernels, `USER.EXE`, `WINVER.EXE`
and the W4 container matched their first F5 state byte for byte.

### Third F5 restart and HDD boots

The German RetroBoot CD still showed generation 6. CD 1 replaced it
after handoff. Windows reached the desktop. System Properties reported
`Microsoft Windows Me` and `4.90.3000`. A DOS box returned
`Windows Millennium [Version 4.90.3000]` for `VER`. The volume serial
from `VOL` matched the prepared P3.

After a normal shutdown, two separate copies booted directly from the
hard disk with no CD inserted. The first copy was unchanged at startup.
Its desktop, `VER` and `VOL` reproduced the previous observations. The
second copy had two test programs added to `C:\` while powered off.
Each row compares a run with its own starting disk, excluding the offline
addition of the probes.

| Run through normal shutdown | IDE write commands | Changed sectors | Writes or differences outside P3 |
| --- | ---: | ---: | ---: |
| Third F5 | 49,823 | 37,332 | 0 |
| HDD only | 2,354 | 254 | 0 |
| HDD with probes | 2,586 | 484 | 0 |

All three runs preserved the post-F5 MBR and P3 boot sector. The final
MBR SHA-256 was `d53a0c69b140a06daee03dcf731b410143072b01d998eab0f0affe1ac9318115`.

### Registry and runtime measurements


A read-only check followed the key hierarchy in `WINDOWS\SYSTEM.DAT`
to `HKLM\Software\Microsoft\Windows\CurrentVersion` after copying and
after each of the three F5 restarts,
using the [CREG format description](https://github.com/libyal/libcreg/blob/main/documentation/Windows%209x%20Registry%20File%20%28CREG%29%20format.asciidoc).
All three string values were already present before F5 and stayed the same.

| Value | Observed data |
| --- | --- |
| `Version` | `Windows Millennium Edition` |
| `VersionNumber` | `4.90.3000` |
| `SubVersionNumber` | One space, byte `20` |

The [two probes](Win16VersionProbe.md#windows-me-cross-check) ran
in the same desktop session. The 32-bit program also read the three
registry strings above through the Windows API.

| Interface | Raw result | Interpretation |
| --- | --- | --- |
| Win16 `GetVersion`, AX, two launches | `0x5F03` | 3.95 |
| Win32 `GetVersion`, EAX | `0xC0005A04` | 4.90 from the low word |
| Win32 `GetVersionExA` | Major 4, minor 90, build `0x045A0BB8`, platform 1 | Build 3000 from `0x0BB8` |

For `GetVersion` the low byte gives the major version and the next
byte gives the minor version. Here `0x5F` is decimal 95 and `0x5A`
is decimal 90. The Win16 result alone would misidentify this system.
The [matrix](WindowsIdentification.md#windows-95-98-and-me) keeps the
runtime readings separate from the installed file versions.

### Limits of this experiment

On the third F5 boot, Device Manager reported code 24 for Plug and Play
BIOS and a warning on the display adapter. My Computer showed no CD-ROM
drive. The cause was not isolated. The direct boots exercised the
Windows MBR with P3 active. The private profile stopped there. The second run below
uses the built-in profile for trial, approval and F6.

## Built-in profile

### Selection and handoff

The second run used the same reference layout, emulated hardware and
CD 1 as the [private experiment](#private-profile-experiment). The
[version 5 catalog](InstallerProfiles.md#file-format) supplied
`winme` directly. No private profile was loaded. The German wizard
refused **1**, **7** on FAT16. **3**, **7** selected P3 on FAT32.
The plan contained one installation with ID 1, revision 1 and profile
code 7. Restricting this profile to FAT32 describes the tested scope.

The wizard wrote two sectors for the draft and plan, 13 for preparation
and one for handoff. The read counts matched the first run. At each
boundary the entire 8 GB disk matched an independent reconstruction
using the new identity. The backup remained unchanged. Setup started
on a copy of the reconstructed handoff disk.

**2 → 1**, then **F3** twice again returned to `D:\WIN9X` without
writing to disk. The target checks and `SETUP /IE` followed the
[same procedure](#cd-setup). Setup wrote LBA 0 four times and each
EBR twice. Only LBA 0 changed outside P3. The post-copy MBR and P3
boot sector matched the [first run](#first-restart-boundary) exactly.

### Setup restarts

On the first **F5** restart, the first write advanced `RBSTATE.B`
from generation 4 to 6. Write 7,934 again changed only MBR bytes
220–223. Bytes 218–223 now read `00 00 80 57 08 14`. The time differed
from the private experiment. The fixed bootstrap bytes matched the
[Windows 98 and Me check](../core/installer_mbr.c). This check can
confirm a compatible bootstrap for an already selected profile. It
cannot distinguish Windows Me from the two Windows 98 editions.

The English CD handled the second **F5** restart. All 181,056 IDE
write commands stayed on P3. Setup removed exactly the line
`DoubleBuffer=2` and its CRLF from `MSDOS.SYS`. Its size fell from
1,676 to 1,660 bytes. The MBR and P3 boot sector stayed identical,
but the independently calculated trial code changed from `0x19D6981A`
to `0x360A6BCE`. The first value also matched the German preview
before this restart. F6 blocked at that point with zero writes.

The third **F5** restart from the German CD reached the desktop. On
each restart the debug log confirmed release of the emulated floppy
before the boot transfer. The drive then switched to Windows Me CD 1.
The DOS prompt reported `Windows Millennium [Version 4.90.3000]` and
volume serial `5222-5EB9` for C:. A new file provided a check on
subsequent boots.

```dos
CD \WINDOWS
ECHO retroboot p3 me>RBME.TXT
TYPE RBME.TXT
```

### Trial and approval

The German preview and the English **F5**, **V** trial agreed on
`0x360A6BCE`. The English CD remained in the drive for this boot.
The trial wrote generation 7 to `RBSTATE.A` and reached the desktop.
After shutdown, the earlier code, a one-digit change to the current
code and cancellation at the consent prompt each left the disk
untouched. F6 still refused installation without writing.

Approval from the German CD changed only `RBCFG.A` and `RBSTATE.B`
(generation 8). The full disk matched a separate calculation of the
two records. A cold start from the English CD confirmed approval
without writing.

### HDD installation and repair

Each language started with its own copy of the approved disk. The
following F6 checks passed on both CDs.

- Changes at offsets 0, 217, 219, 220, 224 and 439, a missing stamp,
  invalid BCD and out-of-range hours, minutes or seconds blocked
  installation with zero writes. Times `00 00 00` and `59 59 23`
  (seconds, minutes, hours) reached review. A change to another
  valid time between review and confirmation stopped installation
  before the first write.
- F6 saved the complete Windows MBR in L2 first and wrote LBA 0 last.
  All 77 writes matched the expected order and the full disk matched
  the reconstructed result. Bytes 440–511 stayed intact. Repeating F6
  on the installed disk was read-only.
- Separate copies simulated a restored Windows MBR and an interrupted
  switch after 119 bytes. Each repair wrote only LBA 0 and restored
  the exact installed disk. A different valid Windows timestamp, an
  empty bootstrap or an altered saved MBR blocked repair without writes.

### Boot result and limits

Both HDD menus showed **P3 · Windows Me · FAT32** at LBA `0x00601788`.
**Enter** started the desktop with no CD inserted. A separate copy
taken after the third Setup restart booted directly through the
Windows MBR. All three boots reproduced the version, C: volume serial
and contents of `C:\WINDOWS\RBME.TXT`. All guest writes stayed on P3.

Both FAT copies agreed and the volume was clean after shutdown. The
following ten files matched the state after the third restart byte
for byte through trial, approval, F6 and the menu boots, as well as on
the direct-boot copy.

- Root directory — `IO.SYS`, `MSDOS.SYS`, `COMMAND.COM`
- `WINDOWS` — `WIN.COM`, `WINVER.EXE`, `RBME.TXT`
- `WINDOWS\SYSTEM` — `KRNL386.EXE`, `KERNEL32.DLL`, `USER.EXE`, `VMM32.VXD`

**Scope.** This qualifies the single-target boot path on P3 FAT32 in
QEMU. On both the third F5 start and the direct Windows MBR boot,
Device Manager showed code 24 for Plug and Play BIOS and code 23 for
standard VGA. My Computer listed no CD-ROM drive. These observations
precede F6. QEMU also reported a missing `kvmvapic.bin` under TCG.
The cause of the device warnings remains open. Other targets, multiple
successive installations and physical hardware need separate tests.

### Writes and disk comparisons

Each row compares the whole disk with its own starting point. The IDE
column counts repeat commands. The last column lists only sectors that
ended up different outside P3. Each menu boot used its own copy after
F6. The Windows MBR boot used a separate copy.

| Session | IDE write commands | Changed sectors | Of these, outside P3 |
| --- | ---: | ---: | --- |
| CD Setup | 914,279 | 859,354 | MBR |
| F5 #1 · DE | 30,784 | 10,844 | MBR, `RBSTATE.B` |
| F5 #2 · EN | 181,056 | 68,279 | – |
| F5 #3 · DE and marker file | 43,400 | 31,166 | – |
| Trial · EN | 2,254 | 257 | `RBSTATE.A` |
| Approval · DE | 2 | 2 | `RBCFG.A`, `RBSTATE.B` |
| Windows MBR | 2,996 | 606 | – |
| F6 · DE | 77 | 77 | L2 and MBR |
| F6 · EN | 77 | 77 | L2 and MBR |
| HDD menu · DE | 2,211 | 103 | – |
| HDD menu · EN | 2,370 | 104 | – |

### Checksums

P1, P2, L1 and L3 had the same hashes at handoff, after approval and
after both HDD menu boots. Each MBR hash covers the full 512 bytes.

| Region | SHA-256 |
| --- | --- |
| P1 | `8274dfceb620fbf219a21ab0048d337d15289bde695db85791ae1c73afd15164` |
| P2 | `11a2a413f83f8a1331f691fcd1e7dfdc1a711eca0774a771a42db93521fc4b23` |
| L1 | `2a80b36faeef7ab375bc06ea9b526d0ffd2d5bc96ab94fc822bfc20dd84c94f4` |
| L3 | `9ac245ddadae15642d85bc398858ad1e993f3f0cd3794b1d168ef340d1fc1812` |
| P3 at handoff | `2a34c321e784d80c3dd271c2c7db00d410924c4a5b101e1228072323bbea7b6a` |
| L2 at handoff | `cc8676be91361d2e596a20e97857597bcb6d5b3532ef260adcc859ee606cc884` |
| P3 after approval | `2426c55635e89ab0bb9e58744e3fb51a0414e7a6c54c9f89b97da197f40f3cd2` |
| L2 after approval | `ef15da5c08b8129b287829d2e4f8ff5953ca74cf7155ce5a38d372d635bc5e57` |
| Windows MBR from first F5 | `6da3c6785d900d51950dfb83493f0d54583dfc8687d4b87a26e2cfe8bd38e7e7` |
| P3 boot sector from end of CD copy | `b963d661282d195d817ac7964e7c18d6bada10a36b007afa0974e4443640ee13` |
| MBR after F6 · DE | `64e3c6a32a5144d2f0b5cbbbc558a80b359fc4c812b4d796412dfb56e2a5e9a4` |
| MBR after F6 · EN | `64e3c6a32a5144d2f0b5cbbbc558a80b359fc4c812b4d796412dfb56e2a5e9a4` |
