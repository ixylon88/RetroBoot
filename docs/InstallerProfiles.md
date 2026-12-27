# Built-in installer profiles

The [BIOS wizard](Installer.md) assigns **one installation per selected primary**.
Each compatible profile can appear on any number of those primaries, in any
review order. A profile describes an operating system. The
[disk layout](../profiles/rb-8g-chs255.json) supplies the partition types,
addresses and sizes. The installation order is a separate list.

| Menu key and saved OS code | Template | Accepted FAT | Preferred FAT | Choices on the supplied 8 GB disk |
| --- | --- | --- | --- | --- |
| 1 | [MS-DOS 6.22](../profiles/os/dos622.json) | FAT16 | FAT16 | P1 |
| 2 | [Windows 95 OSR2](../profiles/os/win95osr2.json) | FAT16, FAT32 | FAT32 | P1, P2, P3 |
| 3 | [Windows 98 SE](../profiles/os/win98se.json) | FAT16, FAT32 | FAT32 | P1, P2, P3 |

P1 uses FAT16. P2 and P3 use FAT32. DOS also requires type `0x06`
(`0x16` while hidden) and fewer than 4,194,304 sectors of 512 bytes.
Every target still needs a valid geometry, an approved layout and the
existing occupancy checks. The FAT preference never changes the disk.

For example, Windows 95 OSR2 can be planned on P3, P2 and P1 in that
order. Each installation gets a distinct ID. Three isolated DOS systems
with Windows 3.x would need three eligible FAT16 primaries. Windows 3.x
shares its DOS installation's boot target. The current media only prepare
and start the first target. The [support matrix](Baseline.md) records
the separate evidence for real installations.

## Build and compatibility

[The host loader](../tools/installer_profiles.py) reads version 1 UTF-8
JSON. The built-in ID matches the filename stem. The fixed ID list preserves
the original menu keys and the low 16 bits of the installation ID across
builds. Directory order has no effect. The remaining fields are the CP437
display title (up to 18 bytes on the preparation screen), distinct FAT
widths in `allowed_fat` and a `preferred_fat` from that list.

The build emits C constants, localized prompts and the canonical
[configuration and state prefixes](../tools/installer_draft.py) for each
compatible target. The title is part of the stored draft. Renaming a
built-in title or renumbering a profile therefore needs a compatibility
plan. The templates carry no partition numbers, installation IDs or boot
approvals. The 16-bit programs use the generated data directly. Runtime
editing and per-installation aliases remain separate work.

The older OSR2/P2 rehearsal and the installed HDD menus use the fixed
labels of the [reference disk](../tools/disk_measure.py). Their recovery
records identify exact binaries. A planner title or FAT filter must not
introduce another version of a released HDD menu.

## Regression checks

- `make check` checks the original keys, titles, draft and state bytes,
  DOS limits and hidden partition types. Synthetic tables move FAT16 to
  each primary and exercise three instances of the same OS.
- The [QEMU installer campaign](../tools/test_installer.py) checks all nine
  OS/slot choices in both languages on the reference disk. It saves three
  OSR2 entries in German, compares the complete target with the expected
  disk and reloads the order after an English cold start.
- [Alternate test disks](InstallerLayouts.md) preserve all three boundaries.
  The [compatibility matrix](InstallerCompatibility.md) separates the tested
  installer layouts from the legacy P3 FAT32 rehearsal and actual installations.

## Building an alternate test disk

After `make toolchain` and `make iso-deps`, with the same QEMU dependencies
as the [installer tests](Installer.md), the following command builds the
two languages and verifies saving and reloading the six primary orders.

```sh
python3 tools/test_installer_layout.py --fat 16 16 16
```

The three widths apply independently to P1, P2 and P3. The default combination
`16 32 32` stays with `make installer-test`. Alternate results have a distinct
directory, such as `build/installer-16-16-16/RetroBoot-Installer-16-16-16.zip`.
The included `layout.json` records the generated geometry. Editing this file
after the build never changes the CDs. Adding `--prepare 2 3 --host-tools`
checks formatting and isolation on two fresh copies and verifies each
filesystem with dosfstools and mtools. The published VDIs stay blank.
