# Windows 95 RTM on P1

[Deutsch](InstallerWin95RTM.de.md) · [Compatibility matrix](InstallerCompatibility.md)

## Target and media

The German Windows 95 OEM CD (volume `WINDOWS95`, August 1995) was
tested on its own. In the wizard, **1**, **5** assigns the built-in
`win95rtm` profile to P1. The target uses CHS FAT16, type `0x06`, at
LBAs 63–3,148,739. P2 and P3 remained unassigned. Both language builds
accepted the P1 preview and blocked a P2 FAT32 preview without writing.

The private offline machine ran QEMU 10.0.13 with TCG, SeaBIOS 1.16.3,
`pc-i440fx-8.2`, CPU `486`, 32 MiB RAM, standard VGA, IDE and no NIC.
The virtual disk contained 8,000,000,000 bytes. The initial floppy session used
the default TCG clock. Each reboot ended the process. The next
session started from a copy of the preceding disk.

The CD had no El Torito boot entry. A temporary read-only startup
floppy used the CD's WINBOOT.SYS as IO.SYS, COMMAND.COM and SMARTDRV,
with OAKCDROM.SYS and MSCDEX for CD access. Before Setup, `VER` showed
4.00.950. C: was empty, with volume serial `0x5242490E` and
1,611,890,688 bytes free. The CD appeared as D:.

```dos
A:\SMARTDRV
D:
CD \WIN95
SETUP
```

Setup ran ScanDisk and used the standard installation in C:\WINDOWS.
The optional online service, mail, fax and startup disk were skipped.
The test kit contains no Windows files, boot floppy or installed disk.

## What changed before Windows started

The German wizard saved the draft and committed the plan with the backup
attached. Preparation wrote seven sectors. After detaching the backup, the
English handoff wrote state A, generation 5. The backup remained unchanged.
The floppy run started in parallel on a host-generated copy of the expected
handoff. A full comparison with the actual wizard disk matched every byte.
F8 left that disk unchanged. F5 and F6 each refused the empty handoff
without a write.

Setup issued the same five writes outside P1 twice, in this order.

1. LBA 0
2. The EBRs at LBAs 10,474,380, 11,518,605 and 11,647,125
3. LBA 0 again

All three EBRs ended byte-identical. Of the 440 bootstrap bytes, **202**
changed, compared with [349 for Windows 95 B](InstallerWin95B.md).
The entire tail at 440–511 survived, including the disk ID and partition
table. Inside P1 the OEM field became `MSWIN4.0`. The FAT16 layout and
serial survived. Both FATs matched. The volume boot sector CRC32 was
`0x237222CE`.

## Cold starts from the same copy

F5 on the English CD allowed a review and cancellation with zero writes.
Each of the three following runs started from the same post-copy disk.
F5 wrote state B generation 6 and transferred control to P1. The Windows
CD replaced the installer CD. Windows later wrote LBA 0 once in each run.

| CD and clock | MBR bytes 218–223 in stored order | Last observation |
| --- | --- | --- |
| Before F5 | `00 00 00 00 00 00` | CD copy finished |
| German, default TCG | `00 00 80 28 48 17` | Stalled while loading Windows |
| English, default TCG | `00 00 80 00 49 17` | Same stop |
| German, instruction counting | `00 00 80 50 50 17` | Hardware setup, time zone and printer wizard |

The two stalled runs stopped making progress after the same 7,953 sector
writes. Their disks were discarded from the test sequence. The successful
retry used `-icount shift=3,align=off,sleep=on`. The time zone was accepted
and printer installation cancelled.

A control booted the same post-copy disk directly through the Windows
MBR with the Windows CD attached. With the default TCG clock it also
stalled at “Windows wird geladen”. Excluding the initial F5 write to L2,
the sequence of 7,952 sector writes matched both F5 traces in order,
LBA and length. The control changed 5,209 sectors, with only LBA 0
outside P1. Bytes 218–223 were `00 00 80 14 05 18`. The stop was
reproducible without RetroBoot. Its precise cause remains open.

