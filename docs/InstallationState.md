# Installation-state records and F6 diagnosis

On the diagnostic HDD image, F6 reads `RBCFG.A/B` and `RBSTATE.A/B` independently, then compares a selected
profile with the current target's validated volume boot record (VBR). This
implements the read-only foundation of specification v0.2 sections 10 and 12.
It does not run an OS, establish safe visibility, inspect OS files, execute a
transaction, or replace the future recovery-backed installer.

F6 reads the four files on demand. A separate operation in the prepared-DOS
kit can put an installation into recovery on a new disk copy. F6 displays the
result at the next boot. [Saving a DOS boot block](#saving-a-dos-boot-block)

## First installation on the installer CD

The [installation wizard](Installer.md#commit-a-plan) starts with the
original empty configuration v2 and state v1 files on a separate staging
disk. Its hidden FAT16 volume initially has no HDD loader. The first
changed draft uses configuration v3. A plan for that draft starts with
state v2. Only explicit [DOS volume adoption](#changed-dos-volume-serial)
introduces state v3.

| L2 file | LBA | Initial contents | Permitted change |
| --- | --- | --- | --- |
| `RBCFG.A` | `0x00AFC3E9` | Empty generation 1 | Alternate draft saves, first profile approval if A is older |
| `RBCFG.B` | `0x00AFC3ED` | Empty generation 1 | First and alternate draft saves, first profile approval if B is older |
| `RBSTATE.A` | `0x00AFC3F1` | Empty generation 1 | Generation 3 with a recovery hold, 5 for `media_handoff`, 7 for `verification_required` |
| `RBSTATE.B` | `0x00AFC3F5` | Empty generation 1 | Generation 2 with all entries `planned`, 4 for `prepared`, 6 for `setup_in_progress`, 8 for `ready` |

### Wizard identities and revisions

The [draft rules](InstallerProfiles.md#saved-identities-and-compatibility)
apply to P1–P3. Each installation has its own ID and revision. The permanent
OS profile code may repeat. The medium, layout, slot, start LBA, sector
count and normalized type remain independently checked. The inclusive end
is the start plus the count minus one. Neither a FAT volume serial nor an
OS name determines installation identity.

Both formats use little-endian fields, a 64-byte header and the CRC32 of
bytes 0–507 at offset 508. Entry offsets below are relative to each 64-byte
entry starting at offset 64. File offsets are absolute. Unused bytes and
unused entries are zero.

| File | Location | Meaning |
| --- | --- | --- |
| RBCFG v3 | Header | Same binding as [v2](Configuration.md#version-2-installation-binding), version 3 and one to three entries |
| RBCFG v3 | Entry 0–43 | Original target, flags and stored profile name |
| RBCFG v3 | Entry 44–51 | Opaque nonzero installation ID, unique on this medium |
| RBCFG v3 | Entry 52–55 | Nonzero 32-bit installation revision |
| RBCFG v3 | Entry 56–57 | Nonzero permanent OS profile code |
| RBCFG v3 | File 256–263 | Highest ID issued, including removed entries |
| RBSTATE v2 | File 38–41 | Generation of the committed draft, retained after approval |
| RBSTATE v2 | Entry 0–23 | State v1 fields, including ID, target, phase and VBR CRC |
| RBSTATE v2 | Entry 24–29 | Revision and profile code copied from the committed draft |

Each save writes the allocation counter and the complete ordered selection
in the same sector. Where two consecutive drafts exist, the wizard replays
the edit against the preceding copy and compares every byte. A damaged
checksum permits inspection of the surviving draft only. A committed plan
pins the original draft and all later phases compare every entry. The
approval copy may change only the generation, first entry flags and CRC.

**Compatibility.** Earlier wizard drafts packed the generation, primary
and OS code into 32, 16 and 16 bits respectively. The legacy reader checks
that exact encoding. Loading, saving an unchanged draft and resuming a
committed v2/v1 plan preserve its format. The first changed draft retains
each surviving legacy ID in full, starts from implicit revision 1 and
allocates above the largest previous ID. Old generations occupy lower
ranges. Only the matching wizard, installer CD programs F1–F7, F9, F10,
CD key 3 and the wizard HDD loaders understand the new records. The separate reference menu and generic recovery codecs
retain their original formats. An older CD cannot continue a new draft.

### Committing a draft

**P** requires the exact saved selection. After separate confirmation, the
wizard checks the two enrolled disks, all four records and their allocation
before and after a full scan of the selected targets. It writes one sector,
flushes and repeats the observation. The state must match the complete
canonical encoding of the latest draft in order, including the installation
IDs, media ID, phase, zero VBR CRCs, padding and record CRC. Neither draft
may change during the operation. The reference disk retains its four
initial records.

At startup the two state sectors are only a probe. Any difference from
the initial records requires a fresh check of the records and allocation.
Both enrolled disks are required through preparation. Only a complete
prepared, handoff, Setup, verification or ready state permits inspection
with the backup detached.
An exact planned state opens the read-only summary. A partial write,
unexpected phase, damaged copy or mismatch blocks further writes, even
when the older empty state is intact. An unchanged pair leaves the draft
editable. The summary confers no permission to format, change the MBR
or boot a target.

### Preparing just the first installation

**F** opens a [separate review](Installer.md#prepare-the-first-target).
The CD reconstructs the original four table sectors from the reference
image. During preparation the secondary IDE master must contain those exact tables
and the original L2. The target's own L2 retains both draft copies.
Only these state pairs are accepted after plan commitment.

| A | B | Additional evidence required on the primary master |
| --- | --- | --- |
| Empty, 1 | All planned, 2 | Original tables and free selected metadata |
| First entry on recovery hold, 3 | All planned, 2 | Exact leading sequence of writes for this target, possibly empty |
| First entry on recovery hold, 3 | First entry prepared, 4 | Complete empty FAT metadata and final isolated tables |
| First entry in media handoff, 5 | First entry prepared, 4 | The same complete FAT metadata and isolated tables |

The generation-3 record uses `recovery_required` as a persistent boot
block before the first FAT write. Its only eligible continuation is this
specific preparation with fresh confirmation. The generation-4 record
changes the first entry to `prepared`. Each transition advances the older
copy, keeps all later entries `planned` and makes no VBR claim.

The formatter checks every sector of the first target on both drives.
A resumed run allows the exact previously published metadata on the target.
Every other byte in that partition still has to be zero. Before each write
the CD rechecks identities, geometry, tables, L2 allocation, records and
the expected FAT and table sequence. The assembly writer accepts indices
into a fixed primary-master address list. Each sector is flushed and read
back. The data clusters, other systems, logical volume contents apart from
the two state sectors, and the backup disk are outside the write set.

| First slot | Ordered FAT writes (relative sectors) | Table writes after the FAT |
| --- | --- | --- |
| P1 | 1, 194, 0 | L1 EBR, L3 EBR |
| P2 | 1, 2, 7, 8, 32, 3107, 6, 0 | L1 EBR, L3 EBR, MBR |
| P3 | 1, 2, 7, 8, 32, 4111, 6, 0 | L1 EBR, L3 EBR, MBR |

The primary VBR is published last within the FAT. The shared volumes
are hidden before switching primaries. P1 is already visible and active
on the initial disk. Its MBR is never rewritten. The CD and separate
comparison disk provide the original table image for this empty fixture.
This procedure does not provide general rollback for a formatted disk
or repair a torn sector. Unexpected bytes, missing prerequisites or a
different write order block preparation. A failed flush leaves the actual
disk state uncertain until it is inspected again.

### Recording a media handoff

The [handoff review](Installer.md#handoff-to-original-media) becomes available
only after a cold boot on the enrolled primary master alone. INT 13h and the
BIOS data area must each report one hard disk. The three other legacy IDE
positions must be empty or identify as optical drives. A failed backup
comparison cannot enable single-disk operation. The original CD enrollment,
primary ATA model, serial, capacity and EDD layout remain mandatory.

**H** requires the full A3/B4 history, both configuration copies, the L2
allocation, all FAT metadata and the isolated view. After confirmation,
the wizard scans the rest of the first partition for nonzero bytes, repeats
the observation and replaces only the older A3 sector. It flushes and checks
A5 through ATA and BIOS. B4 remains byte-identical. Later entries remain
`planned` and every VBR CRC remains zero. The primary tables and FAT are
outside the handoff write set.

A cold inspection of A5/B4 is read-only. The displayed `C:` serial is the
disk ID XOR the first partition's start LBA. The phase records intent only.
It authorizes neither a Setup continuation nor an HDD boot. A torn record,
out-of-order generation or changed metadata blocks the operation. This kit
does not infer a successful external boot, deploy a loader or repair Setup
writes. Original media never receive RetroBoot status files.

### Confirming a Setup restart

The [F5 program](Installer.md#controlled-setup-restart) on the same CD
accepts two complete histories for Setup restarts. Both require the single enrolled disk,
the original draft and L2 layout, and the isolated view of the first
planned primary. The normal wizard cannot advance either history.

| Before confirmation | RetroBoot write | Required before transfer |
| --- | --- | --- |
| A5/B4, `media_handoff` | Replace B4 with B6 at `0x00AFC3F5`, flush and read back | A5/B6, `setup_in_progress` |
| A5/B6, `setup_in_progress` | None | A5/B6, `setup_in_progress` |

Both records must equal the canonical encodings, including later `planned`
entries and zero approval CRCs at entry offset 20. A Setup restart can
write only state B.
The F5 ATA writer limits all operations, including verification and
approval, to the four preallocated L2 record sectors.
A failed write, failed flush or failed post-write inspection stops
the transfer. A fresh CD boot checks the observed pair again. Partial
records, B6 without A5, and unexpected changes to a later entry block
the operation. There is no automatic retry or rollback.

Only the MBR bootstrap at bytes 0–439 may have changed since isolation.
The disk ID, reserved bytes, partition entries, signatures and all three
EBRs must match. The complete observed MBR is pinned during review. It is
never executed or rewritten. Each target sector used by the FAT reader
must agree through BIOS and ATA. The reader checks the prepared geometry,
serial, loader, FAT headers, visited links in both FATs and the three
system files. The FAT32 path also checks the backup boot sector and FSInfo
signatures. The sector fingerprints detect changes during this review.
They cannot authenticate boot code, prove an OS edition or certify all
files on the disk.

The checks run before the ID prompt, after confirmation and again after
the first state update. The handoff passes the checked VBR, the actual
partition entry and BIOS drive `0x80`. Control then belongs to the guest.
No boot permission survives a reset. B6 records a confirmed restart
attempt, even if power is lost before the guest starts. It neither records
success nor advances the next entry or enables a normal menu boot.

For the built-in `win98se`, `win98fe` and `winme` profiles, F5 handles the CD
boot drive immediately before transfer, including a trial. The [BIOS call](../bios/end_cd.asm)
follows [El Torito 1.0, section 6.2 and figure 9](https://www.quaxio.com/files/2018/bootable_cd_retro_game_tweet/el_torito.pdf#page=17).
Only a boot from drive `0x00` requests status with INT 13h, AX = `0x4B01`.
A valid 19-byte packet must report a 1.44 MB floppy on that drive with
the reserved media bits clear. Only then does AX = `0x4B00` request the
release of that mapping. On success the debug log records
`RB INSTALLER CD FLOPPY RELEASED`. The BIOS operation leaves the disc
in place and makes no disk writes. An unsupported service, a different
mapping or a failed release preserves the existing transfer path. There
are no further boot-medium reads. The [Second Edition test](InstallerWin98SE.md)
compares both paths. The [first edition test](InstallerWin98FE.md) and
[Windows Me test](InstallerWinME.md#built-in-profile) record the handoff
for each of the other profiles.

### Changed DOS volume serial

Only the first **F5** inspection of an isolated A5/B4 target with a
DOS-family profile and FAT16 may discover a different nonzero volume
serial. The matching disk, installation ID, profile, geometry, loader,
FAT copies for the visited chains and three readable system files remain
mandatory. A change to an ATA serial, disk ID or Windows target still
blocks the restart. The value in the [P1 measurement](InstallerDos622.md)
has no special status.

The CD displays both serials. **Y** in English or **J** in German proceeds
to the existing disk-ID prompt. Neither that key nor entering the ID writes
anything. **Esc** cancels. **Enter** with the correct disk ID triggers a
fresh comparison. Only an unchanged observation may replace B4 with B6.
The sector is flushed, read back and checked again before transfer.
Neither the serial on the system partition nor its installation ID or
revision is rewritten. This completes one step in the same installation.

A confirmed change uses **RBSTATE v3**. The v2 state fields, draft
generation and 64-byte entry stride remain in place. For a legacy v2
configuration the original installation IDs and OS codes are retained
with implicit revision 1. The first entry adds the following fields.

| Entry offset | Bytes | Little-endian value |
| --- | ---: | --- |
| 32 | 4 | Confirmed FAT16 serial |
| 36 | 4 | Observed boot sector CRC32 |
| 40 | 8 | Two stable file fingerprint words in trial order |
| 48 | 12 | Lengths of `IO.SYS`, `MSDOS.SYS` and `COMMAND.COM` |

Bytes 60–63 remain zero. All later entries retain zeroes at offsets 32–63.
The observed boot CRC grants no boot approval. Only B8 carries the separate
approval CRC at offset 20 and both values must then agree. The original
A5 stays unchanged. A7 must repeat B6's observation, and B8 must repeat
A7's. Replacing A5 during the trial still requires its original v1 or v2
bytes. F1–F7, F9, F10, CD key 3 and the installed HDD stages check the live volume against
the confirmed observation. File access dates and unrelated FAT entries
remain outside that fingerprint. A second change blocks the operation
without another adoption prompt. A torn sector blocks continuation.
A complete B6 after an interrupted flush is inspected on cold return.

Unchanged serials retain the previous v1/v2 history and prompts. An older
CD cannot continue a v3 history. General external changes after installation
are tracked separately in [#152](https://github.com/ixylon88/RetroBoot/issues/152).

### Verifying and approving the first installation

The [one-time trial](Installer.md#verification-boot-and-approval) uses the
same single disk and isolated layout. **V** is available only in the A5/B6
review with an empty input field. The configuration generation must allow
one more save. A separate disk ID confirmation begins the trial. A7 is
flushed and checked before handoff. Its first entry has phase 5 and a zero
VBR claim. A7 consumes the attempt even if execution never reaches the guest.
Only a cold return to the CD can open approval.

| Input on F5 | Explicit action | Only permitted change | Result |
| --- | --- | --- | --- |
| A5/B6 with committed draft | V, disk ID, Enter | Replace A5 with A7 | One checked VBR transfer after readback |
| A7/B6 with committed draft | Matching code, Enter, Y or J | Write a new generation to the older configuration sector | Profile flags staged, all starts blocked |
| A7/B6 with staged profile | Continue the confirmed operation, or confirm again after interruption | Replace B6 with B8 | First installation ready, VBR CRC recorded |
| A7/B8 with matching profile | Inspect | None | Read-only status, no transfer |

The operator retains the eight hexadecimal digits displayed before the
trial. The CD does not store the code in a reserved field, in file slack
or on OS media. On return it recomputes the comparison value without
displaying it. The comparison uses the CRC32 of eight little-endian 32-bit
words in the following order.

1. CRC32 of the original committed configuration body (bytes 0–507).
2. CRC32 of the complete observed MBR.
3. CRC32 of the complete primary VBR.
4. Both words of the sector fingerprint, in order.
5. Lengths of `IO.SYS`, `MSDOS.SYS` and `COMMAND.COM`, in that order.

The fingerprint covers the FAT32 auxiliary boot sectors at offsets 2 and
8 when present, then each file in the order above. Each file contributes
its content and sector addresses, with the final sector zero-padded past
the recorded length. Unrelated FAT entries, access dates and FSInfo counts
can change during normal OS activity. Within a single review the stricter
comparison still pins every observed sector across confirmation and writes.
The code detects accidental differences. It is neither authentication nor
evidence that a desktop or DOS prompt appeared. The operator must confirm
the observed startup of the intended system and record it in the test log.

The newer configuration must equal the committed draft plus exactly one
generation, the first profile's installed value of 2 and approval flag of 1,
and the recomputed record CRC. All IDs, revisions and profile codes remain
unchanged. The original draft remains available for comparison.
Only A7 permits these flags, and A7/B6 continues to block every start.
The final B8 is valid only with that exact profile and the full VBR CRC.
All later entries remain planned. F5 compares the live sector against the
recorded CRC before reporting a completed approval.

A write or flush error terminates the current operation. On a fresh boot,
only complete pairs are accepted. A staged configuration beside A7/B6
requires the original trial code and explicit success confirmation again.
Only B8 remains to write. A damaged copy, a foreign ID, a changed target
or a missing approval alongside B8 blocks continuation. With no successful
trial or no retained code, preserve the disk and use a separate pre-trial
copy for another attempt. The approval process never installs an HDD loader
or changes the MBR, EBRs, FAT, system files or visibility.

The CD resolves the four preallocated records from its verified L2 template.
The HDD file loader still requires an installed RetroBoot MBR marker and
management pointer. A profile that passes the record and live VBR checks
does not supply those missing boot components.

### Read-only preview after first approval

With A7/B8 and at least two entries, **F5 → N** selects the second
installation by saved position. Slot order and profile equality do not
determine its position. The CD checks the isolated disk, all four table
sectors, both configuration and state pairs, and the second target's
extent and FAT plan on both sides of a complete zero scan. It also
compares the first system's boot sector and installed-file observations
with the live review. Only sectors visited by the installed-system
checks contribute to this comparison.

On success the wizard's table renderer projects the change from the first
isolated view to the second. The disk stays at A7/B8, with the first target
active and later entries planned. No scan result or authorization survives
the preview. F7 repeats the checks before the transition.

## Switching to the second target

[CD F7](Installer.md#switch-to-the-second-target) loads a separate checked
`RBNEXT.BIN` program. It is an alternative to F6 deployment on a disposable
copy of a first approval. There is no chainload path. F7 leaves an
active **empty** second target, with its plan entry still `planned`.
[CD F4](#preparing-the-second-target) handles preparation and handoff.

The sole enrolled disk must match the CD. F7 verifies both configuration
and state pairs through A7/B8, all three EBRs, the approved first VBR
and installed-file evidence. It applies the F6 bootstrap policy for the
first profile and FAT type. The original and destination MBR tails are
rendered from the template and the first two positions in saved order.
Their only differences are the active flag and hidden type bit in each
of those two entries. Bytes 0–439 (including a Windows stamp), the disk
ID, partition boundaries, all other entries and the signature survive.

The review shows the two targets and only bytes still to change. It
requires the disk ID, Enter and a separate confirmation in the selected
language. Before any write, F7 repeats the checks, including a complete
zero scan of the second partition, a check of unused L2 ranges and a
comparison against the reviewed first volume. A preview in F5 confers
no permission. Neither a confirmation nor a successful scan persists.

### Switch journal

F7 can write exactly two LBAs in order. The first is a reserved sector
immediately after the 512-byte `RBSTATE.B` file, inside its allocated
four-sector cluster on L2 (`0x00AFC3F6` on the reference disk). It is
outside the file length. File copies cannot preserve this record. F6
requires this sector to be zero. In turn, F7 requires the F6 deployment
area to be empty. The second allowed LBA is zero. Both addresses are
compiled into the ATA writer. The disk cannot supply a destination.

| Offset | Bytes | Contents in little-endian order for integers |
| ---: | ---: | --- |
| 0 | 8 | ASCII `RBNEXT01` |
| 8 | 8 | Original draft generation and CRC32 of the draft body |
| 16 | 8 | CRC32 of the complete original and destination MBRs |
| 24 | 28 | First volume serial, VBR CRC32, two trial fingerprints and three observed file sizes |
| 52 | 8 | Two fingerprints from the live first-volume read sequence |
| 60 | 440 | Exact original bootstrap bytes |
| 500 | 8 | Zero |
| 508 | 4 | CRC32 of bytes 0–507 |

Every write requires ATA flush and matching BIOS and ATA readback. The
first approval, live MBR and expected journal are checked again before
the MBR write. After it, F7 verifies the new view and the same journal.
The matching MBR is the completion evidence. The journal stays in place,
so there is no third write to mark completion or clear a flag.

### Cold recovery from the same CD

A torn sector here means a prefix of the expected new bytes followed by
the corresponding unchanged suffix of the old sector. The original
journal sector is zero. For the MBR both full images are known. Where
several cut positions yield identical bytes, they lead to the same action.

| Journal | Live MBR | F7 action |
| --- | --- | --- |
| Empty | Original | Offer a new switch. |
| Exact partial prefix | Original | Offer to finish the journal and then the switch. |
| Complete and matching | Original or matching partial prefix | Offer to write only the MBR. |
| Complete and matching | Destination | Verify and report completion without writing. |
| Any other combination | Any | Stop without writing. |

An interrupted change can leave no active primary or two active primaries.
Only F1, F7 and the installed two-system menu tolerate a second active flag
in the scratch copy during the partition walk. The preserved sector must still pass the entire ordered comparison.
No repair runs on boot. All paths that can write require fresh consent and
the full scan. An I/O error stops the operation even if a failed flush left
the new sector visible. A fresh CD boot checks the bytes actually present.

This model assumes a single writer and a device that honors flush ordering.
The fingerprints cover the sectors read during installation checks. They
are not a complete volume backup. Unrecognized tears, lost sectors or
other mismatches require read-only diagnosis and an external disk copy.

## Preparing the second target

[CD F4](Installer.md#prepare-and-hand-off-the-second-target) loads
`RBFAT2.BIN`. It accepts only the completed F7 view, with the original
journal intact, the second primary active and the first hidden. The
first approval and its recorded volume evidence must still match.
Position two in the committed order selects the target, including when
both entries use the same OS profile. A7/B8 and both configuration files
remain unchanged. The second entry stays `planned` in those records.

### On-disk order

The last two sectors of the same four-sector L2 cluster as `RBSTATE.B`
carry the format hold and media receipt. F7 requires both sectors to be
zero. Once preparation has begun, recovery belongs to F4. The F4 ATA
table contains only the two marker addresses and the candidate FAT
metadata addresses for this CD. The verified second slot selects a single
range of indices. No partition table, F7 journal or approval record is
addressable by that writer.

| Step | Sector order on the reference layout |
| --- | --- |
| Hold | `RBFMT201` at `0x00AFC3F7` |
| FAT16 | First sector of each FAT, then the primary VBR |
| FAT32 | Relative sectors 1, 2, 7, 8, first sector of each FAT, backup VBR, then primary VBR |
| Separate H confirmation | `RBMED201` at `0x00AFC3F8` |

Both markers are 512 bytes. Integers use little-endian order.

| Offset | Bytes | Contents |
| --- | --- | --- |
| 0 | 8 | Hold or receipt signature |
| 8 | 492 | Bytes 8–499 of the reconstructed `RBNEXT01` journal |
| 500 | 4 | Start LBA of the second target |
| 504 | 4 | Length in sectors |
| 508 | 4 | CRC32 of bytes 0–507 |

### Restart rules

F4 compares every listed sector with its expected image. It accepts a
complete prefix of the sequence, optionally followed by one torn sector
with an exact new prefix and zero suffix. All later sectors must be zero.
The rest of the metadata, including the empty root, must be zero as well.
A hole, conflicting suffix or changed first-system observation blocks
continuation. A changed filesystem after Setup has started also blocks
this formatter.

Each writing operation requires the disk ID and a fresh confirmation.
Before writing, F4 scans the rest of the second partition for nonzero
data and checks unused L2 space. It repeats the table, record, journal,
first-volume and metadata checks around the scan and after each flushed,
verified write. A cold start offers only the remaining writes. With a
complete primary VBR, only the separately confirmed receipt may remain.
A complete receipt permits a read-only scan and display of the external
boot instructions. No boot transfer or installation approval occurs here.

The F7 single-writer and flush assumptions also apply to F4. Both markers
are outside the file length. Recovery requires the actual disk or a
sector-level copy that preserves the entire cluster.

## Second-system restarts and approval

[CD F3](Installer.md#restart-and-approve-the-second-system) loads
`RBFOLLOW.BIN`. The only possible boot target is position two in the
saved order. The first approval, both configuration files, A7/B8 and all
three F7/F4 records stay unchanged. No F3 write can reach a primary,
the partition tables or the earlier records.

### Checks before a second-system boot

F3 reconstructs both F7 views using the original 440 bytes in `RBNEXT01`.
The journal must match the first approval and current observations of
the hidden first system. The saved code must satisfy the first profile's
bootstrap policy. All 72 switched tail bytes and the EBRs must still match.
Setup can leave the code unchanged or install a recognized Windows
bootstrap for the second profile and FAT width. F3 never runs or repairs
the MBR. Each restart record binds all 512 bytes as observed at that step.

The CD requires the exact `RBFMT201` and `RBMED201` sectors and checks the
active volume using the same installed FAT readers as F5. It compares
the plan, both systems, the previous records and unused L2 space again
after confirmation and after each flushed write. The CD reads each
written sector back through BIOS and ATA. A failed check blocks transfer.
Only a restart or trial passes the checked second VBR and partition entry
to the handoff routine. The Windows 98/Me CD emulation rule follows the
second profile.

### Windows stamp on the first guest boot

A new Windows bootstrap can still have four zero bytes at offsets
220–223 when Setup requests its first restart. Only F3 and F10 allow
this intermediate state on the current target. The remaining code must
match a measured fingerprint for the selected profile and FAT width.
The disk ID, table and signature still have to match the planned view.
A partial stamp or an invalid BCD clock blocks the restart.

While the stamp is pending, only ordinary Setup restarts are available.
A trial, even a partial trial record, cannot coexist with a pending stamp.
After the guest sets drive `0x80` and a valid clock, a complete first
restart record can still refer to the earlier sector. For a replacement
bootstrap, replay reconstructs that sector in memory by clearing exactly
the four stamp bytes. The entire reconstructed record must match, including
its checksum. Otherwise only the current sector qualifies.

This exception applies to `RBRUN201` and `RBRUN301` alone. Repair of
a partial restart record uses the current MBR. The trial and approval
always bind the full sector including the observed stamp. Later CD and
HDD checks replay this same history from the recorded MBR views. Neither
the saved MBR nor any receipt is rewritten to accommodate the clock.

### Ordered records

The F3 ATA table contains only the three sectors after `RBSTATE.A`,
within its four-sector cluster. The reference addresses are shown below.
All three records use 512 bytes and little-endian integers.

| Step | Signature | LBA | Result |
| --- | --- | --- | --- |
| First restart | `RBRUN201` | `0x00AFC3F2` | Further confirmed Setup restarts make no writes |
| Verification | `RBTRY201` | `0x00AFC3F3` | Trial consumed before transfer |
| Approval | `RBAPP201` | `0x00AFC3F4` | Read-only checks on later F3 visits |

| Offset | Bytes | Contents |
| --- | --- | --- |
| 0 | 8 | Signature for this position |
| 8 | 4 | CRC32 of reconstructed `RBMED201` bytes 0–507 |
| 12 | 4 | CRC32 of all 512 live MBR bytes |
| 16 | 4 | Start LBA of the second primary |
| 20 | 4 | FAT serial |
| 24 | 24 | VBR CRC32, two trial fingerprints and three system file sizes, or zeros as described below |
| 48 | 460 | Zero |
| 508 | 4 | CRC32 of bytes 0–507 |

The first restart normally leaves bytes 24–47 zero so Setup can update
its files between boots. When MS-DOS on FAT16 changes the serial, the
first restart requires separate acceptance and pins the full observation
immediately. Trial and approval always include the full observation.

F3 reconstructs every sector from the checked disk. Only a complete
ordered prefix, at most one matching new prefix with a zero suffix,
and zero sectors thereafter qualify. Cold recovery requires a fresh
confirmation. A partial trial permits only trial review or cancellation.
A complete trial permits no further transfer, including when a failed
flush or power loss left the whole record visible before the boot.
The trial CRC is displayed before confirmation and must be recorded
externally. It checks consistency across boots. Only a separate human
confirmation after a successful boot attests to the result.

The F7 single-writer, flush and external sector backup assumptions apply
here too. The records occupy cluster slack outside the file length.
The second approval permits a separate F2 deployment. Position three
remains planned.

### Third target preview

Before F2 deployment, [F3 and N](Installer.md#check-the-third-target)
use the third position in the saved order. The initial check and the
check after the scan bind the same disk, partition tables, A/B records,
F7 intent, F4 receipts, F3 history and installed-file observations for
both systems. Unallocated L2 ranges must still be empty.

The span check derives the FAT plan again and reads the entire third
primary, including the metadata area. It checks the tail first. A read
error, occupied byte, cancellation or changed evidence stops the preview.
The comparison uses the current second-system MBR and the projected
third-system view. Only two active flags and two visibility bits differ.
The result has no on-disk representation. F1 repeats the checks and
requires separate consent.

## Switching to the third target

[CD F1](Installer.md#switch-to-the-third-target) loads the separately
sealed `RBTHIRD.BIN`. It requires three saved positions, one enrolled
disk, a staged first approval, the complete F7 intent, both F4 receipts
and all three F3 records through `RBAPP201`. The two installed volumes
must still match their approvals. All other L2 gaps must be empty.
F2 deployment and F1 switching use separate copies of the same state.

F1 reconstructs the first switch from the template, order, first system
and original boot code in `RBNEXT01`. The second system may have replaced
that code under the [F3 policy](#second-system-restarts-and-approval).
For the second approval F1 joins the accepted live code with the
**reconstructed second tail**. This gives the same pre-switch MBR CRC32
even when the live partition table is halfway through a switch. The
third MBR uses that same code and the third isolated view. The complete
live MBR must match the [prefix rules](#cold-recovery-from-the-same-cd)
for this pair of views.

The F1 ATA table contains only the first slack sector after `RBCFG.B`
(L2 LBA `0x00AFC3EE` on the reference disk) and LBA zero, in that order.
The new journal follows the [F7 layout](#switch-journal) with these fields.

| Offset | Bytes | F1 contents |
| ---: | ---: | --- |
| 0 | 8 | ASCII `RBNEXT02` |
| 8 | 8 | Original draft generation and CRC32, as in F7 |
| 16 | 8 | Complete second and third MBR CRC32 values |
| 24 | 36 | Approved second volume and both live read fingerprints |
| 60 | 440 | Exact bootstrap at the second approval |
| 500 | 8 | CRC32 of bytes 0–507 of `RBNEXT01` and `RBAPP201`, respectively |
| 508 | 4 | CRC32 of bytes 0–507 of this journal |

Every write path requires the disk ID, Enter, explicit confirmation
and a fresh zero scan of the full third partition. Both installed
volumes and the history are checked before and after the scan, before
the MBR write and after readback. A complete journal is never rewritten.
The final sector changes only the two active flags and the two hidden
type bits. The F7/F4/F3 history and the four A/B files remain untouched.
F2 and F3 require this journal area to be zero. A completed F1 switch
ends at a blank active target, without a format writer or boot transfer.
On a cold return after completion, F1 checks the journal, MBR and two
approved systems without writing. This verifies the completed switch.
It does not certify the current contents of the third volume.

## Preparing the third target

[CD F9](Installer.md#prepare-and-hand-off-the-third-target) loads
`RBFAT3.BIN`. The active primary must match position three of a committed
plan. Both earlier approvals, the full F1 journal and the switched MBR
must match the reconstructed values. The checks run again before and
after each full scan and after each sector write. The target may contain
only the ordered [format prefix](#preparing-the-second-target) and zeroes
elsewhere. Each scan covers the rest of the primary through its last byte.

| Action | Record | Reference LBA |
| --- | --- | --- |
| Before FAT metadata | `RBFMT301` | `0x00AFC3EF` |
| Separate H approval after preparation | `RBMED301` | `0x00AFC3F0` |

These are the last two slack sectors of the `RBCFG.B` cluster. Each
contains the eight-byte signature, the CRC32 of `RBNEXT02` bytes 0–507
at offset 8, the target start and length in sectors at 12 and 16,
zeroes at 20–507 and a CRC32 of bytes 0–507 at 508. The F1 CRC binds
both history fields. The F9 writer can address these two sectors and
the compiled FAT metadata for the selected layout. It cannot change
the MBR or transfer control to a volume. A complete handoff permits
read-only inspection of the still empty target.

## Third-system restarts and approval

[CD F10](Installer.md#restart-and-approve-the-third-system) loads
`RBRUN3.BIN`. It reconstructs the first MBR from F7 and the second from
the code saved by F1 and the second partition view. The complete F3
history must match that second MBR. The live MBR must retain the exact
third view from byte 440 through 511. Its code must either match the F1
copy or match an accepted Windows bootstrap for the third profile and
FAT width. Each subsequent transition rechecks all three installations.

| Action | Record | Reference LBA |
| --- | --- | --- |
| First Setup restart | `RBRUN301` | `0x00AFC3EA` |
| One-time trial | `RBTRY301` | `0x00AFC3EB` |
| Approval after cold return | `RBAPP301` | `0x00AFC3EC` |

Only these three slack sectors of the `RBCFG.A` cluster are present in
the F10 write table. The [F3 record layout and recovery rules](#second-system-restarts-and-approval)
apply with `RBMED301`, the live third MBR and the third volume. The first
restart normally leaves file observations open for Setup. A changed
MS-DOS serial on FAT16 pins them immediately. A complete trial consumes
the boot even if transfer failed. Approval needs the recorded trial code
and a separate confirmation. Subsequent visits check all three systems
without writing. The F2 two-entry deployment remains a separate branch
from the state before F1.

All five new records use cluster slack outside the 512-byte file lengths.
Recovery requires a sector copy. The same single-writer, flush and
readback assumptions as for F7 apply.

## Deploying two approved HDD entries

[CD F2](Installer.md#two-system-hdd-menu) uses `RBPAIR.BIN` and
`RBPAIRL2.BIN`. The two entries follow the original installation order.
A repeated profile name still has two distinct positions and primaries.
Deployment requires the first approval, the F7 intent, both F4 receipts
and all three F3 records. It reconstructs the isolated MBR tails from
the original layout, checks the saved boot code and verifies both live
boot volumes. No state transition changes either approval.

F2 follows the [L2 write order](#l2-files-and-write-order) below. The
six F7, F4 and F3 sectors remain allocated to the history checks. The
saved sector is the whole pre-deployment MBR with position two active.
The comparison record uses `RBHDD002` and the same nine fields as
`RBHDD001` for the first entry. Byte offset 44 holds one additional
little-endian 32-bit value, the CRC32 over bytes 0 through 507 of the
F3 approval. Zero padding and the final record CRC retain their layout.
The initial deployment changes only bytes 0 through 439 of the MBR.
An incomplete deployment needs the matching CD and fresh consent.

The installed menu rechecks both approvals, their intervening records,
the saved sector and the stable boot files before selection and again
before handoff. After deployment, F7's original raw observations remain
historical. Normal changes to access dates need not match that snapshot.
The active position starts selected. Enter on that position and Esc
issue no disk write. Switching requires a separate confirmation.

The installed writer has one destination, LBA 0. The two expected
512-byte sectors differ only in the active and type bytes of the two
primaries. After a confirmed write the stage requires a flush, matching
ATA and BIOS readback, and renewed checks before passing the selected VBR
and partition entry to the guest. The stage writes neither L2 nor any
OS volume.

A cold boot with a complete view selects its active entry. An exact
destination prefix followed by the remaining source bytes identifies
an interrupted switch. Only the original direction can be completed,
with fresh confirmation. Esc halts. Other mixed views and I/O errors
block handoff. This assumes a single writer, ordered flushes and an
intact boot path. A damaged bootstrap or arbitrary sector loss still
requires external recovery.

## Deploying three approved HDD entries

[CD key 3](Installer.md#three-system-hdd-menu) loads `RBTRIO.BIN` and uses
`RBTRIOL2.BIN` for the static sectors. The only supported starting point
is the enrolled single EDD disk with all three positions approved and
the third active. F2 and F6 installations use separate disk copies.

The loader rebuilds both switch records from the plan in installation
order. F7 preserves the code before the second installation. F1 preserves
the second system's MBR code and binds the F7 intent and the second
approval. The MBR saved at deployment supplies the third system's code.
The check covers both pairs of format and media receipts, all three F3
and all three F10 records, the original approval and the live boot files.
After publication, the two pre-switch raw FAT digests remain historical.
Each cold boot verifies the stable boot evidence again.

The second sector of `RBSTART.BIN` uses the F2 field layout with tag
`RBHDD003` and the final F10 approval CRC at byte 44. Deployment writes
the saved MBR and proof first, then two identical sequence-1 baselines,
the loader and the management metadata. Publication replaces bytes
0–439 of LBA 0 last. A cold CD retry requires an exact completed prefix
and the same release. It cannot reset a later HDD transaction.

| File on L2 | FAT16 cluster | Sectors in the cluster |
| --- | ---: | --- |
| `RBTXN.A` | 48 | 0 header, 1 old MBR, 2 new MBR |
| `RBTXN.B` | 49 | 0 header, 1 old MBR, 2 new MBR |

Each file occupies 1,536 bytes. Sector 3 of each cluster is outside
the write set. The HDD writer contains only the six fixed journal
addresses and LBA 0. No on-disk pointer selects a write destination.

## Cold observation of three HDD entries

The read-only observer runs inside the installed three-entry menu.
The caller supplies three distinct
complete MBR images reconstructed from the approved installation order,
released bootstrap and validated layout. Position 3 starts active after
deployment. Its physical slot depends on the plan.

A partial MBR alone cannot identify the intended destination. For example,
after P1 has become hidden, but before the next primary is made active,
the same sector can occur during P1 → P2 and P1 → P3. Of the 3,078 byte
boundaries across six directed switches, 152 produce incomplete sectors.
These form 14 distinct images. At 60 boundaries more than one destination
would be possible.

The model uses the existing two-slot RBTXN reader. Both slots must be
readable and valid for the same medium, disk layout and geometry. Two
identical empty records must match the initial view. A new prepare retains
the previous end in the opposite slot. A commit must retain its matching
prepare. Both snapshots in both slots must match approved images exactly.
The first switch must start at position 3 whenever its record is present.

| Evidence | Observation |
| --- | --- |
| Empty pair with initial MBR, or committed pair with exact new MBR | Stable current view |
| Prepare with exact old MBR | Switch pending |
| Prepare with exact new prefix and old suffix, differing from both complete views | Interrupted switch with known direction |
| Prepare with exact new MBR | Completion still pending |
| Any other combination | Blocked, with no selected position |

The initial review and the check after keyboard input must agree on
both records, all approvals, the boot files and the current MBR. Enter
on the current position boots without a write. Esc halts. A switch
requires separate confirmation. At the maximum sequence number, a new
switch is blocked.

1. Publish the next prepare in the opposite slot, writing both snapshots
   before the header. Check both records and the unchanged source MBR.
2. Write the selected view to LBA 0. Only two active flags and two
   visibility bytes differ. Verify that the same prepare now names the
   live new MBR.
3. Publish the matching commit in the other slot with the same sequence.
   Check the committed pair, boot files and live partition entry before
   handing control to the selected VBR.

Each sector write requires a flush and matching ATA and BIOS readback.
A cold start with a valid prepare offers only the recorded target and
requires fresh confirmation. An old or interrupted MBR resumes at step 2.
An exact new MBR resumes at step 3. A damaged record, an unmatched
direction or a failed write blocks handoff. Recovery assumes a single
writer, ordered flushes and an intact loader. Preserve an external sector
copy for failures such as a torn journal update.

The host tests use synthetic tables and
records on both FAT16/FAT32/FAT32 and FAT32/FAT16/FAT32 layouts. They
cover both slot assignments, non-prefix tears and damaged records.
For each journal update they also check every distinct partial image
produced when the old MBR snapshot, the new snapshot and finally the
header reach the inactive slot in that order. A surviving complete
record alone cannot establish a stable view or a recovery direction.

## Deploying the first approved HDD entry

[CD F6](Installer.md#hdd-startup-and-mbr-repair) is a separate, sealed
program. The CD checks Rescue before presenting the menu.
The HDD stage is linked with read-only disk services. Neither program
performs a Setup restart or changes a configuration or state record.

Both require the sole enrolled primary master, EDD, the reviewed isolated
MBR tail and all three EBRs. Both repeat the F5 checks on the canonical
draft and approved profile, A7/B8, first VBR, system files and active
partition. The HDD context uses the fixed release identity without a CD.
Every later entry stays planned. The HDD stage checks the installation
before display and again after Enter. Esc halts. No other key starts an OS.

### L2 files and write order

| Order | Address on the reference disk | Action |
| --- | --- | --- |
| 1 | `0x00AFC3F9`, `0x00AFC3FA` | Store the complete pre-switch MBR and comparison record in `RBSTART.BIN`. |
| 2 | From `0x00AFC3FD` and `0x00AFC40D` | Copy the nonzero sectors of `RBBOOT.SYS` and `RBSTG2.BIN` from the sealed CD release. |
| 3 | `0x00AFC2CD`, `0x00AFC34B`, `0x00AFC3C9` | Extend the two FATs and the root directory. Clusters 2 through 5 keep the four original files. |
| 4 | `0x00AFC2CC` | Install the L2 VBR with the bootstrap pointer, count and checksum. Preserve the staged volume parameters. |
| 5 | `0x00000000` | Switch to the RetroBoot MBR with the L2 pointer. Keep all 72 tail bytes. |

The comparison record begins with `RBHDD001`. Nine little-endian 32-bit
fields follow in order. The first three are the CRC32 values of the saved
512-byte MBR, the original 508-byte draft body and the approved 512-byte
VBR. Next come the two stable file and boot-area fingerprints used for the
trial, three file lengths and the original draft generation. Zero padding
extends to byte 507. The final CRC32 covers the preceding 508 bytes. This
record detects accidental changes. A separate external backup is necessary.

The generated ATA address list excludes all A/B records and all OS volumes.
Before allocation the CD checks the rest of the L2 data area for zeroes,
including cluster slack. Only an exact prefix of the expected sector
sequence can resume. A pending metadata sector must still equal its original
four-file template. Each confirmed write requires a fresh before-image,
a flush and matching BIOS and ATA readback. The CD verifies the completed
L2 release and live installation before switching LBA 0 and checks them
again after the switch. Any error ends the attempt. Resume uses the same
CD release and language with a fresh disk ID and explicit confirmation.

### Recognition before the first write

The kit captures LBA 0 in `RetroBoot-Original.mbr` before any VM writes
and compares it with both guest disks. This file records the initial
layout. The sector saved later in `RBSTART.BIN` records the approved
installation, including its current partition visibility.

F6 accepts blank code, the halted test stub and the project active-partition
bootstrap. For a Windows bootstrap the **first approved target** must
match both the built-in profile and the FAT width of the measurement.
RTM and OSR1 use CHS FAT16. The other entries below use FAT32.

| Profile | Measured German Setup | SHA-256 of the normalized 440 bytes |
| --- | --- | --- |
| `win95rtm` | [Windows 95 RTM, OEM](InstallerWin95RTM.md) | `36645aa7246f89fbb5e50c3785e67a0df5d051bd75c43bdecd4338e5a7161da6` |
| `win95osr1` | [Windows 95 A, OSR1](InstallerWin95A.md) | `36645aa7246f89fbb5e50c3785e67a0df5d051bd75c43bdecd4338e5a7161da6` |
| `win95osr2` | [Windows 95 B, OSR2.1](InstallerWin95B.md) | `6607f7b50753db32939576cd1f1e232a0809f82228c95ac789101ea23944a6d2` |
| `win98se` | [Windows 98 SE](InstallerWin98SE.md) | `aff6f9e75c39545069d994c2cee1c7d10f5da18af8080b2e95b3d5216dad15eb` |
| `win98fe` | [Windows 98 first edition](InstallerWin98FE.md) | `aff6f9e75c39545069d994c2cee1c7d10f5da18af8080b2e95b3d5216dad15eb` |
| `winme` | [Windows Me](InstallerWinME.md#built-in-profile) | `aff6f9e75c39545069d994c2cee1c7d10f5da18af8080b2e95b3d5216dad15eb` |

The German Windows 95 RTM and OSR1 CDs produced the same bootstrap.
The two Windows 98 CDs and Windows Me produced a second shared
bootstrap. F6 cannot distinguish the editions within either group from
LBA 0. The saved profile code and name preserve the wizard selection.
A Windows 95 B bootstrap on a Windows 98 or Me target, or the reverse,
blocks installation. Private copies have no Windows fingerprint entry. All checks
use the following zero-based offsets.

| MBR bytes | Check |
| --- | --- |
| 0–219, 224–439 | SHA-256 over 440 bytes with 220–223 replaced by zero **only for this calculation**. Bytes at 218–219 must match the measured `00 00`. |
| 220 | BIOS disk number `0x80` for the sole target. |
| 221–223 | Packed BCD seconds, minutes, hours. Decimal limits 59, 59, 23. Both nibbles must be decimal. |
| 440–511 | Exact match with the reviewed tail. The full disk checks still apply. |

The [CD matcher](../core/installer_mbr.c) contains three fixed digests.
No Windows code is bundled. The trial, write checks, saved sector and
comparison record retain the actual stamp. Any change after review
invalidates the pending operation. The build rejects a RetroBoot MBR with
six zero bytes at offsets 218–223 to prevent a Windows startup stamp there.

### Code-only repair

With all L2 files and metadata intact, a matching MBR leads to read-only
inspection. An exact return of the saved bootstrap permits repair. For a
saved Windows MBR, even a different valid time or blank code blocks this
path. An interrupted switch can also leave a RetroBoot prefix followed by
the exact saved suffix. The extra blank and active-test replacements remain
limited to fixture backups. A matching 436-byte RetroBoot prefix with a
changed L2 pointer permits repair using the CD's own L2 address. The CD
never follows the damaged pointer.

After another review, only LBA 0 may be written. The first 440 bytes come
from the verified release and bytes 440 through 511 come from the rechecked
live disk. No saved partition table is replayed. An unrecognized bootstrap,
changed table, foreign disk, missing approval or inconsistent L2 stops the
operation. Reviewing additional Setup variants and deploying a second system remain
separate work under [#51](https://github.com/ixylon88/RetroBoot/issues/51).

## Manual check

A fresh image or freshly converted VDI is required. Old converted images do
not acquire the new files or executable when a download is replaced.

| Image | Expected F6 result |
| --- | --- |
| `hdd/retroboot-hdd.img` | Both record pairs `0000 / 0000`; state generation `00000001`, copy A; no selected profile; check/detail `0006 / 0000` |
| `hdd/retroboot-handoff.img` | Both pairs `0000 / 0000`; generation `00000001`, copy A; green matching-records/current-VBR result; check/detail `0000 / 0000`; profile `Test VBR` |
| Corresponding files under `hdd-de/` | Identical results with German labels |

The two A/B copy-status lines are separate from the check/detail line. On
the normal image, healthy copies (`0000 / 0000`) and no configured entry
(`0006 / 0000`) are expected together. The F6 manual test was reported complete;
no additional platform or language coverage was specified.

The handoff image's installation ID is `0000000100000001`. Its state record
is marked `ready` solely for the synthetic, owned test VBR. The corresponding
F5 declaration is now `2 / 1`; this does not claim an installed or approved
operating system. The displayed CRC depends on the compiled test sector.

Left/Right selects profiles and repeats the current-target check. F6 rereads
both record families. Esc returns to the main menu; F8 opens recovery help.
Only the handoff image's main-menu F4 executes T07 and displays
`RB HANDOFF PASS`. A reboot returns from that terminal test.

## Identities and independent selection

The configuration's Entry ID identifies an editable menu profile. A nonzero
128-bit media ID identifies a managed medium; a nonzero 64-bit installation
ID identifies one installation on that medium. Renaming a profile, changing
its Entry ID, or independently advancing its configuration generation does
not change installation identity. Reinstalling into the same slot requires a
new installation ID. The wizard allocation rules above cover draft changes
on the enrolled test pair. Reinstallation is a separate future operation.

The reproducible test builder uses fixed **synthetic** IDs. They are not an
allocation algorithm for real media. CRC32, disk signatures and stored IDs
provide consistency checks, not cryptographic authentication. Byte-identical
clones remain indistinguishable. A matching VBR does not prove intact OS files.

Each record pair selects its newest completely valid unsigned generation;
equal valid generations must be byte-identical. Identical copies select A.
Selection never retries an older state just because it matches an old
configuration. Configuration and state generations need not agree.

The diagnostic loaders can select one valid copy while reporting a rejected
copy. F6 deliberately refuses a successful cross-check whenever **any** copy
is missing, unreadable or invalid. This prevents a degraded fallback from
being treated as completed installation evidence. An equal-generation
conflict is a hard failure. Generation counters do not wrap.

Legacy configuration version 1 remains readable through F5. It has no media
or installation identity and yields F6 status `0004`; no identity is guessed
and no migration is performed at runtime. New generated images use
[configuration version 2](Configuration.md#version-2-installation-binding).

## RBSTATE version 1 format

A record occupies exactly 512 bytes in one preallocated FAT16 cluster.
Integers are unsigned little-endian. IEEE CRC32 is calculated over bytes
0–507 with reflected polynomial `EDB88320` and initial/final XOR `FFFFFFFF`.

| Offset | Bytes | Field |
| ---: | ---: | --- |
| 0 | 8 | `RBSTATE` followed by one zero byte |
| 8 | 2 | Version `1` |
| 10 | 2 | Header length `64` |
| 12 | 4 | Record length `512` |
| 16 | 4 | Nonzero generation |
| 20 | 4 | Nonzero MBR disk signature |
| 24 | 4 | RBL1 structural layout CRC, as specified in Configuration.md |
| 28 | 4 | Management-volume absolute start LBA |
| 32 | 4 | Management-volume sector count |
| 36 | 2 | Entry count, `0` through `4` |
| 38 | 10 | Reserved zero |
| 48 | 16 | Nonzero opaque media ID; displayed in stored byte order |
| 64 | 256 | Four 64-byte installation slots |
| 320 | 188 | Reserved zero |
| 508 | 4 | CRC32 |

Unused slots are entirely zero. Used slots have the following fields:

| Relative offset | Bytes | Field |
| ---: | ---: | --- |
| 0 | 8 | Nonzero installation ID, unique within this medium's record |
| 8 | 4 | Target absolute start LBA |
| 12 | 4 | Target sector count |
| 16 | 1 | Primary slot `1` through `4`, unique within the state record |
| 17 | 1 | Visible type `06/0E/0B/0C/07` |
| 18 | 1 | Kind `1` = `dos9x_isolated`, `2` = `nt_chain`; DOS cannot use `07` |
| 19 | 1 | Installation phase, from the table below |
| 20 | 4 | CRC32 of the entire 512-byte VBR; zero unless phase is `ready` |
| 24 | 40 | Reserved zero |

| Phase | Value | F6 treatment |
| --- | ---: | --- |
| `planned` | 1 | Cannot establish readiness; does not block unrelated ready installations |
| `prepared` | 2 | Blocks all profiles |
| `media_handoff` | 3 | Blocks all profiles |
| `setup_in_progress` | 4 | Blocks all profiles |
| `verification_required` | 5 | Blocks all profiles |
| `ready` | 6 | Eligible for the remaining consistency checks |
| `recovery_required` | 7 | Blocks all profiles |

The prepared-DOS kit can place a ready installation on hold. The HDD menu
can consume that hold for one explicitly requested verification boot. Granting
`ready` after an original-OS test requires a separate confirmation.

## Saving a DOS boot block

On a powered-off prepared DOS disk, the external kit can mark the single
existing installation as `recovery_required` on a new disk copy. The source
remains available. The review shows the profile, primary slot, stable
installation ID, both record names, destination LBA, generation and phase.
German kits accept **J** and English kits accept **Y**. The command accepts a raw input and a new VDI output.

```text
python3 RetroBoot-DOS.pyz input.img --require-recovery --output blocked.vdi
```

The tool checks the live DOS volume, partition layout, ownership of all eight
management files, both FATs, both configuration records and the idle journal.
Each healthy state record must agree with the installation ID in the independent
configuration. A `ready` record must match the live DOS VBR. Equal generations
must be byte-identical. Accepted histories cover the original ready pair,
the transition into recovery, the single verification boot, and a return from
verification to recovery. Conflicting or disjoint histories stop the operation.

Confirmation triggers a fresh read of the same disk context, including the
allocation metadata and the full record pairs. The tool updates the inactive
`RBSTATE` sector. The new generation carries phase 7 and a zero VBR claim.
Only the generation (offsets 16–19), phase and claim (83–87), and CRC
(508–511) can change. The tool flushes the sector, reloads both copies,
validates selection and compares the expected records and disk context before
publishing the new image. Two healthy copies already selecting the block
produce no output. Advancing a `ready` or `verification_required` record at
`0xFFFFFFFF` is refused.

A single CRC failure can be handled by the same command with fresh confirmation
when the immutable bytes match and every independent check succeeds. A
surviving `ready` record supplies the identity and previous generation for
completing the block. A surviving `verification_required` record advances
to recovery by the same rule. A surviving `recovery_required` record can restore its
peer at the same generation, including at `0xFFFFFFFF`. Two bad records or a
disagreement in identity require separate diagnosis. The command only publishes
an installation that remains blocked.

On a disk prepared with the updated BIOS menu, the menu checks the independent
installation records before offering DOS or arming its timer. A recovery block
leaves the diagnostics available. For the supplied fixture F6 shows generation
`0x00000002`, copy B, and check/detail `0x0007 / 0x0007`. A damaged copy
also suppresses boot. Enter and an already running timer repeat the full
layout and VBR checks at handoff. Earlier prepared disks retain the menu
version used to create them. [VirtualBox test procedure](PreparedDOS.md#testing-the-installation-boot-block)

## Consuming one verification boot

On a prepared single-DOS disk, **V** reviews a controlled boot from the
`recovery_required` phase. Both installation records must validate. The
previous generation must be `ready`, refer to the same installation and
contain the CRC of the current 512-byte DOS boot sector. The current record
must be the immediately following recovery hold. Two recovery records have
no earlier verified VBR to compare. An exhausted generation also blocks the
attempt. Normal selection and the countdown stay disabled throughout.

**Enter** repeats the partition scan, management-file ownership audit, profile,
state-pair, idle-journal, volume and BIOS geometry checks. Any change to the
reviewed records, allocation metadata, partition entry or VBR ends the
review. On a match RetroBoot replaces the older READY sector with the next
generation in `verification_required`, phase 5, with a zero VBR claim. It
reads back both copies and rechecks the same disk context and staged VBR
before transferring control. The recovery record stays intact. **Esc** during
review performs zero writes. A write or readback error ends the attempt.

| State after a power cut | Next boot |
| --- | --- |
| Original READY sector fully intact beside the hold | Normal boot stays blocked. A new review and explicit consent are required for another attempt. |
| Torn installation sector | The menu reports degraded state. The external recovery tool can restore the surviving hold to its peer on a new copy. |
| Complete phase 5 sector | The menu reports verification pending even if power failed before the jump. No automatic or manual retry is available. |

The released test VBR checks the transfer and displays `RB HANDOFF PASS`.
A real OS test includes its own startup and the operator's subsequent
confirmation before granting `ready`. The external `--require-recovery` command
can return a pending disk to the recovery phase on a new copy. Its two records
then contain no READY VBR claim for another trial.
[VirtualBox procedure](PreparedDOS.md#one-dos-verification-boot)

## Approving a completed prepared-DOS trial

A pending phase records consumption of the attempt before the jump. The
operator supplies the missing observation of a successful target boot and
return to RetroBoot. The host tool requires the tested disk and an independent
reference from before that attempt. A retained hold contains the original
READY VBR claim in its older slot. An identical READY pair retained just
before creating that hold also works. A current VBR or a pending disk alone
cannot supply that evidence.

Both disk views undergo the prepared-DOS audit. Their disk and installation
IDs, media ID, MBR, EBR, DOS volume geometry, configuration copies, management
file allocations and idle journals must agree. The current 512-byte DOS VBR
must match the reference byte for byte and the reference READY checksum.
The tested disk must contain exactly the recovery and verification sectors
derived from that reference, in the expected physical slots and generations.

| Step in the supplied fixture | RBSTATE.A | RBSTATE.B |
| --- | --- | --- |
| Retained reference | generation 1, READY | generation 2, recovery |
| Tested input after cold boot | generation 3, verification | generation 2, recovery |
| First verified write on a private copy | generation 3, verification | generation 4, READY |
| Published result | generation 4, READY | generation 4, READY |

Explicit **J** (German) or **Y** (English) enables the transition. Each write
targets one preallocated state sector, is flushed, and is followed by a fresh
full record selection and comparison against the expected disk context. The
reference is rechecked across both writes. Mirroring the verified READY
sector preserves the existing F9 and host countdown tools, which require two
identical READY records. A tie selects A. The configured delay and all other
disk sectors retain their previous contents.

Cancellation, a write/readback failure or an exhausted generation prevents
publication. The tested disk keeps its prior state for a fresh attempt. The
recovery command can put an interrupted intermediate pair back on hold. An
already completed matching approval produces no second output. A real original-OS
test records its observed DOS startup and return in the test report.
[VirtualBox procedure and command](PreparedDOS.md#approving-an-observed-verification-boot)

## Read and comparison boundary

Both loaders use `core/record_io.c`: fresh full partition scan, startup/current
management pointer comparison, validated hidden logical FAT16 BPB, bounded
root traversal, exact names, directory checks and two-FAT EOC checks. All four
known files must have distinct starting clusters. FAT and data sectors are
read only for the requested pair. Missing state files do not prevent F5 from
diagnosing a legacy configuration. This reader does not audit every other
file chain and cannot establish write ownership.

After both independent loads, F6 checks record health, version, disk/layout/
media binding, selected installation ID, phase, exact slot/extent/type/kind
and the configuration's installed/approved declaration. Pending or recovery
state anywhere on the managed medium blocks the comparison. Then a further
fresh full scan must still match the structural fingerprint and target.
The normal volume validator reads the selected VBR once; CRC is computed
from that exact validated read, with no later sector reread. Current active
flags/hidden-type pairs are not proof of safe OS visibility.

Failures clear the observed CRC and matched-installation index. The F6 page
shows the relevant reason and LBA without a stale success value. F6 is an
on-demand observation, not a continuing monitor or persistent authorization.

| Hex | F6 result |
| --- | --- |
| `0000` | Records and current VBR match |
| `0001` | Configuration unavailable; detail is configuration status |
| `0002` | State unavailable; detail uses the same record status vocabulary |
| `0003` | At least one rejected/missing/unreadable copy |
| `0004` | Legacy configuration lacks installation binding |
| `0005` | Record disk/layout/media identities differ |
| `0006` | No selected profile |
| `0007` | Pending/recovery installation; detail is its phase |
| `0008` | No matching installation ID |
| `0009` | Matched installation and profile targets/kinds differ |
| `000A` | Selected installation is not ready; detail is its phase |
| `000B` | Profile lacks installed/approved declaration |
| `000C` | Fresh scan failed; detail is scanner status |
| `000D` | Fresh layout/target changed |
| `000E` | Current volume invalid/unreadable; detail is volume status |
| `000F` | Current VBR CRC differs |

## Verification

`make state-test RB_LANGUAGE=en` builds and runs the F6 campaign; `de` selects
German. Direct invocation is `python3 tools/test_state.py --language en`,
with optional `--qemu` and `--bios`. Evidence is under `build/state/` and
`build/state-de/`. Only the normal and T07 handoff images are published.

The native C16 state suite has 86 assertions covering format boundaries,
all seven phases, independent generation selection, stale identities,
renaming, degraded records, fresh scan/VBR checks and failure clearing.
The configuration suite now has 84 assertions, including both record versions.
F6 has 65 emulator campaigns and 650 observed states per language: both BIOS
routes for 30 fault/positive fixtures and both published images, plus an
uninstrumented run. Checks include exact reads, real injected I/O failures
and retries, VGA text/colors/borders, CP437 umlauts/`ß`, loaded code/BSS,
stack guard, unchanged low-memory handoff areas, source hashes and zero writes.
