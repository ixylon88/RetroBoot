# Windows 95 B OSR2.0 on P2 and the differences from OSR2.1

[Deutsch](InstallerWin95B20.de.md) · [Compatibility](InstallerCompatibility.md) · [OSR2.1](InstallerWin95B.md)

**28 December 2026.** The German OSR2.0 CD completed Setup on P2 FAT32.
The Windows MBR and both RetroBoot HDD menus booted to the desktop.
The existing **2**, **2** selection works for both German B CDs. Both
installed the same MBR code but different copies of `IO.SYS`. A trial
on one copy cannot stand in for the other.

## Two German CDs

The release labels below identify the supplied CDs. The volume dates
come from ISO 9660. The optional USB supplement was absent from the first
CD and was left uninstalled in the [OSR2.1 run](InstallerWin95B.md).
Neither CD had an El Torito boot entry.

| Source | OSR2.0 | OSR2.1 |
| --- | --- | --- |
| Volume and date | `WINDOWS95B`, 1996-09-05 | `DEW95_FULL`, 1997-05-01 |
| All files / files under `WIN95` | 2,462 / 54 | 2,463 / 56 |
| Only on this CD, outside `WIN95` | `AUTORUN.INF`, `AUTORUN/AUTORUN.EXE`, two files in `OTHER/IE30` | `OTHER/IE302/MSIE302.EXE`, two files in `OTHER/USB` |
| Only on this CD, under `WIN95` | None | `WINBOOT.SYS`, `RMM.PDR` |

All 2,458 common paths matched in length and SHA-256, including all 30
CABs in `WIN95`. The two additional loose files affect Setup even without
running `USBSUPP.EXE`.

## Repeatable starting point

The [8 GB reference disk](../profiles/rb-8g-chs255.json) held one
assignment. **2**, **2** selected P2 and `win95osr2`. P2 was the only
visible volume, FAT32 type `0x0B`, LBAs 3,148,740–6,297,479, 4 KiB
clusters. On separate cold starts, the German installer wrote two
sectors for the draft and plan, then 13 for preparation. The English CD
wrote one state sector for handoff with the backup detached. The backup
digest stayed unchanged. All three images matched independent predictions.

Setup ran on a copy of the predicted handoff. A full guest disk comparison
against the actual wizard handoff and the earlier OSR2.1 handoff found
**zero differing bytes**. F8 rescue, the blocked F5 restart and the
premature F6 attempt each wrote zero sectors.

The private offline guest used QEMU 10.0.13, TCG, `pc-i440fx-8.2`, CPU
`486`, SeaBIOS 1.16.3, IDE, standard VGA and no NIC. Windows ran with
32 MiB RAM. A read-only startup floppy used `WINBOOT.SYS` as `IO.SYS`
and `COMMAND.COM` from the OSR2.0 CD's `PRECOPY1.CAB`, plus `SMARTDRV`
from the same CD. HIMEM, OAKCDROM and MSCDEX came from a Windows 98
startup disk. The empty `C:` showed `5272-42F5` and 1,608,982,528 bytes
free. After `SMARTDRV`, `D:\WIN95\SETUP.EXE` ran ScanDisk and copied the
standard selection to `C:\WINDOWS` with the default TCG clock. The
additional startup disk was skipped. Every subsequent start used a fresh
copy of a powered-off disk.

## What identifies the installed system?

| Observation before any USB update | OSR2.0 CD | OSR2.1 CD |
| --- | --- | --- |
| System Properties | `4.00.950 B` | `4.00.950 B` |
| DOS prompt, `VER` | `4.00.1111` | `4.00.1111` |
| `SYSTEM.DAT`, `VersionNumber` | `4.00.1111` | `4.00.1111` |
| `SYSTEM.DAT`, `SubVersionNumber` | Space + `B` | Space + `B` |
| `IO.SYS` source, 214,836 bytes each | `WINBOOT.SYS` in `PRECOPY1.CAB` | Loose `WINBOOT.SYS` |
| `RMM.PDR` | 13,229 bytes, `4.0.0.950` | 13,294 bytes, `4.0.0.1112` |

Both offline registries contained matching length-delimited string records.
The installed `IO.SYS` files matched their respective sources byte for byte.
The later `RMM.PDR` matched the loose file on the second CD. Ten other
files compared equal across installations, including `MSDOS.SYS`,
`COMMAND.COM`, `WIN.COM`, `EXPLORER.EXE`, `KERNEL32.DLL`, `SHELL32.DLL`,
`USER.EXE` and the three drivers discussed below.

### Where 4.03.1214 comes from

The following is a **package inspection**. Neither guest ran the update.
On the second CD, `OTHER/USB/USBSUPP.EXE` contains `WDMUSB.EXE`, which
contains `DETROIT.INF`. Its default installation invokes
`DetroitVersion_add.reg` to set `VersionNumber` under
`HKLM\Software\Microsoft\Windows\CurrentVersion` to **`4.03.1214`**.
The uninstall section invokes `RestoreVersion.reg` to set `4.00.1111`
and a space followed by lowercase `b`.