Only bytes 220–223 of the MBR varied from the post-copy disk. The drive
byte and packed BCD clock follow the same convention as OSR2.1, with a
different fixed bootstrap. [F6](InstallationState.md#recognition-before-the-first-write)
checks those four bytes separately. Its digest covers all 440 bytes
with only those four bytes set to zero for the comparison. The first
approved profile must be the built-in RTM entry on FAT16. A private entry
with the same title or numeric code has no such permission.

## Second F5 start and version checks

The English CD resumed P1 and was ejected after the transfer. The
desktop appeared. All Windows sessions from the successful hardware
setup onwards used the same instruction-counting setting. A command
prompt in C:\WINDOWS ran the following checks.

```dos
ver
vol
echo retroboot p1 95rtm>rb95.txt
type rb95.txt
```

`VER` returned `4.00.950` and `VOL` reported `5242-490E`. After a normal
shutdown, the file contained the exact text with one CRLF. Both FAT
copies agreed and the clean bit was set. The second restart wrote only
inside P1. The MBR and the four control records stayed unchanged.

| Version evidence | Result |
| --- | --- |
| Installed Windows command prompt, `VER` | `4.00.950` |
| System Properties after boot from both HDD menus | `4.00.950` |
| File versions of EXPLORER.EXE, KERNEL32.DLL, USER.EXE and SHELL32.DLL | `4.0.0.950` |
| Fixed version fields in COMMAND.COM at file offset 14,619 | `4.0.0.256` |

The last row comes from the block starting with bytes `BD 04 EF FE`
in the 95,382-byte COMMAND.COM. Both file and product version fields
give the same value. This is a separate observation from the running
system's version. All five files above and IO.SYS, MSDOS.SYS and
WIN.COM matched byte for byte after the initial copy, the hardware
setup and the second restart.

## Trial and approval

The German CD showed the **F5 → V** review. Stopping there preserved
the entire VDI. On a fresh copy, the displayed trial code matched an
independent calculation from the MBR, configuration, boot sector and
startup files. After CD ejection, Notepad opened `C:\WINDOWS\RB95.TXT`
and showed the test line. The only write outside P1 advanced RBSTATE.A
to generation 7.

After shutdown, stopping before final confirmation with a matching
code produced zero writes. F6 still blocked installation. Both checks
preserved the entire VDI. Approval on the English CD changed 47 bytes
in two sectors. RBCFG.A reached generation 3 and RBSTATE.B reached
generation 8. A cold start from the German CD recognized the approval
without writing.

## Windows MBR and RetroBoot HDD menus

Three independent copies of the approved disk booted with no optical
drive or floppy attached. The control started from the Windows MBR.
The German and English copies each went through F6 before HDD startup.

### F6 installation and repair

Each CD checked the RTM bootstrap, drive and clock. The normalized
SHA-256 was
`36645aa7246f89fbb5e50c3785e67a0df5d051bd75c43bdecd4338e5a7161da6`.
The first two writes saved the complete stamped Windows MBR at LBA
11,518,969 and the comparison record at LBA 11,518,970. An independent
calculation reproduced that record from the MBR, configuration,
FAT16 boot sector and three startup files. The last write switched
LBA 0. Bytes 440–511 stayed intact. The entire 8 GB disk matched the
prediction for each language.

| Check | German CD, writes | English CD, writes | Result |
| --- | ---: | ---: | --- |
| Windows 95 B bootstrap with the RTM stamp before installation | 0 | 0 | Blocked |
| Install on the approved RTM copy | 77 | 77 | Installed |
| Cold inspection | 0 | 0 | Intact |
| Zeroed first 440 bytes after installation | 0 | 0 | Blocked |
| Windows MBR returned with another valid time | 0 | 0 | Blocked |
| Exact Windows MBR returned | 1 | 1 | Repaired LBA 0, whole disk matched |
| Changed time in the saved copy | 0 | 0 | Blocked |

The changed stamp bytes were `80 51 33 09`. Before installation,
midnight, 23:59:59 and 09:33:51 all reached confirmation on the English
CD. A change to another valid time **after** review blocked installation.
Drive `0x81`, 60 seconds, invalid BCD, 24 hours, a missing stamp, a
changed prefix and single-bit changes at offsets 0, 217, 224 and 439
were also blocked. All these checks recorded zero writes.

### HDD-only results

Both menus identified the single approved installation as
**Windows 95 RTM**, P1, FAT16, VBR `0x0000003F`. **Enter** started
Windows. Notepad showed the test line on all three HDD boots. Both
menu runs also opened System Properties. After normal shutdown the
marker, boot sector and three startup files matched their inputs.
Both FATs agreed and the clean bit was set. All three MBRs and every
byte outside P1 matched their respective pre-boot copies.

This evidence covers one German OEM CD as the first system on P1
in QEMU. Other media, P2/P3, an installation alongside another
approved system, other BIOS implementations and physical hardware
remain open.

## Disk comparisons

The IDE trace counts every sector write, including repetitions. The last two columns compare each complete 8 GB input with its powered-off result. HDD-only runs start from separate copies. The table follows the successful path.

| Session | Sectors written | Writes outside P1 | Changed sectors | Changed bytes |
| --- | ---: | --- | ---: | ---: |
| CD copy | 89,258 | 4 MBR, 6 EBR | 76,378 | 32,814,013 |
| First F5, DE | 21,224 | 1 RBSTATE.B, 1 MBR | 10,792 | 5,098,078 |
| Second F5, EN | 2,105 | 0 | 895 | 371,332 |
| Trial, DE | 1,326 | 1 RBSTATE.A | 762 | 304,080 |
| Approval, EN | 2 | 1 RBCFG.A, 1 RBSTATE.B | 2 | 47 |
| Windows MBR | 1,180 | 0 | 722 | 286,170 |
| DE HDD menu | 1,312 | 0 | 722 | 286,281 |
| EN HDD menu | 1,312 | 0 | 722 | 286,281 |

### SHA-256

| Region | SHA-256 |
| --- | --- |
| P2 unchanged | `11a2a413f83f8a1331f691fcd1e7dfdc1a711eca0774a771a42db93521fc4b23` |
| P3 unchanged | `a130db24a7ef58a3c5e8df5e1576d83cc106b3d54a30eba4b306b8a16232e3d9` |
| L1 unchanged | `2a80b36faeef7ab375bc06ea9b526d0ffd2d5bc96ab94fc822bfc20dd84c94f4` |
| L3 unchanged | `9ac245ddadae15642d85bc398858ad1e993f3f0cd3794b1d168ef340d1fc1812` |
| P1 at handoff | `8fb4c336072b56ed1cb35fee977e1214db917e657f4816cc0835a62aad6b49e4` |
| L2 at handoff | `aaf6423c46ff1f18d726a35706cae7ba7723df3b4e03ab77924468d7ce75fb35` |
| P1 after approval | `b8db3da5b810b12196610284d342acaa60ecec0baa50b869e31fe73dd71c673e` |
| L2 after approval | `7cff11fe251ea57b75987e6e4fba5f9cd29a4b3e99c028c56970577fd8bf457c` |
| LBA 0 after CD copy | `8a9a884dd143b7483853df90095d9fea50d922208ba2956711f496b3ad932939` |
| LBA 0 after first F5 | `564b5570860136a3f13afdff0639157a2ae8b14eb6e6a8077400f15390428d72` |
| LBA 0 after approval | `564b5570860136a3f13afdff0639157a2ae8b14eb6e6a8077400f15390428d72` |
| LBA 0 after DE menu | `ef07a3d6bf750ed22d39925eb3c975107c336c9c173a53e23e5d84ef39319f8e` |
| LBA 0 after EN menu | `ef07a3d6bf750ed22d39925eb3c975107c336c9c173a53e23e5d84ef39319f8e` |
| P1 boot sector after approval | `8980974ac9c5b0589319c907165938c86f5706a2bb7183c0b68360e1d59f8630` |
