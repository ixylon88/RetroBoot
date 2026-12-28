# Windows 95 C on P2 with the bundled IE 4.01

[Deutsch](InstallerWin95C.de.md) · [Compatibility](InstallerCompatibility.md) · [OSR2.0 and OSR2.1](InstallerWin95B20.md)

The German OSR2.5 CD completed Setup on P2 FAT32 with the existing
**2**, **2** selection. The C suffix appeared before the first Windows
start. The first F5 restart stamped the MBR. The second installed IE
4.01 and RealPlayer without writing outside P2. The trial, approval,
both F6 repairs and all three hard disk boot paths passed in QEMU.

## Which CD?

The German OSR2.5 image used here has volume label `WIN95_ARK25`, a
size of 673,884,160 bytes and no El Torito boot entry. Its SHA-256 is
`decb4ea782b92e903304d5ccd44c412fccf4679e91ca5890b8cb91d732d99b6f`.
The [earlier T12 run](T12.md#dos-first-installation-on-the-reference-disk)
used different media with the same label. The results are separate.

A path and byte comparison with the German [OSR2.1 CD](InstallerWin95B.md)
found 2,370 identical files at 2,374 common paths. Directly under
`WIN95`, 51 of the 55 common files were identical, including all 30
of the older CD's CABs, `WINBOOT.SYS` and `RMM.PDR`. The C disc adds
134 files there. Setup can change behaviour without replacing a CAB.

| File under `WIN95` | Effect on this installation |
| --- | --- |
| `SETUPPP.INF` | Sets `SubVersionNumber` to a space followed by `C` in Windows CurrentVersion. |
| `OHARE.INF` | Registers `OSRInstall` under Microsoft Active Setup. The command starts `IE4SETUP.EXE` with `IE4WZD.EXE /P:WC /M:2 /S:#e`. |
| `IE4SETUP.INI` | Requests desktop integration with `Shell_Integration=1`. |
| `IE4SETUP.INF` inside `IE4SETUP.EXE` | Selects RealPlayer for mode 2. `R32MSIE4.EXE` carries file version `4.0.20.49`. |

The CD's `SETUP.TXT` identifies IE 4.01 and online services as part
of Setup. The INI and the component selection were left intact.

## What changed when?

A length-delimited `SYSTEM.DAT` record already contained a space and
`C` after the DOS file-copy phase, before the first Windows start.
The `VersionNumber` value was `4.00.1111` and remained so after
IE 4.01. The initial snapshot also contained the Active Setup command.
The first F5 restart completed hardware configuration. All 16 files checked at
both stops matched the installed OSR2.1 baseline byte for byte.

| File version | After copy and after first F5 | After second F5 with IE |
| --- | --- | --- |
| `EXPLORER.EXE` | `4.0.0.950` | `4.72.2106.4` |
| `SHELL32.DLL` | `4.0.0.1111` | `4.72.2106.4` |
| `MSHTML.DLL` | `4.70.0.1156` | `4.72.2106.6` |
| `SHDOCVW.DLL` | `4.70.0.1158` | `4.72.2106.7` |
| `WININET.DLL` | `4.70.0.1157` | `4.72.2106.5` |
| `IEXPLORE.EXE` | `4.70.0.1155` | `4.72.2106.1` |

The sixteen files comprise `IO.SYS`, `MSDOS.SYS`, `COMMAND.COM`,
`WIN.COM`, `KERNEL32.DLL`, `USER.EXE`, `RMM.PDR`, `IOS.VXD`,
`ESDI_506.PDR`, `SCSIPORT.PDR` and the six files above.
`IO.SYS` and `RMM.PDR` also matched the C CD's loose `WINBOOT.SYS`
and `RMM.PDR`. File versions in the table come from the version
resources. File equality was checked separately.

### IE 4.01 and RealPlayer

For the second F5 restart the English RetroBoot CD released its
emulated floppy. The original German Windows CD was inserted again
after handoff. The IE wizard showed RealPlayer at 77%. Six seconds
later the next observation showed DirectAnimation at 78%. No process
was terminated. The Active Desktop and the German channel bar appeared
during this same boot.

The component has several distinct version fields. The RealPlayer
section of `IE40.CIF` in `IE40CIF.CAB` lists `4,0,20,155` and runs
`R32MSIE4.EXE`. Its payload includes `PNSETUP.EXE` (`4.0.20.214`)
and `RVPLAYER.EXE` (`4.0.20.158`). The installed copy
at `PROGRA~1\REAL\PLAYER\RVPLAYER.EXE` matched all 89,600 bytes of
the executable inside the package. Playback was not tested.

System Properties showed **4.00.950 C** and **IE 4.0 4.72.2106.8**.
In a DOS window, `VER` printed **4.00.1111**. The C suffix was already
present on disk before the desktop update.

### Same driver version, different contents

Seven of the sixteen files had changed by the time the desktop with
IE 4.01 appeared. In addition to the six files in the table, Setup
replaced `WINDOWS\SYSTEM\IOSUBSYS\RMM.PDR`. Both versions report
**4.0.0.1112**. The shorter file contains English text in place of
a German error message.

| Matching CD source | Length in bytes | SHA-256 |
| --- | ---: | --- |
| `WIN95\RMM.PDR` | 13,294 | `4edbfff40c9a72cdeaed22ffd428b33e4b6d4af773861c6aecf97cc37fc6ebcf` |
| `WIN95\IE4_S2.CAB` → `IE4_2.CAB` → `rmm.pdr` | 13,290 | `f1bae623855a5030aaaab41b57cef7e6e31c77c8dbd1c8401a88202f242306b1` |

The comparison extracted the second folder in the inner cabinet using
its complete contiguous blocks. The boot files `IO.SYS`, `MSDOS.SYS`
and `COMMAND.COM` remained byte-identical.

### The two USB packages

The image name's `1216` occurs in one driver on the CD. Both optional
packages under `OTHER\UPDATES\USB` were inspected offline and left
uninstalled. The following entries describe package contents.

| Component | `USBSUPP.EXE` | `USBUPD2.EXE` |
| --- | --- | --- |
| `VMM.VXD` | `4.3.0.1212` | `4.3.0.1216` |
| `USBHUB.SYS` | `4.3.0.1214` | `4.3.0.1215` |
| `USBD.SYS` | `4.3.0.1214` | `4.3.0.1214` |

`USBSUPP.EXE` matches the OSR2.1 supplement byte for byte. Its nested
`DETROIT.INF` assigns `4.03.1214` to `VersionNumber`. The additional
update's `PATCH.INF` copies files without assigning that field.
A driver version, the registry value and the displayed edition are
three separate observations.

## Reproducing the first restart

The [8 GB reference disk](../profiles/rb-8g-chs255.json) held one
assignment. **2**, **2** selected P2 and `win95osr2`. P2 was the only
visible volume, FAT32 type `0x0B`, LBAs 3,148,740–6,297,479, 4 KiB
clusters. On cold starts the German installer wrote two sectors for
draft and plan, then 13 for preparation. The English CD wrote one
state sector for handoff with the backup detached. Each disk matched
the independently predicted result. F8 rescue and premature F5 and F6
attempts each issued zero writes. The disk handed to Setup matched the
OSR2.1 handoff across all 8 GB.

The private offline guest ran QEMU 10.0.13, TCG, `pc-i440fx-8.2`, CPU
`486`, 32 MiB RAM, SeaBIOS 1.16.3, IDE, standard VGA and no NIC. The
read-only [OSR2.1 startup floppy](InstallerWin95B.md) gave access to the
CD. The empty C: volume showed `5272-42F5` and 1,608,982,528 bytes free.
After `SMARTDRV`, `D:\WIN95\SETUP.EXE` ran ScanDisk and copied the
standard selection to `C:\WINDOWS` under the default TCG clock. The
extra startup disk was skipped. Every subsequent start used a fresh
copy of a stopped guest.

| First restart from the same disk | Writes outside P2 in order | Result |
| --- | --- | --- |
| Default TCG, Windows MBR, HDD only | LBA 0 | IOS protection error |
| Default TCG, DE F5 | `RBSTATE.B`, LBA 0 | IOS protection error |
| DE F5 with `-icount shift=3,align=off,sleep=on` | `RBSTATE.B`, LBA 0 | Hardware configured |

The failed starts issued 7,073 and 7,074 sector writes respectively.
Both had already changed MBR offsets 220–223 before the error. A new
clock stamp alone cannot prove that Windows finished starting. Both
failed copies were discarded. All further Windows starts used the
third row's clock setting. No CPU patch was applied.

## What wrote to the MBR?

1. During the DOS phase the IDE trace recorded the same sequence twice.
   The LBAs in order were 0, 10,474,380, 11,518,605, 11,647,125 and 0.
   The three EBRs finished unchanged. Windows replaced 349 of the first
   440 bytes at LBA 0. Bytes 440–511, including the partition table,
   survived unchanged.
2. After file copy the entire MBR matched the OSR2.1 result. Of the
   32 reserved sectors on P2, only the live FSInfo sector at P2 + 1
   differed from OSR2.1, at offsets 488, 489, 492 and 493.
3. The first F5 restart wrote state B at LBA 11,518,965, then Windows
   stamped LBA 0. Bytes 218–223 went from `00 00 00 00 00 00` to
   `00 00 80 03 16 23` in disk order (drive `0x80`, 23:16:03).
   Only offsets 220–223 changed. A cancelled EN review left the entire
   VDI intact.
4. The second F5 restart reused state B, generation 6. All 494,937
   sector writes, including IE setup, the marker file and shutdown,
   landed inside P2. The Windows MBR stayed identical through approval.

### A one-byte change during F5 review

On two extra copies of the Windows disk after the first F5 restart, the
German and English CDs reached the repeat confirmation with state B at
generation 6. After entry of the disk ID and before Enter, the test
changed the seconds byte at offset 221 from `0x03` to `0x02`. Both values
are valid. Both confirmations stopped with the changed-input warning
and **zero guest writes**. Restoring that one byte externally reproduced
the entire original disk.

The [automated restart test](../tools/test_installer_restart.py) uses a
synthetic P2 with the same profile. A repeat at 23:59:59 reaches the
guest. Changing the seconds to 58 during review blocks the handoff.
Neither repeat writes a state sector.

## Trial, approval and F6

On the second F5 desktop the DOS prompt wrote and read back
`C:\WINDOWS\RB95.TXT` (18 bytes including CRLF). The English trial
preview matched the independently computed code and wrote nothing.
**F5**, **V** on the German CD then wrote state A, generation 7, at
LBA 11,518,961. Windows reached the desktop without the Windows CD.
Notepad displayed `retroboot p2 95c`. After a normal shutdown the
code still matched. Cancelling approval on the German CD and trying
F6 before approval each left the full VDI unchanged.

The English CD wrote configuration A, generation 3, at LBA 11,518,953
and state B, generation 8, at LBA 11,518,965. A German F5 cold start
recognised the approval without writing. Both F6 builds then installed
the HDD menu on separate copies. All 77 sector writes per copy were
in the expected order, starting with the entire stamped Windows MBR
at LBA 11,518,969 and the verification record at the next LBA. LBA 0
was last. Each full image matched its independently constructed result.

| Separate F6 controls on each language build | Result |
| --- | --- |
| Exact saved Windows MBR restored to LBA 0 | Repaired, one write to LBA 0 |
| First 119 bytes of loader followed by Windows bytes | Repaired, one write to LBA 0 |
| OSR2.1 MBR at LBA 0, same bootstrap with another valid time | Blocked, zero writes |
| First 440 bytes zeroed | Blocked, zero writes |
| OSR2.1 MBR substituted for the saved sector | Blocked, zero writes |

The OSR2.1 sample held bytes `00 00 80 34 29 09` at 218–223. Its
clock was valid. Each successful repair reproduced the full installed
image. On the approved disk before installation, the English F6 review
accepted midnight and 23:59:59. It blocked drive `0x81`, 60 seconds,
minute byte `0x3C`, 24 hours, a missing stamp, a nonzero byte at 219
and single bit changes at offsets 0, 217, 224 and 439. A different
valid time introduced after review blocked the final write too.
All these controls left the guest write count at zero.

## Three starts from the hard disk

With no floppy or CD, the Windows MBR and **Enter** on each of the
two RetroBoot menus reached the Active Desktop. Notepad read the marker
in all three runs. All 16 sampled system files, the marker, RealPlayer
and the P2 boot sector matched the approved disk after shutdown.

Compared with the direct Windows boot, the final P2 differed in only
the following bytes. These counts describe the three runs, without
attributing each change to the choice of boot path.

| Menu | Directory time fields | `USER.DAT` | `SYSTEM.DAT` | Total |
| --- | ---: | ---: | ---: | ---: |
| DE | 17 | 20 | 8 | 45 |
| EN | 17 | 27 | 8 | 52 |

## Sector counts

The IDE trace counts every write, including repeated writes. The last
two columns compare the entire 8,000,000,000-byte disk with its own
starting image. The three HDD rows begin after approval or after F6,
so the 77 installation writes are counted separately.

| Phase | Sectors written | Outside P2 | Sectors changed | Bytes changed |
| --- | ---: | --- | ---: | ---: |
| DOS copy | 197,153 | 4 MBR, 6 EBR | 182,211 | 80,626,203 |
| First F5, DE | 28,821 | 1 RBSTATE.B, 1 MBR | 18,936 | 7,244,021 |
| Second F5, EN | 494,937 | 0 | 270,117 | 113,143,286 |
| Trial, DE | 4,873 | 1 RBSTATE.A | 3,426 | 1,470,821 |
| Approval, EN | 2 | 1 RBCFG.A, 1 RBSTATE.B | 2 | 50 |
| Windows MBR | 4,659 | 0 | 3,362 | 1,446,701 |
| DE HDD menu | 4,536 | 0 | 3,361 | 1,446,697 |
| EN HDD menu | 4,536 | 0 | 3,362 | 1,446,702 |

After every step both FATs matched and reported a clean volume with
no I/O error. The P2 boot sector kept CRC32 `0x6191CE30`. P1, P3,
L1 and L3 were unchanged. This test covers one system on P2 FAT32 in
QEMU. FAT16, P1/P3, multiple installations, physical hardware and
installation of the USB updates remain open.

### SHA-256 for this run

| Extent | SHA-256 |
| --- | --- |
| P1 unchanged | `8274dfceb620fbf219a21ab0048d337d15289bde695db85791ae1c73afd15164` |
| P3 unchanged | `a130db24a7ef58a3c5e8df5e1576d83cc106b3d54a30eba4b306b8a16232e3d9` |
| L1 unchanged | `2a80b36faeef7ab375bc06ea9b526d0ffd2d5bc96ab94fc822bfc20dd84c94f4` |
| L3 unchanged | `9ac245ddadae15642d85bc398858ad1e993f3f0cd3794b1d168ef340d1fc1812` |
| P2 at handoff | `c05767ac46d36779f08a68972726f9b0966d0843420ea2578538a290e380832b` |
| L2 at handoff | `d6025f36700075899cd2a11324ec4d75ff21f3f6fbc1579a4c6aa4c688b94a8a` |
| P2 after approval | `ee95cadb7d7338486f7ecd992169146e9f062d8977ee949037de6863bc07f0e9` |
| L2 after approval | `e867feb2d51bd1c43feaa8bd9b398f1ac31efd9de9764a4f38c70e7e46c8d8bf` |
| LBA 0 after file copy | `6aaab1e2b8fbf0f61f5defe67d11f1718a5230927a28d0616fc804d71816b923` |
| LBA 0 after approval | `7817cb5dc255144c7dca80de6b1c526a8ddeb11b31e4a62e0e3dc9bbe3f74af3` |
| LBA 0 after F6, DE and EN | `acc22cd4bb7f31e45af7105f4812dd3c968597c730978e1e677a642a50a438a8` |
| P2 boot sector after approval | `256ca4dbc8882df5ad4049f3d5f29082f0777f25095f1ba959be188b2bf85ada` |
| RetroBoot-Installer.zip | `8c86d69e552e7bcd55885e3ddff8fc2d0ec1e10949f10324ab660f9b2d8966e0` |
