# RetroBoot in VirtualBox

**Windows 95 OSR2 (P2) → MS-DOS 6.22 (P1) → Windows 98 SE (P3)**

Zehn Aufnahmen zeigen den deutschen Installationsassistenten mit der
8-GB-Testplatte. Der Plan bleibt im Arbeitsspeicher. Der Assistent
formatiert keine Partition und startet kein Setup.

*These ten screens follow the German wizard on the 8 GB test disk.
The preview stays in memory. It never formats a partition or starts an OS setup.*

## 1 · Systeme wählen · Choose systems

Auf der aktuellen CD öffnet **Enter** den hier gezeigten Assistenten.
**F5** führt zu Setup-Neustart und Prüfstart. **F6** prüft den
Festplattenstart der freigegebenen Testinstallation. **F7** wechselt auf
einer separaten Testkopie vor dem F6-Einbau zum leeren zweiten Ziel.
Danach bereitet **F4** das zweite Ziel vor. **H** bestätigt die Übergabe
nach erneuter Prüfung und separater Freigabe. Nach Prüfstart und
Freigabe des zweiten Systems mit **F3** kann **F2** das gemeinsame
Festplattenmenü einrichten. Auf einer separaten Kopie vor **F2** schaltet
**F1** zum leeren dritten Ziel um. **F9** bereitet es vor und **H**
bestätigt die Übergabe. Nach der externen Installation übernimmt **F10**
die Neustarts, den Prüfstart und die dritte Freigabe. Die Ziffer **3** auf der
CD installiert anschließend das Festplattenmenü für alle drei Systeme.
**F8** startet die unabhängige Rettungsdiagnose. Das neue Startmenü geht den Aufnahmen voraus.
Der Assistent liest die
Partitionstabellen und prüft die für FAT-Metadaten vorgesehenen Bereiche.

*On the current CD, **Enter** opens the wizard shown here.
**F5** covers Setup restarts and verification. **F6** checks HDD startup
on an approved test disk. **F7** switches to the empty second target on
a separate test copy before F6 deployment. **F4** then prepares the second
target. **H** opens a separate handoff review. After verification and
approval of the second system with **F3**, **F2** can install the joint
HDD menu. On a separate copy before **F2**, **F1** switches to the empty
third target. **F9** prepares it and **H** confirms the handoff. Once
Setup has installed the boot files, **F10** handles restarts, the trial
boot and third approval. CD key **3** then installs the three-system
HDD menu. **F8** starts
the independent rescue diagnostic. The new menu precedes these screenshots.
The wizard reads the partition tables and checks the sectors reserved for
FAT metadata.*

![Der Assistent prüft die Partitionstabellen und FAT-Bereiche im Modus „Nur lesen“.](images/installer/01-scan.png)

P1, P2 und P3 sind noch frei zur Auswahl. Die erweiterte Partition P4
enthält die Datenlaufwerke L1 und L3 sowie L2 für RetroBoot.

*All three primary slots are unassigned. The extended partition P4 contains
two data drives, L1 and L3, and the RetroBoot volume L2.*

![Die Übersicht zeigt FAT16 für P1 und FAT32 für P2 und P3. Alle drei Ziele sind noch ohne Zuordnung.](images/installer/02-slots.png)

Die erste Taste wählt das Ziel, die zweite das System. Diese Tastenfolge
ergibt den abgebildeten Plan.

*The first key selects the partition and the second selects the system.
The following sequence reproduces this plan.*

| Folge · Order | Tasten · Keys | Ziel · Target | System |
| --- | --- | --- | --- |
| 1 | **2**, **2** | P2 · FAT32 | Windows 95 OSR2 |
| 2 | **1**, **1** | P1 · FAT16 | MS-DOS 6.22 |
| 3 | **3**, **3** | P3 · FAT32 | Windows 98 SE |

Hier ist die Auswahl für P1 erneut geöffnet. **Esc** schließt das Menü
ohne Änderung. **0** würde die Zuordnung entfernen.

*The menu for P1 is open again. **Esc** keeps the assignment.
**0** would remove it.*

![Der Pfeil steht vor P1. Das Menü bietet MS-DOS 6.22, Windows 95 OSR2 und Windows 98 SE an.](images/installer/03-select-system.png)

Die Tabelle bleibt nach Partitionen sortiert. Weil P2 zuerst zugewiesen
wurde, steht die grüne **1** in der Spalte **Folge / Fundort** neben Windows 95.

*Rows stay in partition order. The green **1** beside Windows 95 marks
the first step because P2 was assigned first.*

![P1 mit DOS steht in der ersten Zeile, P2 mit Windows 95 hat die erste Position im Plan. Windows 98 folgt auf P3.](images/installer/04-order.png)

## 2 · Vorschau · Preview

**Enter** öffnet die Vorschau und blättert weiter. **Rücktaste** geht
einen Schritt zurück. **Esc** führt zur Auswahl.

