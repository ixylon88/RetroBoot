# RetroBoot · Installationsassistent

[English](#installation-wizard)

Mit **einer ISO** lassen sich bis zu drei Systeme für die mitgelieferte
8-GB-Testplatte einplanen. **R** und **B** prüfen nur lesend. **S** bietet
an, die Auswahl als Entwurf auf L2 zu speichern. **L** lädt den Entwurf
nach einem Kaltstart wieder in die Auswahl. **P** legt den gespeicherten
Entwurf nach eigener Bestätigung und Vollprüfung als Installationsplan fest.

**Für den ersten Test beide VDIs und die ISO aus diesem Paket verwenden.**
Die VDIs aus #137 und #139 haben andere Kennungen und noch keine
Zustandsdateien. Ein Wechsel der ISO allein genügt daher nicht.
Nach dem Speichern dieselbe neue Ziel-VDI weiterverwenden.

Der [VirtualBox-Durchlauf in zehn Bildern](Installer-VirtualBox.md) beginnt
mit Windows 95 OSR2 auf P2. Im folgenden Beispiel steht MS-DOS auf P1 am
Anfang. Die Zuordnung der Systeme zu den Partitionen ist in beiden Fällen gleich.

## Start in VirtualBox

1. Die BIOS-Test-VM ausschalten. EFI bleibt deaktiviert. Die VM benötigt
   kein Diskettenlaufwerk. Nur die unten genannten Testmedien anschließen.
   Die Zielplatte enthält drei unformatierte Systempartitionen.
2. Für die erste Vorschau genügt die neue Zielplatte. Für **B**, **S**,
   **L**, **P** und die Anzeige des festen Plans sind beide VDIs nötig. Das optische
   Laufwerk in der Startreihenfolge vor die Festplatte setzen und die VM starten.

   | IDE-Anschluss | Vorschau mit **R** | Vollprüfung und Entwürfe |
   | --- | --- | --- |
   | Primärer Master (0, 0) | `RetroBoot-Setup.vdi` | `RetroBoot-Setup.vdi` |
   | Sekundärer Master (1, 0) | `Deutsch/RetroBoot.iso` | `RetroBoot-Backup.vdi` |
   | Sekundärer Slave (1, 1) | frei | `Deutsch/RetroBoot.iso` |

3. Auf der frischen Zielplatte erscheint **Systeme wählen**. Die erste Taste wählt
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

## Entwurf speichern und laden

1. **2**, **2** wählt Windows 95 OSR2 auf P2. Zweimal **Enter** und dann
   **R** führen zu **Plan geprüft**. Für diesen Speichertest reicht **R**.
   **B** bleibt als zusätzliche Vollprüfung verfügbar.
2. **S** zeigt die Platten-ID, die Auswahl, die zu ersetzende Datei auf
   L2, die Sektoradresse und die alte und neue Generation.
3. Die acht gelben Stellen der **Platten-ID** neben dem Eingabefeld
   abtippen. Auf der Testplatte steht dort `0x52424931`. Das `0x` steht
   schon vor dem Feld. Die LBA oben bezeichnet den Sektor der Datei.
   **Rücktaste** löscht die letzte Stelle, auch eine **0**. Bei einem
   Fehler bleibt der Dialog offen. Nur **Esc** bricht ab. Erst **Enter**
   bei passender ID bestätigt das Speichern. Nach erfolgreicher Prüfung
   mit **Esc** beenden und die VM ausschalten.
4. Mit denselben VDIs wieder von der CD starten. Bei leerer Auswahl
   **L** drücken. Windows 95 OSR2 sollte auf P2 an erster Stelle erscheinen.
   Auch ein Wechsel zwischen deutscher und englischer ISO ist möglich.

Der Entwurf enthält Systeme, Zielpartitionen und Reihenfolge. Beim Laden
werden die Platten und die FAT-Metadaten neu geprüft. Eine vorherige
Vollprüfung oder eine Startfreigabe wird nie übernommen. Ein unveränderter
Entwurf löst keinen Schreibzugriff aus. Bei unklarem Schreibstatus erst
neu starten und mit **L** den lesbaren Stand prüfen.

## Installationsplan festlegen

1. Nach dem Speichern mit **S** bietet die Ergebnisseite **P** an.
   Bei einem geladenen Entwurf führen Vorschau, **R** und **S** wieder
   dorthin. Ein unveränderter Entwurf behält seine Generation.
2. **P** zeigt die Reihenfolge und den einzigen vorgesehenen Schreibzugriff
   auf `RBSTATE.B` auf L2 bei LBA `0x00AFC3F5` (512 Bytes, Generation 1 auf 2).
   **Esc** führt zur Bearbeitung zurück. Zum Festlegen die acht gelben
   Stellen der Platten-ID erneut eingeben und **Enter** drücken.
3. Die Vollprüfung liest alle gewählten Partitionen auf beiden Platten.
   Sie kann mehrere Minuten dauern. **Esc** bricht den Suchlauf ab,
   solange die Taste angezeigt wird. Eine frühere Prüfung mit **B** wird
   nicht übernommen. Nach der abschließenden Kontrolle speichert und
   prüft der Assistent den Zustand `planned` für alle Einträge.
4. Mit **Esc** beenden, die VM ausschalten und mit beiden VDIs wieder
   von der CD starten. Die Übersicht erscheint automatisch und markiert
   das erste geplante System. Es erfolgt kein Schreibzugriff.

Der festgelegte Plan ist schreibgeschützt. Für eine andere Testauswahl
bietet sich eine frische Ziel-VDI aus demselben Paket an. Die bisherige
Ziel-VDI bleibt separat erhalten. Es gibt noch keine Formatierung und
keine Übergabe an ein Originalmedium.

Bei unklarem Schreibstatus mit denselben Medien neu starten. Ein vollständig
gespeicherter Plan erscheint automatisch. Sind beide Zustandsdateien noch
im Ausgangszustand, bleibt der Entwurf mit **L** abrufbar. Ein teilweise
geschriebener oder widersprüchlicher Zustand sperrt die Bearbeitung.
Die CD wiederholt keinen Schreibzugriff automatisch.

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

## Vollprüfung mit Sicherungsplatte

Nach **Plan geprüft** startet **B** den Vergleich mit der zweiten Testplatte.
Für einen ersten Test genügt **1**, **1** für DOS auf P1, zweimal **Enter**,
dann **R** und **B**. Die Prüfung kann mehrere Minuten dauern. Ein Balken
zeigt den Fortschritt pro Partition. **Esc** bricht ab. Nach Abbruch oder
Fehler liest **R** die Platte neu ein und löscht die Auswahl.

Die CD kennt Modell, Seriennummer und Kapazität beider IDE-Platten.
Nur die mitgelieferten VDIs mit ihren ursprünglichen Kennungen passen.
Die Vollprüfung erfordert genau zwei BIOS-Festplatten mit EDD. Der Assistent
vergleicht den MBR und alle drei EBRs mit der Vorschau und prüft die
gewählten Partitionen in der geplanten Reihenfolge. Der letzte Block kommt
zuerst, dann folgen die übrigen Sektoren ab Partitionsbeginn. Ein einziges
belegtes Byte auf einer der beiden Platten stoppt den Vergleich.

Bei Erfolg erscheint **Alle gewählten Partitionen sind auf beiden Platten
leer.** Die Aussage gilt nur für den geprüften Stand. Die zweite VDI ist
eine vorbereitete Vergleichskopie. Der Assistent legt keine Sicherung an.
Nicht gewählte Partitionen und logische Laufwerke bleiben außerhalb der
Vollprüfung. Ein echtes externes Backup bleibt erforderlich.

# Installation wizard

A single BIOS CD plans up to three systems on the supplied 8 GB test disk.
The preview is read-only. **S** saves a draft and **P** commits a plan.
Each requires separate confirmation. The new ISO and both new VDIs belong
together. The earlier #137 and #139 disks have different identities and
lack the state files. A committed plan requires both disks on every CD boot.

The [VirtualBox walkthrough in ten screenshots](Installer-VirtualBox.md) puts
Windows 95 OSR2 on P2 first. The example below puts DOS first. Both use the
same partitions for each system.

1. Power off the BIOS test VM, disable EFI and attach only the test media
   listed below. Boot the optical drive first. No floppy drive, installed
   OS or original media are needed.

   | IDE position | Quick preview with **R** | Full check and drafts |
   | --- | --- | --- |
   | Primary master (0, 0) | `RetroBoot-Setup.vdi` | `RetroBoot-Setup.vdi` |
   | Secondary master (1, 0) | `English/RetroBoot.iso` | `RetroBoot-Backup.vdi` |
   | Secondary slave (1, 1) | Free | `English/RetroBoot.iso` |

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

## Save and reload a draft

1. With both test disks attached, **2**, **2** selects Windows 95 OSR2 on P2.
   Press **Enter** twice, then **R**. Saving a selection does not require a
   full partition scan. **S** is also available after a successful **B**.
2. **S** displays the target disk ID, the ordered selection, the single
   file sector to replace and the generation change.
3. Type the eight yellow **disk ID** digits beside the input field. The
   test disk shows `0x52424931`. The `0x` prefix is already on screen.
   The LBA above identifies the file sector. **Backspace** removes the
   last digit, including **0**. Errors keep the dialog open. Only **Esc**
   cancels. Press **Enter** with the matching ID to confirm. After
   successful readback verification, exit with **Esc** and power off.
4. Boot either language CD with the same VDIs. On the empty selection
   screen, **L** reloads the draft. The selected edition, slot and order
   should match the saved plan. Recheck the disk before installation.

The supplied hidden L2 is a staging FAT16 volume with two configuration files
and two state files of 512 bytes each. It has no HDD loader. Both configuration copies
start at generation 1 with no entries. The first save updates `RBCFG.B`
at LBA `0x00AFC3ED`. The next change updates `RBCFG.A` at `0x00AFC3E9`.
Subsequent changes alternate. Saving an unchanged plan writes nothing.

Before and after confirmation the wizard checks both disk identities,
the partition tables, the complete L2 boot sector, both FATs, the root
directory and all four files against the expected layout and original backup.
A draft save replaces the older configuration copy on the primary master,
flushes the cache and checks the result. The
other copy and backup disk remain unchanged. If the write result is
uncertain, restart and inspect the records with **L** before proceeding.
A single bad record checksum permits loading the surviving valid copy
but blocks further saves. Conflicting records block loading.

## Commit a plan

1. **P** is available on the **S** result page. For an existing draft,
   **L**, the preview, **R** and **S** lead back to this page. Saving
   identical choices leaves the draft generation unchanged.
2. **P** shows the ordered installations and the single proposed write to
   `RBSTATE.B` at LBA `0x00AFC3F5` (512 bytes, generation 1 to 2).
   **Esc** returns to the editor. The disk ID and **Enter** confirm
   a fresh full check followed by the write. A prior **B** result expires.
3. The scan covers every sector of the selected partitions on both disks.
   **Esc** cancels while the key is shown. The wizard rechecks the disks
   and records, writes the state, flushes the cache and verifies the result.
4. **Esc** exits. After power-off, boot either CD with both VDIs.
   A committed plan opens automatically in a read-only summary with the
   first step marked. Each entry is still in the `planned` phase. Testing
   another plan requires a fresh target VDI from the same kit.

On an uncertain write, a cold boot distinguishes an intact plan from the
initial state pair. The latter still allows **L** to load the draft.
An incomplete or inconsistent state blocks editing. The wizard never
retries a write automatically or resumes an OS setup.

## Full check with the backup disk

From **Plan checked**, **B** starts the optional read-only comparison. A short
example uses **1**, **1** for DOS on P1, **Enter** twice, **R**, then **B**.
Allow several minutes per slot. Each row shows progress. **Esc** cancels
the scan. After cancellation or failure, **R** clears the choices and rescans.

The CD expects the two VDIs from the same kit with their original identities.
The second VDI is a prepared reference copy. The wizard creates no backup.

1. Check both IDE masters against the model, serial and capacity recorded
   on the CD. Require two EDD disks with 512-byte sectors. Compare the
   complete MBR and three EBRs with the preview on both disks. Reject
   foreign bootstrap code and data at either GPT header location.
2. Read every sector of each selected partition on both disks in installation
   order. Check the last block first, then the remaining sectors from the
   beginning in groups of up to 32. Any nonzero byte stops the check, even
   if the same byte exists on both disks.
3. Recheck the layout, FAT metadata, CD profile and disk identities before
   reporting **All selected partitions are empty on both disks.** Editing
   the plan requires a fresh review.

## Protection and limits

A nonzero byte in any proposed reserved sector, FAT copy or root directory
protects that slot. **R** reports the first occupied LBA within that span.
**B** and the check in **P** cover the remaining sectors of the selected
partitions. Neither check certifies unselected partitions or logical volumes, locks the disks
against later changes or replaces a verified external backup.

The preview requires the supplied disk ID, layout and compatible BIOS
geometry. Drafts and plans never carry over verification results or
authorize a boot. Formatting, later installation phases, media handoff
and resuming the original setups remain open in
[#51](https://github.com/ixylon88/RetroBoot/issues/51).

On Linux, `make toolchain` followed by `make installer-test` builds and boots
both packaged ISOs in QEMU. The tests check VGA text, partition-table
differences, memory guards, read addresses and device counters. They verify
zero writes on preview and refusal, and the exact write, flush and cold
reload on draft and plan saves. The routine test includes a full P1 check
and commitment. `python3 tools/test_installer.py --plan-faults` adds write
and flush failures during plan commitment. The option `--full-pair 2 1 3`
adds a read-only check in walkthrough order (about 10.7 GB across both VDIs).
The **BIOS ABI and Rescue** workflow publishes the **retroboot-installer**
artifact containing `RetroBoot-Installer.zip`.
