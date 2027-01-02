# Read-only inspection of installed systems

The [comparison](../core/installer_inspect.h) for
[#152](https://github.com/ixylon88/RetroBoot/issues/152) checks a disk against
the evidence recorded at HDD menu publication. The one-, two- and three-entry
menus and the standalone observer share this code.

## Automatic HDD warning

The HDD menu checks **all approved entries**, including hidden primaries,
before offering a choice and again before starting a system or switching
the active view. A refusal at either point can open a read-only
[warning](../core/installer_warning.h) in the language of the installed menu.
The additional comparison runs only on the failure path. The original boot
request remains blocked even if the discrepancy disappears on a second read.

Each page identifies one affected installation by its **approved** name,
primary slot, ID and revision. The two columns show the approved and observed
boot sector CRC32, raw volume ID, combined fingerprint and file sizes in bytes.
An exclamation mark highlights a difference. A dash means that the file
evidence could not be verified. The current OS remains unknown.

**Tab** cycles through affected entries in approval order. **Esc** ends
inspection and stops startup. Selection and confirmation keys have no effect.
The warning cannot change a partition, update an approval or start a guest.
Untrusted history, a torn switch or inconsistent observations retain the
original blocking error. Errors during a switch retain their recovery path.

Only a running HDD stage can show this warning. Replacing the CD alone leaves
a previously installed HDD menu unchanged. If foreign MBR code bypasses
RetroBoot, the HDD check cannot run. The same comparison is available
from the matching installer CD.

## Manual CD rescan

**R** at the [CD boot menu](Installer.md#rescan-installed-systems) loads
a [separate read-only program](../core/installer_rescan.h). It requires a
published HDD menu and the matching single test disk. **F8** still opens
independent Rescue, including on an empty machine. Rescue is verified before
the CD menu appears. The CD checks the length and CRC32 of the R program
only on selection. A fault in that program leaves F8 available on reboot.

The tag at the fixed L2 proof location selects a count from one through
three. This is a hint, never a source of addresses or authorization. The
CD checks the corresponding release metadata and rebuilds the complete
proof from the original draft and approval history. A two-entry release
must match one of the two complete views. A three-entry release also
requires a stable journal. Failure never retries with fewer entries.
A different build, language or catalog can prevent a match.

The result page separates the MBR code comparison from the boot evidence
for each installation. **Tab** cycles through *all* approved entries in
order. Identical profile names can have different IDs. **R** starts a new
observation. **Esc** during inspection discards the pending results and
allows another attempt. **Esc** from a result or error page exits. No choice
enters Setup, changes visibility, repairs the MBR or registers an upgrade.
The stored profile remains historical. Identifying a replacement OS is
separate work.

## Reading the report

The standalone observer has no sector writer, boot handoff or menu.
The matching build verifies the medium, partition layout, L2 configuration,
approval history and active view. A changed MBR bootstrap is reported
separately. For multi-entry menus only a scratch copy receives the expected
440 code bytes. The live disk signature, partition table and trailer still
have to match a permitted view. An interrupted switch blocks inspection.

The observer reads the evidence twice and rechecks the history between
passes and at the end. Cancellation, inconsistent reads or rejected history
discard the installation list. Only `RB_INSPECT_COMPLETE` returns entries.
Completion permits inspection only. It never authorizes a boot or a write.

Each [entry](../core/installer_changes.h) carries the saved catalog index,
primary slot, extent, full 64-bit ID, revision and both sets of evidence.
Entries follow approval order, including repeated profiles. Planned slots
without a published approval are omitted.

| Flag | Observation |
| --- | --- |
| `VBR` | The primary boot sector CRC differs. |
| `SERIAL` | The raw volume serial field differs. |
| `LENGTHS` | At least one of the three system file sizes differs. |
| `CONTENT` | The combined fingerprint differs. It includes sector locations, the three files and, on FAT32, boot sectors at offsets 2 and 8. |
| `UNVERIFIED` | The installed FAT reader rejected the volume or file chain. Only the raw primary header evidence is available. |

Flags can coexist. A combined change cannot identify an individual file or
establish which OS is now installed. The saved profile describes the earlier
approval. An identical clone or a change outside the monitored bytes can
produce a match. See also [Windows identification](WindowsIdentification.md).

## Shared data

L1 and L3 have separate results. The observer checks their partition records
and reads their volume headers, ignoring the DOS status byte on a valid FAT
volume. Ordinary data writes leave installation evidence alone. Existing L2
records contain no shared header baseline. Without a trusted prior observation
a valid or empty header is `UNBOUND`. With one, a changed serial, FAT width or
header checksum can reveal a reformat inside unchanged boundaries. Invalid
headers are reported even without a baseline.

The CD retains both headers from the first complete scan in RAM for the
current session only. A retry compares each header with that first reading.
This cannot date a reformat or detect one that preceded the first reading.
The FAT column shows a dash for an empty sector and a question mark for
an invalid header. A partition table failure can identify a changed type,
extent or table at a known EBR without probing a volume at an untrusted
address. No baseline is written to L2.

## Reproduction on disposable disks

The [test campaign](../tools/test_installer_changes.py) uses a Linux C89 host
build and Open Watcom. The host checks run the same fixtures through the
three fixed observers and the CD program with automatic count selection.
A separate cancellation check interrupts the metadata scan of an empty
slot. The temporary diagnostics CD runs the three-entry observer under
QEMU with SeaBIOS. A simulated Windows 95 to 98 change on P2
and erased MBR code exercise cancellation and two complete scans on a writable
disk with zero guest writes. The [HDD campaign](../tools/test_installer_warning.py)
boots the generated menus without a CD in both languages. It checks the VGA
output, guest writes, handoff markers and stack guard, including a change
injected while the switch confirmation is visible.

The [CD campaign](../tools/test_installer_rescan.py) uses the packaged ISOs
in both languages and writable synthetic disks. It checks matching and
changed entries, erased MBR code, repeated profiles, shared headers,
cancellation, retry, a false release count and an interrupted journal.
[CD selector checks](../tools/test_installer.py) damage the rescan payload
and verify F8 independently. No original Windows media are used.

```sh
make toolchain
make iso-deps
python3 tools/build_rescue.py --language en
python3 tools/build_rescue.py --language de
python3 tools/test_installer_changes.py
python3 tools/test_installer_warning.py
python3 tools/test_installer_rescan.py
```
