# Windows 95 B on P2 with the installer wizard

[Deutsch](InstallerWin95B.de.md) · [Compatibility](InstallerCompatibility.md) · [Installer](Installer.md#hdd-startup-and-mbr-repair)

This run used the German OSR2.1 CD without installing its USB supplement.
The [OSR2.0 comparison](InstallerWin95B20.md) covers the earlier CD,
both versions of `IO.SYS` and the optional update.

**28 December 2026.** This run started with a fresh copy of the
[8 GB reference disk](../profiles/rb-8g-chs255.json). Windows 95 B was the
first and only installation, with P2 as its own `C:` drive. The earlier
[T12 run](T12.md#releasing-p2-after-ms-dos-622) installed Windows 95 B
after MS-DOS on a disk prepared with different tools.

**Result.** Both Setup restarts through **F5**, the trial and approval
passed. At `4222208`, **F6** blocked installation without writes.
The [follow-up](#f6-and-the-retroboot-menu) verified the Windows MBR,
installed the loader and booted Windows from P2 through both language
versions of the menu.

## Setup and evidence

The initial revision was `4222208` on `historical`. QEMU 10.0.13 used TCG,
`pc-i440fx-8.2`, a 486, VGA, SeaBIOS 1.16.3 and an IDE disk configured
with logical CHS 973/255/63. The wizard reported 972/255/63.
The VM had no network adapter. Standalone wizard and CD checks used 16 MiB.
Windows sessions used 32 MiB.

1. On the German RetroBoot CD, the wizard saved one `win95osr2` entry for
   P2 and its plan. The trace showed two sector writes on L2. A cold start
   prepared FAT32 in 13 writes, including the two state records, eight
   filesystem sectors and three partition table sectors. The paired backup
   disk retained its SHA-256 digest.
2. With the backup detached, the English CD handed off P2 in one more
   state write. After each of the three steps the entire disk matched
   the independently generated image. **F8** on the German CD issued no
   writes on a writable copy. On two more copies before Windows Setup,
   **F5** blocked the restart at LBA `0x00300BC4` and **F6** required
   approval first. Both traces recorded zero writes and both images
   remained byte-identical to their input.
3. P2 occupied LBAs 3,148,740–6,297,479, type `0x0B`, with 4 KiB
   clusters. P1, P3 and all three logical volumes were hidden.
   A private startup floppy used the Windows 95 B real-mode system files
   with HIMEM, the CD driver and MSCDEX from a Windows 98 SE startup disk.
   The empty `C:` showed `5272-42F5` and 1,608,982,528 bytes free.
   `D:` showed `DEW95_FULL`.
4. After `SMARTDRV`, the German CD's `D:\WIN95\SETUP.EXE` ran ScanDisk
   and installed the standard selection in `C:\WINDOWS`. The option to create
   another startup disk was declined. The OSR 2.1 designation refers to the
   supplied medium. The CD included `OTHER\USB\USBSUPP.EXE`. The optional USB
   supplement was left uninstalled.

## What Setup wrote before the first restart

The IDE trace showed two passes outside P2. In each pass the writes
addressed the MBR, the three extended boot records (EBRs) in chain order,
then the MBR again. A comparison of all 8,000,000,000 guest bytes after
power-off found a different result from simply counting write requests.

| Region | Sectors written, counting repeats | Final difference |
| --- | ---: | --- |
| MBR at LBA 0 | 4 | 349 of the first 440 bytes changed. The disk ID, partition table and signature survived |
| EBRs at LBAs 10,474,380, 11,518,605 and 11,647,125 | 6 | All three 512-byte sectors matched |
| P2 | 169,912 | 154,917 sectors changed |
| All other sectors | 0 | Identical |

All 6,387,844,608 bytes outside the MBR and P2 matched the handoff disk,
including the EBRs and both pairs of L2 records. This rules out a lasting
change in that region. The final image alone cannot establish what each
intermediate write contained.

P2 retained its serial `0x527242F5` and the BPB at offsets 11–64. In the
32-sector reserved area, only relative sectors 0, 1, 2, 6, 7 and 8 changed.
The boot sectors at 0 and 6 matched, as did their extensions at 2 and 8.
The FSInfo sectors at 1 and 7 differed only within the free cluster count
and next free cluster hint. The FATs matched and indicated a clean volume.

## Two Setup restarts through F5

The initial floppy session used the default TCG clock. From the first
Windows restart onward the VM used `-icount shift=3,align=off,sleep=on`.
Each start used a separate copy of the preceding powered-off disk.

1. Cancelling on the English CD after entering the disk ID left the
   entire disk unchanged. On the German CD, **F5** wrote state generation
   6 to L2 and booted P2 directly. The Windows CD replaced the RetroBoot
   CD after the handoff. Plug and Play configuration completed, the time
   zone was accepted and the printer wizard was cancelled.
2. On the English CD, **F5** started P2 again. The CD was ejected at
   handoff. Windows reached the desktop. In a DOS window, `VER` reported
   `4.00.1111` and `VOL` reported `5272-42F5`. A write and read with
   `ECHO` and `TYPE` created and checked `C:\WINDOWS\RB95.TXT`.
   After a normal shutdown the file contained the expected 18 bytes,
   including CRLF. All writes in this session stayed in P2.

### Two different MBRs from the same input

The first restart recorded an L2 write followed later by an MBR write.
Only offsets 220–223 (zero-based) in the MBR changed. Repeating that
restart from an identical copy of the first Setup shutdown changed the
same four bytes. Comparing the two resulting MBRs showed differences at
offsets **221 and 222** only. The disk ID and the partition table matched.

The two copies had the same P2 boot sector, both boot extensions, and the
same contents and cluster chains for `IO.SYS`, `MSDOS.SYS` and
`COMMAND.COM`. Only the MBR differed among the inputs to the trial code.
Independent calculations produced two different codes. Approval therefore
requires the code from the actual trial on the same disk. The clock tests below
isolate the variable bytes.

## Trial, approval and F6

On a copy of the completed installation, **F5 → V** on the English CD
reached the final prompt and **Esc** cancelled without writes. The German
CD then started the trial from the same input. The displayed code matched
the independent calculation. With the CD ejected after handoff, Windows
reached the desktop and Notepad displayed the saved text. After shutdown
the code still matched. The test file and boot files matched byte for byte.

| Cold check on a fresh copy | Result | Sectors written |
| --- | --- | ---: |
| German CD, return from trial | Correct code, then Esc at the approval prompt | 0 |
| German CD, F6 before approval | Approval required | 0 |
| English CD, explicit approval | Configuration A generation 3, then state B generation 8 | 2 |
| German CD, F5 after approval | Approved P2, VBR CRC32 `0x6191CE30` | 0 |
| German and English CDs, F6 after approval | Unrecognized bootstrap, installation blocked | 0 each |

All read-only copies were byte-identical to their inputs. The approval
writes affected only LBAs 11,518,953 and 11,518,965. The installation
kept ID `0x0000000000000001` and revision 1.

The F6 diagnostic named LBA `0x00AFC3F9`. This is the sector reserved
for the saved MBR. It contained 512 zero bytes, so
the F6 implementation at `4222208` checked the current MBR. The Windows
bootstrap matched none of the three allowed cases. No MBR repair or
loader installation took place.

## HDD-only boot

A separate copy of the approved disk started with no CD or floppy
attached. The unchanged Windows MBR booted the installed system.
Notepad opened the saved file with the expected text. **System
Properties** reported `4.00.950 B` on the same installation where
`VER` reported `4.00.1111`. This verifies the Windows startup path.
The initial run did not exercise the RetroBoot HDD menu.

## Write trace and final disk differences

Each row compares the guest disk with its immediate input. The IDE trace
counts sectors written, including repeated writes. The final two columns
count differences across the full 8 GB after power-off.

| Session | Sectors written | Writes outside P2 | Changed sectors | Changed bytes |
| --- | ---: | --- | ---: | ---: |
| Setup from CD | 169,922 | MBR, 3 EBRs | 154,918 | 66,634,157 |
| F5, first restart | 29,064 | L2 B, MBR | 18,883 | 7,222,731 |
| F5, independent repeat¹ | 29,638 | L2 B, MBR | 19,712 | 7,472,257 |
| F5, desktop and file | 5,057 | – | 3,880 | 1,227,384 |
| F5 → V, trial | 2,233 | L2 A | 1,480 | 468,713 |
| Approval | 2 | L2 A + B | 2 | 50 |
| Windows HDD boot | 2,110 | – | 1,430 | 450,139 |

¹ The repeat also started at the end of CD Setup. Only the original
branch continued to the desktop test. The L2 references denote state B
(11,518,965), state A (11,518,961) and, for approval, configuration A
and state B.

After each step the FAT copies matched and indicated a clean volume.
Both configuration and both state sectors on L2 matched the independently
calculated records.

### SHA-256

| Extent | SHA-256 |
| --- | --- |
| P1 unchanged | `8274dfceb620fbf219a21ab0048d337d15289bde695db85791ae1c73afd15164` |
| P3 unchanged | `a130db24a7ef58a3c5e8df5e1576d83cc106b3d54a30eba4b306b8a16232e3d9` |
| L1 unchanged | `2a80b36faeef7ab375bc06ea9b526d0ffd2d5bc96ab94fc822bfc20dd84c94f4` |
| L3 unchanged | `9ac245ddadae15642d85bc398858ad1e993f3f0cd3794b1d168ef340d1fc1812` |
| P2 after handoff | `c05767ac46d36779f08a68972726f9b0966d0843420ea2578538a290e380832b` |
| P2 after CD Setup | `806ac8109fa6e54ee4f01c6fbb1142f26823a70c3d1601015c9634775caad000` |
| P2 after first F5 | `4d3dca49657b6dfe5ca7b08df4eeb7eebf23d4590acca43d81e06b76f1a89d89` |
| P2 after desktop test | `aa02683d8ada920102349bd8d5c2a5409e3b64341e50155c0c59f61333940116` |
| P2 after trial and after approval | `4713a5992f80fd21dbb82d34543def2553fa59bd251dff47c3913c3b9b8dc53a` |
| P2 after HDD boot | `2e7f66e2e35eca968cde5835d18d2c14e80ac7e666e43099432bb202eabfdc72` |
| L2 after approval and after HDD boot | `e867feb2d51bd1c43feaa8bd9b398f1ac31efd9de9764a4f38c70e7e46c8d8bf` |
| P2 boot sector after Setup | `256ca4dbc8882df5ad4049f3d5f29082f0777f25095f1ba959be188b2bf85ada` |
| MBR bytes 0–439, CD Setup | `6607f7b50753db32939576cd1f1e232a0809f82228c95ac789101ea23944a6d2` |
| MBR bytes 0–439, first F5 | `9f0a9f7a9f9abd3fb5c62516a4531706e5ec01e39dde18eceb1d36f4e0f6f9c3` |
| MBR bytes 0–439, repeat | `c0c02613feb12d026e773d408b4cac00c3f25c7aa648fc1de7945dd78c9d7874` |

## Controlled clock tests

Four further copies of the approved disk started with the Windows MBR
from CD Setup. Only the six bytes at offsets 218–223 varied in the input.
QEMU used a fixed RTC base and `clock=vm`. The two six-zero cases each
wrote LBA 0 once, on the third IDE write. The only changed MBR bytes were
220–223. Both controls left LBA 0 untouched.

| RTC base | Input bytes | Final bytes | MBR writes |
| --- | --- | --- | ---: |
| 14:16:05 | `00 00 00 00 00 00` | `00 00 80 07 16 14` | 1 |
| 19:47:05 | `00 00 00 00 00 00` | `00 00 80 07 47 19` | 1 |
| 14:16:05 | `7C B9 00 00 00 00` | `7C B9 00 00 00 00` | 0 |
| 14:16:05 | `7C B9 00 01 31 D2` | `7C B9 00 01 31 D2` | 0 |

The fixed code in both Setup restarts matches the first bootstrap digest
above when only the drive and time bytes are zeroed. [F6 checks those four
bytes separately](InstallationState.md#recognition-before-the-first-write).
F5 still passes control directly to the partition boot sector.

## F6 and the RetroBoot menu

Fresh disposable copies started from the approved P2 installation (A7/B8).
Each language CD saved the complete Windows MBR first on L2, then the
comparison record. The last write switched LBA 0. Bytes 440–511 matched
the live input. Both complete 8,000,000,000-byte results matched separately
constructed expectations. The different write counts reflect the sizes of
the localized loaders.

| Step | Sector writes | Result |
| --- | ---: | --- |
| German / English F6 | 78 / 76 | Windows sector and proof at LBAs 11,518,969 and 11,518,970, loader, metadata, then LBA 0 |
| Cold F6 check, both | 0 each | Intact |
| Exact Windows MBR restored on a copy, both | 1 each | LBA 0 only, identical to the installed disk |
| Interrupted switch after byte 119, English | 1 | Same result |
| German and English menus, Enter, no CD or floppy | 2,109 each | Desktop, test file in Notepad, normal shutdown. All writes inside P2 |

In each run 1,430 sectors differed by 450,139 bytes after shutdown. Both FATs matched
and indicated a clean volume. The boot files, test file, MBR, L2 and all
other bytes outside P2 were unchanged.

| Complete sector or volume | SHA-256 |
| --- | --- |
| Initial kit MBR, before disk preparation | `9039f019d5b6d91a18a0027c162df4fccf5b1b9428f9be600fc6859cfbab30e8` |
| Saved Windows MBR, stamp bytes `00 00 80 34 29 09` | `fed3488127a13ed6bf792c2cc7f8c0a0596a283c97d7747ab6f39c397465fa0c` |
| Installed RetroBoot MBR, both languages | `acc22cd4bb7f31e45af7105f4812dd3c968597c730978e1e677a642a50a438a8` |
| P2 after the German menu boot | `951ee716a138b9debc68859a0e1cfa339e64c07f173c2eff1740320e84f754f5` |
| P2 after the English menu boot | `446f3a80afa12cec53a6734e6f7f938a47ec5b1d1a763682fada5a9aae08c149` |

F6 rejected the wrong drive, a missing stamp, 60 seconds, invalid BCD,
hour 24 and changes at offsets 0, 217, 219, 224 and 439 without writes.
Midnight, 23:59:59 and a second valid sample reached confirmation, then
the tests stopped before writing. A valid time substituted after review,
in a returned Windows MBR or in the saved copy blocked the operation.
Blank replacement code also failed with a saved Windows MBR.

Evidence covers German Windows 95 B as the sole system on P2 FAT32 in QEMU.
Other slots, FAT16, additional bootstraps and a second installation remain
open under [#51](https://github.com/ixylon88/RetroBoot/issues/51) and
[#54](https://github.com/ixylon88/RetroBoot/issues/54).
