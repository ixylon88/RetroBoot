# Installer profiles and installation names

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
| 4 | [Windows 98 FE](../profiles/os/win98fe.json) | FAT16, FAT32 | FAT32 | P1, P2, P3 |
| 5 | [Windows 95 RTM](../profiles/os/win95rtm.json) | FAT16 | FAT16 | P1 |
| 6 | [Windows 95 OSR1](../profiles/os/win95osr1.json) | FAT16 | FAT16 | P1 |
| 7 | [Windows Me](../profiles/os/winme.json) | FAT32 | FAT32 | P2, P3 |

On an empty reference disk, **1**, **5** assigns Windows 95 RTM to P1.
**1**, **6** assigns [Windows 95 A (OSR1)](InstallerWin95A.md) to P1.
Both editions use the same FAT16 layout checks as MS-DOS 6.22. The DOS exception
for an explicitly confirmed volume serial change remains specific to DOS.

For Windows 98 first edition as the only target on P3, select **3** for
the partition and **4** for the edition. **3**, **3** still selects
Second Edition. Both choices use the same FAT checks. Their saved profile
codes and names identify the selected edition throughout Setup.

**3**, **7** selects [Windows Me on P3](InstallerWinME.md). The supplied
Me profile limits planning to FAT32. On the reference disk P2 also
passes the planner and synthetic restart checks. The original CD test
covers P3 only.

P1 uses FAT16. P2 and P3 use FAT32. DOS, Windows 95 RTM and OSR1 require
type `0x06`
(`0x16` while hidden) and fewer than 4,194,304 sectors of 512 bytes.
Every target still needs a valid geometry, an approved layout and the
existing occupancy checks. The FAT preference never changes the disk.

For example, Windows 95 OSR2 can be planned on P3, P2 and P1 in that
order. Each installation gets a distinct ID. Three isolated DOS systems
with Windows 3.x would need three eligible FAT16 primaries. Windows 3.x
shares its DOS installation's boot target. The current media only prepare
and start the first target. The [support matrix](Baseline.md) records
the separate evidence for real installations.

## Private catalog

The supplied files remain unchanged. The optional [host editor](../tools/profile_editor.py)
edits a separate JSON document. The [example](../profiles/examples/custom.json)
adds DOS 6.22 with Windows 3.11 and a Windows 95 C experiment. The latter
uses the OSR2 family's filesystem checks. Neither choice implies a tested
installation or includes operating system files.

With Python 3.12 from the repository root, an example preview requires no
compiler, emulator or disk image.

```sh
python3 tools/profile_editor.py --file profiles/examples/custom.json --fat 16 16 32 show
```

The following commands create a private `build/PROFILES.JSN` and show
the effective settings after each change. The file is outside the supplied
templates and ignored by Git. A separate copy preserves edits if the build
directory is removed.

```sh
python3 tools/profile_editor.py init
python3 tools/profile_editor.py copy win95osr2 win95c --code 950 --title "Windows 95 C"
python3 tools/profile_editor.py alias win95c P2 --title "Win95 CAD"
python3 tools/profile_editor.py alias win95c P3 --title "Win95 Office"
python3 tools/profile_editor.py set win95osr2 --prefer 16
python3 tools/profile_editor.py copy dos622 dos622win311 --code 311 --title "DOS 6.22 + Win3.11"
python3 tools/profile_editor.py --fat 16 16 16 show
```

`set win95c --allow 16 --prefer 16` narrows this copy to FAT16.
`alias win95c P2 --clear` removes one display alias. `reset win95osr2`
removes all overrides on the supplied profile. Private copies inherit directly
from the shipped definition, so a change to an override never changes a copy.
A private field can also be removed in JSON to restore its inherited value.

### File format

The editor creates version 5 catalogs. Existing files keep their version
when edited. The version applies only to the private catalog. Each shipped
template still uses template format 1.

