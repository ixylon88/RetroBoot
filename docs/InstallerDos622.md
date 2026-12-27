# Installing MS-DOS 6.22 on P1 with the wizard

[Deutsch](InstallerDos622.de.md) · [Compatibility](InstallerCompatibility.md) · [Installer task #51](https://github.com/ixylon88/RetroBoot/issues/51)

**27 December 2026 · Setup completed. F5 blocked before confirmation.**
The German installer on a custom CD installed MS-DOS 6.22 on the empty
FAT16 primary prepared by the [wizard](Installer.md). Setup assigned a new
volume serial. The installed system reached the DOS prompt on a separate
copy with the earlier P1 bootstrap. The wizard disk remains at
`media_handoff`. Verification, approval and F6 are still open.

## Test conditions and sequence

- Standard kit from [#149](https://github.com/ixylon88/RetroBoot/pull/149),
  merged as `b4efca7` on `historical`. One planned entry, `dos622` on P1.
  The [8 GB reference disk](../profiles/rb-8g-chs255.json) uses FAT16,
  FAT32 and FAT32 for P1, P2 and P3. Only P1 was visible and active.
- QEMU 10.0.13, TCG, `pc-i440fx-8.2`, 486, 16 MiB, SeaBIOS
  `1.16.3-debian-1.16.3-2`. IDE target with logical CHS 973/255/63.
  No physical machine or VirtualBox run is implied.
- The German RetroBoot CD saved the draft and plan. After a cold start
  **F** prepared P1. After removal of the backup disk, **H** recorded the
  handoff. Full disk comparisons matched the expected contents at all
  three boundaries. The backup remained unchanged. **F8** and a cold
  return to the wizard wrote no sectors.
- The owner-built `MSDOS622` CD booted with El Torito floppy emulation
  on `A:`. Option **5** loaded the Oak ATAPI driver. MSCDEX 2.23 assigned
  the CD to `D:`. No separate floppy was attached. `VER` reported 6.22.
  `VOL C:` matched the expected serial and `DIR C:\` showed an empty root.
- `D:\SETUP.EXE` created `C:\DOS` with Germany and the US keyboard
  selected. No repartition or format was requested. At the final restart
  prompt the VM stopped on reset. The disk was captured before another
  boot. The two measurements cover this Setup session only.

## Disk changes

The IDE trace recorded 12,723 single-sector writes to 12,158 distinct
LBAs. The only write outside P1 went to LBA 0. All 512 MBR bytes matched
after shutdown, including the empty 440-byte bootstrap and disk ID
`0x52424931`. The table counts **retained differences** across all
8,000,000,000 guest bytes. Both FAT copies matched each other.

| Area | Changed sectors | Changed bytes |
| --- | ---: | ---: |
| P1 boot sector, LBA 63 | 1 | 436 |
| FAT 1, LBAs 64–65 | 2 | 397 |
| FAT 2, LBAs 257–258 | 2 | 397 |
| Root, LBA 450 | 1 | 147 |
| Data area, starting at LBA 482 | 11,710 | 5,375,737 |
| Outside P1, including MBR, EBRs, P2, P3 and L1–L3 | 0 | 0 |
| **Total** | **11,716** | **5,377,114** |

P1 retained 3,148,677 sectors of 512 bytes, 64 sectors per cluster,
one reserved sector, two FATs of 193 sectors, 512 root entries and
63 hidden sectors. Setup replaced the boot code, OEM field (`RETROBT1`
to `MSDOS5.0`), BPB label (`NO NAME` to `MS-DOS_6`) and volume serial
(`0x5242490E` to `0x5D9B9C0F`). The root contained readable `IO.SYS`
(41,055 bytes), `MSDOS.SYS` (38,186) and `COMMAND.COM` (57,377).
The A/B generations stayed at 1/2 for RBCFG and 5/4 for RBSTATE.

## Why F5 stopped

Both installer languages read 29,997 sectors on fresh copies and stopped
at LBA `0x0000003F` with `WZ_RESTART_VOLUME`. No write commands occurred.
Each disk still matched the post-Setup image in full. The
[FAT16 restart check](../core/installed_fat.c) expects the disk ID XOR
the start LBA, which still gives `0x5242490E`.

On a synthetic P1 disk, both CDs offered confirmation with the prepared
serial. Changing only bytes 39–42 of its VBR to the observed value
reproduced the block in both languages. The [automated test](../tools/test_installer_restart.py)
keeps this case separate from a zero serial. The [earlier selector
run](T12.md#first-installation-using-the-p1-selector) reported a different
serial after Setup. The measured value identifies one run and cannot
serve as a general approval rule.

## Independent cold boot

Only a separate copy received the earlier 440-byte `dos-p1-mbr.bin`
bootstrap. All bytes from offset 440 onward matched the saved image.
With only the hard disk attached, `VER` reported MS-DOS 6.22 and `VOL C:`
reported `MS-DOS_6` with serial `5D9B-9C0F`. `C:\DOS\EDIT.COM` was present.
After `SMARTDRV /C` and power-off the complete copy still matched its
pre-boot contents. This verifies the installed DOS system independently.
The wizard's F5 path and a full three-system T12 run remain unverified
for this disk.

## SHA-256 measurements

| Extent | SHA-256 |
| --- | --- |
| P1 before | `8fb4c336072b56ed1cb35fee977e1214db917e657f4816cc0835a62aad6b49e4` |
| P1 after | `bbf9c6ff794585bf09b8c26b13c9459dffd6cbf8dcc8c83e91911e2c9bdde32f` |
| P2 before and after | `11a2a413f83f8a1331f691fcd1e7dfdc1a711eca0774a771a42db93521fc4b23` |
| P3 before and after | `a130db24a7ef58a3c5e8df5e1576d83cc106b3d54a30eba4b306b8a16232e3d9` |
| L1 before and after | `2a80b36faeef7ab375bc06ea9b526d0ffd2d5bc96ab94fc822bfc20dd84c94f4` |
| L2 before and after | `51dfbdea03a8cc7e357390791d845e083026cc32a64922de07ec3f04ef1597fe` |
| L3 before and after | `9ac245ddadae15642d85bc398858ad1e993f3f0cd3794b1d168ef340d1fc1812` |
