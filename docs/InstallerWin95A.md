# Windows 95 A (OSR1) on P1

[Deutsch](InstallerWin95A.de.md) · [Compatibility matrix](InstallerCompatibility.md) · [RTM comparison](InstallerWin95RTM.md)

The German `GER_CDFULL` CD reached the Windows 95 desktop on P1.
**System Properties displayed `4.00.950a`**. The `VER` output and the
MBR boot code matched RTM. The installer therefore keeps
separate profiles even though F6 can use one check for the boot code.

## Disk and installation

The reference disk contained 8,000,000,000 bytes. **1**, **6** selected
P1 and the built-in `win95osr1` profile. Only P1 was assigned, with CHS
FAT16, type `0x06`, LBAs 63–3,148,739. Both language builds blocked
the P2 FAT32 selection without writing.

The private offline guest used QEMU 10.0.13 with TCG, SeaBIOS 1.16.3,
`pc-i440fx-8.2`, CPU `486`, 32 MiB RAM, standard VGA, IDE and no NIC.
Reboots ended the emulator process. Each continuation used a separate
copy of a stopped disk.

The German wizard saved the draft and committed the plan in two writes.
Preparing P1 took seven more writes. With the backup detached, the
English CD handed over to the guest with one write to RBSTATE.A,
generation 5. All three full disks matched independently computed
images. The backup remained unchanged. The installation started from
a byte-identical copy of the handoff disk. **F8** rescue and the
blocked **F5** and **F6** paths on the empty target wrote nothing.
Cancelling the first English F5 restart after the copy also preserved
the entire disk.

The CD had no El Torito boot entry. A temporary read-only floppy used
WINBOOT.SYS as IO.SYS, COMMAND.COM and SMARTDRV from the OSR1 CD,
plus HIMEM.SYS, OAKCDROM.SYS and MSCDEX from a Windows 98 startup
disk. C: was empty with 1,611,890,688 bytes free. D: was `GER_CDFULL`.
The copy phase ran with the default TCG clock.

```dos
A:\SMARTDRV
D:
CD \WIN95
SETUP
```

ScanDisk ran before the standard installation in `C:\WINDOWS`. Mail,
fax, online service and startup disk creation were skipped. The kit
contains no guest media, Windows files or installed disk.

## MBR and volume boot sector

