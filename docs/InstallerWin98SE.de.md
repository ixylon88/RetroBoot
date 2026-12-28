# Windows 98 SE auf P3 mit dem Installationsassistenten

[English](InstallerWin98SE.md) · [Kompatibilität](InstallerCompatibility.md) · [Installationsassistent](Installer.md)

**28. Dezember 2026.** Der Test verwendete die deutsche CD von Windows 98
Second Edition und eine frische [8-GB-Referenzplatte](../profiles/rb-8g-chs255.json).
Der Assistent plante nur einen Eintrag `win98se`. P3 war das erste und
einzige Ziel. Der frühere [T12-Test](T12.de.md) verwendete einen anderen
Installationsweg.

## Start von der deutschen CD ohne Löschabfrage

Die CD zeigte nacheinander zwei Startmenüs. Nach **2** (CD) und
**1** (Setup) meldete das Textsetup „MS-DOS-fremde Betriebssystemdateien“.
Obwohl das FAT32-Hauptverzeichnis leer war, war **Dateien löschen**
vorausgewählt. Der Test brach an dieser Stelle mit **F3** ab.
Bis zur Rückkehr zu DOS verzeichnete die IDE-Spur keinen Schreibzugriff
auf die Festplatte.

Auf einer weiteren Kopie führte **2 → 2** direkt zum Start mit
CD-ROM-Unterstützung. Die folgenden Befehle erreichten die Setup-Datei
ohne Schreibzugriff auf die Festplatte. Nach dem Ausschalten stimmte die
gesamte VDI byteweise mit der Ausgangsdatei überein.

```dos
DIR C:\
D:
CD \WIN98
DIR SETUP.EXE
```

Auf dieser Testplatte meldete `C:` die Seriennummer `5222-5EB9`, ein
leeres Verzeichnis und 2.134.372.352 freie Bytes. Die CD lag auf `D:`.
Der Installationslauf ging an der Eingabeaufforderung nach Abbruch des
Textsetups weiter. Nach derselben Prüfung von `C:` startete `SETUP /IE`
in `D:\WIN98` zunächst ScanDisk und dann das grafische Setup. Die
Standardinstallation nutzte `C:\WINDOWS`. Partitionierung und Formatierung
blieben erhalten.

### Warum die Warnung trotz leerem Verzeichnis erschien

Auf separaten Diagnosekopien hing die Meldung vom Typ `0x16` in der
primären Partitionstabelle ab. Bei gleichbleibendem P3 reichte eine
Änderung des Typbytes von P1 an MBR-Offset 450. Der Gegenversuch an
Offset 466 brachte die Meldung zurück. Jeder Lauf endete vor einer
Bestätigung der angebotenen Aktion.

| P1 | P2 | Erste Abfrage nach dem Begrüßungsbild | Schreibzugriffe auf LBA 0 |
| --- | --- | --- | ---: |
| `0x16` | `0x1B` | Dateien löschen | 0 |
| `0x1B` | `0x1B` | Laufwerk formatieren | 1 |
| `0x1B` | `0x16` | Dateien löschen | 0 |

In allen drei Fällen blieb die VDI am Ende bytegleich. Auch mit
ausgetauschtem MBR-Startcode, gelöschter Platten-ID oder geändertem
OEM-Feld im P3-Startsektor blieb die ursprüngliche Löschabfrage erhalten.
Die Typvarianten dienten nur der Diagnose. Ein geändertes Typbyte kann
das Dateisystem falsch ausweisen. Die Installation verwendete die
ursprüngliche Tabelle der ersten Zeile.

## Referenzplatte und Vorprüfungen

