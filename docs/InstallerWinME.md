# Windows Me on P3

[Deutsch](InstallerWinME.de.md) · [Identification matrix](WindowsIdentification.md) · [Installer coverage](InstallerCompatibility.md)

**29 December 2026.** The German Windows Millennium Edition CD ran
in a private offline QEMU test with P3 as the only target. The test
used a [private profile](InstallerProfiles.md#saved-identities-and-compatibility).
The result concerns this installation and its version signals. The
shipped installer menu stays unchanged.

## Reference disk and profile

QEMU 10.0.13 used TCG, `pc-i440fx-8.2`, SeaBIOS, standard VGA, an IDE
disk and no network adapter. The wizard ran with a 486 and 16 MiB.
Windows ran with a Pentium II and 64 MiB. On the [8 GB reference
layout](../profiles/rb-8g-chs255.json), P3 spans LBAs 6,297,480 through
10,474,379 inclusive. It uses FAT32, type `0x0B` and 4 KiB clusters.
P1, P2 and the three logical drives were hidden during Setup.

These commands describe the private version 4 catalog in a fresh build
directory. The menu selection was **3** for P3 followed by **7** for
Windows Me.

```sh
python3 tools/profile_editor.py init
python3 tools/profile_editor.py copy win98se winme --code 490 --title "Windows Me"
python3 tools/profile_editor.py set winme --allow 32 --prefer 32
python3 tools/build_profile_kit.py --file build/PROFILES.JSN
```

The stored identity was `win98se/winme` with profile code 490. The
display name was `Windows Me`. The private code identifies a choice in
this catalog. It does not derive from a detected kernel version.

### Comparing the disk before Setup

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

## CD Setup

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

## First restart boundary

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

## Comparing CD and installed files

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

## First F5 restart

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

## Second F5 restart

The English RetroBoot CD showed generation 6. The Windows CD replaced
it again after the P3 handoff. The private profile did not trigger the
[floppy emulation release](InstallerWin98SE.md#why-the-second-cd-boot-stalled)
for the built-in Windows 98 profiles. Setup completed the Start menu
shortcuts, updated system settings and requested another restart.

All 199,781 IDE write commands stayed within P3. The full disk
comparison found 68,711 changed sectors, all on P3. The MBR and P3
boot sector stayed unchanged. Both kernels, `USER.EXE`, `WINVER.EXE`
and the W4 container matched their first F5 state byte for byte.

## Third F5 restart and HDD boots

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

## Registry and runtime measurements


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

## Limits

On the third F5 boot, Device Manager reported code 24 for Plug and Play
BIOS and a warning on the display adapter. My Computer showed no CD-ROM
drive. The cause was not isolated. The direct boots exercised the
Windows MBR with P3 active. RetroBoot trial, approval, F6 and boot from
an installed RetroBoot menu remain untested for Me.
