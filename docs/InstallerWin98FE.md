# Windows 98 first edition on P3

[Deutsch](InstallerWin98FE.de.md) · [Compatibility matrix](InstallerCompatibility.md) · [Second Edition](InstallerWin98SE.md)

**28 December 2026.** The German Windows 98 OEM CD was tested on a fresh
[8 GB reference disk](../profiles/rb-8g-chs255.json). P3 was the first
and only system. The first key **3** selected P3. The second key **4**
selected `win98fe`. Key **3** in the edition list still selects
`win98se`. Both entries have their own stored name and code.

## Starting Setup

The CD offered two menus. **2 → 1** started text Setup. After the
welcome page it reported non-DOS operating system files and selected
**Delete files**. Cancelling with **F3** and confirming the cancellation
returned to DOS. There had been no disk write. The entire VDI still
matched the input.

On a fresh copy, **2 → 2** started the computer with CD-ROM support.
The following checks identified the target and the installer.

```dos
DIR C:\
D:
CD WIN98
DIR SETUP.EXE
```

The empty FAT32 root on `C:` showed serial `5222-5EB9` and
2,134,372,352 bytes free. The CD was `D:`. From `D:\WIN98`,
`SETUP /IE` started ScanDisk and the graphical wizard. The standard
installation used `C:\WINDOWS`. No deletion, partitioning or formatting
was confirmed.

### Why the direct Setup option matters

Two additional test copies isolated the effect of the hidden primary
types. Each run stopped at the first prompt after the welcome page.
P3 stayed identical throughout.

| P1 type | P2 type | Prompt | Writes to LBA 0 |
| --- | --- | --- | ---: |
| `0x16` | `0x1B` | Delete files | 0 |
| `0x1B` | `0x1B` | Format drive | 1 |
| `0x1B` | `0x16` | Delete files | 0 |

