# Choosing a RetroBoot recovery image

The **installed three-system menu** and the **journaled HDD menu** record
partition switches differently. The image must match the installation.
An error message identifies where boot stopped. The recovery program checks
the cause and the specific disk before offering a repair.

## Read-only checks

| Situation | Entry point | What the result establishes |
| --- | --- | --- |
| The journaled menu still opens | [F8, then Enter](JournalDiagnosis.md) | Reads both transaction records and compares the live MBR with their snapshots. F8 returns to the recovery instructions. |
| The installer target cannot boot or a handoff is pending | [F8 at the installer CD menu](Installer.md#independent-rescue-boot) | Starts Rescue from the CD even without a usable HDD loader. Enter checks the first disk's partition tables. The handoff stays unchanged. |
| The HDD cannot start | [Independent floppy or ISO](RescueCD.md#t17-independent-rescue-boot) | The external diagnostic runs even with the HDD disconnected. F4 checks a saved file. Enter examines the system disk. |
| A FAT mirror, the menu file or a configuration copy looks damaged | [T16](T16.md) | Compares the two FAT paths and selects a valid configuration by generation. Different valid records at the same generation produce a conflict. |

T16 leaves both configuration copies unchanged. The installed shared menu
has no `RBCFG.A/B` files. Missing copies there are expected.

## First system on the installer test disk

Use the [same installer CD and language with F6](Installer.md#hdd-startup-and-mbr-repair).
An intact loader produces a read-only result. A complete prefix of L2
writes can resume after another review. When L2 is complete and verified,
a recognized replacement or interrupted MBR code switch permits a separate
repair of bytes 0 through 439. The current disk identity, table and signature
must already match. Preserve the disk on any discrepancy. **F8** remains
independent. The three-system recovery images below use another L2 layout.

## Installed three-system menu

The 8 GB layout uses one primary IDE master. Boot the repair floppy in the
installed menu language, then insert the original enrolled `mbr-rettung.img`
when prompted. **Enter** reads that diskette. The comparison with the saved
MBR and proof on L2 establishes agreement. It cannot establish that the
floppy was stored independently.

| Evidence | Repair image | Maximum change after confirmation |
| --- | --- | --- |
| Recognized setup code or an invalid L2 pointer | [t15.img](T15.md) | LBA 0, bytes 0–439 or only 436–439. The current disk ID and partition table survive. |
| Damaged L2 boot sector or bootstrap | [t15.img](T15.md) | One verified L2 boot sector or the listed sectors of `RBBOOT.SYS`. Damage to both blocks the repair. |
| One defective link chain for the menu file | [fat-repair.img](FATRecovery.md) | One sector in the indicated destination FAT, copied from the verified mirror. |
| Damaged `RBSTG2.BIN` | [stage-repair.img](Stage2Recovery.md) | Only sectors containing changed file bytes. The final sector retains the bytes beyond the file. |
| Interrupted primary selection | [switch-repair.img](SwitchRecovery.md) | Only the displayed active flags and partition types in LBA 0. L1 and L3 stay shared. |

The review shows the serial, BIOS drive, observed disk ID, capacity in
512-byte sectors and backup comparison. The L2 range identifies the management
volume. The active primary stays selected during boot code, FAT and file repairs.
For both files, the address list follows write order. A changed header goes last.

If all three systems are hidden, no previous key can be inferred. Only a
recognized all-hidden table permits a new choice from the compatible profiles.
Choosing a system opens its review. **Y** (English) or **J** (German)
confirms the displayed operation. Any other input at this final prompt
cancels it. The program checks the disk and media again before writing.
After an I/O error, a fresh boot reviews any changes already on disk.

## Journaled HDD menu and separate backup disk

These test kits use a system disk on the primary IDE master and a matching
backup disk on the secondary IDE master. The review shows the system disk
identity and the approved MBR revision. **Esc** cancels. **Enter** cannot
approve a repair.

| Situation | Kit | Scope |
| --- | --- | --- |
| Erased executable prefix | [mbr-restore.img](MBRRestore.txt) | Restores bytes 0–431 of LBA 0. The current loader pointer, disk ID and table remain in place. |
| First switch, sequence 2 | [journal-recovery.img](JournalRecovery.txt) | Discards an unpublished snapshot or completes the verified switch. A discard keeps the live MBR unchanged. |
| Later switch, sequence 3 or higher | [profile-recovery.img](LaterProfileRecovery.txt) | Restores the previous journal or finishes the approved profile. The screen lists the remaining sectors in order. |

The resulting profile and its inclusive LBA range appear when a profile
is being restored or completed. A conflicting backup, changed target or
unrecognized partial operation blocks approval or stops the retry.

## Qualification on 12 December 2026

The installed-disk check used a disposable copy of the powered-off T13
checkpoint with MS-DOS 6.22, Windows 95 C and Windows 98 SE. P3 was active.
The German repair floppies ran in QEMU 8.2.2 with SeaBIOS 1.16.3, i440FX,
a 486 CPU model, 16 MiB of RAM and one IDE disk. The test floppy held a
copy of the MBR and proof recovered from L2. This run therefore tests
agreement with that copy. [Earlier independent enrollment tests](https://github.com/ixylon88/RetroBoot/issues/52)
cover the original backup procedure.

| Injected fault | Target LBAs in displayed and observed write order |
| --- | --- |
| Windows setup code in the MBR | 0 |
| L2 pointer set to `0xFFFFFFFF` | 0 |
| Erased L2 boot sector | 11,518,668 |
| All three sectors of `RBBOOT.SYS` erased | 11,518,954 → 11,518,955 → 11,518,953 |
| Broken first link in FAT 1 | 11,518,669 |
| Broken first link in FAT 2 | 11,518,795 |
| Three damaged sectors in `RBSTG2.BIN` | 11,519,330 → 11,519,332 → 11,519,329 |
| All 66 file sectors damaged | 11,519,330 through 11,519,394, then 11,519,329 |
| All systems hidden, explicit new choice of P3 | 0 |

For each fault the test captured the VGA review before sending the key,
cancelled once, confirmed on a fresh boot and repeated the check on the
repaired disk. All nine cancellations and all nine intact retries issued
zero writes. After each repair all 8,000,000,000 logical bytes matched
the original checkpoint. The 66-sector review fit on one 80×25 screen.

Simultaneous damage to the MBR and L2 boot sector blocked the review.
Changing a bootstrap sector after review blocked the confirmed repair.
Neither case issued a guest write. The final cold HDD boot showed Windows 98
as the default. The test stopped at the menu. The source VDI and reference
floppy retained their original hashes.

### Reproducible coverage

- [Shared menu tests](../tools/test_shared_menu.py) compare the complete
  VGA review with the disk identity and expected changes before sending
  a confirmation key. The QEMU block trace checks the physical writes,
  including partial progress on an I/O error.
- [First-switch recovery](../tools/test_profile_switch_recovery.py)
  checks every intermediate publication boundary. In a separate regression
  case P1 is the sole configured profile. A valid external approval would
  activate P1 while leaving the unregistered P3 visible. The previous
  revision offered the repair. The corrected build refuses it before
  confirmation and preserves the complete disk.
- [Journal diagnosis](../tools/test_journal.py) checks the F8 path on
  EDD and CHS. [T16](../tools/test_t16.py) and [T17](../tools/test_t17.py)
  cover configuration conflicts and independent media startup.

The rescue build enforces a minimum of 1,536 bytes of static memory reserve
below the fixed stack guard. The measurements below are bytes remaining
after code, constants, initialized data and BSS.

| Repair program | English | German |
| --- | ---: | ---: |
| `t15` | 2,062 | 1,700 |
| `fat-repair` | 4,384 | 4,050 |
| `stage-repair` | 2,632 | 2,248 |
| `switch-repair` | 3,074 | 2,674 |
| `mbr-restore` | 8,686 | 8,586 |
| `journal-recovery` | 2,230 | 2,020 |
| `profile-recovery` | 2,136 | 1,946 |
