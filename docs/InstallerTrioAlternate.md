# Installing Windows 98 SE before DOS and Windows 95 B

[Deutsch](InstallerTrioAlternate.de.md) · [Compatibility](InstallerCompatibility.md) · [First order](InstallerTrio.md)

**31 December 2026.** This run changes the order on the same
[8 GB reference layout](../profiles/rb-8g-chs255.json). Each operating
system keeps its partition and filesystem. Each moves to a different
position in the plan. That position determines both the CD restart key
and the number in the HDD menu.

| Position | System | Target | CD restart | HDD key |
| --- | --- | --- | --- | --- |
| 1 | Windows 98 SE | P3 FAT32 | F5 | 1 |
| 2 | MS-DOS 6.22 | P1 FAT16 | F3 | 2 |
| 3 | Windows 95 B OSR2.1 | P2 FAT32 | F10 | 3 |

## P3 first

The German wizard used the [same offline VM and checks](InstallerTrio.md#method)
as the first order. Counts refer to 512-byte sectors and include repeated
accesses. The plan, preparation and handoff read 21,117,952,
8,662,675 and 4,230,705 sectors respectively. They wrote 2, 13 and 1.
The complete images matched the host predictions. The backup remained
unchanged and was detached before handoff.

After checking the empty `C:`, standard Setup ran from `D:\WIN98` with
`SETUP /IE`. The first copy wrote 398,319 sectors on P3, four at LBA 0
and six in the EBRs. P3 retained 360,609 changed sectors. The EBRs were
byte-identical to their initial contents. The MBR matched the first
Windows 98 SE restart in the [other order](InstallerTrio.md#p3).

| F5 observation | MBR bytes 220–223 in disk order | MBR CRC32 | DoubleBuffer |
| --- | --- | --- | ---: |
| Before the first restart | `00 00 00 00` | `0x60D382C0` | 1 |
| After the first restart | `80 49 06 00` | `0x11DC7C18` | 2 |
| After the second restart | `80 49 06 00` | `0x11DC7C18` | 1 |

Only offsets 220–222 changed in the MBR. The last byte of a completed
[Windows stamp](InstallationState.md#windows-stamp-on-the-first-guest-boot)
can be zero. In `MSDOS.SYS` only byte 119 changed. By the end of the
second restart all three DOS boot files matched the first observation
byte for byte. All 224,063 writes in that restart went to P3.

The third start reached the desktop. A DOS window reported `4.10.2222`
and serial `5222-5EB9`. It created and read `C:\WINDOWS\RB98.TXT`.
**F5 → V** displayed the independently calculated code `0xECFC643C`.
Notepad opened the file on the trial boot. After a normal Windows
restart, both FATs agreed and the volume was clean. Cold approval
wrote only `RBCFG.A` and `RBSTATE.B`.

## P1 second

**F7** wrote the switch journal at LBA 11,518,966, then LBA 0. Only
offsets 446, 450, 478 and 482 changed in the MBR. The Windows stamp
survived. **F4** and **H** wrote three sectors on P1 and two on L2.
All 8,000,000,000 bytes matched the independent prediction.

The custom German MS-DOS 6.22 CD showed an empty `C:` with
serial `5242-490E`. Setup used `C:\DOS`, Germany and a US keyboard.

The IDE trace counted 12,714 writes on P1 and one at LBA 0. The final
MBR matched all 512 bytes from before DOS Setup, including the Windows
bootstrap. P1 retained 11,716 changed sectors. **F3** displayed both
serials and required explicit acceptance of `5D9F-0455` before the
disk ID. The first restart reached the DOS prompt. `VER` reported 6.22
and `VOL` reported `MS-DOS_6` with that new serial.

**F3 → V** displayed the expected code `0x48ECCB4D`. The same version,
label and serial appeared again. Both DOS sessions ended after
`SMARTDRV /C`. The first restart, trial and cold approval each wrote
one L2 sector, in order `RBRUN201`, `RBTRY201` and `RBAPP201`. The
complete P3 hash stayed unchanged from its approval through all six
steps on P1.

## P2 last

**F1** wrote `RBNEXT02` at LBA 11,518,958 and then LBA 0. Only
offsets 446, 450, 462 and 466 changed. The 440-byte bootstrap still
belonged to Windows 98 SE. Independent reconstruction of the **F7**
and **F1** journals matched all 512 bytes of each, including the F1
references to `RBNEXT01` and `RBAPP201`.

**F9** and **H** read 7,110,524 sectors in total. They wrote eight
sectors on P2 and two on L2. The complete disk matched the prediction.
The [startup floppy](InstallerWin95B.md#setup-and-evidence) reported
`4.00.1111`. The empty `C:` showed serial `5272-42F5` and 1,608,982,528
free bytes. After `SMARTDRV`, the German OSR2.1 CD ran `SETUP /IE` from
`D:\WIN95`. The standard selection used `C:\WINDOWS`. The optional USB
supplement stayed off the disk.

Setup wrote 169,912 sectors on P2, four at LBA 0 and six in the EBRs.
As in the [single-system run](InstallerWin95B.md), 154,917 P2 sectors
retained changes. This time the starting MBR already contained Windows
98 SE code. Only 61 bytes differed after Setup, all within the first
440 bytes. The two early writes to LBA 0 left no lasting change at the
first sample. The replacement was visible after the last two writes.

Starting with the first **F10** boot, QEMU used
`-icount shift=3,align=off,sleep=on` for Windows 95. The first restart
receipt binds the MBR with four zero bytes. The guest then filled the
drive and time fields. Again only offsets 220–222 changed.

| Observation | MBR bytes 220–223 in disk order | MBR CRC32 |
| --- | --- | --- |
| First F10 review and `RBRUN301` | `00 00 00 00` | `0xC874FBB7` |
| After first F10 boot | `80 54 55 00` | `0xCA1D4E53` |

On this first restart, RetroBoot wrote `RBRUN301`. Windows wrote LBA 0
once and 29,927 sectors on P2. Plug and Play completed. Setup accepted
the default time zone and the printer wizard was cancelled.

The second F10 boot reached the desktop with the CD ejected. All 5,131
sector writes were on P2. A DOS window showed `4.00.1111` and `5272-42F5`
and wrote and read `C:\WINDOWS\RB95.TXT`. After **F10 → V** displayed
`0xE6CC10F8`, Notepad opened the file. The trial wrote `RBTRY301` and
2,309 guest sectors on P2. Windows restarted normally with a clean volume
and matching FATs. Cold approval wrote only `RBAPP301`.

Independent reconstruction matched all six restart, trial and approval
sectors for P1 and P2. P2's restart record binds the earlier MBR. Its
trial and approval bind the stamped MBR. The complete P1 and P3 hashes
stayed unchanged through all seven P2 steps.

### Windows identification

All ten pairs of file and product versions matched the first run.
Eight files also matched byte for byte. The two exceptions were the
[personalized copies of USER.EXE](WindowsIdentification.md#why-the-hash-of-userexe-can-differ).
On both Windows volumes the [VMM32.VXD signature](WindowsIdentification.md#when-vmm32vxd-changes)
changed during the first boot. Neither volume had a standalone
`VMM.VXD` in `SYSTEM` or `SYSTEM\VMM32` at approval.

## Common HDD menu

After all three approvals, key **3** on the German CD installed the
menu. All 94 writes matched the expected order, 93 on L2 and LBA 0
last. A comparison covered all 8,000,000,000 bytes. Offsets 440–511 in
the MBR stayed identical. The CRC32 on the review screen covers only
the first 440 bytes. The restart records cover the entire sector.

| Range | Before installation | After installation |
| --- | --- | --- |
| Bootstrap, bytes 0–439 | `0x38A59201` | `0x569DE34A` |
| Sector 0, bytes 0–511 | `0xCA1D4E53` | `0xBE8F38FF` |

### Seven cold boots with only the HDD attached

**Enter** started the active Windows 95 B entry in third position.
The next six boots covered every direction once. The numbers select
positions in the plan. For example, **2** selected DOS on P1 from
either Windows installation.

| From → to | Keys | Sequence | Menu writes | Guest writes | Guest check |
| --- | --- | ---: | ---: | ---: | --- |
| P2 → P2 | Enter | 1 | 0 | 2,032 | `RB95.TXT` |
| P2 → P3 | 1 → Enter → J | 2 | 7 | 1,185 | `RB98.TXT` |
| P3 → P1 | 2 → Enter → J | 3 | 7 | 0 | `MS-DOS_6` |
| P1 → P2 | 3 → Enter → J | 4 | 7 | 2,038 | `RB95.TXT` |
| P2 → P1 | 2 → Enter → J | 5 | 7 | 0 | `MS-DOS_6` |
| P1 → P3 | 1 → Enter → J | 6 | 7 | 1,010 | `RB98.TXT` |
| P3 → P2 | 3 → Enter → J | 7 | 7 | 2,038 | `RB95.TXT` |

Counts include repeated writes to the same 512-byte sector. On each
switch, the menu wrote three preparation sectors, LBA 0 and three
commit sectors in that order. Both journal copies and the MBR matched
the predicted bytes. The guest wrote only to its own primary. The
complete hashes of both inactive primaries and all three volume boot
sectors stayed unchanged. Both FAT copies agreed on every volume.

Notepad displayed the expected file contents before each Windows
restart. DOS reported 6.22 and `5D9F-0455` on both visits. Each DOS
session ended after `SMARTDRV /C`. All volumes were clean at each stop.

An earlier attempt stopped with Windows 95 still running and P2 marked
dirty. The entire seven-boot series above was repeated from the verified
post-deployment image. No counts from the interrupted series are included.

### Why the CD blocked a second deployment

The first and last HDD boots selected P2. The final MBR again matched
the initial menu MBR byte for byte (`0xBE8F38FF`). The journal still
recorded the last switch from P3 to P2, at sequence 7.

| Check | Result | Sectors read | Sectors written |
| --- | --- | ---: | ---: |
| CD key **3** before the first HDD boot | `RB INSTALLER HDD INTACT` | 16,637 | 0 |
| CD key **3** after the six switches | `RB INSTALLER BLOCKED` at LBA `0x00AFC4A2` | 9,783 | 0 |
| HDD menu, then **Esc** | Three entries, P2 active | 9,917 | 0 |

The CD detected the changed journal and left the switch history intact.
The [HDD menu](Installer.md#three-system-hdd-menu) accepted that same
journal. Full disk comparisons confirmed all three read-only results.
The ten versioned Windows files retained their hashes from the last
approval through the final check.

The [two runs](InstallerCompatibility.md#consecutive-installations)
cover two installation orders with fixed partition assignments. Other
assignments, physical hardware and recovery after actual power loss
require separate tests.