| Catalog | Reserved keys and codes | Private codes | Maximum private menu entries |
| --- | --- | --- | ---: |
| 1 | 1–3, through Windows 98 SE | 4–65535 | 6 |
| 2 | 1–4, including Windows 98 FE | 5–65535 | 5 |
| 3 | 1–5, including Windows 95 RTM | 6–65535 | 4 |
| 4 | 1–6, including Windows 95 OSR1 | 7–65535 | 3 |
| 5 | 1–7, including Windows Me | 8–65535 | 2 |

Version 1 keeps its existing keys even if a private copy uses code 4 or
the ID `win98fe`. Version 2 likewise keeps private code 5 and the
private ID `win95rtm` available. A version 3 catalog can still use
code 6 and the ID `win95osr1` for a private copy. This copy receives no
permission to install over a Windows bootstrap. To use the built-in OSR1
profile, use a version 4 or 5 catalog.

Version 4 keeps code 7 and the ID `winme` available for private copies.
The earlier Me experiment stored `win98se/winme` with code 490. It
remains a private entry even when its menu key and title match the
built-in. Version 5 reserves key and code 7 for the supplied `winme`
profile. Only the built-in receives Me's floppy release and Windows MBR
checks. A fresh test disk keeps the two installation histories separate.

If the private IDs, codes and menu fit the new limits,
they can be kept as written. Otherwise, retain the original catalog for
the existing disk and try the new mapping on a fresh pair. The editor
never renumbers saved entries.

| JSON field | Meaning |
| --- | --- |
| `format_version` | Required integer 1 through 5 |
| `overrides` | Optional object keyed by a shipped ID. Only the settings below can change. |
| `profiles` | Optional array of copies. Each requires `base`, `id`, `code` and `title`. |
| `menu` | Optional ordered list of distinct private IDs within the version's limit. Defaults to all copies in file order. |

A private `base` is one shipped ID. A private `id` starts with a lowercase
ASCII letter and has at most 14 characters including lowercase letters,
digits, underscores and hyphens. The permanent `code` is a distinct integer
in the version's private range. Codes and IDs remain reserved while any saved draft
refers to them. Extra definitions can stay in the document outside the
selected `menu`. The BIOS wizard accepts one digit per choice, with 0 for
clearing an assignment.

| Setting | Validation and effect |
| --- | --- |
| `title` | Distinct printable CP437 display text of 1–18 bytes without surrounding whitespace |
| `allowed_fat` | A nonempty subset of the supplied FAT widths, without repetitions |
| `preferred_fat` | A member of that set. An omitted preference falls back to the remaining width if necessary. |
| `aliases` | Optional display labels keyed by P1, P2 or P3. The same length limit applies. Effective labels must be distinct within each slot. |

A slot alias applies whenever this profile occupies that slot. It neither
reserves the slot nor moves an installation. The chooser lists profile
titles. The inventory, review and sequence pages display the matching
aliases. Duplicate keys, unsupported versions, unknown settings and
invalid combinations are errors. No profile can change approval,
partition geometry, formatter limits or the required confirmations.

### Building personal test media

After `make toolchain` and `make iso-deps` on the Linux build host with
`qemu-img`, the builder reads the file explicitly. The standard build
never discovers a private file automatically.

```sh
python3 tools/build_profile_kit.py --file build/PROFILES.JSN --fat 16 16 16
```

This creates `build/installer-16-16-16-user/RetroBoot-Installer-16-16-16-user.zip`.
Omitting `--fat` selects 16/32/32 and `build/installer-user/RetroBoot-Installer-user.zip`.
Each kit includes two CDs, two blank test VDIs and a CP437 summary in
`PROFILES.TXT`. Names on the CDs and in the summary are visible to anyone
with the kit. The private document and inactive profiles are excluded.
The VDIs retain the same VirtualBox identities as the corresponding
layout. For a changed catalog on an existing test pair, only the matching
CD needs replacing. Registering another pair with the same UUIDs can cause
conflicts. The original VDIs must remain intact.