Setup issued this sequence **twice** outside P1. It wrote LBA 0,
then the EBRs at LBAs 10,474,380, 11,518,605 and 11,647,125, then
LBA 0 again. All three EBRs ended byte-identical to their inputs.
Only 202 bytes of the MBR changed, all in the first 440 bytes. The
disk ID and partition table survived. The full MBR and the P1 boot
sector matched the respective [RTM results](InstallerWin95RTM.md#sha-256)
after the copy. The OEM field read `MSWIN4.0`, the VBR CRC32 was
`0x237222CE` and the FAT16 geometry and serial stayed intact.

## First restart under three clock settings

All five attempts started from the same post-copy image. The direct
boots used the Windows MBR and the Windows CD. F5 used the indicated
installer CD, wrote RBSTATE.B generation 6, transferred to P1 and
then let the Windows CD take its place. Each run wrote the MBR once.
Only bytes 220–223 changed from the post-copy MBR.

| Path | QEMU clock | MBR bytes 218–223 in stored order | Sectors written | Result |
| --- | --- | --- | ---: | --- |
| Windows MBR | Default | `00 00 80 39 17 20` | 7,969 | Stalled |
| F5, EN | Default | `00 00 80 41 18 20` | 7,970 | Stalled |
| Windows MBR | `shift=3` | `00 00 80 35 23 20` | 15,191 | Registry error |
| F5, DE | `shift=3` | `00 00 80 37 20 20` | 15,193 | Registry error |
| F5, DE | `shift=4` | `00 00 80 11 23 20` | 21,237 | Hardware setup and requested restart |

With the default clock, the 7,969 writes after the F5 state update
matched the direct boot in order, LBA and length. With the RTM setting
`-icount shift=3,align=off,sleep=on`, the two traces differed but both
boots showed the same registry error. Both failures occurred without
RetroBoot as well. The specific cause remains open.

The successful retry used `-icount shift=4,align=off,sleep=on`. The time
zone was accepted and the printer wizard cancelled. All subsequent
Windows boots retained that clock. No failed disk or registry recovery
was used to continue installation. The change applied to the emulator
alone.

## Second restart and version evidence

The English F5 path resumed P1. The installer CD was ejected after
transfer. The desktop opened. `VOL` reported `5242-490E`. A DOS window
in `C:\WINDOWS` created a file with `echo retroboot p1 osr1>rb95a.txt`.
After normal shutdown, the file contained the expected line followed
by one CRLF. The MBR and L2 were unchanged and the two FAT copies
matched with the clean bit set.

| Source | Observed value |
| --- | --- |
| Floppy and installed Windows prompt, `VER` | `4.00.950` |
| System Properties on the desktop | `4.00.950a` |
| EXPLORER.EXE, KERNEL32.DLL and USER.EXE, file versions | `4.0.0.950` |
| SHELL32.DLL, file and product versions | `4.0.0.951` and `4.0.0.950` |
| COMMAND.COM, file and product versions | `4.0.0.256` |

The fixed version blocks start with bytes `BD 04 EF FE` at file offsets
803,580 in SHELL32.DLL and 14,619 in COMMAND.COM. These five files
plus IO.SYS, MSDOS.SYS and WIN.COM matched byte for byte after the
copy, hardware setup and second restart.

## Trial and approval

A cancelled **F5**, **V** trial left the complete disk unchanged. On a
fresh copy, an independent calculation matched the code displayed by
the German installer. After confirmation and transfer, the CD was
ejected. Windows opened the marker in Notepad and shut down normally.
The only write outside P1 was RBSTATE.A, generation 7.

Cancelling after entering the correct code preserved the whole disk.
F6 still refused installation while approval was pending. Approval on
the English CD wrote RBCFG.A generation 3 and RBSTATE.B generation 8.
Only 48 bytes changed. The German CD recognized the approved system
after a cold start without writing.

## F6 installation and repair

For the built-in RTM and OSR1 profiles on FAT16, F6 checks the same
440 bytes of boot code. It validates drive `0x80` and the BCD time
separately. Replacing only bytes 220–223 with zeros for the comparison
gives SHA-256
`36645aa7246f89fbb5e50c3785e67a0df5d051bd75c43bdecd4338e5a7161da6`
on both editions. A private profile derived from either template does
not inherit this permission.

Each CD first saved the complete, stamped Windows MBR at LBA 11,518,969
and wrote the comparison record at LBA 11,518,970. An independent
calculation reproduced this record from the MBR, configuration,
P1 boot sector and IO.SYS, MSDOS.SYS and COMMAND.COM. The last write
switched LBA 0 and preserved bytes 440–511. All 8,000,000,000 bytes
matched the prediction for each language.

| Check on a copy | DE writes | EN writes | Result |
| --- | ---: | ---: | --- |
| Windows 95 B boot code with the OSR1 stamp | 0 | 0 | Blocked |
| Approved OSR1 installation | 77 | 77 | Loader installed |
| Cold inspection | 0 | 0 | Intact |
| First 440 bytes zeroed after installation | 0 | 0 | Blocked |
| Windows MBR returned with another valid time | 0 | 0 | Blocked |
| Exact Windows MBR returned | 1 | 1 | LBA 0 repaired, entire disk matched |
| Another valid time in the saved copy | 0 | 0 | Blocked |

Before installation the English CD allowed midnight, 23:59:59 and
09:33:51 (stamp bytes `80 51 33 09`) to reach confirmation. A change
to another valid time after review blocked the switch. Further
rejections covered drive `0x81`, 60 seconds, invalid BCD, 24 hours,
a missing stamp, a changed prefix at offset 219 and individual bit
flips at offsets 0, 217, 224 and 439. All these checks recorded zero
writes.

## HDD-only starts

Three separate copies started without a floppy or optical drive. The
first booted directly from the approved Windows MBR. On the other two,
**Enter** started Windows 95 OSR1 from P1 in the German and English
RetroBoot menus. All three reached the desktop and showed the expected
line in Notepad. System Properties in both menu runs showed
`4.00.950a`. After each shutdown the marker, eight system files and
P1 boot sector matched the reference. Both FATs agreed and the clean
bit was set. No writes reached the MBR, any EBR or another partition.

The result applies to this German CD as the first system on P1 in
QEMU. Other media, P2/P3, coexistence with another approved system,
different BIOS implementations and physical hardware remain open.

## Disk comparisons

The IDE trace counts every sector write, including repetitions. The
last two columns compare all 8 GB before and after each session on
the successful path. Each HDD-only run uses its own starting disk.

| Session | Sectors written | Writes outside P1 | Changed sectors | Changed bytes |
| --- | ---: | --- | ---: | ---: |
| CD copy | 95,417 | 4 MBR, 6 EBR | 81,729 | 34,979,567 |
| First F5, DE | 21,237 | 1 RBSTATE.B, 1 MBR | 11,135 | 5,244,343 |
| Second F5, EN | 2,291 | 0 | 1,061 | 411,707 |
| Trial, DE | 1,413 | 1 RBSTATE.A | 860 | 336,167 |
| Approval, EN | 2 | 1 RBCFG.A, 1 RBSTATE.B | 2 | 48 |
| Windows MBR | 1,314 | 0 | 562 | 203,652 |
| DE HDD menu | 1,314 | 0 | 562 | 203,653 |
| EN HDD menu | 1,314 | 0 | 562 | 203,653 |

### SHA-256

| Region | SHA-256 |
| --- | --- |
| P2 unchanged | `11a2a413f83f8a1331f691fcd1e7dfdc1a711eca0774a771a42db93521fc4b23` |
| P3 unchanged | `a130db24a7ef58a3c5e8df5e1576d83cc106b3d54a30eba4b306b8a16232e3d9` |
| L1 unchanged | `2a80b36faeef7ab375bc06ea9b526d0ffd2d5bc96ab94fc822bfc20dd84c94f4` |
| L3 unchanged | `9ac245ddadae15642d85bc398858ad1e993f3f0cd3794b1d168ef340d1fc1812` |
| P1 at handoff | `8fb4c336072b56ed1cb35fee977e1214db917e657f4816cc0835a62aad6b49e4` |
| L2 at handoff | `fab6a5d01711931a1a921006f7d16ac83d1dc91a74bf5b3549f22d4e5b933568` |
| P1 after approval | `8feb7021b67780b8cef74c416ae81689a8e532369d6cdb97e386c1a268abfacc` |
| L2 after approval | `94c13ca798efe7e8197b34bce2a7bebb66606f01b298eb39fdf6b5adecf64b75` |
| LBA 0 after CD copy | `8a9a884dd143b7483853df90095d9fea50d922208ba2956711f496b3ad932939` |
| LBA 0 after first F5 | `b7a64df90002987062f0e387292ff05db76aa4f0550164decd97c4da25e52d43` |
| LBA 0 after approval | `b7a64df90002987062f0e387292ff05db76aa4f0550164decd97c4da25e52d43` |
| LBA 0 after DE menu | `ef07a3d6bf750ed22d39925eb3c975107c336c9c173a53e23e5d84ef39319f8e` |
| LBA 0 after EN menu | `ef07a3d6bf750ed22d39925eb3c975107c336c9c173a53e23e5d84ef39319f8e` |
| P1 boot sector after approval | `8980974ac9c5b0589319c907165938c86f5706a2bb7183c0b68360e1d59f8630` |