Das Testpaket stammte von `92df3c8` aus [#158](https://github.com/ixylon88/RetroBoot/pull/158).
QEMU 10.0.13 lief mit TCG, `pc-i440fx-8.2`, einem 486er, VGA,
SeaBIOS 1.16.3 und einem IDE-Ziel mit logischer Geometrie 973/255/63.
Der Assistent meldete 972/255/63. Die VM hatte keinen Netzwerkadapter.
Die Einzelprüfungen der CDs liefen mit 16 MiB RAM, Windows mit 32 MiB.

- P3 belegte die LBAs 6.297.480–10.474.379, Typ `0x0B`, mit 4 KiB je
  Cluster. P1, P2 und alle drei logischen Laufwerke waren verborgen.
- Die deutsche CD speicherte Entwurf und Plan mit zwei Schreibzugriffen
  auf L2. Nach einem Kaltstart bereitete sie P3 mit 13 Schreibzugriffen
  vor. Die Prüfsumme der angeschlossenen Sicherung blieb gleich.
- Nach Abtrennen der Sicherung schrieb die englische CD zur Übergabe
  genau einen Zustandssektor auf L2. Nach jedem Schritt stimmten alle
  8.000.000.000 Gastbytes mit dem unabhängig berechneten Abbild überein.
  **F8** auf der deutschen CD las die Platte ohne Schreibzugriff.
- Die Windows-Tests liefen parallel zur Vorbereitung auf einer separaten
  Kopie des berechneten Übergabestands. Der Vergleich mit der vom
  Assistenten erstellten Platte bestätigte jedes Gastbyte.
- Vor Setup sperrte **F5** auf der deutschen CD das leere Ziel bei
  LBA `0x00601788`. **F6** verlangte auf der englischen CD die Freigabe.
  Beide Prüfungen liefen auf beschreibbaren Kopien ohne Schreibzugriff.
  Beide VDIs blieben bytegleich.

## Schreibzugriffe vor dem ersten Neustart

Außerhalb von P3 zeigte die IDE-Spur zweimal dieselbe Folge. Setup
schrieb zuerst LBA 0, dann die drei EBRs bei LBA 10.474.380, 11.518.605
und 11.647.125 und zuletzt erneut LBA 0. Nach dem Ausschalten stimmten
alle **5.861.426.688 Bytes** außerhalb von P3 und MBR mit dem Stand bei
Übergabe überein. Das schließt trotz der sechs Schreibzugriffe alle drei
EBRs ein.

- In LBA 0 änderten sich 348 Bytes, alle innerhalb der ersten 440 Bytes.
  Platten-ID, reservierte Bytes, vier Partitionseinträge und Signatur
  blieben erhalten. Die Bytes 218–223 enthielten noch `00 00 00 00 00 00`.
- Im reservierten Bereich von P3 änderten sich die Sektoren 0, 1, 2, 6,
  7 und 8. Die BPB-Bytes 11–64 und die Seriennummer blieben erhalten.
  Beide FATs stimmten überein. In den beiden FSInfo-Sektoren unterschieden
  sich die Hinweise zu freien Clustern. Der Startsektor und seine
  Fortsetzung stimmten jeweils mit der Sicherungskopie überein.
- Die Dateiversion war bei `KERNEL32.DLL` und `USER.EXE` jeweils
  `4.10.0.2222`. Die Kennung `MSWIN4.1` im Startsektor allein erlaubt
  keine Zuordnung zu dieser Ausgabe.

Der [F6-Vergleich](InstallationState.md#recognition-before-the-first-write)
erfasst 436 feste Bytes. Die deutschen Ausgaben von
[Windows 95 B](InstallerWin95B.de.md) und Windows 98 SE unterschieden
sich darin an **58 Positionen**. Die Uhrzeit im MBR allein hätte
eine Verwechslung der beiden Startprogramme nicht erkannt.

## Wann die Uhrzeit erschien

Vier Diagnosekopien starteten nach der Kopierphase direkt über den
Windows-MBR. Die Echtzeituhr erhielt jeweils eine feste Startzeit und
lief mit der virtuellen Maschine. Die IDE-Spur erfasste je Start
mindestens die ersten 7.800 Schreibzugriffe. Diese Kurztests endeten
vor Abschluss der Installation.

| Startzeit | MBR-Bytes 218–223 vorher | MBR-Bytes 218–223 nachher | Schreibzugriffe auf LBA 0 |
| --- | --- | --- | ---: |
| 14:16:05 | `00 00 00 00 00 00` | `00 00 80 06 16 14` | 1 |
| 19:47:05 | `00 00 00 00 00 00` | `00 00 80 06 47 19` | 1 |
| 14:16:05 | `7C B9 00 00 00 00` | `7C B9 00 00 00 00` | 0 |
| 14:16:05 | `7C B9 00 01 31 D2` | `7C B9 00 01 31 D2` | 0 |

In den ersten beiden Läufen änderten sich in LBA 0 nur die
Laufwerksnummer und die BCD-Werte für Sekunden, Minuten und Stunden.
Die dritte Kopie enthielt vor dem Start zwei geänderte Bytes direkt
vor der Kennzeichnung. Die vierte enthielt dort die sechs Bytes des
RetroBoot-Laders. Der eigentliche Installationslauf verwendete den
unveränderten Windows-Startcode.

## Setup-Neustarts über F5

Beim ersten Neustart prüfte die deutsche CD P3 und aktualisierte
`RBSTATE.B` an LBA 11.518.965 von Generation 4 auf 6. Windows setzte
die Installation mit der Hardwareerkennung fort. Der einzige
Schreibzugriff von Windows außerhalb von P3 ging an LBA 0. Der
Plattenvergleich ergab vier geänderte MBR-Bytes an Position 220–223.
Die Bytes 218–223 lauteten nun `00 00 80 26 07 13`, passend zu
Laufwerk `0x80` um 13:07:26 Uhr. Beide Zustands- und beide
Konfigurationsdatensätze auf L2 entsprachen dem erwarteten Inhalt.

Beim nächsten Neustart zeigte die englische CD Generation 6 an.
**Enter** setzte das Setup über P3 fort. Die Option **V** blieb
bis nach dem ersten erfolgreichen Desktopstart ungenutzt.

### Warum der zweite CD-Start hängen blieb

Mit dem bisherigen CD-Startprogramm hielt Setup nach dem Anlegen der
Verknüpfungen bei „Programme im Menü Start“ an. In der Windows-Taskliste
reagierte `Grpconv` nicht mehr. Der Effekt trat auf separaten Kopien mit
486 und 32 MiB sowie mit Pentium und 64 MiB auf. Weder ein leeres
Diskettenlaufwerk noch eine leere, schreibgeschützte Diskette halfen.
Alle Kopien hatten denselben Stand A5/B6. Kein Lauf wurde durch
Beenden des hängenden Programms als erfolgreich gewertet.

Zwei Gegenproben erreichten die nächste Phase. Eine Kopie startete
direkt über den Windows-MBR. Eine weitere startete das unveränderte
englische F5-Abbild als Diskette mit bereits eingelegter Windows-CD.
Dieser Lauf erreichte den angeforderten Neustart. Alle 243.366
Sektorschreibvorgänge lagen innerhalb von P3.

Der direkte Vergleich nutzte denselben 486, 32 MiB, dieselbe Platte,
dieselbe IDE-Konfiguration, denselben CD-Wechsel und eine gleichzeitige
Bestätigung der Zeitzone. Mit der bisherigen F5-CD blieb Setup wieder
stehen. Eine Testversion beendete unmittelbar vor der Übergabe an P3
die Diskettenemulation des BIOS. Damit erreichte Windows die
Aktualisierung der Systemeinstellungen. Bis zum Ende der Beobachtung
verzeichneten die IDE-Spuren 15.848 bzw. 83.350 Sektorschreibvorgänge,
alle innerhalb von P3. Diese Gegenproben sind separat gezählt.

Die [F5-Änderung](InstallationState.md) beschränkt sich auf das Profil
`win98se`. Sie beendet nur die vom BIOS bestätigte 1,44-MB-Emulation
auf `A:`. Nach der Übergabe kann die Original-CD die RetroBoot-CD
ersetzen. In einem separaten Test mit künstlichem P3-Startsektor
blieb die Freigabemeldung beim Start desselben Abbilds als virtuelle
Diskette aus. Der Startsektor bestätigte die Übergabe. Die gesamte
Platte entsprach bytegenau der Vorhersage.

### Fortsetzung der Installation

Die englische Installations-CD aus `22fcb4c` startete denselben Stand
A5/B6. Im Protokoll stand unmittelbar vor `RB INSTALLER RESTART BOOT`
die Meldung `RB INSTALLER CD FLOPPY RELEASED`. Eine Sekunde später
ersetzte die Windows-CD die Installations-CD. Setup kam über die
Einrichtung des Startmenüs hinaus und forderte einen weiteren Neustart
an. Alle 231.096 Sektorschreibvorgänge lagen innerhalb von P3. Der
vollständige Vergleich ergab keine Änderungen an MBR oder L2.

Beim dritten F5-Start beendete die deutsche CD desselben Stands die
Emulation erneut. Windows erreichte die Anmeldung. Der Monitor-Assistent
fand bei eingelegter Windows-CD `C:\WINDOWS\INF\MONITOR.INF`.
Nach dem Schließen des Willkommensfensters liefen in der
MS-DOS-Eingabeaufforderung ab `C:\WINDOWS\Desktop` folgende Befehle.

```dos
cd ..
ver
vol
echo retroboot p3 98se>rb98.txt
type rb98.txt
```

`VER` meldete `4.10.2222` und `VOL` die ursprüngliche Seriennummer
`5222-5EB9`. Die Prüfdatei enthielt genau eine Zeile mit CRLF.
Nach dem regulären Herunterfahren zeigten die Versionsressourcen von
`KERNEL32.DLL` und `USER.EXE` jeweils `4.10.0.2222`. Beide FAT-Kopien
stimmten überein und das Clean-Bit war gesetzt. `IO.SYS`, `MSDOS.SYS`
und `COMMAND.COM` waren seit der Kopierphase bytegleich geblieben.

## Prüfstart und Freigabe

Die deutsche CD erreichte die Kontrolle vor dem Prüfstart ohne
Schreibzugriff. Die englische CD startete eine frische Kopie über
**F5 → V**. Der berechnete Prüfcode stimmte mit der Anzeige überein.
Unmittelbar vor `RB INSTALLER TRIAL BOOT` meldete das BIOS-Programm
die beendete Emulation. Der einzige Schreibzugriff außerhalb von P3
brachte `RBSTATE.A` an LBA 11.518.961 von Generation 5 auf 7.
Nach dem Auswerfen der CD öffnete Windows die Datei
`C:\WINDOWS\RB98.TXT` im Editor. Nach dem regulären Herunterfahren
ergab die erneute Berechnung denselben Prüfcode.

Die Eingabe des Codes mit Abbruch vor der letzten Bestätigung auf
der deutschen CD ließ die gesamte VDI unverändert. Die Freigabe
über die englische CD änderte 48 Bytes in zwei Sektoren in dieser
Reihenfolge.

1. `RBCFG.A` an LBA 11.518.953 wechselte von Generation 1 auf 3.
2. `RBSTATE.B` an LBA 11.518.965 wechselte von Generation 6 auf 8.

Alle vier Datensätze auf L2 entsprachen dem erwarteten Inhalt.
Die ältere deutsche CD aus #158 blockierte F6 auf dieser freigegebenen
Platte wegen des unbekannten Startcodes. Die Spur enthielt keinen
Schreibzugriff. Die gesamte VDI blieb bytegleich.

## Festplattenstart und Versionsangaben

Eine Kopie startete direkt über den Windows-MBR mit Zeitstempel, ohne
CD oder Diskette. Der Editor öffnete die Prüfdatei. Dieselbe Installation
zeigte drei Formate für die Versionsnummer.

| Beobachtung | Anzeige |
| --- | --- |
| `VER` in der MS-DOS-Eingabeaufforderung | `4.10.2222` |
| Systemeigenschaften, Allgemein | Microsoft Windows 98, Zweite Ausgabe, `4.10.2222 A` |
| Feste Dateiversion in `KERNEL32.DLL` und `USER.EXE` | `4.10.0.2222` |

Der direkte Windows-Start änderte 77 Sektoren, alle innerhalb von P3.
Für F6 dienten separate Kopien vom Stand der Freigabe vor diesem Start.

### Zuordnung zum installierten System

Bei der Gegenprobe blieben die vier Bytes des Zeitstempels auf jeder
freigegebenen Platte erhalten. Nur die übrigen 436 Startcode-Bytes
stammten jeweils von der anderen Installation. Die deutsche CD erreichte
mit dem ursprünglichen Windows 95 B auf P2 die Einbauprüfung, die
englische mit Windows 98 SE auf P3. Beide blockierten den vertauschten
Startcode. Alle vier Prüfungen liefen ohne Schreibzugriff.

### F6-Einbau und Reparatur

Die ersten beiden Schreibzugriffe speicherten auf jeder Kopie den
vollständigen Windows-MBR und den Vergleichsdatensatz an den LBAs
11.518.969 und 11.518.970. Eine unabhängige Berechnung prüfte den
Datensatz anhand von MBR, Konfiguration, Startsektor, Folgesektoren
und drei Startdateien. F6 schaltete LBA 0 zuletzt um. Die Bytes
440–511 blieben unverändert. Die gesamte 8-GB-Platte entsprach für
jede Sprache der Vorhersage.

| Prüfung | Deutsche CD, Schreibzugriffe | Englische CD, Schreibzugriffe | Ergebnis |
| --- | ---: | ---: | --- |
| Einbau | 78 | 76 | Menü installiert |
| Prüfung nach Kaltstart | 0 | 0 | Intakt |
| Erste 440 Bytes nach Einbau genullt | 0 | 0 | Blockiert |
| Windows-MBR mit anderer gültiger Uhrzeit zurückgespielt | 0 | 0 | Blockiert |
| Exakt gesicherter Windows-MBR zurückgespielt | 1 | 1 | Nur LBA 0 repariert, gesamte Platte wie vorhergesagt |
| Andere gültige Uhrzeit in der Sicherung | 0 | 0 | Blockiert |

Der geänderte Stempel lautete in beiden Zeitkontrollen `80 51 33 09`.
Der auf L2 gesicherte Originalsektor behielt bei der Reparatur die
Bytes `80 26 07 13`.

Vor dem Einbau erreichten auf separaten Kopien Mitternacht, 23:59:59 Uhr
und 09:33:51 Uhr die Prüfung. F6 lehnte Laufwerk `0x81`, ungültiges BCD,
60 Sekunden, 24 Stunden, einen fehlenden Stempel, eine geänderte
Kennung vor dem Stempel und einzelne Bitänderungen an den Positionen
0, 217, 224 und 439 ab. Ein Wechsel zwischen zwei gültigen Uhrzeiten
**nach der Prüfung** stoppte die letzte Bestätigung. Bei allen diesen
Kontrollen blieb die Anzahl der Schreibzugriffe null.

### Start über das RetroBoot-Menü

Ohne CD oder Diskette zeigten beide Festplattenmenüs nur **Windows 98 SE**
auf P3, FAT32, Startsektor `0x00601788`. **Enter** führte jeweils bis zum
Desktop. Der Editor öffnete `C:\WINDOWS\RB98.TXT` und zeigte die erwartete
Zeile. Nach dem regulären Herunterfahren stimmten die FAT-Kopien überein
und das Clean-Bit war gesetzt. Beide Läufe änderten jeweils 72 Sektoren
innerhalb von P3. Alle Bytes außerhalb von P3 einschließlich RetroBoot-MBR
und L2 blieben identisch mit dem jeweiligen Ausgangsstand. Das galt auch
für die drei Startdateien, den P3-Startsektor und die Prüfdatei.

Das Ergebnis gilt für die deutsche Ausgabe von Windows 98 SE
als erstes System auf P3 in QEMU. Windows 98 Erstausgabe, andere primäre Partitionen, FAT16
und andere BIOS-Implementierungen erfordern eigene Tests.

## Datenträgervergleich

Die IDE-Spur zählt auch wiederholte Schreibzugriffe. Die letzten beiden
Spalten vergleichen nach dem Ausschalten alle 8 GB mit dem jeweiligen
Ausgangsstand. Jeder Festplattenstart lief auf einer eigenen Kopie mit
dem angegebenen Startprogramm.

| Sitzung | Sektoren geschrieben | Schreibzugriffe außerhalb P3 | Sektoren geändert | Bytes geändert |
| --- | ---: | --- | ---: | ---: |
| CD-Setup | 398.314 | MBR × 4, EBR 1 × 2, EBR 2 × 2, EBR 3 × 2 | 360.620 | 154.453.272 |
| Erster F5-Start | 50.383 | RBSTATE.B, MBR | 27.500 | 13.149.283 |
| Zweiter F5-Start | 231.096 | – | 52.857 | 23.279.141 |
| Dritter F5-Start und Prüfdatei | 22.060 | – | 12.910 | 5.996.601 |
| F5 → V | 2.150 | RBSTATE.A | 469 | 140.257 |
| Freigabe | 2 | RBCFG.A, RBSTATE.B | 2 | 48 |
| Windows-MBR | 1.847 | – | 77 | 4.773 |
| DE-Menü | 1.705 | – | 72 | 4.303 |
| EN-Menü | 1.658 | – | 72 | 4.313 |

### SHA-256

| Bereich | SHA-256 |
| --- | --- |
| P1 unverändert | `8274dfceb620fbf219a21ab0048d337d15289bde695db85791ae1c73afd15164` |
| P2 unverändert | `11a2a413f83f8a1331f691fcd1e7dfdc1a711eca0774a771a42db93521fc4b23` |
| L1 unverändert | `2a80b36faeef7ab375bc06ea9b526d0ffd2d5bc96ab94fc822bfc20dd84c94f4` |
| L3 unverändert | `9ac245ddadae15642d85bc398858ad1e993f3f0cd3794b1d168ef340d1fc1812` |
| P3 bei Übergabe | `2a34c321e784d80c3dd271c2c7db00d410924c4a5b101e1228072323bbea7b6a` |
| L2 bei Übergabe | `2ac0ed4df4fd400530d3a62a556ef9e9fafabee7ee303d2ab055e0dcdebff9c9` |
| P3 nach Freigabe | `2cfc8e51ee74a8ac8eda78663ff1caf34cfba5707495233a3baa57c3b36bbb4e` |
| L2 nach Freigabe | `4ec439cd911c750463be8201ee3365eb75b2c44b859d916fc08c18d586886fcb` |
| LBA 0 nach CD-Setup | `8d78d132c9e11f06b025dbe9e7de89d0286f3315e4049632aa6bafaae4626413` |
| LBA 0 nach Erster F5-Start | `9b94c9138f9d45882f5582ec7ad399e0545292476137f35e4d43b2af11a48fc2` |
| LBA 0 nach Freigabe | `9b94c9138f9d45882f5582ec7ad399e0545292476137f35e4d43b2af11a48fc2` |
| LBA 0 nach DE-Menü | `64e3c6a32a5144d2f0b5cbbbc558a80b359fc4c812b4d796412dfb56e2a5e9a4` |
| LBA 0 nach EN-Menü | `64e3c6a32a5144d2f0b5cbbbc558a80b359fc4c812b4d796412dfb56e2a5e9a4` |
| P3-Startsektor nach Freigabe | `bcc44920a268283f9f523666bea36d75d5232a30f49bcf40777502df499afde1` |