The editor reads and writes `.json` as UTF-8 and `.JSN` as CP437, using
CRLF when saving. Both contain JSON. `EDIT PROFILES.JSN` works with an
8.3 filename. The file must return to the host for validation and a new
build. The BIOS programs contain the generated values. Editing the
file alone has no effect on a CD or on an installed HDD loader.

### Saved identities and compatibility

An installation is identified by the **media ID and a 64-bit number**
allocated on that medium. The number has no OS, slot, sector, volume serial
or generation fields. The [allocator](../core/installer_identity.h) issues
numbers in selection order, beginning at 1. The saved counter also covers
retired numbers. A new selection starts at revision 1.

| Change to an uncommitted draft | Installation ID | Revision |
| --- | --- | --- |
| Reorder two entries, even with identical OS profiles | Retained for each primary | Unchanged |
| Change the profile code of one retained primary | Retained | Increases once for that entry |
| Change a display label or menu key in the catalog | Retained | Unchanged |
| Save the removal of one entry, then add it again | Fresh | 1 |
| Approve the first target or advance Setup | Retained | Unchanged |

The editor reconciles selections with the last saved draft on empty
targets. Clearing and reselecting a primary before saving counts as one
edit. Saving an unchanged draft leaves both copies intact. Only a
confirmed save persists newly allocated IDs. A draft generation counts
configuration writes. A state generation identifies a Setup transition.
Neither is an installation revision. Counters never wrap.

The [record formats](InstallationState.md#wizard-identities-and-revisions)
retain the exact binding to the target. An installed system remains locked.
A future explicit upgrade or move would keep the ID and increment its
revision once. A clone or replacement installation would receive a new
identity. A matching extent or profile alone cannot establish continuity.

The stored configuration name is the original supplied title for a built-in
profile and `base/id` for private copies. Even a version 1 copy named
`win98fe` with code 4 and the same display title has a distinct stored name.
A display rename, alias change or reordered menu preserves the stored
bytes. Reusing a code for another ID
or base fails the full-sector comparison. A missing or newly incompatible
entry blocks loading. Restoring the previous catalog and layout recovers
the original mapping without rewriting the disk. Previously installed
HDD programs keep their compiled labels.

The older OSR2/P2 rehearsal and the installed HDD menus use the fixed
labels of the [reference disk](../tools/disk_measure.py). Their recovery
records identify exact binaries. A planner title or FAT filter must not
introduce another version of a released HDD menu.

## Regression checks

- `make check` checks the original keys, titles, draft and state bytes,
  DOS limits and hidden partition types. Synthetic tables move FAT16 to
  each primary and exercise three instances of the same OS.
- The [private catalog campaign](../tools/test_installer_profiles.py)
  saves two Win95 C instances and a DOS/Windows 3.11 entry, reloads the
  draft with renamed labels and reordered keys, rejects an ID mismatch
  and checks a separately seeded committed plan. No original media are used.
- A separate local QEMU run with German MS-DOS 6.22 and EDIT changed
  `Win95 Büro` to `Win95 Büro 2` in `PROFILES.JSN` on a FAT12 floppy.
  The host read back exactly the two inserted bytes with all other CP437
  bytes and CRLF endings preserved. This was an editor test only.
- The [QEMU installer campaign](../tools/test_installer.py) checks all 21
  OS/slot choices in both languages on the reference disk. It verifies
  saved IDs and revisions across reordering, editing, removal and reuse,
  checks legacy plans and rejects inconsistent resealed copies. Switching
  P3 from SE to FE revises only P3. Private copies saved under codes
  4 and 7 must fail to load as the respective built-in FE and Me profiles.
  The test saves three OSR2 entries in German, compares the complete target
  with the expected disk and reloads the order after an English cold start.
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
