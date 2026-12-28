# Windows 98 SE on P3 with the installer wizard

[Deutsch](InstallerWin98SE.de.md) · [Compatibility](InstallerCompatibility.md) · [Installer](Installer.md#handoff-to-original-media)

**28 December 2026.** This run used the German Windows 98 Second Edition
CD and a fresh [8 GB reference disk](../profiles/rb-8g-chs255.json).
The wizard planned a single `win98se` entry. P3 was the first and only
target. The earlier [T12 test](T12.md) used a different installation path.

## Starting the German CD without deleting files

The CD offered two successive boot menus. Selecting **2** (CD) and
then **1** (Setup) produced a warning about non-DOS operating system
files. **Delete files** was selected even though the FAT32 root was
empty. The test stopped at that prompt and cancelled with **F3**.
The IDE trace showed no disk writes up to the return to DOS.

On another copy, **2 → 2** started the computer with CD-ROM support.
The following checks reached the installer file with zero disk writes.
The complete VDI still matched its input after shutdown.

```dos
DIR C:\
D:
CD \WIN98
DIR SETUP.EXE
```

On this fixture `C:` showed serial `5222-5EB9`, an empty directory and
2,134,372,352 bytes free. The CD was `D:`. The installation run continued
at the prompt left by the cancelled text setup. After the same volume
check, `SETUP /IE` in `D:\WIN98` started ScanDisk and the graphical
installer. The standard installation used `C:\WINDOWS`. There was no
repartitioning or reformatting.

### Why the warning appeared on an empty volume

On separate diagnostic copies, the prompt tracked the presence of type
`0x16` in the primary table. Changing the P1 type byte at MBR offset 450
was sufficient to change the prompt while P3 stayed identical. Changing
the P2 type byte at offset 466 brought the warning back. Each run
stopped before confirming the proposed operation.

| P1 | P2 | First prompt after the welcome page | Writes to LBA 0 |
| --- | --- | --- | ---: |
| `0x16` | `0x1B` | Delete files | 0 |
| `0x1B` | `0x1B` | Format drive | 1 |
| `0x1B` | `0x16` | Delete files | 0 |

All three VDIs were byte-identical to their respective inputs at shutdown.
Replacing the MBR bootstrap, clearing the disk ID or changing the P3 boot
sector's OEM field in separate controls left the original warning in place.
The altered types were diagnostic inputs only. A changed type can mislabel
the filesystem. The installation used the original table in the first row.

## Reference disk and preconditions

The starting kit was built at `92df3c8` from [#158](https://github.com/ixylon88/RetroBoot/pull/158).
QEMU 10.0.13 used TCG, `pc-i440fx-8.2`, a 486, VGA, SeaBIOS 1.16.3 and
one IDE target with logical CHS 973/255/63. The wizard reported
972/255/63. There was no network adapter. Standalone CD checks used
16 MiB of RAM and Windows sessions used 32 MiB.

- P3 covered LBAs 6,297,480–10,474,379, type `0x0B`, with 4 KiB
  clusters. P1, P2 and all three logical volumes were hidden.
- The German CD saved the draft and plan on L2 in two writes. A cold
  start prepared P3 in 13 writes. The paired backup retained its digest.
- With the backup detached, the English CD recorded the handoff in
  one L2 state write. After each step, all 8,000,000,000 guest bytes
  matched an independently calculated image. The German CD's **F8**
  issued no writes.
- The Windows tests started in parallel on a separate copy of the
  calculated handoff image. A comparison with the wizard's actual
  handoff disk confirmed every guest byte.
- Before Setup, **F5** on the German CD blocked the empty target at
  LBA `0x00601788`. **F6** on the English CD required approval. Each
  test used a writable copy, recorded zero writes and left the VDI
  byte-identical.

## What Setup wrote before the first restart

Outside P3 the IDE trace recorded two identical sequences. Each started
with LBA 0, rewrote EBRs 1–3 at LBAs 10,474,380, 11,518,605 and
11,647,125, then wrote LBA 0 again. All **5,861,426,688 bytes** outside
P3 and the MBR matched the handoff disk after power-off. This includes
all three EBRs despite the six writes.

- LBA 0 changed at 348 byte positions, all in the first 440 bytes. The
  disk ID, reserved bytes, four partition entries and signature survived.
  Bytes 218–223 were still `00 00 00 00 00 00`.
- On P3 the changed reserved sectors were 0, 1, 2, 6, 7 and 8. The boot
  sector retained BPB bytes 11–64 and the serial. Both FATs matched.
  The two FSInfo sectors differed in their free-space hints. The boot
  sector and its backup matched, as did their continuation sectors.
- The files `KERNEL32.DLL` and `USER.EXE` both reported `4.10.0.2222`.
  The `MSWIN4.1` boot sector label alone does not identify this edition.

The [F6 comparison](InstallationState.md#recognition-before-the-first-write)
covers 436 fixed bytes. Within this set, the German installations of
[Windows 95 B](InstallerWin95B.md) and Windows 98 SE differed at
**58 positions**. A check for a Windows-style clock stamp
alone would have accepted either bootstrap on the wrong target.

## When the clock appeared

Four diagnostic copies started directly from the Windows MBR after the
copy phase. Each used a fixed initial RTC with QEMU's VM clock. The
trace covered at least the first 7,800 disk writes of each boot. These
short runs stopped before completing Setup.

| Initial RTC | MBR bytes 218–223 before | MBR bytes 218–223 after | LBA 0 writes |
| --- | --- | --- | ---: |
| 14:16:05 | `00 00 00 00 00 00` | `00 00 80 06 16 14` | 1 |
| 19:47:05 | `00 00 00 00 00 00` | `00 00 80 06 47 19` | 1 |
| 14:16:05 | `7C B9 00 00 00 00` | `7C B9 00 00 00 00` | 0 |
| 14:16:05 | `7C B9 00 01 31 D2` | `7C B9 00 01 31 D2` | 0 |

The first two runs changed only the drive byte and the packed BCD
seconds, minutes and hours in LBA 0. The third changed the two bytes
just before the stamp in the input. The fourth used the six bytes
at that position in the RetroBoot loader. Only the original Windows
bootstrap went through Setup in the main run.

## Setup restarts through F5

On the first restart the German CD checked P3 and advanced
`RBSTATE.B` from generation 4 to 6 at LBA 11,518,965. Windows continued
through hardware detection. Its only write outside P3 was to LBA 0.
The disk comparison showed four changed MBR bytes at offsets 220–223.
Bytes 218–223 now read `00 00 80 26 07 13`, corresponding to drive
`0x80` at 13:07:26. Both L2 state records and both configuration records
matched the expected contents.

At the next restart the English CD showed generation 6. **Enter**
continued Setup through P3. The **V** option was reserved for a later
boot after the desktop was available.

### Why the second CD boot stalled

With the original CD loader, **Programs on the Start menu** stalled after
creating shortcuts. The Windows task list showed `Grpconv` as unresponsive.
Several disposable copies reproduced the symptom with either 32 MiB and
a 486 or 64 MiB and a Pentium. An empty diskette drive and a blank,
read-only diskette did not clear it. All these copies began with the same
A5/B6 disk. No process was killed to force Setup past this step.

Two controls reached the next stage. One booted the Windows MBR directly
on a copy. The other started the unchanged English F5 boot image as a
diskette with the Windows CD already present. The latter reached the
requested restart. All 243,366 sector writes were inside P3.

A paired test used the same 486, 32 MiB, disk, IDE configuration, CD
exchange and time-zone confirmation. The unmodified F5 CD stalled
again. A diagnostic build released the BIOS floppy emulation just
before the P3 handoff. That copy reached the system settings update.
The IDE traces recorded 15,848 and 83,350 sector writes, respectively,
all inside P3, up to the end of observation. These are control runs.

The [F5 change](InstallationState.md) targets the `win98se` profile.
It releases only the 1.44 MB emulation on `A:` when the BIOS confirms
the mapping. The original CD can then replace the RetroBoot CD after
the transfer. On a separate synthetic P3 test, the very same boot image
in a virtual floppy drive produced no release marker. The VBR reported
a valid handoff and every disk byte matched the prediction.

### Continuing the installation

The English installer CD at `22fcb4c` resumed the same A5/B6 disk.
The log showed `RB INSTALLER CD FLOPPY RELEASED` immediately before
`RB INSTALLER RESTART BOOT`. The Windows CD replaced the installer CD
one second after that marker. Setup passed the Start menu step and
requested another restart. All 231,096 sector writes were inside P3.
The full comparison found no changes to the MBR or L2.

On the third F5 restart the German CD at the same revision released
the emulated drive again. Windows reached the logon dialog. The monitor
wizard found `C:\WINDOWS\INF\MONITOR.INF` with the Windows CD present.
After closing the welcome window, the following commands ran in a DOS
box starting in `C:\WINDOWS\Desktop`.

```dos
cd ..
ver
vol
echo retroboot p3 98se>rb98.txt
type rb98.txt
```

`VER` reported `4.10.2222` and `VOL` showed the original serial
`5222-5EB9`. The test file contained a single line ending in CRLF.
After normal shutdown, the version resources of both `KERNEL32.DLL`
and `USER.EXE` read `4.10.0.2222`. The FAT copies matched and the clean
bit was set. `IO.SYS`, `MSDOS.SYS` and `COMMAND.COM` still matched their
copies before the first restart.

## Trial and approval

The German CD stopped at the trial review without a write. The English
CD then started a fresh copy through **F5 → V**. The calculated trial
code matched the display. The release marker appeared immediately before
`RB INSTALLER TRIAL BOOT`. The only write outside P3 advanced
`RBSTATE.A` from 5 to 7 at LBA 11,518,961. After the CD was ejected,
Windows opened `C:\WINDOWS\RB98.TXT` in Notepad. The code calculated
after normal shutdown still matched.

On the return to F5, entering the code and stopping at the German
confirmation left the entire VDI unchanged. Confirming on the English
CD changed 48 bytes in two sectors, in this order.

1. `RBCFG.A` at LBA 11,518,953 advanced from generation 1 to 3.
2. `RBSTATE.B` at LBA 11,518,965 advanced from generation 6 to 8.

All four records on L2 matched the expected contents. The earlier
German CD from #158 blocked F6 because it did not recognize the
bootstrap on the approved disk. The trace showed no write and the entire VDI remained identical.

## Hard disk boot and version checks

One copy booted directly from the stamped Windows MBR with no CD or
floppy. Notepad opened the test file. The same installation showed
three version formats.

| Observation | Result |
| --- | --- |
| `VER` in the DOS box | `4.10.2222` |
| System Properties, General | Microsoft Windows 98, Zweite Ausgabe, `4.10.2222 A` |
| Fixed file versions in `KERNEL32.DLL` and `USER.EXE` | `4.10.0.2222` |

The Windows-only boot changed 77 sectors, all within P3. F6 used
separate copies of the approved disk, before this Windows-only boot.

### Matching the installed system

A control kept the four stamp bytes on each approved disk and replaced
only the other 436 bootstrap bytes with those of the other installation.
The German CD reviewed the original Windows 95 B disk on P2. The English
CD reviewed the original Windows 98 SE disk on P3. Both refused the
exchanged code. All four checks recorded zero writes.

### F6 installation and repair

On each copy the first two writes stored the complete Windows MBR
and the comparison record at LBAs 11,518,969 and 11,518,970. An
independent calculation checked that record against the actual MBR,
configuration, VBR, continuation sectors and three boot files. F6
switched LBA 0 last. Bytes 440–511 survived unchanged. The entire
8 GB disk matched the prediction for each language.

| Check | German CD, writes | English CD, writes | Result |
| --- | ---: | ---: | --- |
| Install | 78 | 76 | Menu installed |
| Cold inspection | 0 | 0 | Intact |
| Zeroed first 440 bytes after install | 0 | 0 | Blocked |
| Windows MBR returned with a different valid time | 0 | 0 | Blocked |
| Exact saved Windows MBR returned | 1 | 1 | LBA 0 restored, identical to the predicted disk |
| Saved MBR changed to another valid time | 0 | 0 | Blocked |

The changed stamp in the two clock controls was `80 51 33 09`.
The original sector saved on L2 retained `80 26 07 13` through the repair.

On fresh pre-installation copies, midnight, 23:59:59 and 09:33:51
reached the review. Drive `0x81`, invalid BCD, 60 seconds, 24 hours,
an absent stamp, a changed prefix and single-bit changes at offsets
0, 217, 224 and 439 were refused. Changing a valid time to another
valid time **after review** stopped the final confirmation. None of
these checks wrote a sector.

### Starting from the RetroBoot menu

Without any CD or diskette, both HDD menus listed only **Windows 98 SE**
on P3, FAT32, VBR `0x00601788`. **Enter** started the desktop in each
case. Notepad opened `C:\WINDOWS\RB98.TXT` and showed the expected
line. After normal shutdown the FATs matched and the clean bit was set.
Both runs changed 72 sectors inside P3. Everything outside P3, including
the RetroBoot MBR and L2, remained byte-identical to the respective input.
The three boot files, P3 boot sector and test file also stayed intact.

This result covers one German Windows 98 SE installation on P3 as the
first system in QEMU. Windows 98 first edition, other primary slots,
FAT16 and other BIOS implementations require separate tests.

## Disk comparisons

The IDE count includes repeat writes. The last two columns compare all 8 GB
after power-off with the input to each step. Each HDD-only run used a
separate copy. Its input already contained the indicated loader.

| Session | Sectors written | Writes outside P3 | Changed sectors | Changed bytes |
| --- | ---: | --- | ---: | ---: |
| CD Setup | 398,314 | MBR × 4, EBR 1 × 2, EBR 2 × 2, EBR 3 × 2 | 360,620 | 154,453,272 |
| First F5 | 50,383 | RBSTATE.B, MBR | 27,500 | 13,149,283 |
| Second F5 | 231,096 | – | 52,857 | 23,279,141 |
| Third F5 and marker file | 22,060 | – | 12,910 | 5,996,601 |
| F5 → V | 2,150 | RBSTATE.A | 469 | 140,257 |
| Approval | 2 | RBCFG.A, RBSTATE.B | 2 | 48 |
| Windows MBR | 1,847 | – | 77 | 4,773 |
| DE menu | 1,705 | – | 72 | 4,303 |
| EN menu | 1,658 | – | 72 | 4,313 |

### SHA-256

| Region | SHA-256 |
| --- | --- |
| P1 unchanged | `8274dfceb620fbf219a21ab0048d337d15289bde695db85791ae1c73afd15164` |
| P2 unchanged | `11a2a413f83f8a1331f691fcd1e7dfdc1a711eca0774a771a42db93521fc4b23` |
| L1 unchanged | `2a80b36faeef7ab375bc06ea9b526d0ffd2d5bc96ab94fc822bfc20dd84c94f4` |
| L3 unchanged | `9ac245ddadae15642d85bc398858ad1e993f3f0cd3794b1d168ef340d1fc1812` |
| P3 at handoff | `2a34c321e784d80c3dd271c2c7db00d410924c4a5b101e1228072323bbea7b6a` |
| L2 at handoff | `2ac0ed4df4fd400530d3a62a556ef9e9fafabee7ee303d2ab055e0dcdebff9c9` |
| P3 after approval | `2cfc8e51ee74a8ac8eda78663ff1caf34cfba5707495233a3baa57c3b36bbb4e` |
| L2 after approval | `4ec439cd911c750463be8201ee3365eb75b2c44b859d916fc08c18d586886fcb` |
| LBA 0 after CD Setup | `8d78d132c9e11f06b025dbe9e7de89d0286f3315e4049632aa6bafaae4626413` |
| LBA 0 after First F5 | `9b94c9138f9d45882f5582ec7ad399e0545292476137f35e4d43b2af11a48fc2` |
| LBA 0 after Approval | `9b94c9138f9d45882f5582ec7ad399e0545292476137f35e4d43b2af11a48fc2` |
| LBA 0 after DE menu | `64e3c6a32a5144d2f0b5cbbbc558a80b359fc4c812b4d796412dfb56e2a5e9a4` |
| LBA 0 after EN menu | `64e3c6a32a5144d2f0b5cbbbc558a80b359fc4c812b4d796412dfb56e2a5e9a4` |
| P3 boot sector after approval | `bcc44920a268283f9f523666bea36d75d5232a30f49bcf40777502df499afde1` |