The package also ships binaries. File versions include `4.3.0.1212`
for `KERNEL32.DLL`, `NTKERN.VXD` and `VMM.VXD`, and `4.3.0.1214`
for `USBD.SYS`, `USBHUB.SYS`, `UHCD.SYS` and `OPENHCI.SYS`.
[Microsoft KB158238][ver] explains why System Properties can still show
B after installation and points to the installed **USB Supplement to OSR2**
entry and `NTKERN.VXD`. [KB181661][files] lists the update contents.
Media revision, installed supplement and individual file versions are
separate observations.

[ver]: https://www.betaarchive.com/wiki/index.php/Microsoft_KB_Archive/158238
[files]: https://www.betaarchive.com/wiki/index.php/Microsoft_KB_Archive/181661

## Why the first restart matters

| OSR2.0 from the same first shutdown | Direct Windows MBR | German CD, F5 |
| --- | --- | --- |
| Default TCG clock | IOS protection error | IOS protection error |
| `-icount shift=3,align=off,sleep=on` | Configuration completed | Configuration completed |

The virtual CPU stayed at `486`. No Windows patches were installed. Each
failed copy was discarded. Even those starts wrote the MBR before
stopping. Changing the clock on a clean copy was enough to finish the
first restart by either route.

A second direct boot with the default clock reproduced the IOS error on
OSR2.0. On OSR2.1 one attempt stopped progressing after the configuration
files were updated and another gave the IOS error. Two further direct
runs with QEMU `-d int`, one per CD, each recorded **one x86 divide error**
(`v=00`, `i=0`) and displayed the IOS message. With instruction counting,
both traced runs passed that point with zero such events. Those diagnostic
runs ended during device setup.

Two additional cold starts from the same post-copy disks, without a CD,
recorded the failing instruction with QEMU `-d int,in_asm`. Both showed
the IOS message. The exception address matched the earlier traces. A 32-bit
unsigned `DIV` used `ECX` as its divisor. In both additional runs
`EDX:EAX` held 10,000,000,000 and `ECX` held 2. The quotient 5,000,000,000
exceeds the unsigned 32-bit limit of 4,294,967,295. This is a
[quotient overflow][div] with a nonzero divisor. The earlier traces
recorded divisors of 1 and 2 at the same instruction.

This fits the timing loop described in [Microsoft KB192841][kb] for the
AMD K6-2 at 350 MHz and above. Both CDs supplied the same `IOS.VXD`,
`ESDI_506.PDR` and `SCSIPORT.PDR` at `4.0.0.1111`. The update lists
`4.00.1113`, `4.00.1118` and `4.00.1112`, respectively. The fault address was not resolved
using driver symbols. An equivalent CPU frequency and the causes of the
earlier RTM and OSR1 failures remain unknown.

[kb]: https://www.betaarchive.com/wiki/index.php/Microsoft_KB_Archive/192841
[div]: https://eun.github.io/Intel-Pentium-Instruction-Set-Reference/data/div.html

## From Setup to the first approved boot

1. Under the normal clock, the file copy issued the same sequence
   outside P2 **twice**. The decimal LBAs were
   `0, 10474380, 11518605, 11647125, 0`.
   All three EBRs finished unchanged. Windows replaced 349 of the first
   440 bytes of LBA 0. Bytes 440–511, including the disk ID, partition
   table and signature, were preserved. The resulting MBR and P2 sectors
   +0, +1, +2, +6, +7 and +8 matched the OSR2.1 copy stage byte for byte.
2. With instruction counting, the first German **F5** restart wrote state
   B generation 6 before Windows updated MBR offsets 220–223. The second
   **F5** start from the English CD kept every write in P2. The Windows
   desktop was reached and `C:\WINDOWS\RB95.TXT` was created.
3. On the German CD, **F5 → V** displayed the independently calculated
   trial code and saved state A generation 7. After handoff, Notepad
   displayed the expected line. The code still matched after shutdown.
   Stopping at the restart, trial and approval prompts on separate
   copies, and trying F6 before approval, each left the disk unchanged.
4. Approval from the English CD wrote configuration A generation 3
   (LBA 11,518,953), then state B generation 8 (LBA 11,518,965).
   A cold German F5 check saw approved P2 with VBR CRC32 `0x6191CE30`
   and wrote nothing.

After approval, the OSR2.0 and OSR2.1 MBRs differed only at offsets
221–223. The six bytes at 218–223 were `00 00 80 30 56 21` and
`00 00 80 34 29 09`, respectively. The drive number matched and the
clock differed. Among the six P2 sectors listed above only byte 493
of the live FSInfo sector (+1) differed, within the free cluster count.
The clock and the free cluster count do not identify a release.

### Changing just IO.SYS

On a disposable copy awaiting approval, replacing the contents of
`IO.SYS` with the OSR2.1 copy changed **628 bytes in three sectors**.
The first difference was at file offset 20,982, the last at 21,685.
A whole-disk comparison confirmed that nothing else changed, including
the MBR clock, directory entry and FAT chain. F5 refused the original
trial code and issued **zero writes**.

