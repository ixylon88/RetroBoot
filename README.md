# RetroBoot

A BIOS boot manager for classic x86 PCs: isolated primary DOS/Windows 9x
systems, shared data volumes and optional chainloading of existing NT loaders.

![RetroBoot in VirtualBox. The order column places Windows 95 OSR2 on P2 first, MS-DOS 6.22 on P1 second and Windows 98 SE on P3 third.](docs/images/installer/04-order.png)

*Read-only preview on the 8 GB reference disk. Windows 95 goes first in this plan.*

[VirtualBox walkthrough in 10 screenshots](docs/Installer-VirtualBox.md) ·
[English guide](docs/Installer.md#installation-wizard) · [Deutsche Anleitung](docs/Installer.md)

## The MBR layout in a nutshell

A classic Master Boot Record (MBR) has **four partition-table entries**. All
four can describe primary partitions. RetroBoot uses P4 for an **extended
partition** containing multiple logical drives. This allows more than four
volumes on the disk while leaving **three primary slots** (P1–P3).

Each independent DOS or Windows 9x installation boots from its own primary
partition, which RetroBoot marks active when selected. In an optional Windows NT
layout, one primary partition holds the NT startup files. Its loader, `NTLDR`,
reads `BOOT.INI` and can start several compatible NT installations on separate
logical drives. [NT boot layout in the specification](docs/spec/RetroBoot_Phase1_Technische_Spezifikation_v0.2.md#31-nt-als-delegierter-startpfad)

| Layout | Primary slots P1–P3 | Logical drives inside P4 |
| --- | --- | --- |
| Tested reference disk | MS-DOS 6.22 (P1), Windows 95 OSR2 (P2), Windows 98 SE (P3) | Shared FAT16 data (L1), hidden RetroBoot management volume (L2), shared FAT32 data (L3) |
| Example with NT | Two DOS/Windows 9x installations and one NT startup partition | Separate volumes for the NT installations |

The [support matrix](docs/Baseline.md) lists the operating systems, drive letters
and recovery paths verified on the reference disk, along with the remaining installation tests.

## Plan an installation from one BIOS CD

| CD key | Purpose |
| --- | --- |
| **Enter** | Open the installation wizard |
| **F1** | [Switch to the empty third target](docs/Installer.md#switch-to-the-third-target) or resume the switch before HDD deployment |
| **F2** | [Install the two-system HDD menu](docs/Installer.md#two-system-hdd-menu) after both approvals |
| **F3** | [Restart, verify and approve the second system](docs/Installer.md#restart-and-approve-the-second-system) after the F4 handoff |
| **F4** | [Prepare the active second target after F7](docs/Installer.md#prepare-and-hand-off-the-second-target) and separately record the media handoff |
| **F5** | [Restart Setup](docs/Installer.md#controlled-setup-restart) or [verify and approve](docs/Installer.md#verification-boot-and-approval) the first system |
| **F6** | [Install single-system HDD startup or restore RetroBoot code](docs/Installer.md#hdd-startup-and-mbr-repair) on the approved test disk |
| **F7** | [Switch to the empty second target](docs/Installer.md#switch-to-the-second-target) or review an interrupted switch before HDD deployment |
| **R** | [Rescan all approved installations](docs/Installer.md#rescan-installed-systems) without writing, even if the MBR boot code has been replaced |
| **F8** | Run [read-only Rescue](docs/Installer.md#independent-rescue-boot) even without a disk or a working installer |
| **F9** | [Prepare the third target](docs/Installer.md#prepare-and-hand-off-the-third-target) after F1 and confirm the handoff with **H** |
| **F10** | [Restart, verify and approve the third system](docs/Installer.md#restart-and-approve-the-third-system) after the F9 handoff |
| **3** | [Install the three-system HDD menu](docs/Installer.md#three-system-hdd-menu) after all three approvals |

The CD verifies Rescue before presenting these choices. In Rescue,
**Enter** checks the first disk's partition tables.

The [installation wizard](docs/Installer.md#installation-wizard) previews up to
three systems on the supplied 8 GB test VDI. **R** rechecks the partition
tables and FAT metadata. With the [second test VDI](docs/Installer.md#full-check-with-the-backup-disk)
attached, **B** checks every sector of the selected partitions on both disks.
Both checks are read-only. **S** offers to [save an editable draft on L2](docs/Installer.md#save-and-reload-a-draft)
after entry of the full disk ID and confirmation with **Enter**.
**L** reloads the selection after a cold boot. After saving, **P** offers to
[commit the plan](docs/Installer.md#commit-a-plan) after a separate confirmation
and a fresh full check. The next CD boot displays the fixed sequence and
its first target. **F** [reviews the first target](docs/Installer.md#prepare-the-first-target).
After a separate disk ID confirmation, the wizard checks the whole target
on both disks, creates an empty FAT16 or FAT32 volume and isolates it for
setup. Only the first installation reaches `prepared`. An interrupted write
sequence requires review on a fresh CD boot.

After power-off, detach the backup and boot the RetroBoot CD again.
**H** [reviews the handoff to original media](docs/Installer.md#handoff-to-original-media).
It checks the isolated target, records `media_handoff` on L2 and displays
the expected volume serial for `C:`. The external boot is manual. The
handoff check ends at the DOS prompt or first Setup screen. The disk
pairs from #140 through #145 work with the new ISO.

The **F5** test path requires the first isolated target, a recorded handoff
and a populated system volume. Each restart requires a fresh disk ID and
**Enter**. When [DOS Setup changes the FAT16 volume serial](docs/InstallerDos622.md),
the first restart also requires explicit acceptance of the displayed change.
The first confirmation records `setup_in_progress` on L2. Later restarts
leave L2 unchanged. RetroBoot passes control to the checked
partition boot sector without running or repairing the MBR.

After Setup has finished, **V** on the **F5** review offers one controlled
boot of the first system. Record the displayed trial code before confirming.
On a fresh CD boot the code checks the target against the earlier observation.
Only explicit confirmation of a successful DOS prompt or Windows desktop
can release the first profile. Other planned systems stay untouched.

Two original-media runs keep MS-DOS 6.22 on P1, Windows 95 B OSR2.1
on P2 and Windows 98 SE on P3. The first installs in
[partition order](docs/InstallerTrio.md) ([Deutsch](docs/InstallerTrio.de.md)).
The second installs [P3 → P1 → P2](docs/InstallerTrioAlternate.md)
([Deutsch](docs/InstallerTrioAlternate.de.md)), so every system changes
its position in the wizard and HDD menu.

On a separate test copy **before F6**, **F7** records the switch on L2
and changes the active and hidden flags of the first two selected primaries.
After interruption the [journal](docs/InstallationState.md#switching-to-the-second-target)
allows a fresh review from the CD. After the switch, **F4** prepares the
empty second partition. **H** requires separate confirmation and records
the handoff on L2. After the external media check and initial Setup file
copy, **F3** restarts the **second** system in the saved order. A separate
**V** trial and a cold return to **F3** allow approval. The first approval
stays intact. For a three-entry plan, **N** on the **F3** approval screen
[checks the third target](docs/Installer.md#check-the-third-target)
and previews the switch without writing. Save a complete copy of the
powered-off disk here. Two separate tests start from this point.

- **F1** switches to the empty third primary after fresh confirmation.
  In P3 → P1 → P2 this makes P2 active. A cold return to F1 can complete
  an interrupted switch. **F9** prepares FAT on that primary. **H**
  records a separate handoff. Once external Setup has installed the
  boot files, **F10** handles its restarts, a one-time **V** trial and
  approval on a cold return. With all three systems approved, **3** on
  the CD installs the three-entry HDD menu. After removing the CD, **1**,
  **2** and **3** follow installation order. In this example **1** boots
  P3, **2** boots P1 and **3** boots P2. A switch needs **Enter** and
  **Y** (German **J**). The [two journal files](docs/InstallationState.md#deploying-three-approved-hdd-entries)
  preserve the confirmed direction across an interrupted MBR write.
- **F2** installs the joint menu for the two approved systems on a copy
  with the second primary still active and no F1 journal.

With the CD removed after F2, **1** and **2** select entries in installation
order. **Enter** boots the active system without writing. Switching
requires a further **Y** (German **J**). Only the two active flags and
two visibility bytes in LBA 0 change. After an interrupted switch, the
[HDD menu](docs/InstallationState.md#deploying-two-approved-hdd-entries)
can finish a recognized partial change after fresh confirmation.
On the F2 copy the third entry remains planned and cannot boot.

Each test kit includes `RetroBoot-Original.mbr`, a separate copy of the
pristine guest disk's first sector. Before any F7 switch, **F6** saves the full
current MBR on L2, adds the loader beside the four existing records and
switches the MBR last. Only bytes 0–439 can change. On the next HDD-only
boot, **Enter** starts the first approved system. Unknown code blocks F6.

[German Windows 95 RTM on P1](docs/InstallerWin95RTM.md) used a startup
floppy with CD support. The installer selects P1 with **1**, then RTM
with **5**. The first restart stalled with the default QEMU clock,
including on a direct Windows MBR boot. Instruction counting allowed
Setup to finish. Both HDD menus booted RTM from CHS FAT16.

[German Windows 95 A (OSR1) on P1](docs/InstallerWin95A.md) uses
**1**, **6**. System Properties displayed `4.00.950a` although `VER`
still reported `4.00.950`. The two editions shared the same FAT16
MBR boot code. OSR1 completed Setup with QEMU `-icount shift=4,align=off,sleep=on`.
Both CDs installed and repaired the loader. Both HDD menus started Windows.

Both German Windows 95 B CDs, [OSR2.0](docs/InstallerWin95B20.md) and
[OSR2.1](docs/InstallerWin95B.md), completed two **F5** restarts, a trial
and approval on P2 FAT32 with **2**, **2**. The MBR code matched, but
628 bytes differed in the two equal-length `IO.SYS` files. Exchanging
only that file invalidated the trial code. Both RetroBoot CDs installed
and repaired the loader. Both HDD menus reached the desktop without a CD.

[Windows 95 C OSR2.5](docs/InstallerWin95C.md) used the same P2 plan.
Setup had already recorded the C suffix before the first Windows start.
The second **F5** restart installed IE 4.01 with desktop integration and
RealPlayer. System Properties showed `4.00.950 C` while `VER` reported
`4.00.1111`. The first restart stamped the MBR. IE setup left it unchanged.

For the German Windows 98 CDs, both [first edition](docs/InstallerWin98FE.md)
and [Second Edition](docs/InstallerWin98SE.md) proposed deleting files
when started directly into Setup, even on an empty P3 FAT32
volume. Starting with CD-ROM support instead allowed a check of the
target before running `SETUP /IE` from the CD's `WIN98` directory.
The installer selects P3 with **3**, then FE with **4** or SE with **3**.
Both editions finished creating Start menu shortcuts after F5 released
the CD's emulated floppy. On the third FE start an
[NDIS protection error](docs/InstallerWin98FE.md#ndis-on-the-third-start)
also occurred with the Windows MBR alone. QEMU instruction counting
allowed FE to reach the desktop. Both editions passed the trial, approval
and F6 repair checks. Both RetroBoot HDD menus then started Windows
without removable media.

For [German Windows Me](docs/InstallerWinME.md#built-in-profile),
**3**, **7** selects the built-in Me profile on P3 FAT32. On the
tested CD, **F3** twice left the initial Setup prompt and returned to
the CD directory for a target check before `SETUP /IE`. Windows 98 FE,
98 SE and Me wrote identical MBR code. The wizard keeps the selected
edition in the installation record. Both CDs installed and repaired
the menu. Both HDD menus started Me without a CD. [Device warnings](docs/InstallerWinME.md#boot-result-and-limits)
also appeared on a direct Windows MBR boot.

The [MS-DOS 6.22 test on P1](docs/InstallerDos622.md#hdd-startup)
followed the installation from a custom German CD through verification,
approval and F6. With the CD removed, the RetroBoot menu started DOS
on the first approved partition. This result covers the QEMU reference
disk with an initially blank MBR bootstrap.

[Windows identification from 3.0 to Me](docs/WindowsIdentification.md)
([Deutsch](docs/WindowsIdentification.de.md)) compares all eight Windows
setups on the DOS CD. The Win16 API returned only two different values.
The installed kernel and WINVER file hashes together distinguished all
eight reference installations.

[German Windows 3.11](docs/InstallerWin311.md) also ran on a copy of
that P1 installation. The existing DOS menu entry remained in place.
Both `WIN` and `WIN /S` reached Program Manager and returned to DOS.

[Windows for Workgroups 3.11](docs/InstallerWfw311.md) passed a separate
installation on the same DOS baseline. C: passed file readback with both
16-bit and 32-bit file access. The 32-bit disk driver stayed unavailable.

## From the BIOS to the three-system menu

![RetroBoot starts the menu through the hidden L2 boot sector. Keys D, W and 8 boot MS-DOS 6.22, Windows 95 OSR2 and Windows 98 SE. Dotted arrows trace the P4 partition entries, including EBR 2's reference to the same L2 sector.](docs/BootOverview.svg)

[German explanation](docs/T15.md#vom-bios-zum-dreiermenü) · [Which recovery image to boot](docs/Recovery.md) · [T15 boot code repair](docs/T15.md)

## Project status

Until the first working preview, development PRs target `historical`.
The `dev` and `master` branches start at the original project brief. At the
preview milestone a squash PR from the tested `historical` revision to `dev`
will introduce the implementation in one commit. The full history then
stays on `historical` as an archive. Subsequent feature PRs target `dev`,
and release PRs promote reviewed versions from `dev` to `master`.
Both branches require a pull request and block force pushes and deletions.
The rules apply to administrators as well. An independent approving review
is optional. [Active branch rules](https://github.com/ixylon88/RetroBoot/rules/28299823)

The prepared DOS disk boots MS-DOS 6.22 and supports a persistent F9 boot delay.
[Prepared disk and VirtualBox check](docs/PreparedDOS.md#saving-the-delay-from-the-hdd-menu)
The multi-profile HDD menu previews FAT16 partition changes, journals a confirmed
switch and boots the selected profile. [Single-disk VirtualBox check](docs/PreparedDOS.md#switching-profiles-on-one-disk)
The independent rescue floppy can repair an interrupted return to P1 using
the previously approved MBR. [VirtualBox recovery kit](docs/LaterProfileRecovery.txt)
The custom MBR uses BIOS EDD or automatic CHS fallback to load the hidden FAT16
management volume and a fragmented Stage 2 file. Custom startup code establishes
the C environment, clears BSS and passes the BIOS context to C. The separate
C/assembly test floppy remains available. F5 now validates stored start-profile
records against the actual disk layout. F6 compares independent installation
records with the current target VBR. F7 previews current and intended primary
partition types and active flags. F10 audits allocation of the eight current
management files, both FAT copies and unowned allocated clusters. An independent
test VBR checks the real-mode transition in an explicitly selected test image.

MS-DOS 6.22, Windows 95 B OSR 2.1 and Windows 98 SE passed the
[T12 installation isolation checks](docs/T12.md#windows-98-se-after-windows-95-b)
on one 8 GB disk. Each installer left both other system partitions unchanged.
The [earlier Windows 95 C run](docs/T12.md#dos-first-installation-on-the-reference-disk)
has its own measurements.

## Documentation

- [Getting started: downloads, VirtualBox, images and keys](docs/GettingStarted.md)
- [English and German builds, character encoding](docs/Languages.md)
- [Current specification v0.2](docs/spec/RetroBoot_Phase1_Technische_Spezifikation_v0.2.md)
- [Build commands, verification and next steps](docs/Entwicklung.md)
- [BIOS/ABI test floppy](docs/ABI_Probe.md)
- [Independent FAT12 rescue-floppy diagnosis and manual check](docs/ExternalRescue.md)
- [Bootable rescue CD: ISO download, VirtualBox and verification](docs/RescueCD.md)
- [External metadata container and native validation boundary](docs/ExternalBackup.md)
- [Native metadata encoding and standalone test floppy](docs/BackupEncoding.md)
- [Live payload checksums and standalone test floppy](docs/BackupPayloads.md)
- [Provisional container output and standalone test floppy](docs/BackupStreaming.md)
- [Saved partition/record consistency and remaining recovery checks](docs/BackupRecords.md)
- [F5 rescue file/HDD comparison and matching-image setup](docs/RescueTargetCheck.md)
- [Read-only target-claim comparison core and its limits](docs/BackupTarget.md)
- [HDD boot, memory contract and QEMU/VirtualBox instructions](docs/HDD_Boot.md)
- [Three-system menu recovery after `RB MBR ERROR` or `RB VBR ERROR` (T15)](docs/T15.md)
- [Menu operation and verification](docs/Menue.md)
- [MBR/EBR checks and their limits](docs/Partitionen.md)
- [F3 FAT volume header checks and their limits](docs/VolumeHeaders.md)
- [T07 test-VBR handoff and manual test](docs/Handoff.md)
- [F5 configuration copies, profile format and manual check](docs/Configuration.md)
- [F6 installation state, identity binding and manual check](docs/InstallationState.md)
- [F7 current/intended partition preview and manual check](docs/Visibility.md)
- [F9 checked-profile test handoff and manual check](docs/ProfileTest.md)
- [F10 management-volume allocation and manual check](docs/AdminAllocation.md)
- [Transaction-journal format and native observation model](docs/TransactionJournal.md)
- [DOS guest file test on RetroBoot FAT16 and FAT32 volumes](docs/DOSGuestTest.md)
- [Multi-system installation wizard on one BIOS CD](docs/Installer.md#installation-wizard)
- [Read-only DOS and Windows installation target planner](docs/InstallationPlan.md)
- [Apply and restore the Windows 95 OSR2 setup view on P2](docs/InstallationView.md)
- [Cold-boot external installation media with P2 isolated](docs/InstallationMedia.md)
- [Verify the prepared OSR2 FAT32 target as C: under DOS](docs/InstallationTarget.md)
- [Start the installed Windows 95 OSR2 partition through RetroBoot](docs/InstalledBoot.md)
- [Boot the original disk start sector from the OSR2 rescue floppy](docs/InstalledMbrRescue.md)
- [Install RetroBoot on the OSR2 hard disk and restore native startup](docs/InstalledHdd.md)
- [Install MS-DOS 6.22 on P1 and Windows 95 OSR2 on P2 in either order](docs/DosP1Setup.md)
- [Choose installed DOS or Windows at every hard-disk boot](docs/DualHddMenu.md)
- [Prepare the hidden P3 for Windows 98 SE on the dual-boot disk](docs/Win98P3.md)
- [Install Windows 98 SE on P3 as C: and restore the DOS/95 menu](docs/Win98Setup.md)
- [Boot the three installed systems from the hard-disk menu](docs/ThreeHddMenu.md)
- [Check the mounted drive letters from each running DOS or Windows installation](docs/DriveView.md)
- [Prepare the hidden FAT16 and FAT32 shared volumes on the three-system disk](docs/SharedData.md)
- [Enable the shared drives and test file exchange between DOS and Windows](docs/SharedMenu.md)
- [T14 partition hashes before and after writes in DOS and Windows](docs/T14.md)
- [Saved project state and resumption](docs/Arbeitsstand.md)
- [Windows/Linux CI explained](docs/CI.md)
- [All documents and archived drafts](docs/README.md)

Most detailed design and development documents are currently in German.
Specification v0.2 is authoritative; earlier notes contain superseded layouts.
Repository prose uses impersonal language and excludes private personal details;
the conventions are recorded in [AGENTS.md](AGENTS.md).

## Host checks

The host suite requires Python 3.12 and the pinned ISO packaging library.
With GNU Make on Linux, create an isolated Python environment first:

```sh
python3.12 -m venv build/host-venv
. build/host-venv/bin/activate
make iso-deps
make check
```

Ubuntu's system Python may require the `python3-venv` package for this setup.
The environment keeps the dependency separate from OS-managed Python packages.

Without Make, for example on Windows:

```powershell
py -3.12 -m pip install --require-hashes -r tools/requirements-iso.txt
py -3.12 -m unittest discover -s tests -v
py -3.12 tools/retroboot_layout.py profiles/rb-8g-chs255.json
```

The layout checker reads a JSON plan and prints a report. It does not open
images or physical drives, partition or format media. Successful arithmetic
does not establish BIOS or operating-system compatibility.

## BIOS test floppy

On Linux x86_64 (reference: Ubuntu 24.04), with Python 3.12, GCC, GNU Make
and `qemu-system-x86`:

```sh
make toolchain
make boot-test
```

The toolchain downloads are versioned and SHA-256 checked. The test builds
twice and verifies one successful and two deliberately failing QEMU boots.
`build/abi/abi-probe.img` is an isolated test floppy displaying `RB ABI PASS`.
The **retroboot-abi-probe** CI artifact includes the image and evidence.
It is not an installation or recovery disk.

## Independent diagnostic floppy

```sh
make rescue-test RB_LANGUAGE=en
make rescue-test RB_LANGUAGE=de
```

The **retroboot-rescue-diagnostics** artifact in the **BIOS ABI and Rescue** workflow
contains `rescue/retroboot-rescue.img` and `rescue-de/retroboot-rescue.img`.
Both are FAT12 floppies with an independent loader and C startup. They boot
without a working HDD MBR, FAT16 bootstrap or Stage 2. Enter probes the first
HDD and reads its MBR/EBRs; Esc clears the diagnosis. There is no write,
restore or OS-start action. The separate F5 path compares supported saved and
live metadata; unique physical identity and recovery authorization remain open.

The **F4** path checks `RBBACKUP.RBB` on the boot floppy. The artifact also
contains `rescue/retroboot-rescue-demo.img` and its German counterpart under
`rescue-de/`, with synthetic metadata. Booting a demo as floppy A: and pressing
F4 should produce `0x0000 / 0x0000 / 0x0000`, volumes `0x0002 / 0x0001 / 0x0001`, reserved
sectors `0x0021` and one READY VBR match. Enter repeats; Esc returns to HDD
diagnosis. The normal image intentionally has no backup file (`0x0005 / 0x0000 / 0x0000`).
The [file-validation guide](docs/RescueBackupFile.md) describes the manual test
and boundaries. A matching result never identifies an attached HDD or permits
restoration. F4 alone needs no HDD.

**F5 in RetroBoot Rescue** now compares the saved file with freshly discovered
HDD metadata. The same artifact includes `retroboot-rescue-target-hdd.img`
under both language directories: identical synthetic 128 MiB HDDs matching
the demo backup. The [F5 guide](docs/RescueTargetCheck.md) gives the exact pair,
new-VDI setup, codes and limits. Expected success is `0x0000 / 0x0000 / 0x0000`;
Enter repeats, F4 selects the file-only check, and Esc clears the comparison.
This HDD is nonbootable and is not the ordinary HDD/handoff fixture.

Across both programs, hexadecimal numbers now carry `0x`; media IDs use
space-separated byte pairs in stored order. The [display convention](docs/Languages.md#numbers-and-byte-sequences)
distinguishes numeric values from byte sequences. Decimal counters and debug
markers keep their existing form.

Automated rescue floppy checks cover 252 boots and 1,848 VGA/keyboard states across both
languages. The original ABI floppy remains unchanged.

## Rescue CD

The same workflow also publishes **retroboot-rescue-cd**. Its
`rescue-iso/retroboot-rescue-demo.iso` and German counterpart under
`rescue-iso-de/` start the unchanged rescue program from an optical drive.
The BIOS emulates floppy A: from the CD, so F4/F5 and their expected results
remain the same. Normal ISOs without the example backup are included too.
The [CD guide](docs/RescueCD.md) covers direct ISO attachment in VirtualBox,
the matching HDD and the build commands. No ISO-to-VDI conversion is needed.
CD tests add 56 boots and 538 states, including starts without a test ROM.
The English F4/F5 success pages were reported from a VirtualBox CD boot on
14 November 2026. Exact ISO revision and old-floppy removal were not separately
recorded; the [CD evidence](docs/RescueCD.md#manual-evidence) states the limits.

## Preliminary backup planning

**F6 in RetroBoot Rescue** lists live HDD metadata ranges, estimates backup
size and checks complete supported FAT boot areas, including FAT32 FSInfo,
primary/backup copies and READY first-VBR checksums. Its CRC32 column now shows
each complete live range after two validated payload passes. The
[F6 guide](docs/BackupCapturePlan.md#manual-virtualbox-check) identifies the
exact workflow, good/bad HDD fixtures, keys and expected results.
Both normal/demo floppies and CDs work. The good target still yields eight
ranges, two pages and 23,040 bytes. The new `retroboot-rescue-bad-fsinfo-hdd.img`
must produce `0x0000 / 0x0009 / 0x0007 / 0x0001` and no ranges. No backup file
is written. Enter/F6 repeats; Left/Right pages; Esc clears.

The expanded native model has 139 scenarios / 710 assertions per language.
Its optional `backup-plan-model.img` shows `G=02C6` and `RB BACKUP PLAN PASS`
on VGA; the 2,188-address success trace remains in debug logs. Live F6 tests
cover 86 floppy/CD boots and 884 states across both languages. The preceding
German range preview was confirmed under VirtualBox on 15 November 2026;
manual evidence and its limits are retained in the F6 guide.

The [payload observer](docs/BackupPayloads.md), now used by F6, adds per-extent CRCs
from two freshly validated passes. Its standalone `backup-payload-model.img`
shows `I=03F6` and `RB BACKUP PAYLOAD PASS` without an attached HDD. No payload
bytes are retained, no MBR role is approved and no backup file is written.

The separate [stream assembler](docs/BackupStreaming.md) emits complete
container bytes from explicitly described sources into a provisional sink.
It checks payload CRCs before output and again during output, and rejects
different body/tail fingerprints or callback failures. Its standalone
`backup-stream-model.img` shows `J=03E3` and `RB BACKUP STREAM PASS` without an
HDD.

**F7 in RetroBoot Rescue** runs the complete stream against a reference
`RBBACKUP.RBB`. A fresh BIOS probe brackets the live reads. Each generated
sector is compared with the corresponding reference bytes. The verified count
appears after the closing checks. The intact test pair reports **45 sectors**.
The [F7 guide](docs/BackupLiveSources.md#f7-in-normal-rescue) lists the floppy,
target HDD and expected failures.

The [MBR provenance model](docs/MbrProvenance.md) preserves the pre-installation
original and tracks later explicit approvals. Its standalone test floppy boots
without an HDD and ends with `N=00DB` and `RB MBR PROVENANCE PASS`.
The [cold-start test](docs/MbrRestart.md) boots a trusted witness, then
accepts a current recovery floppy or rejects an older one after a power
cycle. The [reservation test](docs/MbrReservation.md) advances the highest
issued number on two dedicated writable test floppies. A cold boot after
an interruption resumes from the independently retained witness.

## Boot an installed MS-DOS 6.22 system

The [prepared DOS disk kit](docs/PreparedDOS.md) adds a selectable DOS entry
to a copy of an existing VirtualBox hard disk. The original OS loader, files
and partition position are preserved. The manual milestone is the C drive
prompt followed by the MS-DOS 6.22 version report.

## HDD builds and tests

```sh
make hdd-test                   # English: repeat build, boot tests and UI tests
make hdd-ui-test RB_LANGUAGE=de # German: repeat build and the same UI tests
```

English is the default. The menu language is selected at build time; the
program logic is shared. The German catalog includes `ÄÖÜäöüß`. Builds can
alternate between languages without cleaning or overwriting the other output:

```sh
make hdd RB_LANGUAGE=en         # build/hdd/retroboot-hdd.img
make hdd RB_LANGUAGE=de         # build/hdd-de/retroboot-hdd.img
```

The full test runs 104 boot cases covering both BIOS read paths, the 8 GB
reference layout, fragmented files and injected failures. Each language also
runs 75 general menu states, 204 scanner/error/paging states and 318 volume
header states, 185 handoff states, 678 configuration states, 650 installation-state states
and 370 visibility states, plus 336 checked-profile, 370 allocation-audit and 495 journal-diagnosis states, through
emulated keyboard input with VGA, memory and disk-write checks: 7,362 states
across both languages. There are 186 host tests.

The compact 64 MiB image opens an 80×25 text menu after the startup checks.
Arrow keys select, Enter opens a page, Esc returns, F2 scans MBR/EBR tables,
Page Up/Down changes partition pages and F8 opens recovery information.
F3 checks FAT16/FAT32 headers; Left/Right cycles through data partitions.
Header plausibility does not establish filesystem integrity or OS bootability.
F5 reads the two configuration files and displays validated profile descriptions.
F6 checks independent installation records and the current target VBR.
F7 previews current and intended primary-partition visibility and active flags.
F8 followed by Enter reads the transaction journal; Enter repeats the diagnosis.
F10 checks the eight management files and the complete FAT allocation.
Automatic boot remains disabled pending OS-start authorization.

The **HDD BIOS boot** workflow publishes both compact diagnostic images, both
128 MiB handoff-test images and their evidence
in **retroboot-hdd-bios**. These images are test media for an empty BIOS VM.
The [HDD guide](docs/HDD_Boot.md) includes QEMU and VirtualBox instructions.
Manual success was reported for the earlier floppy, HDD startup, menu (PR #6)
and partition scanner (PR #7), followed by the English/German builds (PR #8) and F3 view (PR #9).
T07 from PR #10 was also manually confirmed, without further platform details.
The F5 test from merged PR #11 was also reported complete, without additional
platform or language-coverage details. F6 from merged PR #12 was subsequently
confirmed. German F7 screenshots from PR #13 confirmed both expected views
under VirtualBox. English F7 followed by [F9](docs/ProfileTest.md) was confirmed
there on 13 November 2026: matching preview and `RB HANDOFF PASS`.
No BIOS version, physical-hardware coverage or original-OS start was established.

For the allocation check, boot either current image and press **F10**.
The expected result is a green consistency message, `0000 / 0000` and an
eight-file table. F10 rereads; Esc returns. The [allocation guide](docs/AdminAllocation.md)
records expected counts and limitations. F10 status `0000 / 0000` was manually
confirmed on 13 November 2026, without additional coverage details.

The [journal diagnosis](docs/JournalDiagnosis.md) is available through
**F8, then Enter**. On the standard EDD route, expect a green empty-baseline
message, `0000 / 0000`, journal codes `0000 / 0000 / 0000`, sequence
`00000001`, phase/copy `0000 / A` and equal old/new MBR CRCs. Enter rereads;
Esc returns. The PR #17 manual procedure was reported checked and confirmed,
without additional image/language or platform details. The linked guide
explains the intentionally rejected geometry on a forced CHS boot and the
matching CHS fixtures used in automated tests.

For the checked-profile test, boot `hdd/retroboot-handoff.img`, press
**F7**, then **F9**. A fresh record and visibility check must pass before
the exact T07 sector can run. The expected result is `RB HANDOFF PASS`.
The normal diagnostic image has no F9 action.

For the earlier isolated T07 test, boot `retroboot-handoff.img` and press **F4 from the main menu**.
The expected result is `RB HANDOFF PASS`; rebooting returns to RetroBoot.
F4 is absent from the normal diagnostic image. The [handoff guide](docs/Handoff.md)
describes the contract and why this result does not yet authorize an OS start.

## Source layout

| Path | Contents |
| --- | --- |
| `docs/` | Specification, development status and archived material |
| `profiles/` | Machine-readable layouts, initially RB-8G-CHS255 |
| `ui/` | UTF-8 menu catalogs; converted to CP437 during the build |
| `tools/`, `tests/` | Host tools, native builds, emulator checks and test fixtures |
| `tests/abi/`, `include/` | BIOS probe, C interfaces and memory contracts |
| `boot/` | MBR, FAT16 VBR/bootstrap and independent FAT12 floppy loader |
| `core/` | Stage 2 startup, C entry, menu, partition/header/configuration parsers and linker script |
| `bios/` | VGA, keyboard, BIOS ticks and sector-reader C interface |
| `runtime/` | ABI/BIOS helpers, HDD unsigned 32-bit arithmetic and linker end markers |
| `.github/workflows/` | Host and BIOS checks for pull requests to `historical` |

Operating-system media and BIOS ROMs are not included in this repository.
