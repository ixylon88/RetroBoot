# Three consecutive installations on the reference disk

[Deutsch](InstallerTrio.de.md) · [Compatibility](InstallerCompatibility.md) · [Wizard](Installer.md#three-system-hdd-menu)

**30 December 2026.** The German wizard assigned three separate
installations on the [8 GB reference layout](../profiles/rb-8g-chs255.json).
Each guest saw its own primary as `C:`. The order here is also the HDD
menu order. Other orders need separate evidence.

| Order | Installed system | Volume | Start LBA | Result of `VER` | Serial at handoff | Serial after Setup |
| --- | --- | --- | ---: | --- | --- | --- |
| 1 | [MS-DOS 6.22](InstallerDos622.md) | P1 FAT16 | 63 | 6.22 | 5242-490E | 5D9E-99AE |
| 2 | [Windows 95 B OSR2.1](InstallerWin95B.md) | P2 FAT32 | 3,148,740 | 4.00.1111 | 5272-42F5 | 5272-42F5 |
| 3 | [Windows 98 SE](InstallerWin98SE.md) | P3 FAT32 | 6,297,480 | 4.10.2222 | 5222-5EB9 | 5222-5EB9 |

## Method

The offline VM used QEMU 10.0.13, TCG, `pc-i440fx-8.2`, a 486 CPU,
IDE, 16 MiB for DOS and the CD wizard, and 32 MiB for Windows.
The BIOS reported EDD and CHS 972/255/63. The test target contained
15,625,000 sectors of 512 bytes. The separate backup VDI remained
byte-identical through planning and preparation and was detached before
handoff. The guest had no network adapter.

The initial plan, first preparation and first handoff were checked
against independent raw images. To overlap long scans with Setup,
some guests started on predicted copies. A branch counted only after
`qemu-img compare` matched all 8,000,000,000 guest bytes against the
wizard result. P2 and P3 inherited the actual preceding installations.
There was no transplant of a separately installed partition.

IDE traces count **sectors written**, including repeats. Comparisons of
powered-off copies cover retained changes, even outside the active
volume. These checks answer different questions. For example, an EBR
can be written during Setup and still match its original bytes.

## P1 and P2

1. The German DOS CD started `D:\SETUP` on the empty P1. Setup wrote
   LBA 0 once and P1 12,722 times. The final MBR was identical.
   **F5** required confirmation of the new serial. The restart and
   **F5 → V** both reached the DOS prompt. `VOL` showed `MS-DOS_6`.
   After `SMARTDRV /C` and cold return, approval changed only `RBCFG.A`
   and `RBSTATE.B`.
2. **F7** wrote its L2 journal and then LBA 0. Only offsets 446, 450,
   462 and 466 changed in the MBR. **F4** and **H** together wrote eight
   P2 sectors and two L2 receipts. The startup floppy for the German
   Windows 95 B CD showed an empty `C:`. Standard Setup ran from
   `D:\WIN95` without the optional USB supplement.
3. Up to the first restart Setup wrote 169,912 sectors on P2, four at
   LBA 0 and six in the EBRs. Only P2 and the MBR retained changes.
   The first **F3** check on `7a0432f` rejected the bootstrap after
   18,759 reads, with no writes. A full comparison confirmed the stop.
   The corrected CD continued from that same image.

### Why the first restart failed

Windows had already replaced the bootstrap, but offsets 220–223 still
held four zero bytes. During the first guest start, Windows filled in
the drive number and clock. The normalized code fingerprint was the
same on both sides of the restart.

| Observation | Bytes at 220–223 in disk order | CRC32 of all 512 bytes |
| --- | --- | --- |
| First F3 review and `RBRUN201` | `00 00 00 00` | `0xC874FBB7` |
| Next F3 review, trial and approval | `80 16 35 19` | `0x2835C095` |

Only those four MBR bytes changed. The [restart rule](InstallationState.md#windows-stamp-on-the-first-guest-boot)
accepts a measured bootstrap in this intermediate state for ordinary
Setup restarts. A trial requires the completed stamp.

From the first Windows 95 restart onward QEMU used
`-icount shift=3,align=off,sleep=on`. After the second F3 start,
a DOS box reported the version and serial above and created
`C:\WINDOWS\RB95.TXT`. The first trial displayed the file, but shutdown
stalled and left the FAT dirty. That copy was discarded. A repeat from
the pre-trial disk opened the file in Notepad, then restarted normally.
Only this clean result counted. The trial and cold approval each wrote
one L2 sector, separate from Windows writes on P2.

### Two-system control

On a separate copy after P2 approval, **F2** installed the pair menu.
All 80 L2 sector writes and the final MBR write matched the predicted
order and full image. HDD-only starts P2 → P1 → P2 recovered the DOS
serial and the Windows 95 text file. The third entry remained planned.
The three-system run continued from the copy before F2.

## P3

**F1** wrote `RBNEXT02` at LBA 11,518,958 and then LBA 0. Only
offsets 462, 466, 478 and 482 changed in the MBR. **F9** and **H**
wrote eight P3 sectors and the next two L2 sectors. Both disk images
matched their respective predictions. The German Windows 98 SE CD
showed an empty `C:` with 2,134,372,352 bytes free. Standard Setup
ran as `SETUP /IE` from `D:\WIN98`, with `C:\WINDOWS` as destination.

Before its first restart, Setup wrote 398,312 sectors on P3, four at
LBA 0 and six in the EBRs. Only 360,619 sectors on P3 and the MBR
retained changes. As on P2, **F10** saw a recognized replacement
bootstrap with four zero bytes. The CD released its emulated floppy
before transferring control. The Windows CD replaced the wizard CD
one second after the handoff marker.

The first F10 run wrote `RBRUN301` at LBA 11,518,954. Windows then
wrote LBA 0 once and 52,333 sectors on P3. Only offsets 220–223
changed in the MBR. On the second F10 visit the earlier receipt
still matched the reconstructed first sector.

| Observation | Bytes at 220–223 in disk order | CRC32 of all 512 bytes |
| --- | --- | --- |
| First F10 review and `RBRUN301` | `00 00 00 00` | `0x60D382C0` |
| Second F10 review | `80 45 19 20` | `0xF26E6987` |

After the first restart `MSDOS.SYS` differed by one byte.
`DoubleBuffer=1` had become `DoubleBuffer=2`. On the second restart
all 229,359 sector writes went to P3. By its end `DoubleBuffer=1`
was back. `IO.SYS`, `MSDOS.SYS` and `COMMAND.COM` again matched the
files before the first restart byte for byte. This distinction matters
for the timing of the trial. A normal Setup restart still permits
changes to these files. The trial binds their final contents.

The third F10 start reached the desktop. All 22,350 sector writes
stayed on P3. The guest wrote and read `C:\WINDOWS\RB98.TXT`. After a
normal Windows restart, **F10 → V** reached the desktop again. Notepad
opened the same file. The trial wrote one L2 sector and Windows wrote
1,929 sectors on P3. Both FAT copies agreed and the volume was clean.
The code calculated independently from the disk matched the displayed
trial code. Cold approval changed only LBA 11,518,956.

| Position | VBR CRC32 | Restart record | Trial code | Approval record |
| --- | --- | --- | --- | --- |
| P2 | `0x6191CE30` | `0x89D0453B` | `0x810C45C2` | `0x4FAD3B5E` |
| P3 | `0xCF7BC589` | `0xEF6B234D` | `0x4B0812E4` | `0x85A96C78` |

### Versions on the installed volumes

File versions were read from `VS_FIXEDFILEINFO` on the powered-off
volumes. The guest version and the two file versions are separate
observations. The OSR2.1 designation comes from the installation medium.

| Volume | `VER` | `KERNEL32.DLL` | `USER.EXE` |
| --- | --- | --- | --- |
| P2 | 4.00.1111 | 4.0.0.1111 | 4.0.0.950 |
| P3 | 4.10.2222 | 4.10.0.2222 | 4.10.0.2222 |

[Windows identification](WindowsIdentification.md#mixed-file-versions-on-one-installation)
compares all five files per system, including the two different values
inside `RMM.PDR` on P2.

## Controls on copies

F3 and F10 each passed the same 16 controls. Each control ended before
handoff. The IDE trace showed zero writes, and the disk comparison
confirmed that the test inputs stayed intact.

| Controls per position | Result |
| --- | --- |
| Partial stamp, wrong drive, invalid BCD, 60 seconds, 60 minutes, 24 hours | All six blocked |
| One changed byte at offset 0, 219, 224 or 439 | All four blocked |
| Zero stamp with or without a restart receipt | Ordinary restart available, trial unavailable |
| Valid stamp with the original complete restart receipt | Trial confirmation available |
| Stamp cleared or replaced after approval, or cleared with a partial trial | All three blocked |

## Common HDD menu

After approval, **3** on the wizard CD showed all three entries with
their starting LBAs. After the disk ID and confirmation, the installer
wrote 93 sectors on L2 and LBA 0 last. The write order and the full
8 GB disk matched the independent expectation. The MBR changed only
within its first 440 bytes. The first cold boot with no CD or floppy
selected the current entry (P3) with **Enter**. Windows 98 SE opened
its file. All 1,215 sector writes came from the guest on P3.

Each switch started with only the target disk attached. The German
menu required a number, **Enter** and **J**. The Windows check opened
the corresponding text file in Notepad before a normal restart. On DOS,
`VER` and `VOL` confirmed version and serial before `SMARTDRV /C`.

| Switch | Journal sequence | Menu sector writes | Guest sector writes | Verified in guest |
| --- | ---: | ---: | ---: | --- |
| P3 → P1 | 2 | 7 | 0 | `MS-DOS_6` |
| P1 → P2 | 3 | 7 | 2,182 | `RB95.TXT` |
| P2 → P3 | 4 | 7 | 1,221 | `RB98.TXT` |
| P3 → P2 | 5 | 7 | 2,113 | `RB95.TXT` |
| P2 → P1 | 6 | 7 | 0 | `MS-DOS_6` |
| P1 → P3 | 7 | 7 | 1,216 | `RB98.TXT` |

The seven writes were three journal sectors for preparation, the MBR
and three journal sectors for commit. Both journal copies and the MBR
matched the expected bytes after each switch. Only the active and
partition-type bytes for the two affected primaries changed in the MBR.
All three volume boot sectors stayed identical. No write targeted either
inactive primary, and SHA-256 over each entire inactive primary stayed
the same. Both FAT32 volumes were clean after each shutdown.

### What the CD sees after switching

At sequence 7 the MBR again matched the fresh installation byte for
byte (`0x03EBFB39`). The switch journal still recorded the last move.
The same German CD and key **3** therefore gave two different results.

| Disk state | Result | Sectors read | Sectors written |
| --- | --- | ---: | ---: |
| Fresh deployment, no switch | `RB INSTALLER HDD INTACT` | 15,899 | 0 |
| After all six switches | `RB INSTALLER BLOCKED` at LBA `0x00AFC4A2` | 9,045 | 0 |
| Subsequent HDD start and **Esc** | Three entries, P3 active | 9,179 | 0 |

The mismatch is in the first journal slot. Reinstalling the empty
journal would discard the switch history. The [HDD menu](Installer.md#three-system-hdd-menu)
recognized the committed pair. Full comparisons confirmed that all three
checks left their input disks unchanged. The ten versioned Windows files
also matched their complete hashes from the third approval.

The [second run](InstallerTrioAlternate.md) puts Windows 98 SE first,
DOS second and Windows 95 B last on the same reference layout. The
[automated interruption tests](../tools/test_installer_trio.py) use
generated media. Physical hardware and actual power cuts need separate
tests.