Changing the byte at MBR offset 450 switched the prompt. Changing
offset 466 brought it back. Even the copy with one write was identical
to its input at shutdown. This reproduces the [SE observation](InstallerWin98SE.md#why-the-warning-appeared-on-an-empty-volume).
These substitutions can mislabel a filesystem. They served only to
diagnose the warning. Installation used the original first row.

## Machine and disk

QEMU 10.0.13 used TCG, `pc-i440fx-8.2`, a 486, SeaBIOS 1.16.3, VGA
and no network adapter. The CD checks used 16 MiB and the Windows
sessions used 32 MiB. The IDE target used logical CHS 973/255/63.
The wizard displayed 972/255/63.
P3 covered LBAs 6,297,480–10,474,379, type `0x0B`, with 4 KiB
clusters. The handoff hid P1, P2, L1, L2 and L3.

The German wizard saved the draft and the plan in two writes to L2.
Preparation issued 13 writes. The English CD recorded the handoff in
one write to L2. All 8,000,000,000 bytes matched the independent
prediction after each step. The German **F8** rescue check issued
no writes. Setup ran on a separate copy of the calculated handoff
disk. The wizard's actual handoff disk matched this input byte for byte.

Before Setup, the German **F5** check stopped
at `0x00601788` and the English **F6** check required approval. Neither
check issued a disk write. Both VDIs remained byte-identical.

## Comparing both editions after the copy phase

The first edition issued 305,088 single-sector writes. The ten writes
outside P3 followed the exact order observed with [SE](InstallerWin98SE.md).
Each of two passes wrote LBA 0, the EBRs at LBAs 10,474,380, 11,518,605
and 11,647,125, then LBA 0 again. All **5,861,426,688 bytes** outside
P3 and the MBR matched the handoff disk at shutdown.

Within the MBR, 348 bytes changed. The disk ID, reserved bytes,
partition entries and signature at offsets 440–511 survived. Bytes
218–223 still read `00 00 00 00 00 00`. The SHA-256 values for the
**entire MBR** at this point matched between FE and SE. The two
installations also produced the same P3 boot sector.

Within P3, reserved sectors 0, 1, 2, 6, 7 and 8 changed. The boot sector
kept bytes 11–64 and the serial. Both FATs matched, as did the boot
sector and its backup, and the two continuation sectors. The FSInfo
copies differed at offsets 488–493 in their allocation hints.

The matching boot sectors cannot establish which Windows CD ran.
`KERNEL32.DLL` and `USER.EXE` already showed `4.10.0.1998` here,
compared with `4.10.0.2222` for SE. The two installer choices retain
separate identities. [F6](InstallationState.md#recognition-before-the-first-write)
uses one measured Windows 98 fingerprint for both built-in profiles.

## Setup restarts through F5

The first boot used the German installer CD. Before handing over to
P3, F5 advanced `RBSTATE.B` at LBA 11,518,965 from generation 4 to 6.
The marker `RB INSTALLER CD FLOPPY RELEASED` appeared immediately
before `RB INSTALLER RESTART BOOT`. The Windows CD replaced the
RetroBoot CD one second after that marker. Windows finished hardware
detection and restarted.

There were two writes outside P3. The first changed six bytes in the
expected state record. The second wrote LBA 0. Only offsets 220–223
changed there, to `80 13 46 15` in stored order. This records drive
`0x80` at 15:46:13. Every byte of both configuration and both state
records matched the prediction.

The installer, restart, stage 2, rescue and CD release binaries in both
languages matched across the F6 update. The second restart used the
English CD with the updated F6 check. It showed generation 6. **Enter**
continued Setup after release of the CD's emulated floppy.

After confirmation of the time zone, Setup completed the Start
menu shortcuts and updated the system settings. All 141,417 writes
were inside P3. Only 38,462 sectors differed at shutdown. The complete
MBR, all three EBRs and both pairs of L2 records were unchanged.

### NDIS on the third start

Before the first logon, the German Setup stopped during NDIS
initialization with a Windows protection error. Each test below
started from a fresh copy of the disk after the second restart.
No virtual network adapter was present.

| Boot path | QEMU timing | Observation |
| --- | --- | --- |
| German F5, then Windows CD | Default TCG | NDIS protection error |
| Windows MBR directly, no CD | Default TCG | Same NDIS protection error |
| German F5, then Windows CD | `-icount shift=3,align=off,sleep=on` | Logon dialog |

The two failed runs produced identical write traces. Both wrote 194
times to 71 distinct sectors. Each left 70 sectors changed, all
within P3. Neither changed
LBA 0, any EBR or either pair of L2 records. Neither disk was used
again. No Windows file was patched.

[Microsoft KB 312108, archived](https://www.betaarchive.com/wiki/index.php/Microsoft_KB_Archive/312108)
describes an NDIS timing calibration failure on fast machines.
[QEMU instruction counting](https://www.qemu.org/docs/master/system/invocation.html)
with shift 3 advances the virtual clock by 8 ns per guest instruction.
This comparison isolates a timing dependency in this VM. It does
not measure a physical CPU frequency.

The third F5 start with instruction counting also released the emulated
floppy. After logon, the monitor wizard selected
`C:\WINDOWS\INF\MONITOR.INF` with the Windows CD present.

After closing the welcome window, a DOS box opened in
`C:\WINDOWS\Desktop`.

```dos
cd ..
ver
vol
echo retroboot p3 98fe>rb98.txt
type rb98.txt
```

`VER` returned `4.10.1998`. `VOL` reported the original serial
`5222-5EB9`.

After normal shutdown, the test file contained one line ending in
CRLF. Both FATs agreed and the clean bit was set. `IO.SYS`, `MSDOS.SYS`,
`COMMAND.COM` and `KERNEL32.DLL` matched the files after the copy phase.

A whole-file comparison of `USER.EXE` initially failed. During the first
F5 session Setup replaced nine spaces at file offsets 538,700–538,708
with the neutral name `RetroBoot`. Every other byte of the 550,503-byte
file matched. The version remained `4.10.0.1998`. The comparison for
subsequent boots checks those exact nine bytes and the rest of the
file. This is a measurement of this installation only.

## Trial and approval

The German CD reached the trial review without writing to disk. The
English CD started a fresh copy through **F5 → V**. The displayed code
matched an independent calculation. The trace recorded the floppy
release immediately before `RB INSTALLER TRIAL BOOT`.

After the CD was ejected, Notepad opened `C:\WINDOWS\RB98.TXT` and
showed `retroboot p3 98fe`. The only write outside P3 advanced
`RBSTATE.A` from generation 5 to 7 at LBA 11,518,961.

After normal shutdown, the English CD accepted the recalculated code.
Stopping at the confirmation left the VDI byte-for-byte unchanged.
Confirmation on the German CD changed 48 bytes in two sectors, in order.

1. `RBCFG.A` at LBA 11,518,953 advanced from generation 1 to 3.
2. `RBSTATE.B` at LBA 11,518,965 advanced from generation 6 to 8.

The English CD recognized the approval on a cold boot. This check
recorded zero writes and the entire VDI still matched the approved
copy. The Windows MBR remained in place.

## Hard disk boot and version checks

The trial and all three hard disk starts retained the successful
`-icount` setting. Each hard disk test used a separate copy of the
approved installation with no CD or floppy attached.

The Windows MBR started the desktop directly. Notepad opened the
test file. After shutdown the disk differed in 80 sectors, all on P3.

| Observation | Result |
| --- | --- |
| `VER` in the DOS box | `4.10.1998` |
| System Properties, General | Microsoft Windows 98, `4.10.1998` |
| Fixed file versions in `KERNEL32.DLL` and `USER.EXE` | `4.10.0.1998` |

### F6 installation and repair

On both disks, F6 first saved the complete Windows MBR at LBA
11,518,969 and the comparison record at LBA 11,518,970. An independent
calculation reproduced that record from the MBR, configuration,
boot sector, continuation sectors and three DOS boot files. F6 wrote
LBA 0 last, preserving bytes 440–511. All 8 GB matched the predicted
disk in each language.

| Check | German CD, writes | English CD, writes | Result |
| --- | ---: | ---: | --- |
| Install | 77 | 76 | Menu installed |
| Cold inspection | 0 | 0 | Intact |
| Zeroed first 440 bytes after install | 0 | 0 | Blocked |
| Windows MBR returned with another valid time | 0 | 0 | Blocked |
| Exact saved Windows MBR returned | 1 | 1 | Repaired LBA 0, whole disk matched prediction |
| Changed time in the saved copy | 0 | 0 | Blocked |

The changed stamp bytes were `80 51 33 09`. The exact repair preserved
the original `80 13 46 15` in the saved MBR.

Before installation, three valid times reached confirmation on the
English CD, including midnight and 23:59:59. Changing the time to
another valid value **after** review blocked the write. The same
CD refused drive `0x81`, 60 seconds, invalid BCD, 24 hours, a missing
stamp, a changed prefix and single-bit changes at offsets 0, 217, 224
and 439. It also refused the Windows 95 B bootstrap carrying the exact
FE stamp. All these controls recorded zero writes.

### Starting from the RetroBoot menu

Both HDD menus listed only **Windows 98 FE** on P3, FAT32, VBR
`0x00601788`. While waiting for input, the BIOS tick counter advanced
by 806 ticks in German and 862 in English. Neither guest wrote to disk
or started Windows during the observation.

**Enter** started Windows in each case. Notepad displayed the expected
line from `C:\WINDOWS\RB98.TXT`. After normal shutdown the German
run had changed 75 sectors and the English run 74. All were on P3.
The MBR, EBRs, L2 and every other byte outside P3 matched each
respective input. The FATs agreed, the clean bit was set, and the P3
boot sector, three DOS boot files and marker were intact.

This result covers one German OEM installation on P3 FAT32 as the
first system in QEMU. FAT16, P1, P2, installation alongside an approved
system and other BIOS implementations remain open.

## Disk comparisons

The IDE trace counts every sector written, including repetitions. The last two columns count differences between all 8 GB of each input and its powered-off result. Each HDD-only boot used a separate copy with the indicated loader.

| Session | Sectors written | Writes outside P3 | Changed sectors | Changed bytes |
| --- | ---: | --- | ---: | ---: |
| CD Setup | 305,088 | MBR × 4, EBR 1 × 2, EBR 2 × 2, EBR 3 × 2 | 274,205 | 117,470,983 |
| First F5 | 49,884 | RBSTATE.B, MBR | 28,145 | 13,212,149 |
| Second F5 | 141,417 | – | 38,462 | 16,686,220 |
| Third F5 and marker file | 15,439 | – | 11,350 | 5,043,234 |
| F5 → V | 1,718 | RBSTATE.A | 555 | 170,233 |
| Approval | 2 | RBCFG.A, RBSTATE.B | 2 | 48 |
| Windows MBR | 1,174 | – | 80 | 9,646 |
| DE menu | 1,162 | – | 75 | 8,216 |
| EN menu | 1,163 | – | 74 | 8,209 |

### SHA-256

| Region | SHA-256 |
| --- | --- |
| P1 unchanged | `8274dfceb620fbf219a21ab0048d337d15289bde695db85791ae1c73afd15164` |
| P2 unchanged | `11a2a413f83f8a1331f691fcd1e7dfdc1a711eca0774a771a42db93521fc4b23` |
| L1 unchanged | `2a80b36faeef7ab375bc06ea9b526d0ffd2d5bc96ab94fc822bfc20dd84c94f4` |
| L3 unchanged | `9ac245ddadae15642d85bc398858ad1e993f3f0cd3794b1d168ef340d1fc1812` |
| P3 at handoff | `2a34c321e784d80c3dd271c2c7db00d410924c4a5b101e1228072323bbea7b6a` |
| L2 at handoff | `1895c6e62bf99c16e390039bc69e5f5383c9d73b8cd620a6d5a7d1e64ebd4932` |
| P3 after approval | `6df71571f6f4ac37c00833c99402d6080494f6bda715e79504cfbff184f056fc` |
| L2 after approval | `d406a05cbecb3b384bd989580e9aba75cc8e2c63a310c2b2747eb3c225363e23` |
| LBA 0 after CD Setup | `8d78d132c9e11f06b025dbe9e7de89d0286f3315e4049632aa6bafaae4626413` |
| LBA 0 after First F5 | `9bcb8da45e69873ce0ea6083dc7cf1f379dcc32cd7ddce129cdd3e5da0fc09e7` |
| LBA 0 after Approval | `9bcb8da45e69873ce0ea6083dc7cf1f379dcc32cd7ddce129cdd3e5da0fc09e7` |
| LBA 0 after DE menu | `64e3c6a32a5144d2f0b5cbbbc558a80b359fc4c812b4d796412dfb56e2a5e9a4` |
| LBA 0 after EN menu | `64e3c6a32a5144d2f0b5cbbbc558a80b359fc4c812b4d796412dfb56e2a5e9a4` |
| P3 boot sector after approval | `bcc44920a268283f9f523666bea36d75d5232a30f49bcf40777502df499afde1` |