***Enter** opens the preview and advances one step. **Backspace** goes
back one step. **Esc** returns to the selection screen.*

### 1/4 · Windows 95 OSR2 · P2

Jede Zeile vergleicht ein Byte im Plan mit dem Wert auf der Festplatte.
Vier Bytes im MBR würden P1 verbergen und P2 aktiv und sichtbar machen.
Zwei weitere Bytes in den erweiterten Bootsektoren (EBRs) würden L1 und L3
verbergen.

*Each row compares one proposed byte with its value on disk. Four changes
in the master boot record (MBR) would make P2 the only active, visible system partition.
Two more bytes in the extended boot records (EBRs) would hide L1 and L3.*

![Sechs vorgeschlagene Änderungen für Windows 95 auf P2, vier im MBR und je eine in den EBRs von L1 und L3.](images/installer/05-win95-p2.png)

### 2/4 · MS-DOS 6.22 · P1

Ab hier gilt der vorige Planschritt als Vergleich. Für DOS wird P1 im Plan
wieder aktiv und P2 verborgen. L1 und L3 bleiben verborgen und fehlen
deshalb in der Änderungsliste.

*From here on, each page compares against the previous step. DOS would
use P1 again and P2 would be hidden. L1 and L3 stay hidden, so neither
needs another change.*

![Vier MBR-Bytes wechseln für DOS den aktiven und sichtbaren Systemplatz von P2 auf P1.](images/installer/06-dos-p1.png)

### 3/4 · Windows 98 SE · P3

Für Windows 98 wechselt das aktive Ziel von P1 auf P3. P2 bleibt
verborgen. Oberhalb der Tabelle stehen die Sektorgrenzen von P3 und
der kleinere Bereich für die FAT32-Metadaten.

*For Windows 98, P3 takes over from P1 as the active partition. P2 stays hidden.
The two ranges above the table distinguish the whole partition from
the smaller area checked for FAT32 metadata.*

![Die Vorschau für Windows 98 SE zeigt vier geänderte Bytes für P1 und P3 und die beiden LBA-Bereiche von P3.](images/installer/07-win98-p3.png)

### 4/4 · Nach dem letzten Setup · After the last setup

Der vierte Schritt gibt den Datenlaufwerken ihre ursprüngliche Sichtbarkeit
zurück. Nur die Typbytes von L1 und L3 ändern sich im Plan. P3 bleibt
aktiv und L2 bleibt verborgen.

*The fourth step restores the original visibility of the data drives.
Only the type bytes of L1 and L3 change in the plan. P3 stays active
and L2 stays hidden.*

![L1 kehrt von 0x16 zu 0x06 zurück, L3 von 0x1B zu 0x0B. Die Tabelle enthält keine Änderung am MBR.](images/installer/08-shared-drives.png)

## 3 · Plan prüfen · Check the plan

**R** liest die Tabellen und die ausgewählten FAT-Bereiche erneut.
**Plan geprüft** zeigt die Reihenfolge und bestätigt hier leere Metadatenbereiche.
Nutzdaten außerhalb dieser Bereiche bleiben ungeprüft. Vor einer Installation
ist eine geprüfte externe Sicherung erforderlich.

***R** rereads the tables and selected FAT areas. **Plan geprüft** lists
the three systems in order and confirms empty metadata areas. File data
outside those areas remains unchecked. Installation requires a verified
external backup.*

![Die grüne Erfolgsmeldung steht über der Reihenfolge Windows 95 auf P2, MS-DOS auf P1 und Windows 98 auf P3.](images/installer/09-verified.png)

Die Aufnahme zeigt den Stand von PR #135. Neuere CDs bieten hier
zusätzlich **B** für die Vollprüfung mit der zweiten Testplatte an.

*This capture shows PR #135. Newer CDs also offer **B** here to check
the selected partitions in full with the second test disk.*

**Enter** kehrt zur Auswahl zurück. **Esc** beendet hier die Planung.
Bei `RB INSTALLER END` kann die VM ausgeschaltet werden.

***Enter** returns to the selection screen. **Esc** ends the session.
Once `RB INSTALLER END` appears, the VM can be powered off.*

![Der Abschlussbildschirm meldet „Planung beendet. Die VM kann ausgeschaltet werden.“ und RB INSTALLER END.](images/installer/10-exit.png)

## Gegenprobe · Replay in QEMU

Ein zweiter Durchlauf mit der deutschen ISO aus PR #135 in QEMU 8.2.2 ergab für alle
zehn Ansichten dieselben 720 × 400 Bildpunkte wie in VirtualBox.
QEMU protokollierte 29.646 gelesene Festplattensektoren und keinen
Schreibzugriff. Die VDI blieb bytegleich.

*A replay with the German ISO from PR #135 in QEMU 8.2.2 matched all ten VirtualBox
screens pixel for pixel at 720 × 400. The QEMU trace recorded 29,646
HDD sectors read and zero writes. The VDI remained byte-for-byte identical.*