The [regression test](../tools/test_installer_verify.py) uses a synthetic
214,836-byte file. It checks offset 20,982, the final file byte at 214,835
and the first slack byte at 214,836. Either change inside the file blocks
confirmation. A change to slack still allows the approval prompt.

## F6 installation and repair

On each language CD, F6 first saved the complete Windows MBR and the
boot evidence on L2 at LBAs 11,518,969 and 11,518,970. LBA 0 came last
of 77 sector writes. Both 8 GB disks matched independently constructed
results in full. Cold F6 checks wrote nothing.

| Change after installation, tested in both languages | Result |
| --- | --- |
| Exact saved Windows MBR restored | Repair wrote only LBA 0 |
| Interrupted switch, 119 loader bytes followed by the Windows suffix | Repair wrote only LBA 0 |
| Windows MBR with the other installation's valid time | Refused, zero writes |
| All 440 bootstrap bytes cleared | Refused, zero writes |
| Saved MBR replaced with the other installation's MBR | Refused, zero writes |

Both repairs restored the expected disk byte for byte. Before installation
the English CD accepted midnight and 23:59:59 for review. It rejected a
missing stamp, drive `0x81`, invalid BCD, 60 seconds, 24 hours, a changed
byte at 219 and individual bit changes at 0, 217, 224 and 439. A valid time
changed after review also blocked the final write. All controls wrote
zero sectors.

## Three HDD-only starts

The approved Windows MBR and **Enter** on each installed RetroBoot menu
started Windows from separate copies without optical or floppy media.
All three reached the desktop and displayed the expected text in Notepad.
After shutdown, all twelve files compared above, the 18-byte test file
and the boot sector matched the approved installation. The two FATs
agreed and indicated a clean shutdown with no I/O error.

The three runs had identical write counts. Comparing the final P2 contents
with the direct Windows boot showed 14 different bytes in directory time
fields after the German menu and 22 after the English menu. The latter
included eight bytes in `USER.DAT`. No HDD-only start wrote outside P2.

These results apply to the supplied German OSR2.0 CD as the only system
on P2 FAT32 in QEMU. FAT16, P1/P3, coexistence, physical hardware and an
actual installation or removal of the USB supplement remain open.

## Disk comparisons

The IDE trace counts every sector write, including repetitions. The last
two columns compare the complete 8,000,000,000 bytes before and after each
session. The last three rows each start from a separate disk.

| Session | Sectors written | Writes outside P2 | Changed sectors | Changed bytes |
| --- | ---: | --- | ---: | ---: |
| CD copy | 169,927 | 4 MBR, 6 EBR | 154,918 | 66,633,981 |
| First F5, DE | 30,578 | 1 RBSTATE.B, 1 MBR | 20,608 | 7,744,471 |
| Second F5, EN | 5,057 | 0 | 3,879 | 1,226,491 |
| Trial, DE | 2,233 | 1 RBSTATE.A | 1,479 | 468,479 |
| Approval, EN | 2 | 1 RBCFG.A, 1 RBSTATE.B | 2 | 50 |
| Windows MBR | 2,184 | 0 | 1,429 | 449,966 |
| DE HDD menu | 2,184 | 0 | 1,429 | 449,966 |
| EN HDD menu | 2,184 | 0 | 1,429 | 449,966 |

### SHA-256

| Region | SHA-256 |
| --- | --- |
| P1 unchanged | `8274dfceb620fbf219a21ab0048d337d15289bde695db85791ae1c73afd15164` |
| P3 unchanged | `a130db24a7ef58a3c5e8df5e1576d83cc106b3d54a30eba4b306b8a16232e3d9` |
| L1 unchanged | `2a80b36faeef7ab375bc06ea9b526d0ffd2d5bc96ab94fc822bfc20dd84c94f4` |
| L3 unchanged | `9ac245ddadae15642d85bc398858ad1e993f3f0cd3794b1d168ef340d1fc1812` |
| P2 at handoff | `c05767ac46d36779f08a68972726f9b0966d0843420ea2578538a290e380832b` |
| L2 at handoff | `d6025f36700075899cd2a11324ec4d75ff21f3f6fbc1579a4c6aa4c688b94a8a` |
| P2 after approval | `3ecf4c9bf4b5c56784af0fb9d0714687327ff1e169dc9594b6f0f90ca302e60f` |
| L2 after approval | `e867feb2d51bd1c43feaa8bd9b398f1ac31efd9de9764a4f38c70e7e46c8d8bf` |
| LBA 0 after file copy | `6aaab1e2b8fbf0f61f5defe67d11f1718a5230927a28d0616fc804d71816b923` |
| LBA 0 after approval | `d61e95806cca2e58df590019b27ef62bdcec6cfc96d8d73dce5d44d93137d59e` |
| LBA 0 after F6, DE and EN | `acc22cd4bb7f31e45af7105f4812dd3c968597c730978e1e677a642a50a438a8` |
| P2 boot sector after approval | `256ca4dbc8882df5ad4049f3d5f29082f0777f25095f1ba959be188b2bf85ada` |
| RetroBoot-Installer.zip | `8c86d69e552e7bcd55885e3ddff8fc2d0ec1e10949f10324ab660f9b2d8966e0` |
