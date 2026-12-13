# RetroBoot · Installationsassistent

[English](#installation-wizard)

Mit **einer ISO** lassen sich bis zu drei Systeme für die mitgelieferte
8-GB-Testplatte einplanen. Diese Vorschau liest die Festplatte. Alle
Zuordnungen bleiben im Arbeitsspeicher und gehen beim Ausschalten verloren.

Der [VirtualBox-Durchlauf in zehn Bildern](Installer-VirtualBox.md) beginnt
mit Windows 95 OSR2 auf P2. Im folgenden Beispiel steht MS-DOS auf P1 am
Anfang. Die Zuordnung der Systeme zu den Partitionen ist in beiden Fällen gleich.

## Start in VirtualBox

1. Eine ausgeschaltete BIOS-Test-VM ohne EFI und ohne Diskettenlaufwerk
   verwenden. `RetroBoot-Setup.vdi` als einzige Festplatte am primären
   IDE-Master anschließen. Die VDI enthält eine vorbereitete Partitionstabelle
   mit drei unformatierten Systempartitionen.
2. `Deutsch/RetroBoot.iso` als optisches Medium am sekundären IDE-Master
   einlegen. Das optische Laufwerk in der Startreihenfolge vor die
   Festplatte setzen und die VM starten.
3. Nach der Prüfung erscheint **Systeme wählen**. Die erste Taste wählt
   die Zielpartition, die zweite das System. Die Reihenfolge der ersten
   Zuweisung bestimmt den Ablauf.

| Beispiel | Ziel | System |
| --- | --- | --- |
| **1**, **1** | P1 · FAT16 | MS-DOS 6.22 |
| **2**, **2** | P2 · FAT32 | Windows 95 OSR2 |
| **3**, **3** | P3 · FAT32 | Windows 98 SE |

![Die Seite „Systeme wählen“ zeigt MS-DOS 6.22 auf P1, Windows 95 OSR2 auf P2 und Windows 98 SE auf P3.](images/RetroBoot-Setup.png)

*Die Spalte „Folge / Fundort“ zeigt hier die geplante Installationsreihenfolge.
Bei geschützten Zielen nennt sie die Adresse (LBA) des ersten belegten
Sektors im geprüften Bereich.*

Auch **2**, **3** und danach **3**, **2** sind möglich. Eine erneute
Zuweisung ändert das System am bisherigen Platz im Ablauf. **0** entfernt
die Zuordnung im Auswahlfenster. Eine spätere Neuzuweisung kommt ans Ende.

**Enter** öffnet die Vorschau und blättert weiter. **Rücktaste** geht
eine Seite zurück. **Esc** führt zur Bearbeitung zurück. Die letzte Seite
zeigt, wie L1 und L3 wieder ihre ursprüngliche Sichtbarkeit erhalten würden.
Hier liest **R** die Tabellen und die vorgesehenen FAT-Bereiche der gewählten
Ziele erneut. Bei Erfolg erscheint **Plan geprüft**. **Enter** kehrt zur
Auswahl zurück. **Esc** beendet den Assistenten auf der Übersichts- oder
Ergebnisseite. Die VM kann dann ausgeschaltet werden.

## Was geprüft wird

Die Vorschau zeigt die LBA-Grenzen der Zielpartition und der FAT-Metadaten
sowie die vorgeschlagenen Änderungen an Aktivflag und Partitionstyp.
Ab dem zweiten Schritt dient der vorige Planschritt als Vergleich.
Die Folgen eines fremden Setups müssen nach jedem Neustart neu geprüft werden.

Bereits ein einzelnes belegtes Byte im vorgesehenen Bereich für reservierte
Sektoren, FAT-Kopien oder Stammverzeichnis schützt das Ziel. Die angezeigte LBA
nennt den ersten Fund. Außerhalb dieses Bereichs können Daten liegen.
Die Vorschau ersetzt keine Sicherung. Sie formatiert keine Partition,
startet kein Betriebssystem und gibt keine Schreibzugriffe frei.

# Installation wizard

A single BIOS CD plans up to three systems on the supplied 8 GB test disk.
The preview is read-only. Assignments stay in memory until exit or power-off.

The [VirtualBox walkthrough in ten screenshots](Installer-VirtualBox.md) puts
Windows 95 OSR2 on P2 first. The example below puts DOS first. Both use the
same partitions for each system.

1. With a BIOS test VM powered off, disable EFI and attach
   `RetroBoot-Setup.vdi` as the only HDD on the primary IDE master.
   Its three primary system partitions are unformatted. Attach
   `English/RetroBoot.iso` to the secondary IDE master and boot the optical
   drive first. No floppy drive, installed OS or original media are needed.
2. Choose a primary with **1**–**3**, then choose **1** for MS-DOS 6.22,
   **2** for Windows 95 OSR2 or **3** for Windows 98 SE. The
   [German screenshot](images/RetroBoot-Setup.png) shows the result of
   **1, 1**, **2, 2**, **3, 3**. DOS needs P1's FAT16 layout.
   Either Windows profile can occupy any compatible system slot, including
   two instances of the same edition.
3. Slots follow their first assignment order. Changing an edition keeps its
   position. **0** in the slot editor removes the assignment. Assigning the
   slot again appends it. **Esc** cancels an edit.
4. **Enter** opens the preview and advances one step. **Backspace** returns
   to the previous page. **Esc** returns to editing. Each page lists the
   target and FAT metadata ranges plus the proposed status and type byte
   changes. The first step compares against the observed MBR and EBRs.
   Later steps compare against the preceding projection. The final page
   restores the original visibility of L1 and L3 in the plan.
5. On that page **R** rereads the layout and selected metadata areas.
   **Plan checked** confirms the review. **Enter** returns to editing.
   After a failed check, **R** discards all assignments and scans again.
   **Esc** on the overview or result page ends the session.

## Protection and limits

A nonzero byte in any proposed reserved sector, FAT copy or root directory
protects that slot. The first occupied LBA is displayed. File data beyond
this span is outside the scan. A clean result cannot prove an empty volume
or replace a verified backup.

The preview requires the supplied disk ID, layout and compatible BIOS
geometry. Disk identity checks for write approval, persistent installation
state, formatting, OS media handoff and restart handling remain separate
work in [#51](https://github.com/ixylon88/RetroBoot/issues/51). Each external
setup can change the disk and requires a fresh review.

On Linux, `make toolchain` followed by `make installer-test` builds and boots
both packaged ISOs in QEMU. The test checks VGA text, the partition-table
diffs, memory guards, exact HDD read addresses and zero guest writes.
The **BIOS ABI and Rescue** workflow publishes the **retroboot-installer**
artifact containing `RetroBoot-Installer.zip`.
