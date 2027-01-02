# RetroBoot · Installationsassistent

[English](#installation-wizard)

Mit **einer ISO** lassen sich bis zu drei Systeme für die mitgelieferte
8-GB-Testplatte einplanen. **R** und **B** prüfen nur lesend. **S** bietet
an, die Auswahl als Entwurf auf L2 zu speichern. **L** lädt den Entwurf
nach einem Kaltstart wieder in die Auswahl. **P** legt den gespeicherten
Entwurf nach eigener Bestätigung und Vollprüfung als Installationsplan fest.
**F** bereitet nach weiterer Bestätigung nur das erste Ziel vor.
**H** merkt nach einem Kaltstart ohne Sicherungsplatte die Übergabe
an das Originalmedium vor. Die CD startet kein Betriebssystem-Setup.

**Enter** öffnet im Startmenü der CD den Assistenten. **F5** führt zum
[Setup-Neustart](#kontrollierter-setup-neustart) oder zu
[Prüfstart und Freigabe](#prüfstart-und-freigabe). Danach prüft **N**
[das zweite Ziel](#zweites-ziel-prüfen) nur lesend. **F6** prüft
[Festplattenstart und MBR-Reparatur](#festplattenstart-und-mbr-reparatur).
**F7** [schaltet auf das zweite Ziel um](#auf-das-zweite-ziel-umschalten).
Danach bereitet **F4** [das zweite Ziel vor](#zweites-ziel-vorbereiten-und-übergeben).
**F3** übernimmt [Neustarts und Freigabe des zweiten Systems](#zweites-system-neu-starten-und-freigeben).
Danach prüft **N** [das dritte Ziel](#drittes-ziel-prüfen) nur lesend.
**F1** [schaltet auf das dritte Ziel um](#auf-das-dritte-ziel-umschalten).
**F9** [bereitet das dritte Ziel vor](#drittes-ziel-vorbereiten-und-übergeben).
**F10** übernimmt [Neustarts und Freigabe des dritten Systems](#drittes-system-neu-starten-und-freigeben).
Die Ziffer **3** installiert das [Festplattenmenü für drei Systeme](#festplattenmenü-für-drei-systeme).
Auf einer separaten Kopie installiert **F2** das [gemeinsame Festplattenmenü](#gemeinsames-festplattenmenü).
**R** [prüft die freigegebenen Installationen](#installationen-neu-erkennen) nur lesend.
**F8** startet [RetroBoot Rescue](#unabhängiger-rettungsstart) direkt von derselben CD.
Die Auswahl wartet ohne Zeitlimit. **0** startet keines der Programme.

**Die Plattenpaare aus #140 bis #145 passen weiterhin.** Bei ausgeschalteter
VM genügt der Wechsel auf die neue ISO. Ein vorhandener Entwurf, Plan
oder eine vorgemerkte Übergabe bleibt erhalten. Für einen frischen Test beide VDIs aus diesem Paket
verwenden. Die älteren VDIs aus #137 und #139 haben andere Kennungen und
noch keine Zustandsdateien. Die Testplatten getrennt von echten Daten halten.

**Vor dem ersten Start** die Datei `RetroBoot-Original.mbr` getrennt
aufbewahren. Sie enthält alle 512 Bytes von LBA 0 der unberührten
Testplatte. Beim Packen wird der Inhalt mit beiden VDIs verglichen.
Die Datei gehört zur jeweiligen Ausgangsplatte. Nach der Vorbereitung
würde ein Zurückschreiben auch die alte Partitionstabelle einspielen.

Der [VirtualBox-Durchlauf in zehn Bildern](Installer-VirtualBox.md) beginnt
mit Windows 95 OSR2 auf P2. Im folgenden Beispiel steht MS-DOS auf P1 am
Anfang. Die Zuordnung der Systeme zu den Partitionen ist in beiden Fällen gleich.

## Start in VirtualBox

1. Die BIOS-Test-VM ausschalten. EFI bleibt deaktiviert. Die VM benötigt
   für den Assistenten kein Diskettenlaufwerk. Nur die Testmedien anschließen.
   Die Zielplatte enthält drei unformatierte Systempartitionen.
2. Für die erste Vorschau genügt die neue Zielplatte. Für **B**, **S**,
   **L**, **P**, **F** und die Fortsetzung von **F** sind beide VDIs nötig. Das optische
   Laufwerk in der Startreihenfolge vor die Festplatte setzen und die VM starten.

   | IDE-Anschluss | Vorschau mit **R**, Übergabe mit **H** oder **F1–F7**, **F9**, **F10**, **3** | Bis einschließlich **F** |
   | --- | --- | --- |
   | Primärer Master (0, 0) | `RetroBoot-Setup.vdi` | `RetroBoot-Setup.vdi` |
   | Sekundärer Master (1, 0) | `Deutsch/RetroBoot.iso` | `RetroBoot-Backup.vdi` |
   | Sekundärer Slave (1, 1) | frei | `Deutsch/RetroBoot.iso` |

3. Im CD-Menü **Enter** drücken. Auf der frischen Zielplatte erscheint
   **Systeme wählen**. Die erste Taste wählt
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

Für Windows 98 Erstausgabe als einziges System auf P3 genügt **3**, **4**
auf der leeren Testplatte. **3**, **3** wählt weiterhin die Second Edition.

**3**, **7** wählt Windows Me auf P3. Das mitgelieferte Profil
setzt FAT32 voraus. Auf der Referenzplatte sind P2 und P3 wählbar.
Der Test mit der deutschen Original-CD gilt für P3.

Für Windows 95 RTM auf einer frischen Testplatte wählt **1**, **5** zuerst
P1 und dann die Erstausgabe von Windows 95. **1**, **6** wählt stattdessen
Windows 95 A (OSR1) auf P1. Die FAT32-Partitionen P2 und P3 sind für
beide Ausgaben gesperrt.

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

Bei **S** steht neben jedem Ziel die 64-Bit-Installations-ID mit der
Revision. Die ID bleibt beim Umsortieren erhalten. Ein Profilwechsel
auf demselben Ziel erhöht nur dessen Revision. Nach gespeichertem
Entfernen erhält ein neu angelegter Eintrag eine neue ID und Revision 1.
Zur Bestätigung dient weiterhin die achtstellige Platten-ID.
Ältere Entwürfe und Pläne bleiben lesbar. Nach der ersten Änderung
eines Entwurfs ist die neue ISO erforderlich.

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
Ziel-VDI bleibt separat erhalten. **P** allein formatiert keine Partition.

Bei unklarem Schreibstatus mit denselben Medien neu starten. Ein vollständig
gespeicherter Plan erscheint automatisch. Sind beide Zustandsdateien noch
im Ausgangszustand, bleibt der Entwurf mit **L** abrufbar. Ein teilweise
geschriebener oder widersprüchlicher Zustand sperrt die Bearbeitung.
Die CD wiederholt keinen Schreibzugriff automatisch.

## Erstes Ziel vorbereiten

1. **F** öffnet die Vorschau direkt nach dem Festlegen oder nach einem
   Neustart von der CD. Entscheidend ist die erste Zeile der gespeicherten
   Reihenfolge. Im [Windows-Beispiel](Installer-VirtualBox.md) ist das P2.
2. In der Vorschau stehen System, Partition, FAT-Bereich, die betroffenen
   Zustandsdateien auf L2 und alle noch nötigen Änderungen der
   Partitionstabellen. **Esc** führt ohne Schreibzugriff zur Übersicht.
3. Die acht gelben Stellen der Platten-ID eingeben und mit **Enter**
   bestätigen. Die CD prüft die gesamte erste Zielpartition auf beiden
   Platten neu. **Esc** bricht ab, solange die Taste angezeigt wird.
   Der Prüflauf kann mehrere Minuten dauern.
4. Nach erfolgreicher Prüfung schreibt die CD zuerst einen Sperrvermerk
   auf L2. Dann erzeugt sie ein leeres FAT-Dateisystem und verbirgt L1
   und L3. L2 bleibt verborgen. Nur das erste Ziel ist sichtbar und aktiv.
   Die CD prüft jeden geschriebenen Sektor und speichert erst am Schluss
   den Zustand `prepared`.
5. **Esc** beendet den Assistenten. Nach dem Ausschalten und erneutem Start
   mit denselben Platten prüft die CD den Zustand und zeigt
   **Vorbereitet und isoliert**. Alle weiteren Ziele bleiben geplant.

| Erstes Ziel | Dateisystem | Geschriebene FAT-Sektoren | Geänderte Tabellen |
| --- | --- | ---: | --- |
| P1 | FAT16 | 3 | L1 und L3 |
| P2 oder P3 | FAT32 | 8 | L1, L3 und MBR |

Hinzu kommen zwei Zustandssektoren auf L2. Der MBR bleibt bei P1 unverändert.
Die Sicherungsplatte wird nur gelesen. Bis hierher ist kein Originalmedium
erforderlich. Die VM kann ausgeschaltet bleiben.

### Nach einem Abbruch der Vorbereitung

Mit denselben beiden Platten von der neuen CD starten. Ein vollständiger
Sperrvermerk und eine lückenlose Folge passender Sektoren führen zur
Anzeige **Vorbereitung unterbrochen**. **F** zeigt die Fortsetzung an.
Erst die erneute Bestätigung und vollständige Prüfung erlauben die
verbleibenden Schreibzugriffe. Bereits geschriebene Sektoren werden
übersprungen. Eine beschädigte Zustandsdatei, fremde Daten oder eine
unerwartete Reihenfolge sperren den Vorgang. In diesem Fall die Testplatte
für die Diagnose behalten und für einen neuen Versuch eine frische Kopie
verwenden. Es gibt keine automatische Reparatur oder Rücknahme.

## Unabhängiger Rettungsstart

Vor dem ersten fremden Setup den Rettungsstart in der vorgesehenen VM
prüfen. Die CD lädt das Rettungsprogramm und prüft dessen CRC32 vor der
Auswahl. Erst der folgende Kaltstart mit **F8** zeigt, dass es in dieser
VM läuft. Dabei wird kein Vermerk auf der Festplatte gespeichert.

1. Von `Deutsch/RetroBoot.iso` starten. **F8** erst im CD-Menü drücken.
   **RetroBoot Rescue** zeigt **Nur lesen** und **Noch kein Festplattenzugriff**.
   Das funktioniert auch in einer BIOS-Test-VM ohne Festplatten. Das BIOS
   stellt das Startabbild der CD als Diskette A: bereit.
2. Optional mit **F4** die CD prüfen. **Keine Datei RBBACKUP.RBB gefunden**
   ist hier zu erwarten. Die CD enthält keine individuelle Sicherung.
   **Esc** führt zur Diagnose zurück.
3. **Enter** liest in der Diagnose die Partitionstabellen der ersten
   Festplatte (`0x80`). Ohne Platte erscheint **Das BIOS meldet keine
   Festplatte**. Ein plausibles Layout belegt weder einen funktionierenden
   Festplattenstart noch eine abgeschlossene Installation.
4. Die VM ausschalten. Zum Assistenten erneut von der CD starten und
   **Enter** wählen. Eine vorgemerkte Übergabe bleibt unverändert.

Bei `RB RESCUE LOAD ERROR` abbrechen und die ISO prüfen. Ein Fehler beim
Laden der Rettung sperrt bereits die Auswahl. Scheitert erst das Laden
nach **Enter**, **F1–F7**, **F9**, **F10**, **3** oder **R**, bleibt **F8** bei einem neuen CD-Start erreichbar.
Die Diagnose repariert keine Sektoren und startet kein Betriebssystem.

## Installationen neu erkennen

Nach dem Einbau des Festplattenmenüs ist ein Vergleich auch dann möglich,
wenn ein fremder MBR-Code RetroBoot umgeht oder keine Warnung erscheint.

1. Nur die zugehörige Testplatte an IDE (0, 0) anschließen. Von der
   passenden Installations-CD an IDE (1, 0) starten. Version, Sprache,
   Plattenaufteilung und Profilkatalog müssen zur Installation passen.
2. Direkt im **CD-Startmenü R** drücken. **Esc** während der Prüfung
   verwirft den laufenden Vergleich. Bei unklarer Zuordnung oder einem
   unterbrochenen Partitionswechsel bleibt die Liste leer.
3. **Tab** zeigt den nächsten freigegebenen Eintrag, auch bei unveränderten
   oder ausgeblendeten Systemen. Der MBR-Code wird getrennt beurteilt.
   Name, ID und Revision stammen aus der Freigabe. **!** markiert abweichende
   Werte. Ein Strich in der Dateispalte bedeutet, dass die Prüfung keine
   verlässlichen Dateidaten ermitteln konnte. Selbst gleiche Werte belegen
   keine bestimmte Windows-Version.
4. **R** liest die Platte erneut. Für L1 und L3 dient die erste vollständige
   Prüfung dieser Sitzung als Vergleich, da L2 keinen früheren Bootsektor
   dieser Laufwerke enthält. **Esc** auf der Ergebnis- oder Fehlerseite
   beendet das Programm. Es gibt keinen Start, keine Reparatur und keine
   Änderung der Freigaben.

Die Taste **R** im bereits geöffneten Planungsassistenten prüft den
Installationsplan. Für die Neuerkennung ist ein Start von der CD nötig.

## Übergabe an das Originalmedium

1. Erst bei **Vorbereitet und isoliert** mit **Esc** beenden und die VM
   vollständig ausschalten. `RetroBoot-Backup.vdi` von der VM abtrennen.
   **Die Datei behalten.** Nur `RetroBoot-Setup.vdi` an IDE (0, 0) bleibt
   als Festplatte angeschlossen. Das optische Laufwerk mit der RetroBoot-CD
   von IDE (1, 1) an den frei gewordenen Anschluss (1, 0) verschieben.
2. Noch einmal von der **RetroBoot-CD** starten und **Enter** wählen. **H** erscheint nur für
   das vollständig vorbereitete erste Ziel. Die Vorschau zeigt System,
   Partition und den einzigen vorgesehenen Schreibzugriff auf L2.
   **Esc** kehrt ohne Änderung zur Übersicht zurück.
3. Für die Übergabe die acht gelben Stellen der Platten-ID eingeben und
   mit **Enter** bestätigen. Während der Vollprüfung bricht **Esc** ab,
   solange die Taste angezeigt wird. Bei Erfolg ersetzt der Assistent
   nur `RBSTATE.A` bei LBA `0x00AFC3F1` (512 Bytes, Generation 3 auf 5).
   Das erste Ziel erhält den Zustand `media_handoff`. Die weiteren Ziele
   bleiben geplant. Es erfolgt kein automatischer Neustart.
4. Bei **Übergabe vorgemerkt** die angezeigte Seriennummer von `C:`
   notieren. **Esc** beendet den Assistenten. Die VM ausschalten.
   Mit derselben einzelnen Platte den [Rettungsstart](#unabhängiger-rettungsstart)
   prüfen. Beim nächsten Start des Assistenten bleibt die Anzeige schreibgeschützt.
5. Für den externen Start die RetroBoot-CD im ausgeschalteten Zustand
   durch das passende startfähige Originalmedium ersetzen. Die Sicherung
   bleibt abgetrennt. Bei einer nicht startfähigen CD ist eine passende
   Original-Startdiskette mit CD-Treiber nötig. Vom externen Medium starten.

**Am DOS-Prompt oder am ersten Setup-Bild anhalten.** Wenn ein Prompt
verfügbar ist, mit `VOL C:` die Seriennummer vergleichen und mit `DIR C:\`
das leere Ziel prüfen. Beispielsweise entspricht `5272-42F5` auf P2 der
Anzeige `0x527242F5`. Keine Partitionierung oder Formatierung bestätigen
und Setup noch nicht fortsetzen. Hier endet die reine Übergabeprüfung.
Der [separate Test mit MS-DOS 6.22 auf P1](https://github.com/ixylon88/RetroBoot/blob/historical/docs/InstallerDos622.de.md)
beschreibt die anschließende Installation auf einer Testkopie.

**Deutsche Windows-95-RTM-OEM-CD auf P1.** Die geprüfte CD benötigt
eine separate Startdiskette mit CD-Treiber. Im [Test auf P1](https://github.com/ixylon88/RetroBoot/blob/historical/docs/InstallerWin95RTM.de.md)
meldete `VER` vor dem Setup `4.00.950`. Die leere FAT16-Partition
behielt ihre Seriennummer. Eine abweichende Nummer sperrt **F5** bei RTM.
Die Übernahme einer neuen Nummer gilt nur für das DOS-Profil.

**Deutsche Windows-95-A-CD auf P1 (OSR1).** Auch die [CD mit der Kennung
`GER_CDFULL`](https://github.com/ixylon88/RetroBoot/blob/historical/docs/InstallerWin95A.de.md)
benötigte eine Startdiskette mit CD-Treiber. `VER` meldete ebenfalls
`4.00.950`. Vor dem Aufruf von `SETUP` in `D:\WIN95` die CD und die
Profilwahl **1**, **6** prüfen. Die Anzeige allein unterscheidet die
beiden Ausgaben nicht.

**Deutsche Windows-98-CD auf P3 (FE und SE).** Im ersten Menü **Von CD-ROM
starten**, im zweiten **Computer mit CD-ROM-Unterstützung starten**
wählen. Im Test führte **2 → 2** zur Eingabeaufforderung. Der direkte
Setup-Eintrag meldete fremde Betriebssystemdateien und markierte
**Dateien löschen** trotz leerem Ziel. Bei dieser Abfrage mit **F3**
abbrechen. Vor der Installation die Seriennummer und das leere
Hauptverzeichnis mit `DIR C:\` prüfen. Bei Abweichungen anhalten.
Bei der [Erstausgabe](https://github.com/ixylon88/RetroBoot/blob/historical/docs/InstallerWin98FE.de.md)
und der [Second Edition](https://github.com/ixylon88/RetroBoot/blob/historical/docs/InstallerWin98SE.de.md)
war die CD unter `D:` erreichbar. Der Aufruf `SETUP /IE` aus
`D:\WIN98` startete ScanDisk und das grafische Setup.

**Deutsche Windows-Me-CD auf P3.** Im [Test mit CD 1](https://github.com/ixylon88/RetroBoot/blob/historical/docs/InstallerWinME.de.md)
öffnete **2 → 1** ebenfalls eine Löschabfrage. Zweimal **F3** führte
zurück nach `D:\WIN9X`. Mit `DIR C:\` die Seriennummer und das leere
Hauptverzeichnis prüfen. Nur bei Übereinstimmung und nach Prüfung
mit `DIR SETUP.EXE` dort `SETUP /IE` aufrufen. Bei jeder Abweichung
anhalten. Die Windows-CD kann nach jeder F5-Übergabe wieder eingelegt
werden.

Bei unklarem Schreibstatus nur mit der Zielplatte wieder von der
RetroBoot-CD starten. Ein unveränderter Stand bietet **H** erneut an,
eine vollständige Vormerkung bleibt sichtbar. Ein widersprüchlicher Stand
sperrt den Vorgang. Die Vormerkung belegt weder einen externen Start
noch eine erfolgreiche Installation.

## Kontrollierter Setup-Neustart

**Geänderte FAT16-Seriennummer nach DOS-Setup.** Beim ersten Neustart
nach **H** kann die Nummer von der vorbereiteten Nummer abweichen. Dann
zeigt **F5** beide Werte sowie das geplante System und die Zielpartition.
Die [Messung auf P1](https://github.com/ixylon88/RetroBoot/blob/historical/docs/InstallerDos622.de.md)
beschreibt einen solchen Fall. Die Nummer muss weder zurückgesetzt noch
die Partition erneut formatiert werden.

**F5** ist für einen angeforderten Start von der Festplatte während
eines laufenden Setups vorgesehen. Der automatisierte Test verwendet
dafür vorbereitete Testkopien. Das leere Ziel direkt nach **H** bleibt
gesperrt. Die CD erkennt eine Aufforderung von Setup nicht selbst.

1. Nur die Zielplatte an IDE (0, 0) angeschlossen lassen. Von der
   RetroBoot-CD an IDE (1, 0) starten. Im Startmenü **F5** wählen.
   Die Sicherung bleibt abgetrennt. Es gibt keinen Zeitablauf.
2. System und Partition in der ersten Zeile des Plans, FAT-Typ und
   Startsektor prüfen. **Esc** bricht vor der Bestätigung ohne Änderung ab.
   Bei einer geänderten FAT16-Seriennummer zuerst beide Werte prüfen.
   Nur nach dem beabsichtigten DOS-Setup auf genau diesem Ziel mit **J**
   fortfahren. Bei Unsicherheit mit **Esc** abbrechen und die Kopie erhalten.
   **J** allein schreibt nichts. Nur wenn Setup den Neustart verlangt,
   die acht gelben Stellen der **Platten-ID** eingeben und **Enter** drücken.
3. RetroBoot prüft die Platte erneut. Beim ersten bestätigten Start ersetzt
   es nur `RBSTATE.B` auf L2 bei LBA `0x00AFC3F5` (512 Bytes, Generation
   4 auf 6) und prüft das Ergebnis. Der erste Eintrag erhält den Zustand
   `setup_in_progress`. Alle weiteren Einträge bleiben geplant.
4. RetroBoot startet direkt über den geprüften Partitionsbootsektor.
   Ab hier kann das gestartete System selbst schreiben. Für jeden weiteren
   angeforderten Neustart sind **F5**, Platten-ID und **Enter** erneut nötig.
   RetroBoot schreibt dabei keinen weiteren Sektor.

**Windows 98 FE, SE und Windows Me.** Nach der letzten Prüfung gibt **F5** die von der
RetroBoot-CD emulierte 1,44-MB-Diskette auf `A:` frei, sofern das BIOS
diese Zuordnung meldet und die Freigabe unterstützt. Das gilt auch
für den Prüfstart. Die CD bleibt im Laufwerk. Erst nach der Übergabe an
Windows bei Bedarf zur Original-CD wechseln. Bei einem Stillstand unter
„Programme im Menü Start“ keine Freigabe bestätigen. Der
[P3-Test](https://github.com/ixylon88/RetroBoot/blob/historical/docs/InstallerWin98SE.de.md)
beschreibt den Vergleich unter SeaBIOS.

**Windows 98 FE unter QEMU.** Falls der dritte Start bei `NDIS` mit
einem Windows-Schutzfehler endet, keine Freigabe bestätigen. Im
[Test der Erstausgabe](https://github.com/ixylon88/RetroBoot/blob/historical/docs/InstallerWin98FE.de.md)
trat der Fehler auch beim Start über den Windows-MBR auf.
Mit `-icount shift=3,align=off,sleep=on` erreichte eine frische Kopie
desselben Plattenstands unter TCG die Anmeldung.

Setup darf den Startcode des MBR ersetzt haben. **F5** überspringt ihn
und lässt ihn unverändert. Platten-ID, isolierte Partitionssicht und
Aufbau des Volumes müssen erhalten bleiben. Die Ausnahme für eine neue,
von null verschiedene Nummer gilt einmalig für DOS-Profile auf FAT16.
Nach Übernahme müssen die bestätigte Nummer, der Bootsektor und die drei
Startdateien bei jedem weiteren Start mit dem Stand auf L2 übereinstimmen.
Für Windows-Profile bleibt die vorbereitete Nummer verbindlich.
Die Prüfung umfasst den Startsektor, die relevanten
FAT-Einträge und die Dateien `IO.SYS`, `MSDOS.SYS` und `COMMAND.COM`.
Sie bestätigt weder die Herkunft der Dateien noch den Abschluss von Setup.

Bei unklarem Schreibstatus ausschalten und den Stand mit **F5** erneut
prüfen. Bei einer Sperre die Platte unverändert lassen. **F8** steht beim
nächsten CD-Start für die Diagnose zur Verfügung. Es gibt keine automatische
Wiederholung, Freigabe oder Vorbereitung des nächsten Ziels.

## Prüfstart und Freigabe

Dieser Ablauf gilt für eine fertig eingerichtete Testkopie nach einem
bestätigten Setup-Neustart. **V** ist erst nach Abschluss von Setup
vorgesehen. Solange Setup noch Neustarts anfordert, gilt der
[normale Ablauf mit F5](#kontrollierter-setup-neustart).

1. Vor dem Prüfstart eine unveränderte Kopie der ausgeschalteten VM
   aufbewahren. Nur die Zielplatte bleibt angeschlossen. Von der CD
   starten und **F5** wählen. Das erste System und die Partition prüfen.
   Bei leerem Eingabefeld **V** drücken.
2. **Den achtstelligen Prüfcode im Testprotokoll notieren.** Er wird
   nach der Rückkehr nicht erneut angezeigt. Die gelben Stellen der
   Platten-ID eingeben und mit **Enter** bestätigen. **Esc** bricht
   vor der Bestätigung ohne Schreibzugriff ab.
3. RetroBoot prüft das Ziel erneut, schreibt `verification_required` in
   `RBSTATE.A` auf L2 und liest den Stand zurück. Erst dann startet es den
   geprüften Partitionsbootsektor. Der Versuch ist damit verbraucht, auch
   wenn vor dem Sprung der Strom ausfällt.
4. Festhalten, ob das **vorgesehene System** den DOS-Prompt oder den
   Windows-Desktop erreicht hat. Nur nach erfolgreichem Start das System
   regulär herunterfahren und wieder von der RetroBoot-CD starten.
   **F5** öffnet jetzt die Freigabe. Die Sprache der CD darf wechseln.
5. Den notierten Prüfcode ohne `0x` eingeben. **Enter** zeigt die
   Bestätigungsfrage. Erst **J** auf der deutschen oder **Y** auf der
   englischen CD bestätigt den Erfolg. **Esc** lässt die Freigabe offen.
   Ein passender Code allein belegt keinen erfolgreichen Start.

Die Freigabe aktualisiert zuerst die ältere Konfigurationskopie auf L2.
Erst nach erneuter Prüfung erhält der erste Eintrag in `RBSTATE.B` den
Zustand `ready` mit der Prüfsumme seines Startsektors. Nach einem Abbruch
zwischen beiden Schreibvorgängen bleiben Prüfcode und Bestätigung nötig.
Die CD zeigt dann nur noch den ausstehenden Schreibzugriff an. Bei
vollständiger Freigabe prüft **F5** den Stand ohne weiteren Schreibzugriff.
Die übrigen Ziele bleiben geplant. Es erfolgt kein automatischer Start.

**Bei fehlgeschlagenem Start, verlorenem Code oder unklarer Zuordnung
mit Esc abbrechen.** Die Platte für die Diagnose aufbewahren. **F8**
bleibt erreichbar. Ein neuer Versuch ist auf einer getrennten Kopie des
Stands vor dem Prüfstart möglich.

## Zweites Ziel prüfen

Bei mindestens zwei geplanten Systemen zeigt **F5** nach der ersten
Freigabe die FAT-Variante und den vollständigen LBA-Bereich des zweiten
Eintrags. Das gilt auch beim erneuten Aufruf nach einem Kaltstart.
Die Sicherungsplatte bleibt getrennt.

1. Die Reihenfolge kontrollieren. Bei P3 → P1 → P2 ist P3 freigegeben.
   **N** prüft P1. P2 bleibt für den dritten Schritt vorgemerkt.
2. **N** liest die letzten 32 Sektoren des zweiten Ziels zuerst und dann
   den Rest ab Partitionsanfang. **Esc** bricht ab. Ein belegter Sektor
   stoppt die Prüfung und seine LBA erscheint auf dem Bildschirm.
3. Vor und nach dem Durchlauf prüft die CD den Plan und die Startdaten
   des ersten Systems erneut. Stimmen sie weiterhin überein und ist
   das zweite Ziel leer, zeigt die CD die vorgeschlagenen Änderungen
   an der Partitionstabelle. **Esc** beendet die Vorschau.

Die Prüfung schreibt nichts. Das erste System bleibt aktiv. Das zweite
Ziel bleibt verborgen und wird weder formatiert noch gestartet. Beim
nächsten Aufruf ist eine neue Prüfung erforderlich.

## Auf das zweite Ziel umschalten

**Nur für eine entbehrliche Testkopie vor dem Einbau mit F6.** Nach dem
Wechsel ist die leere zweite Partition aktiv. Zur Vorbereitung mit **F4**
die VM erneut von der Installations-CD starten. Kein Festplattenstart.
Für einen Test des ersten Systems über **F6** die Kopie von vor dem
Wechsel verwenden.

1. Die ausgeschaltete VM mit der freigegebenen ersten Installation
   vollständig kopieren. Die separate Sicherungsplatte bleibt getrennt.
   Die Original-MBR-Datei allein enthält weder das System noch die Freigabe.
2. Von der Installations-CD starten und **F7** wählen. Die CD prüft das
   erste System, L2 und die Partitionstabellen. Die Anzeige nennt Quelle,
   Ziel, Protokollsektor und die noch ausstehenden Änderungen am MBR.
   Bei P3 → P1 → P2 wird P3 inaktiv und verborgen, P1 sichtbar und aktiv.
   P2 und die logischen Laufwerke bleiben unverändert.
3. Platten-ID eingeben, mit **Enter** prüfen und separat mit **J** bestätigen.
   **Esc** bricht bis zum Schreiben ab. Auch nach einer Vorschau mit **N**
   prüft die CD den gesamten zweiten Bereich erneut auf leere Sektoren.
4. Die CD schreibt und prüft zuerst das Protokoll auf L2 und danach den MBR.
   Erst nach der Erfolgsmeldung mit **Esc** beenden. Die erste Freigabe
   bleibt erhalten. Der Wechsel formatiert keine Partition.

**Nach Stromausfall oder Schreibfehler** die VM kalt von derselben CD
starten und **F7** wählen. Ein vollständiger Wechsel erscheint ohne
erneutes Schreiben. Bei einer eindeutig erkennbaren Unterbrechung
zeigt die CD die verbleibenden Änderungen. Die Fortsetzung erfordert
erneut Platten-ID, Bestätigung und vollständige Prüfung. Bei einer
Sperre die Platte unverändert lassen. **F8** ermöglicht eine lesende
Diagnose. Bei unklarem Zustand die vollständige externe Kopie verwenden.

## Zweites Ziel vorbereiten und übergeben

**Nur nach abgeschlossenem F7-Wechsel auf der entbehrlichen Testkopie.**
Die Sicherungsplatte bleibt getrennt. Das zweite Ziel ergibt sich aus der
gespeicherten Reihenfolge. Bei P3 → P1 → P2 ist es P1, auch wenn zwei
Einträge denselben Systemnamen haben.

1. Im **Startmenü der Installations-CD** die Taste **F4** wählen. Die CD
   vergleicht den Wechsel mit dem freigegebenen ersten System. Der Pfeil
   markiert das aktive zweite Ziel. Vor der Bestätigung Platten-ID,
   Partitionsnummer, FAT-Typ, Sektorbereich und Schreibziele kontrollieren.
2. Die acht Hexadezimalstellen der Platten-ID eingeben, **Enter** drücken
   und mit **J** bestätigen. **Esc** bricht bis zum Schreiben ab. Nach
   vollständiger Prüfung schreibt die CD zuerst den Vermerk auf L2,
   dann die FAT-Metadaten und zuletzt den primären Partitionsbootsektor.
   Das erste System bleibt verborgen und freigegeben. Der MBR bleibt gleich.
3. **Zweites Ziel vorbereitet** erlaubt eine Pause mit **Esc**. Die
   Übergabe erfordert **H**, erneut die Platten-ID, **Enter** und **J**.
   Nach einer neuen Vollprüfung ändert sich nur noch ein Sektor auf L2.
   Ein Neustart erfolgt von Hand.
4. Nach bestätigter Übergabe die VM ausschalten und vom passenden
   Originalmedium starten. Bei Bedarf eine passende Startdiskette mit
   CD-Treiber verwenden. **Am DOS-Prompt oder ersten Setup-Bildschirm
   anhalten. Noch nicht installieren.** Am DOS-Prompt die Seriennummer
   aus `VOL C:` mit der Anzeige der CD vergleichen und mit `DIR C:\` das
   leere Hauptverzeichnis prüfen. Bei Abweichungen sofort anhalten.
   Damit endet die Prüfung der Medienübergabe. Der folgende Test
   benötigt eine eigene Plattenkopie mit den Systemdateien auf dem zweiten Ziel.

**Nach einer Unterbrechung der Vorbereitung oder Übergabe** dieselbe CD
kalt starten und wieder **F4** wählen. Die CD zeigt nur die noch
ausstehenden Sektoren. Ein bereits fertiges Dateisystem wird nicht
erneut formatiert. Jede Fortsetzung erfordert die vollständige Prüfung
und eine neue Bestätigung. Bei unklaren Änderungen bleiben **F8** zur
Diagnose und die externe Plattenkopie. Einzelne Dateikopien von L2
enthalten das [Protokoll](InstallationState.md#preparing-the-second-target) nicht.

## Zweites System neu starten und freigeben

**Nur auf einer entbehrlichen Testkopie nach F7 und F4 → H.** Der Test
beginnt, wenn das externe Setup die Systemdateien kopiert hat und einen
Neustart verlangt. Die Sicherungsplatte bleibt getrennt. **F3** meint
den zweiten Eintrag im Plan. Bei P3 → P1 → P2 startet also P1.

Solange im neuen Windows-MBR noch Laufwerksnummer und Uhrzeit fehlen,
bietet **F3** nur den normalen Setup-Neustart an. Windows trägt die
Werte beim Start ein. Erst danach kann **V** erscheinen.

1. Dieselbe Installations-CD starten und **F3** wählen. Reihenfolge,
   Zielpartition, FAT-Typ und Startsektor prüfen. Nur bei MS-DOS auf
   FAT16 kann eine geänderte Seriennummer zur gesonderten Bestätigung
   erscheinen. Bei unerwarteten Werten mit **Esc** abbrechen.
2. Die acht Hexadezimalstellen der Platten-ID eingeben und **Enter**
   drücken. Beide Systeme werden erneut geprüft. Beim ersten Neustart
   schreibt RetroBoot einen Sektor auf L2 und startet den geprüften
   Partitionsbootsektor. Bei weiteren Setup-Neustarts diesen Schritt
   über **F3** wiederholen. RetroBoot schreibt dabei nichts.
3. Erst nach Abschluss von Setup wieder **F3** und dann **V** wählen.
   Den Prüfcode außerhalb der VM notieren. Die Platten-ID und **Enter**
   bestätigen den einmaligen Prüfstart. Sein Eintrag wird vor dem Start
   gespeichert. Ein vollständiger Eintrag sperrt jeden weiteren Start
   über **F3**, auch nach einer Unterbrechung.
4. Nur nach beobachtetem DOS-Prompt oder Windows-Desktop des zweiten
   Systems die VM herunterfahren, die CD kalt starten und mit **F3**
   zurückkehren. Prüfcode eingeben, **Enter** drücken und die Freigabe
   mit **J** bestätigen. **Esc** lässt die Freigabe offen.

Nach einer Unterbrechung zeigt **F3** den nächsten zulässigen Schritt.
Ein unvollständiger Prüfeintrag erlaubt nur **V** oder **Esc**. Bei
unklarem Start, verlorenem Code oder Widersprüchen bleibt die externe
Plattenkopie zur Wiederherstellung. **F8** dient der Diagnose.

Nach der Freigabe prüft **F3** beide Systeme nur lesend. Die erste
Freigabe bleibt unverändert.

## Drittes Ziel prüfen

**Vor dem Einbau des Festplattenmenüs mit F2.** Bei drei Einträgen
zeigt **F3** nach der zweiten Freigabe auch den FAT-Typ und den ersten
und letzten Sektor des dritten Ziels an. Die Auswahl erscheint auch
nach einem Kaltstart mit derselben Installations-CD.

1. Reihenfolge und Partitionsnummer prüfen. Bei P3 → P1 → P2 steht
   Windows 98 SE auf P3, MS-DOS auf P1 und Windows 95 OSR2 ist auf P2
   geplant. P1 bleibt aktiv.
2. **N** prüft beide Systeme und die gespeicherten Freigaben, liest die
   letzten 32 Sektoren von P2 und danach den Rest ab dem Anfang von P2.
   **Esc** bricht die Prüfung ab.
3. Sind alle Sektoren leer, prüft RetroBoot beide Systeme und den
   Installationsverlauf erneut. Die Vorschau zeigt die vier MBR-Bytes,
   die sich beim Wechsel ändern würden. **Esc** beendet die Vorschau.

Die Prüfung schreibt nichts. Sie erteilt keine Freigabe für einen
Partitionswechsel oder eine Formatierung. Bei nur zwei Einträgen
endet die Prüfung beider Systeme mit der Anzeige der Freigabe.

## Auf das dritte Ziel umschalten

**Nur auf einer entbehrlichen Testkopie nach der zweiten Freigabe und vor
F2.** Bei ausgeschalteter VM die vollständige Platte extern sichern.
Für den Test des Zweiermenüs mit F2 eine eigene Kopie dieses Stands
behalten. Nur die Zielplatte am ersten IDE-Master anschließen.

1. Von der passenden Installations-CD starten und **F1** wählen.
   Bei P3 → P1 → P2 zeigt die Prüfung den Wechsel von P1 nach P2.
   Die Ziffer 3 bei F1 bezeichnet die dritte Position im Plan.
2. Beide Partitionen und die ausstehenden Änderungen prüfen. Die acht
   Hexadezimalstellen der Platten-ID ohne Präfix eingeben, **Enter** drücken und
   mit **J** bestätigen. **Esc** bricht vor dem Schreiben ab.
3. Die CD prüft beide Freigaben, beide Systeme und das gesamte dritte
   Ziel erneut. Zuerst schreibt sie das Protokoll auf L2. Erst nach
   erfolgreichem Nachlesen wechselt der MBR auf das dritte Ziel.
4. Bei einer Unterbrechung erneut von derselben CD starten und **F1**
   wählen. Ein erkannter Teilstand erfordert eine neue Bestätigung.
   Ein vollständiger Wechsel wird nur geprüft. Bei einer Sperre die
   Platte unverändert lassen und mit **F8** untersuchen.

Die dritte Partition ist aktiv und noch leer. Kein Festplattenstart.
**F4** gehört ausschließlich zum zweiten Ziel. Für **F2** bleibt die
separate Kopie vor dem ersten F1-Schreibzugriff.

## Drittes Ziel vorbereiten und übergeben

1. Nach dem vollständigen Wechsel mit **F1** dieselbe CD starten und
   **F9** wählen. Nur die Zielplatte bleibt angeschlossen. Bei der Folge
   P3 → P1 → P2 steht der Pfeil jetzt vor **P2**. Platten-ID, Bereich,
   FAT-Typ und sämtliche Schreibziele kontrollieren.
2. Acht Hexadezimalstellen der Platten-ID ohne Präfix eingeben, **Enter**
   drücken und mit **J** bestätigen. Die CD prüft die beiden früheren
   Installationen und das ganze dritte Ziel. Sie schreibt zuerst den
   Vermerk auf L2 und zuletzt den primären Partitionsbootsektor.
3. Nach erfolgreicher Vorbereitung mit **Esc** pausieren oder mit **H**
   die Übergabe prüfen. Erneut Platten-ID, **Enter** und **J** bestätigen.
   Nach einer weiteren Vollprüfung ändert sich nur ein Sektor auf L2.
4. Die VM ausschalten und vom passenden externen Medium starten. Vor
   der Installation mit `VOL C:` die angezeigte Seriennummer abgleichen
   und mit `DIR C:\` das leere Hauptverzeichnis prüfen. Bei Abweichungen
   anhalten. Die Prüfung der Übergabe endet hier.

Bei einer Unterbrechung vor dem externen Start erneut **F9** wählen.
Nur ausstehende Sektoren erscheinen zur Bestätigung. Nach vollständiger
Übergabe bleibt die Prüfung des leeren Ziels schreibgeschützt. Sobald das
externe Setup Dateien installiert hat, ist für Neustarts **F10** zuständig.

## Drittes System neu starten und freigeben

**Nur auf einer entbehrlichen Testkopie nach F9 und H.** Voraussetzung
sind die Bootdateien auf dem dritten Ziel und die erste Neustartaufforderung
des externen Setups. Die Sicherungsplatte bleibt getrennt.

Wie bei **F3** bleibt **V** gesperrt, solange Windows Laufwerksnummer
und Uhrzeit noch nicht in seinen neuen MBR eingetragen hat.

1. Von derselben CD starten und **F10** wählen. Alle drei Einträge und
   den Bootsektor des dritten Ziels prüfen. Eine geänderte Seriennummer
   kann nur bei MS-DOS auf FAT16 gesondert bestätigt werden.
2. Platten-ID eingeben und **Enter** drücken. Nur der erste Setup-Neustart
   erhält einen eigenen Eintrag auf L2. Für weitere Neustarts **F10**
   wiederholen. RetroBoot schreibt dabei nichts.
3. Nach Abschluss von Setup mit **F10** und **V** den einmaligen Prüfstart
   wählen. Prüfcode außerhalb der VM notieren. Platten-ID und **Enter**
   bestätigen. Ein vollständiger Prüfeintrag sperrt auch bei einem
   Stromausfall vor dem eigentlichen Start jede weitere Startübergabe.
4. Erst nach beobachtetem DOS-Prompt oder Windows-Desktop des dritten
   Systems herunterfahren, die CD kalt starten und mit **F10** zurückkehren.
   Prüfcode eingeben, **Enter** drücken und mit **J** bestätigen.
   **Esc** lässt die Freigabe offen.

Bei einem unvollständigen Prüfeintrag erlaubt **F10** nur **V** oder
**Esc**. Bei unklarem Start oder fehlendem Code die externe Plattenkopie
verwenden. Nach der dritten Freigabe prüft **F10** alle drei Systeme nur
lesend. Der Einbau des Festplattenmenüs ist ein eigener Schritt.

## Warnung bei einem geänderten System

Die Festplattenmenüs für ein bis drei Systeme prüfen auch ausgeblendete
Installationen. Bei einer bestätigten Abweichung zeigt die
[Warnung](InstallerChanges.md#automatic-hdd-warning) den bisher freigegebenen
Namen, die Partition, die ID und die Revision. Ein **!** markiert veränderte
Werte. Ein Strich steht für fehlende Prüfdaten. Das aktuelle Betriebssystem
bleibt unbekannt.

**Tab** wechselt zwischen betroffenen Einträgen. **Esc** beendet die Prüfung.
Der Start bleibt gesperrt. Die Anzeige schreibt nichts auf die Platte.
Bei unklarer Zuordnung bleibt die ursprüngliche Fehlermeldung bestehen.
Die Warnung setzt ein mit dieser Version installiertes Festplattenmenü voraus.

## Festplattenmenü für drei Systeme

1. Nach der dritten Freigabe die VM ausschalten und eine vollständige
   externe Sektorkopie sichern. Nur die entbehrliche Zielplatte am ersten
   IDE-Master und die passende Installations-CD anschließen.
2. Von der CD starten und die **Ziffer 3** wählen. Die Reihenfolge,
   Partitionsnummern und Startsektoren aller drei Systeme prüfen.
   Platten-ID eingeben, **Enter** drücken und mit **J** bestätigen.
   RetroBoot sichert den MBR, richtet Startdateien und Journal auf L2 ein
   und schreibt zuletzt den Startcode in LBA 0. Bei unterbrochenem Einbau
   dieselbe CD in derselben Sprache erneut mit **3** starten.
3. CD entfernen und von der Festplatte kalt starten. Die dritte
   Installation ist zunächst aktiv. **1**, **2** und **3** wählen nach
   Installationsreihenfolge. Bei P3 → P1 → P2 steht **2** also für P1.
   Auch bei gleichen Namen unterscheiden Partitionsnummer und Startsektor
   die Einträge.
4. **Enter** startet das aktive System ohne Schreibzugriff durch RetroBoot.
   Bei einem Wechsel verlangt das Menü zusätzlich **J**. **Esc** hält an.

Nach einem unterbrochenen Wechsel erneut von Festplatte starten. Nur das
im Journal bestätigte Ziel kann mit **J** übernommen werden. Ist es bereits
aktiv, fehlt nur der Journalabschluss. Bei widersprüchlichen Daten bleibt
der Start gesperrt. Die Platte unverändert lassen und die externe Kopie
für die Wiederherstellung verwenden. Die CD-Taste **3** setzt ein benutztes
Wechseljournal nicht zurück.

Auch nach einem Wechsel zurück zum dritten System kann die CD melden,
dass L2 vom Einbauplan abweicht. Die Installationsprüfung erwartet das
leere Journal vom Zeitpunkt des Einbaus. Das Festplattenmenü prüft
dagegen die tatsächliche Wechselfolge. Für den normalen Start nach einem
Wechsel ist die Festplatte zuständig. Bei unerwarteten Abweichungen die
Plattenkopie aufbewahren und die Ursache prüfen.

## Gemeinsames Festplattenmenü

**Nur für eine entbehrliche Testkopie nach der zweiten Freigabe.**
Vor dem Einbau eine vollständige externe Kopie anlegen. Nur die
Zielplatte am ersten IDE-Master und die passende Installations-CD
anschließen. **F6** bleibt der separate Weg für eine Kopie vor F7.

1. Im CD-Menü **F2** wählen. Beide Positionen, Partitionen,
   Systemnamen, FAT-Typen und Startsektoren prüfen. Bei zwei gleichen
   Namen unterscheiden die Position und die Partitionsnummer die Ziele.
2. Platten-ID eingeben, mit **Enter** prüfen und mit **J** bestätigen.
   RetroBoot sichert den aktuellen MBR auf L2 und prüft die Startdateien.
   Erst danach ersetzt es die ersten 440 Bytes in LBA 0. Bei einem
   unterbrochenen Einbau dieselbe CD und Sprache erneut mit **F2** starten.
3. CD entfernen und die VM kalt starten. Das aktive System ist markiert.
   **Enter** startet es ohne Schreibzugriff durch RetroBoot. **1** und
   **2** wählen nach Installationsreihenfolge. Eine geplante dritte
   Position bleibt gesperrt. Es gibt keinen automatischen Start.
4. Zum Wechsel die andere Position wählen. **Enter** zeigt die Auswahl
   zur Prüfung. **J** bestätigt den Wechsel und startet das gewählte System
   nach der Lesekontrolle. Nur die Aktiv- und Typbytes der beiden
   Partitionen ändern sich. **Esc** hält ohne weitere Schreibzugriffe an.

Nach einem unterbrochenen Wechsel erneut von der Festplatte starten.
Bei einer erkannten Teiländerung ist nur der Abschluss in derselben
Richtung mit einer neuen Bestätigung möglich. Bei einer Sperre die
Platte unverändert lassen. **F8** auf der CD dient der Diagnose.
Die externe Kopie bleibt für die Wiederherstellung erforderlich.

## Festplattenstart und MBR-Reparatur

**Nur für die vorbereiteten Testfälle.** Beim Test mit MS-DOS 6.22 auf P1
war der MBR-Startcode vor **F6** leer. Neben leerem Code und den beiden
Testprogrammen erkennt **F6** den gemeinsamen Startcode von Windows 95 RTM
und OSR1 auf FAT16. Auf FAT32 erkennt es den Startcode von Windows 95 B
sowie den gemeinsamen Startcode von Windows 98 FE, SE und Windows Me.
Die Auswahl im Assistenten legt das Profil fest. Startcode und FAT-Typ müssen zum eingebauten Profil
des ersten freigegebenen Ziels passen. Die CD prüft den festen
Code, die Laufwerksnummer und die Uhrzeit getrennt. Bei
unbekanntem Code oder fehlender bzw. ungültiger Kennzeichnung bleibt
der Einbau auch nach einem erfolgreichen Prüfstart gesperrt.

1. Vor dem Einbau eine separate Kopie der ausgeschalteten VM aufbewahren.
   Nur die freigegebene Zielplatte am ersten IDE-Anschluss belassen.
   Von der CD starten und **F6** wählen. Das erste Ziel, die Platten-ID,
   die ausstehenden L2-Sektoren und die beiden CRC32-Werte des MBR-Codes
   prüfen. Bei unklarer Zuordnung mit **Esc** abbrechen.
2. Die acht gelben Stellen der Platten-ID ohne `0x` eingeben. **Enter**
   öffnet die Rückfrage. Erst **J** auf der deutschen oder **Y** auf der
   englischen CD bestätigt die angezeigten Änderungen.
3. RetroBoot sichert den bisherigen MBR auf L2 und legt die Startdateien
   neben den vier vorhandenen Datensätzen an. Nach dem Rücklesen wird
   zuletzt der MBR umgestellt. Die Bytes 440 bis 511 bleiben unverändert.
   Dazu gehören die Plattenkennung, die Partitionstabelle und die Signatur.
4. Nach der Erfolgsmeldung mit **Esc** beenden, ausschalten und die CD
   entfernen. Beim Start von Festplatte wartet das Menü auf **Enter** für
   das hervorgehobene erste System. **Esc** hält an. Die anderen Einträge
   bleiben geplant. Erst das gestartete Gastsystem kann schreiben.

Zur Kontrolle oder nach einem Abbruch dieselbe ISO in derselben Sprache
erneut mit **F6** starten. Ein vollständiger Einbau bleibt unverändert.
Sind die ersten Schritte vollständig gespeichert, zeigt die CD die noch
fehlenden Schreibvorgänge zur erneuten Bestätigung an. Bei einer Sperre
die Platte unverändert lassen. **F8** öffnet die unabhängige Diagnose.

Nach einem Wechsel zurück zum gesicherten Windows-MBR muss dieser
einschließlich der Uhrzeit exakt zur Sicherung in `RBSTART.BIN` auf L2
passen. Auch bei einer anderen gültigen Uhrzeit bleibt die Reparatur
gesperrt. In diesem Fall die Ursache über **F8** prüfen.

Bei passendem Windows-MBR oder bekanntem Testcode bietet **F6** nach
Prüfung von L2 und System nur die Reparatur von LBA 0 an. Sie benötigt
wieder Platten-ID, **Enter** und **J**. Die Kopie auf L2 dient zum Vergleich.
Sie ersetzt keine externe Sicherung. Ein beschädigter Datensatz oder eine
geänderte Partitionstabelle sperrt die Reparatur.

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
**F** prepares the first target. **H** records the handoff to original
media after a cold boot with the backup detached. Each operation requires
separate confirmation. At the CD menu **Enter** opens the wizard,
**F5** offers [Setup restarts](#controlled-setup-restart) and
[verification](#verification-boot-and-approval). After approval **N**
[checks the second target](#check-the-second-target). **F6** checks
[HDD startup and MBR repair](#hdd-startup-and-mbr-repair).
**F7** [switches to the second target](#switch-to-the-second-target).
Then **F4** [prepares the second target](#prepare-and-hand-off-the-second-target).
**F3** handles [restarts and approval of the second system](#restart-and-approve-the-second-system).
After approval **N** [checks the third target](#check-the-third-target) read-only.
**F1** [switches to the third target](#switch-to-the-third-target).
**F9** [prepares the third target](#prepare-and-hand-off-the-third-target).
**F10** handles [restarts and approval of the third system](#restart-and-approve-the-third-system).
The **3** key installs the [three-system HDD menu](#three-system-hdd-menu).
On a separate copy **F2** installs the [two-system HDD menu](#two-system-hdd-menu).
**R** [rescans approved installations](#rescan-installed-systems) without writing.
**F8** starts [RetroBoot Rescue](#independent-rescue-boot). The menu waits indefinitely.
**0** starts nothing. The disk pairs from #140 through #145 remain
compatible. With the VM off, replacing only the ISO preserves the current state.
The earlier #137 and #139 disks have different identities and lack the state
files. Keep the test pair separate from real data.

**Before the first boot**, keep `RetroBoot-Original.mbr` separately.
It contains all 512 bytes of the pristine test disk's LBA 0. Packaging
checks it against both VDIs. It belongs to this initial disk layout.
Restoring it after preparation would also restore the old partition table.

The [VirtualBox walkthrough in ten screenshots](Installer-VirtualBox.md) puts
Windows 95 OSR2 on P2 first. The example below puts DOS first. Both use the
same partitions for each system.

1. Power off the BIOS test VM, disable EFI and attach only the test media
   listed below. Boot the optical drive first. The wizard needs no floppy
   drive or installed OS. Leave both VDIs attached through preparation.

   | IDE position | Preview with **R**, handoff with **H** or **F1–F7**, **F9**, **F10**, **3** | Through **F** |
   | --- | --- | --- |
   | Primary master (0, 0) | `RetroBoot-Setup.vdi` | `RetroBoot-Setup.vdi` |
   | Secondary master (1, 0) | `English/RetroBoot.iso` | `RetroBoot-Backup.vdi` |
   | Secondary slave (1, 1) | Free | `English/RetroBoot.iso` |

2. Press **Enter** at the CD menu. Choose a primary with **1**–**3**,
   then choose **1** for MS-DOS 6.22,
   **2** for Windows 95 OSR2, **3** for Windows 98 SE, **4** for
   Windows 98 first edition, **5** for Windows 95 RTM, **6** for
   Windows 95 A (OSR1) or **7** for Windows Me.
   **1, 5** assigns RTM and **1, 6** assigns OSR1 to P1, the only FAT16
   primary on this disk.
   To start with FE alone on P3, select
   **3, 4** on a fresh disk. **3, 7** selects Windows Me on P3.
   The supplied Me profile accepts FAT32. P2 also passes planning,
   with the original German CD tested on P3 only. The
   [German screenshot](images/RetroBoot-Setup.png) shows the result of
   **1, 1**, **2, 2**, **3, 3**. DOS needs P1's FAT16 layout.
   Any Windows profile can occupy any compatible system slot, including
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

**S** displays the 64-bit installation ID and revision beside each target.
Reordering preserves both values. Changing a profile on a retained target
advances only that revision. Saving a removal and adding the entry again
allocates a fresh ID at revision 1. Confirmation still uses the eight
digits of the disk ID. Earlier drafts and plans remain readable. The first
changed draft requires the new ISO for subsequent sessions.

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

## Prepare the first target

1. **F** opens a review on the plan summary immediately after **P** or
   after a cold CD boot. The first entry in the saved sequence determines
   the target, including P2 in the [Windows example](Installer-VirtualBox.md).
2. The review shows the OS, partition and FAT range, the state sectors on
   L2 and the remaining partition-table byte changes. **Esc** returns to
   the summary without writing.
3. Type the eight yellow disk ID digits and press **Enter**. A fresh check
   covers the entire first partition on both disks. Allow several minutes.
   **Esc** cancels while the key is shown.
4. The CD records a recovery hold on L2, creates an empty filesystem, hides
   L1 and L3 and leaves L2 hidden. Only the first target is active and
   visible. The CD verifies every write before recording `prepared`.
5. Exit with **Esc** and power off. On a cold boot with the same disks
   either language CD verifies the metadata and tables and identifies
   the first entry as **Prepared and isolated**. All others stay planned.

| First target | Filesystem | FAT sectors written | Table writes |
| --- | --- | ---: | --- |
| P1 | FAT16 | 3 | L1 and L3 |
| P2 or P3 | FAT32 | 8 | L1, L3 and MBR |

Two additional writes update the state on L2. The P1 case leaves the MBR
unchanged. The comparison disk is read-only throughout. This is a safe
stopping point without any original media.

### After interrupted preparation

Boot the new CD with both disks. A complete recovery hold and an unbroken
sequence of matching sectors produce **Preparation interrupted**. **F**
reviews the remaining changes. Continuation requires fresh confirmation
and another complete check. Previously verified sectors are skipped.
A torn record, foreign data or an unexpected write order blocks the
operation. Retain the affected disk for diagnosis and use a fresh copy for
another test. The CD never repairs or rolls back a sector automatically.

## Independent rescue boot

Check the rescue path in the intended VM before starting an external Setup.
The CD loads the rescue program and verifies its CRC32 before displaying the
menu. A cold boot with **F8** establishes that the program runs on this VM.
The test leaves no flag on the hard disk.

1. Boot `English/RetroBoot.iso`. Press **F8** at the CD menu. **RetroBoot
   Rescue** shows **Read only** and **No hard-disk access yet**. This also
   works in a BIOS VM without hard disks. The BIOS presents the CD boot
   image as floppy A:.
2. The optional **F4** file check reports **No RBBACKUP.RBB file found**.
   The installer CD contains no disk-specific backup. **Esc** returns
   to the diagnostic screen.
3. In Rescue, **Enter** reads the partition tables on the first hard disk
   (`0x80`). Without a disk the expected result is **No hard disk reported
   by the BIOS**. A plausible layout establishes neither HDD bootability
   nor installation success.
4. Power off. For the wizard, boot the CD again and choose **Enter**.
   A recorded handoff remains unchanged.

On `RB RESCUE LOAD ERROR`, stop and check the ISO. Failure to load Rescue
prevents the menu from appearing. If loading fails after **Enter**,
**F1–F7**, **F9**, **F10**, **3** or **R**, **F8** remains available on the next CD boot. The diagnostic
cannot repair sectors or start an OS.

## Rescan installed systems

Once the HDD menu has been installed, a manual comparison is available
even when foreign MBR code bypasses RetroBoot or no warning appears.

1. Attach only the matching test disk at IDE (0, 0). Boot the installer
   CD at IDE (1, 0) with the matching build, language, layout and catalog.
2. Press **R in the CD boot menu**. During inspection **Esc** discards the
   current comparison. An uncertain mapping or interrupted partition switch
   leaves the entry list empty.
3. **Tab** cycles through approved entries, including hidden and unchanged
   systems. MBR code has a separate result. The name, ID and revision refer
   to the approval. **!** marks differing values. A dash in the file column
   means that file evidence was unavailable. Even a match cannot establish
   which Windows version is present.
4. **R** reads the disk again. L2 stores no earlier L1 or L3 boot sector
   fingerprints, so these two drives use the first complete scan of the
   session for comparison. **Esc** on a result or error page exits. No
   option starts a system, repairs a sector or updates an approval.

Inside the planning wizard **R** checks the installation plan. Boot the CD
again to select the rescan from its opening menu.

## Handoff to original media

1. At **Prepared and isolated**, exit with **Esc** and power off completely.
   Detach `RetroBoot-Backup.vdi` from the VM. **Keep the file.** Leave
   `RetroBoot-Setup.vdi` at IDE (0, 0) as the only hard disk. Move the
   optical drive with the RetroBoot CD from IDE (1, 1) to the free (1, 0).
2. Boot the **RetroBoot CD** again and press **Enter**. **H** is available only for the fully
   prepared first target. Review the system, partition and proposed L2
   write. **Esc** returns to the summary without a write.
3. Enter the eight yellow disk ID digits and press **Enter**. **Esc**
   cancels the full check while shown. On success the wizard replaces
   only `RBSTATE.A` at LBA `0x00AFC3F1` (512 bytes, generation 3 to 5).
   The first entry reaches `media_handoff`. Later entries stay planned.
   There is no automatic restart.
4. At **Handoff recorded**, note the volume serial for `C:`. Exit with
   **Esc** and power off. Verify the [rescue boot](#independent-rescue-boot)
   with the same single disk. The next wizard boot remains read-only.
5. For an external boot, replace the RetroBoot CD with the matching original
   boot medium while powered off. Leave the backup detached. A nonbootable
   CD requires a matching original startup floppy with a CD driver. Boot
   from the external medium.

**Stop at the DOS prompt or first Setup screen.** At a prompt, compare
the serial reported by `VOL C:` and check the empty root with `DIR C:\`.
On P2, for example, `5272-42F5` corresponds to `0x527242F5`. Decline
partitioning and formatting. This completes the handoff check.
The [separate MS-DOS 6.22 test on P1](https://github.com/ixylon88/RetroBoot/blob/historical/docs/InstallerDos622.md)
documents the subsequent installation on a disposable copy.

**German Windows 95 RTM OEM CD on P1.** The tested CD required a
separate startup floppy with CD support. In the [P1 test](https://github.com/ixylon88/RetroBoot/blob/historical/docs/InstallerWin95RTM.md)
`VER` reported `4.00.950` before Setup. The empty FAT16 volume
retained its serial. A changed serial blocks **F5** for RTM.
Adoption of a new serial applies only to the DOS profile.

**German Windows 95 A CD on P1 (OSR1).** The [`GER_CDFULL` CD](https://github.com/ixylon88/RetroBoot/blob/historical/docs/InstallerWin95A.md)
also required a startup floppy with CD support. `VER` reported `4.00.950`
for both editions. Check the medium and the **1**, **6** profile selection
before running `SETUP` in `D:\WIN95`.

**German Windows 98 CDs on P3 (FE and SE).** Select CD boot in the first menu
and computer startup with CD-ROM support in the second. In the test,
**2 → 2** reached the command prompt. The direct Setup option reported
foreign operating system files and selected **Delete files** even
on the empty volume. Cancel that prompt with **F3**. Check the volume
serial and empty root with `DIR C:\` before installation. Stop on
any mismatch. For both [first edition](https://github.com/ixylon88/RetroBoot/blob/historical/docs/InstallerWin98FE.md)
and [Second Edition](https://github.com/ixylon88/RetroBoot/blob/historical/docs/InstallerWin98SE.md)
the CD was `D:`. Running `SETUP /IE` from `D:\WIN98` started ScanDisk
and graphical Setup.

**German Windows Me CD on P3.** In the [CD 1 test](https://github.com/ixylon88/RetroBoot/blob/historical/docs/InstallerWinME.md),
**2 → 1** also opened a deletion prompt. Pressing **F3** twice returned
to `D:\WIN9X`. Check the expected serial and empty root with `DIR C:\`.
Stop on any mismatch. From the CD directory, verify `DIR SETUP.EXE`
before running `SETUP /IE`. The Me disc can be reinserted after each
F5 handoff.

If a write is uncertain, reboot the RetroBoot CD with only the target.
An intact prepared state offers **H** again. A complete handoff stays
visible. Inconsistent records block the operation. The marker establishes
neither an external boot nor an installation result.

## Controlled Setup restart

**Changed FAT16 serial after DOS Setup.** On the first restart after
**H** the volume serial can differ from the prepared value. In that case
**F5** shows both values, the planned system and the target partition.
The [P1 measurements](https://github.com/ixylon88/RetroBoot/blob/historical/docs/InstallerDos622.md)
document an example. No serial reset or reformat is necessary.

**F5** handles a hard disk boot requested by an external Setup. Automated
tests use disposable disks with system files already in place. The empty
target immediately after **H** remains blocked. The CD cannot detect a
restart request on its own.

1. Leave the target at IDE (0, 0) as the only hard disk. Boot the
   RetroBoot CD at IDE (1, 0) and press **F5** at the menu. Leave the
   backup detached. There is no timeout.
2. Check the first system and partition in the displayed order, the FAT
   type and the boot sector address. **Esc** cancels without a write.
   If the FAT16 serial changed, check both values first. Press **Y**
   only after the intended DOS Setup on this exact target. If uncertain,
   cancel with **Esc** and preserve the copy. **Y** alone writes nothing.
   Only when Setup requests a restart, enter the eight yellow **disk ID**
   digits and press **Enter**.
3. RetroBoot checks the disk again. The first confirmed attempt replaces
   only `RBSTATE.B` on L2 at LBA `0x00AFC3F5` (512 bytes, generation 4
   to 6) and checks the result. The first entry reaches `setup_in_progress`.
   All later entries remain planned.
4. RetroBoot transfers control directly to the checked partition boot
   sector. The guest can now write to disk. Each further requested restart
   requires **F5**, the disk ID and **Enter** again. RetroBoot makes no
   further writes.

**Windows 98 FE, SE and Windows Me.** After the final checks, **F5** asks the BIOS
to release the CD's emulated 1.44 MB floppy on `A:` when supported.
This also applies to the trial. The CD stays in the drive. If needed,
switch to the original disc after control passes to Windows.

**Windows 98 FE under QEMU.** If the third boot stops with a Windows
protection error in `NDIS`, withhold approval. The
[first edition test](https://github.com/ixylon88/RetroBoot/blob/historical/docs/InstallerWin98FE.md)
reproduced the error when starting directly from the Windows MBR.
With `-icount shift=3,align=off,sleep=on`, TCG reached the logon
dialog on a fresh copy of the same disk.

Setup may have replaced the MBR bootstrap. **F5** skips that code and
leaves it intact. The disk ID, isolated partition view and prepared volume
layout must remain intact. Only DOS profiles on FAT16 can adopt a new
nonzero serial once. After adoption, each restart requires the confirmed
serial, boot sector and three boot files to match the record on L2. Windows
profiles still require the prepared serial. Checks cover the boot sector,
the relevant FAT links and the files `IO.SYS`, `MSDOS.SYS` and `COMMAND.COM`.
They cannot authenticate these files or establish Setup completion.

After an uncertain write, power off and check again with **F5**. If
blocked, preserve the disk. **F8** remains available for diagnosis on
the next CD boot. No retry, approval or next target preparation is automatic.

## Verification boot and approval

This procedure covers a completed installation on a disposable test copy
after a confirmed Setup restart. Use **V** only after Setup finishes.
For further Setup restarts, continue with the
[ordinary F5 procedure](#controlled-setup-restart).

1. Retain a copy of the powered-off VM from before the trial. Keep only
   the target disk attached. Boot the CD, press **F5** and check the first
   system and partition. Press **V** with an empty input field.
2. **Record the eight-digit trial code in the test log.** It will no longer
   be displayed on return. Enter the yellow disk ID digits and press
   **Enter**. **Esc** cancels without a write before confirmation.
3. RetroBoot checks the target again, records `verification_required` in
   `RBSTATE.A` on L2 and reads it back before transferring control to the
   checked partition sector. The trial is consumed even if power fails
   before the jump.
4. Record whether the **intended system** reached its DOS prompt or Windows
   desktop. Only after a successful boot, shut down cleanly and boot the
   RetroBoot CD again. **F5** now opens the approval review. Either CD
   language works.
5. Enter the recorded trial code without `0x`. **Enter** shows the final
   question. Only **Y** on the English CD or **J** on the German CD confirms
   success. **Esc** leaves approval pending. The code alone cannot establish
   a successful OS boot.

Approval updates the older configuration copy on L2 first. After fresh
checks the first entry in `RBSTATE.B` reaches `ready` with its boot sector
checksum. If interrupted between writes, approval still requires the
code and confirmation. The CD shows only the outstanding write. After
completion, **F5** checks the result without further writes. Other entries
stay planned. There is no automatic boot.

**If the trial failed, the code was lost or the boot was ambiguous, press
Esc.** Preserve the disk for diagnosis. **F8** remains available. A fresh
attempt can use a separate copy of the pre-trial disk.

## Check the second target

For plans with at least two entries, **F5** shows the second entry's FAT
type and inclusive LBA range after first approval, including on a later
cold start. The backup disk stays disconnected.

1. Check the order. For P3 → P1 → P2, P3 is approved, **N** checks P1
   and P2 remains third.
2. **N** reads the last 32 sectors of the second target first, then the
   rest from the start of the partition. **Esc** cancels the scan.
   A nonzero sector stops the check and its LBA appears on screen.
3. The CD rechecks the plan and the first system's boot evidence before
   and after the scan. If both still match and the second target is empty,
   the CD lists the proposed partition table changes. **Esc** exits.

This check writes nothing. The first system stays active. The second target
stays hidden, with no formatting or boot. A later visit requires a fresh
check.

## Switch to the second target

**Only on a disposable copy before F6 deployment.** The switch makes the
empty second partition active. Boot the installer CD again for **F4**.
Keep HDD boot disabled. The copy from before the switch
remains suitable for a separate **F6** test of the first system.

1. With the VM off, keep a complete external copy after first approval.
   Leave the backup disk disconnected. The original MBR file alone cannot
   restore the first installation or its approval.
2. Boot the installer CD and select **F7**. The CD checks the first system,
   L2 and the partition tables. The review shows the source, destination,
   journal sector and remaining MBR changes. For P3 → P1 → P2, P3 becomes
   inactive and hidden, P1 visible and active. P2 and the logical drives
   stay unchanged.
3. Enter the disk ID, press **Enter** to review and confirm separately with
   **Y**. **Esc** cancels before writes begin. Even after an **N** preview,
   the CD checks the entire second partition again for nonzero sectors.
4. The CD writes and verifies the L2 journal first, then the MBR. After the
   success message, **Esc** exits. First approval remains intact. No partition
   is formatted.

**After a power cut or write error**, cold-boot the same CD and select
**F7**. A complete switch is reported without further writes. For a
recognized interruption the review shows the remaining changes. Resuming
requires the disk ID, confirmation and a complete scan again. If blocked,
leave the disk untouched. **F8** provides read-only diagnosis. For an
unrecognized state, recovery requires the full external copy.

## Prepare and hand off the second target

**Only after a completed F7 switch on a disposable disk copy.** Leave the
backup detached. Saved order determines the second target. P3 → P1 → P2
selects P1 even if two profiles have the same display name.

1. Select **F4** at the **installer CD menu**. The CD checks the switch
   against the approved first installation. The arrow marks the active
   second target. Check the disk ID, slot, FAT type, inclusive LBA range
   and remaining write addresses.
2. Type the eight disk ID digits, press **Enter** and confirm with **Y**.
   **Esc** cancels until writing starts. After the full check, the CD
   records the hold on L2, writes FAT metadata and publishes the primary
   partition boot sector last. The first system stays hidden and approved.
   The MBR remains unchanged.
3. At **Second target prepared**, **Esc** allows a pause. Handoff requires
   **H**, the disk ID again, **Enter** and **Y**. A fresh full check
   precedes a single L2 sector write. Restart is manual.
4. After the receipt appears, power off and boot the matching original
   medium. Use a matching startup floppy with a CD driver if necessary.
   **Stop at the DOS prompt or first Setup screen. Do not install yet.**
   At a DOS prompt, compare `VOL C:` with the displayed serial and check
   the empty root with `DIR C:\`. Stop on any mismatch. This completes the
   media handoff check. The next test requires a separate disk copy
   with the system files on the second target.

**After an interruption during preparation or handoff**, cold-boot the
same CD and select **F4** again. The review lists only outstanding sectors.
A complete filesystem is never formatted again. Each continuation requires
a new confirmation and full check. For uncertain changes, use **F8** for
diagnosis and keep the external disk copy. File-level copies of L2 omit
the [journal](InstallationState.md#preparing-the-second-target).

## Restart and approve the second system

**Disposable copy only, after F7 and F4 → H.** The test starts when
external Setup has copied the system files and requests a restart.
Keep the backup detached. **F3** selects the second entry in the
saved order. P3 → P1 → P2 therefore boots P1.

Until Windows fills in the drive number and clock in its new MBR,
**F3** offers only the ordinary Setup restart. Windows writes these
values at boot. Only then can **V** become available.

1. Boot the same installer CD and select **F3**. Check the order, slot,
   FAT type and boot sector address. Only MS-DOS on FAT16 can offer a
   separate confirmation of a changed serial. **Esc** cancels on any
   unexpected value.
2. Enter the eight disk ID digits and press **Enter**. Both systems are
   checked again. On the first restart RetroBoot records one sector on L2
   and boots the checked partition sector. Repeat with **F3** for later
   Setup restarts. RetroBoot makes no writes on those restarts.
3. Only after Setup finishes, select **F3** and then **V**. Record the
   trial code outside the VM. The disk ID and **Enter** confirm a single
   verification boot. The CD records the trial before transferring
   control. A complete trial record blocks another **F3** boot, even
   after interruption.
4. Only after the second system reaches the DOS prompt or Windows desktop,
   shut down, cold-boot the CD and select **F3**. Enter the trial code,
   press **Enter** and confirm approval with **Y**. **Esc** leaves
   approval pending.

After interruption, **F3** offers the next permitted step. A partial
trial record allows only **V** or **Esc**. If the boot result is uncertain,
the code is lost or the checks disagree, recovery requires the external
disk copy. **F8** provides read-only diagnosis.

After approval **F3** checks both systems read-only. The first approval
remains intact.

## Check the third target

**Before deploying the HDD menu with F2.** For a three-entry plan,
**F3** shows the FAT type and inclusive LBA range of the third entry
after the second approval. The same choice is available on a cold
return to **F3** on the installer CD.

1. Check the order and partition numbers. In P3 → P1 → P2, Windows 98 SE
   occupies P3, MS-DOS occupies P1 and Windows 95 OSR2 is planned on P2.
   P1 stays active.
2. **N** checks both systems and their approvals, reads the last 32
   sectors of P2 and then reads the rest from the start of P2.
   **Esc** cancels the scan.
3. If all sectors are empty, RetroBoot checks both systems and their
   history again. The preview shows the four MBR bytes that a switch
   would change. **Esc** exits the preview.

The check makes no writes and grants no permission to switch or format.
For a two-entry plan, the approval screen offers only **Esc**.

## Switch to the third target

**Disposable copy only, after the second approval and before F2.**
Save the entire disk externally with the VM off. Keep a separate copy
of this state for the F2 test. Attach only the target at the primary
IDE master.

1. Boot the matching installer CD and select **F1**. For P3 → P1 → P2
   the review shows P1 → P2. The 3 next to F1 means third in plan order.
2. Check both partitions and the remaining MBR changes. Enter the eight
   disk ID digits without the prefix, press **Enter** and confirm with
   **Y**. **Esc** cancels before writing.
3. The CD rechecks both approvals, both systems and the entire third
   target. It writes the L2 journal first and switches the MBR only
   after successful readback.
4. After an interruption, cold-boot the same CD and select **F1**.
   A recognized partial change requires fresh confirmation. A completed
   switch is verified without writing. If blocked, leave the disk
   unchanged and use **F8** for diagnosis.

The third primary is active and empty. Do not boot from
disk. **F4** prepares only the second target. The **F2** test needs the
separate copy saved before the first F1 write.

## Prepare and hand off the third target

1. After **F1** completes, boot the same CD and select **F9** with only
   the target disk attached. In P3 → P1 → P2 the arrow now points at
   **P2**. Check the disk ID, extent, FAT type and every write address.
2. Enter the eight hex digits of the disk ID without a prefix, press
   **Enter** and confirm with **Y**. The CD checks both earlier systems
   and the entire third target. It writes the L2 intent first and the
   primary volume boot sector last.
3. Pause with **Esc** or select **H** for the separate handoff review.
   Confirm with the disk ID, **Enter** and **Y** again. After another
   complete scan only one L2 sector changes.
4. Power off and boot the matching external medium. Before installation,
   compare the serial from `VOL C:` with the CD display and check the
   empty root with `DIR C:\`. Stop on any difference. This ends the
   handoff test.

After an interruption before external boot, return to **F9**. Only the
outstanding sectors appear for confirmation. A complete handoff allows
read-only verification of the empty volume. After external Setup has
installed files, use **F10** for restarts.

## Restart and approve the third system

**Disposable test copy only, after F9 and H.** External Setup must have
installed boot files on the third target and requested its first restart.
Keep the backup disk detached.

As with **F3**, **V** remains unavailable while the drive number and
clock in a new Windows MBR are still blank.

1. Boot the same CD and select **F10**. Review all three entries and the
   third volume boot sector. Only MS-DOS on FAT16 can offer separate
   acceptance of a changed serial.
2. Enter the disk ID and press **Enter**. Only the first Setup restart
   records a sector on L2. Repeat **F10** for further requested restarts.
   RetroBoot makes no writes on those boots.
3. Once Setup has finished, select **F10** and **V** for the one-time
   trial. Record the trial code outside the VM. Confirm with the disk ID
   and **Enter**. A complete trial record blocks further transfers even
   if power failed before the actual boot.
4. Only after observing the third system's DOS prompt or Windows desktop,
   shut down, cold-boot the CD and select **F10**. Enter the trial code,
   press **Enter** and confirm with **Y**. **Esc** leaves approval pending.

A partial trial record permits only **V** or **Esc** on return to **F10**.
If the boot result or code is unknown, use the external disk copy. After
the third approval, **F10** verifies all three systems without writing.
Deployment is a separate step.

## Warning after a system change

The HDD menus for one to three systems also check hidden installations.
On a confirmed discrepancy the [warning](InstallerChanges.md#automatic-hdd-warning)
shows the approved name, partition, ID and revision. An **!** marks changed
values. A dash indicates missing evidence. The current OS remains unknown.

**Tab** cycles through affected entries. **Esc** ends inspection. Startup
remains blocked. The warning writes nothing to disk. An uncertain mapping
retains the original error. The warning requires an HDD menu installed
from this version.

## Three-system HDD menu

1. After the third approval, power the VM off and save an external
   sector copy of the entire disk. Attach only the disposable target as
   primary IDE master and the matching installer CD.
2. Boot the CD and press the **digit 3**. Check the order, partition
   numbers and starting sectors of all three systems. Enter the disk
   ID, press **Enter** and confirm with **Y**. RetroBoot saves the MBR,
   installs boot files and a journal on L2 and writes the LBA 0 boot code
   last. For interrupted deployment, boot the same CD in the same language
   and press **3** again.
3. Remove the CD and cold-boot the HDD. The third installation starts
   active. **1**, **2** and **3** select by installation order. For
   P3 → P1 → P2, **2** selects P1. The partition number and starting
   sector distinguish entries even when their names match.
4. **Enter** boots the active system without any RetroBoot writes.
   Switching also requires **Y**. **Esc** halts.

After an interrupted switch, cold-boot the HDD. Only the recorded target
can be confirmed with **Y**. If it is already active, only the journal
needs completion. Inconsistent records block startup. Preserve the disk
and use the external copy for recovery. CD key **3** cannot reset a used
switch journal.

Even after switching back to the third entry, the CD can report that L2
differs from the planned release. Deployment checks for the original
empty journal. The HDD menu checks the actual switch history. Normal
startup after a switch uses the HDD. In case of an unexpected difference,
preserve the external copy and investigate.

## Two-system HDD menu

**Disposable test copy only, after the second approval.** Keep a full
external disk copy. Attach only the target at the primary IDE master
and the matching installer CD. **F6** remains a separate path on a
copy saved before F7.

1. Choose **F2** at the CD menu. Check both positions, partitions,
   names, FAT types and boot sector addresses. Position and partition
   distinguish two entries with the same name.
2. Enter the disk ID, press **Enter** for review and confirm with **Y**.
   RetroBoot saves the current MBR on L2 and verifies the boot files
   before replacing the first 440 bytes at LBA 0. After interrupted
   deployment, cold-boot the same CD and language and select **F2** again.
3. Remove the CD and cold-boot from disk. The active system starts
   selected. **Enter** boots it without a RetroBoot write. **1** and
   **2** select by installation order. A third planned entry remains
   unavailable. There is no timeout.
4. To switch, select the other entry. **Enter** opens a review. **Y**
   confirms the switch and boots the selected system after readback.
   Only the two active flags and partition type bytes change.
   **Esc** halts without further writes.

After an interrupted switch, boot from disk again. A recognized partial
change permits only completion in the same direction with fresh consent.
If blocked, preserve the disk. Use CD **F8** for diagnosis and retain the
external copy for recovery. See the [limits of recovery](InstallationState.md#deploying-two-approved-hdd-entries).

## HDD startup and MBR repair

**Disposable fixtures only.** The MS-DOS 6.22 installation on P1 had a
blank MBR bootstrap before **F6**. Alongside blank code and two project
test bootstraps, **F6** recognizes the shared Windows 95 RTM and OSR1
bootstrap on FAT16. On FAT32 it recognizes the Windows 95 B code and
the bootstrap shared by Windows 98 FE, SE and Windows Me. The wizard
selection determines the edition in the plan. The bootstrap and FAT type must match the first approved target's
built-in profile. The CD checks the fixed code, drive
number and clock separately. Unknown code or a missing or invalid Windows
stamp blocks installation even after a successful trial.

1. Keep a separate copy of the powered-off VM. Leave only the approved
   target disk on the primary IDE master. Boot the CD and select **F6**.
   Check the first target, disk ID, remaining L2 sectors and both CRC32
   values for the MBR code. Press **Esc** if anything is uncertain.
2. Enter the eight yellow disk ID digits without `0x`. **Enter** opens
   the final question. Only **Y** in English or **J** in German authorizes
   the displayed changes.
3. RetroBoot saves the current MBR on L2 and installs its boot files
   alongside the four existing records. After readback it switches the MBR
   last. Bytes 440 through 511 retain the disk identity, partition table
   and boot signature.
4. After success, press **Esc**, power off and remove the CD. On HDD boot,
   **Enter** starts the highlighted first system. **Esc** halts. Other
   entries remain planned. The HDD menu only reads the disk. The guest
   can write once started.

For a check or an interrupted install, cold-boot the same ISO in the same
language and select **F6**. An intact installation needs no writes.
A completed prefix allows a fresh review of only the remaining writes.
If blocked, preserve the disk. **F8** remains available for diagnosis.

If the Windows MBR returns, it must match the saved sector in
`RBSTART.BIN` on L2 exactly, including the clock. Even a different
valid time blocks repair. Use **F8** for diagnosis in this case.

For a matching Windows MBR or a recognized fixture replacement, **F6**
checks L2 and the approved system again. The repair writes only LBA 0
after another disk ID,
**Enter** and **Y**. The saved MBR is a comparison record. Keep a separate
external backup. A damaged record or changed partition table blocks repair.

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
authorize a boot. Three-entry HDD deployment, reviewing further OS bootstraps
and validating the original Setup sequences remain open in
[#51](https://github.com/ixylon88/RetroBoot/issues/51).

On Linux, `make toolchain` followed by `make installer-test` builds and boots
both packaged ISOs in QEMU. The tests check VGA text, partition-table
differences, memory guards, read addresses and device counters. They verify
zero writes on preview and refusal, and the exact write, flush and cold
reload on draft and plan saves. The routine test includes a full P1 check
and commitment, FAT16 and FAT32 preparation, and cold starts at every
write boundary on all three primaries. On P1 and P2, **H** runs on the
same VDI after **F**. A cold boot into **F8** checks the isolated disk
and a full comparison verifies that it stayed unchanged. Additional boots
cover a missing HDD, a replaced bootstrap with only partition tables left,
an erased MBR or EBR, a missing CD profile and separate corruption of
each program on disposable ISO copies. The tests verify zero HDD reads
through **F4** and **Esc**, the exact sectors read on **Enter** and zero
guest writes throughout Rescue. A separate FreeDOS test CD checks which volume
DOS mounted as `C:`, its serial and its empty root. The test compares
the whole disk before and after the external boot and the return to the
other language CD. No DOS files are in the installer ZIP.

`python3 tools/test_installer_restart.py --freedos` checks the **F5** path
on all three primaries. A test boot sector checks the actual handoff and
the disk is compared after cancellation, first confirmation and a repeat
boot. The FreeDOS case starts a real FAT32 guest on P2. Additional checks
cover inconsistent records, changed files, invalid chains and write or
flush errors. A changed FAT16 serial exercises both cancellation points,
a stale confirmation and the DOS-only scope.

`python3 tools/test_installer_verify.py --freedos` follows a trial through
a cold return in the other language, explicit approval and read-only
inspection. Independent host encoders supply the expected whole images.
The tests include power-loss boundaries, altered files, rejected codes,
interrupted writes and a P2 FreeDOS boot. A separate P1 case starts with a
changed serial, exercises adoption and repeat boot, then checks the new
binding through trial, approval and cold readback.

`python3 tools/test_installer_switch.py` checks the **F7** journal and
MBR switch. `python3 tools/test_installer_second.py --freedos` checks the
**F4** hold, both FAT widths, separate **H** confirmation and cold recovery.
A separate FreeDOS boot verifies the serial and empty root of the new
`C:` on P1 and P3. Whole-disk comparisons include the hidden first system.

`python3 tools/test_installer_follow.py --freedos` checks **F3** through
restart, verification, approval and cold inspection. The tests cover
FAT16, FAT32, repeated profiles, a FreeDOS kernel on P2 and recovery
from interrupted, failed or unflushed writes. The focused command
`python3 tools/test_installer_follow.py --case third` checks the
read-only third target preview after a cold return to **F3**.

`python3 tools/test_installer_third.py` checks the **F1** journal and
MBR switch in both partition orders. It checks refusal after changes to
either approved system, write and flush failures, interrupted sectors
and cold verification of the completed switch. Each successful switch
is compared with an independent whole-disk image.

`python3 tools/test_installer_final.py --freedos` checks **F9** and
**F10**, including recovery, both FAT widths and repeated profiles.
The FAT32 case carries the same disk from **F1** through handoff, an
external FreeDOS volume check, a test installation confined to P2, and
third approval. The two CI groups run with `--case fat` and `--case run`.
The latter exercises all seven third-system profiles, including FAT16
on P1 and both FAT32 targets.

Two longer runs are available separately. Each uses one disposable raw
disk throughout and compares it against independent whole-disk images.

- `python3 tools/test_installer_final.py --case fat-p3 --freedos` follows
  **F1 → F9 → F10** for Windows 98 SE on P3 after DOS on P1 and Windows
  95 B on P2. The external FreeDOS probe checks the empty P3 as C:.
- `python3 tools/test_installer_final.py --case chain --freedos` starts
  at the first return to **F5**. It follows Windows 98 SE on P3, DOS
  with a changed FAT16 serial on P1 and Windows 95 B on P2 through
  **F7 → F4 → F3 → F1 → F9 → F10**. Each approval and both switches
  remain on disk for the next step.

The three-entry HDD tests extend this path.

- `python3 tools/test_installer_trio.py --freedos` checks deployment,
  six directed switches, repeated names, cold recovery, damaged records
  and failed writes and flushes. QEMU traces and full-disk comparisons
  check the exact write set.
- `python3 tools/test_installer_trio.py --case chain` continues the
  long **F5** run on the same disk through **F10**, CD key **3** and
  HDD-only boots, including FreeDOS on P2.

These tests use fixture volumes in place of external Setup. They do
not install Microsoft software.

`python3 tools/test_installer_pair.py --freedos` checks **F2**, both HDD
selections without a CD, duplicate names, interrupted switches in both
directions, read-only refusal and FreeDOS on P2. It compares each successful
switch against an independent whole-disk image.

`python3 tools/test_installer_hdd.py --freedos` checks the **F6** write
order, independent HDD starts on P1 through P3, the FreeDOS drive identity
on P2 and recovery after write and flush failures. Whole-disk comparisons
cover the initial installation, HDD-only boot and code-only repair. One
legacy P1 draft uses the same VDI from the one-time trial through approval,
F6 and HDD startup. Before the test boot sector draws its own screen it
checks the cleared text page and the visible cursor at the origin on both
the CD and HDD paths.

`python3 tools/test_installer_prepare.py --targets 3 --handoff --resume --faults`
also prepares P3, tests its handoff, continues an interrupted P2 and
injects failures at the first shared EBR and at handoff.
The optional `--host-tools` check uses `fsck.fat` and
mtools on disposable partition copies.
`python3 tools/test_installer.py --plan-faults` adds write
and flush failures during plan commitment. The option `--full-pair 2 1 3`
adds a read-only check in walkthrough order (about 10.7 GB across both VDIs).
The **Installer and disk layouts** workflow publishes the **retroboot-installer**
artifact containing `RetroBoot-Installer.zip`. The separate
**retroboot-installer-16-16-16** package has its own instructions, CDs and
disk identities. All three of its system partitions are FAT16 targets.
