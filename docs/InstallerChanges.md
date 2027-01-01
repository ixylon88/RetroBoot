# Read-only inspection of installed systems

The first step of [#152](https://github.com/ixylon88/RetroBoot/issues/152)
compares a disk with the evidence recorded at HDD menu publication. The
[observer](../core/installer_inspect.h) builds separately for one, two or
three approved systems. It has no sector writer, boot handoff or menu.
The shipped HDD and rescue paths still use their existing checks.

## Reading the report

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
headers are reported even without a baseline. No baseline is saved by a scan.

## Reproduction on disposable disks

The [test campaign](../tools/test_installer_changes.py) uses a Linux C89 host
build and Open Watcom. The temporary diagnostics CD runs the three-entry
observer under QEMU with SeaBIOS. A simulated Windows 95 to 98 change on P2
and erased MBR code exercise cancellation and two complete scans on a writable
disk with zero guest writes. No original Windows media are used.

```sh
make toolchain
make iso-deps
python3 tools/build_rescue.py --language en
python3 tools/test_installer_changes.py
```
