# Windows 98 Erstausgabe auf P3

[English](InstallerWin98FE.md) · [Kompatibilitätsmatrix](InstallerCompatibility.md) · [Second Edition](InstallerWin98SE.de.md)

**28. Dezember 2026.** Der Test mit der deutschen OEM-CD von Windows 98
begann auf einer frischen [8-GB-Referenzplatte](../profiles/rb-8g-chs255.json).
P3 war das erste und einzige Systemziel. Die erste Taste **3** wählte
P3, die zweite Taste **4** die Erstausgabe (`win98fe`). Taste **3** in
der Systemliste steht weiterhin für die Second Edition (`win98se`).
Der Assistent speichert für beide Ausgaben eigene Namen und Kennungen.

## Setup starten

Die CD zeigte nacheinander zwei Menüs. **2 → 1** startete das
Text-Setup. Nach der Begrüßung meldete es MS-DOS-fremde
Betriebssystemdateien. **Dateien löschen** war bereits ausgewählt.
**F3** und die Bestätigung des Abbruchs führten zurück zu DOS.
Bis dahin gab es keinen Schreibzugriff. Die gesamte VDI blieb bytegleich.

Auf einer frischen Kopie führte **2 → 2** über **Computer mit
CD-ROM-Unterstützung starten** zur Eingabeaufforderung. Dort ließen
sich Ziel und Installationsdatei prüfen.

```dos
DIR C:\
D:
CD WIN98
DIR SETUP.EXE
```

Das leere FAT32-Hauptverzeichnis auf `C:` zeigte die Seriennummer
`5222-5EB9` und 2.134.372.352 freie Bytes. Die CD lag auf `D:`.
Aus `D:\WIN98` startete `SETUP /IE` zunächst ScanDisk und dann den
grafischen Assistenten. Die Standardinstallation verwendete
`C:\WINDOWS`. Der Test kam ohne Löschen, Partitionieren oder Formatieren aus.

### Was die Löschabfrage auslöste

Zwei weitere Testkopien grenzten den Einfluss der Typkennungen der
versteckten Primärpartitionen ein. Beide Versuche endeten bei der ersten
Abfrage nach der Begrüßung. P3 blieb in allen drei Fällen identisch.

| Typ P1 | Typ P2 | Abfrage | Schreibzugriffe auf LBA 0 |
| --- | --- | --- | ---: |
| `0x16` | `0x1B` | Dateien löschen | 0 |
| `0x1B` | `0x1B` | Laufwerk formatieren | 1 |
| `0x1B` | `0x16` | Dateien löschen | 0 |

Ein geändertes Byte an MBR-Offset 450 wechselte die Abfrage. Mit der
Änderung an Offset 466 erschien sie erneut. Selbst die Kopie mit einem
Schreibzugriff war am Ende bytegleich mit ihrem Ausgangsstand. Das
entspricht dem [Befund bei der Second Edition](InstallerWin98SE.de.md).
Geänderte Typkennungen können das Dateisystem falsch ausweisen. Die
Änderungen dienten nur der Diagnose. Für die Installation galt die
ursprüngliche erste Zeile.

## Testumgebung und Platte

QEMU 10.0.13 lief mit TCG, `pc-i440fx-8.2`, einem 486er, SeaBIOS 1.16.3,
VGA und ohne Netzwerkkarte. Die CD-Prüfungen liefen mit 16 MiB, die
Windows-Sitzungen mit 32 MiB. Die IDE-Platte verwendete die logische
Geometrie 973/255/63. Der Assistent zeigte 972/255/63 an.
P3 belegte LBA 6.297.480 bis 10.474.379, Typ
`0x0B`, mit 4 KiB pro Cluster. Bei der Übergabe waren P1, P2, L1, L2 und L3
verborgen.

Der deutsche Assistent speicherte Entwurf und Plan mit zwei
Schreibzugriffen auf L2. Die Vorbereitung brauchte 13 Schreibzugriffe.
Die englische CD protokollierte die Übergabe mit einem Schreibzugriff
auf L2. Nach jedem Schritt stimmten alle 8.000.000.000 Bytes mit dem
unabhängig berechneten Ergebnis überein. Die deutsche Rettungsfunktion
**F8** schrieb nichts. Die Installation lief auf einer eigenen Kopie
des berechneten Übergabestands. Die vom Assistenten übergebene Platte
stimmte mit dieser Ausgangslage bytegenau überein.

Vor dem Setup
stoppte **F5** auf der deutschen CD bei `0x00601788`. **F6** auf der
englischen CD verlangte die Freigabe. Beide Prüfungen liefen ohne
Schreibzugriff. Beide VDIs blieben bytegleich.

## Vergleich beider Ausgaben nach dem Kopieren

Die Erstausgabe schrieb 305.088 Mal jeweils einen Sektor. Die zehn
Schreibzugriffe außerhalb von P3 folgten genau der Reihenfolge der
[SE](InstallerWin98SE.de.md). In zwei Durchläufen schrieb Setup jeweils
LBA 0, die drei EBRs an LBA 10.474.380, 11.518.605 und 11.647.125 und
nochmals LBA 0. Nach dem Ausschalten stimmten alle **5.861.426.688 Bytes**
außerhalb von P3 und MBR mit dem Übergabestand überein.

Im MBR änderten sich 348 Bytes. Platten-ID, reservierte Bytes,
Partitionseinträge und Signatur an Position 440–511 blieben erhalten.
Die Bytes 218–223 lauteten weiterhin `00 00 00 00 00 00`. Der SHA-256-Wert
des **vollständigen MBR** war zu diesem Zeitpunkt bei FE und SE gleich.
Auch der P3-Bootsektor stimmte überein.

Im reservierten Bereich von P3 änderten sich die Sektoren 0, 1, 2, 6, 7
und 8. Der Bootsektor behielt die Bytes 11–64 und die Seriennummer.
Beide FATs stimmten überein, ebenso der Bootsektor und seine Sicherung
sowie die beiden Fortsetzungssektoren. Die FSInfo-Kopien unterschieden
sich an Position 488–493 bei den Hinweisen auf freie Cluster.

An diesen Startsektoren allein lässt sich die Ausgabe nicht erkennen.
`KERNEL32.DLL` und `USER.EXE` trugen bereits die Version `4.10.0.1998`,
bei SE war es `4.10.0.2222`. Der Assistent behält die beiden Ausgaben
als eigene Profile bei. [F6](InstallationState.md#recognition-before-the-first-write)
verwendet für beide mitgelieferten Profile denselben gemessenen
Fingerabdruck des Windows-98-Startcodes.

## Neustarts über F5

Beim ersten Start über die deutsche CD setzte F5 vor der Übergabe an
P3 den Eintrag `RBSTATE.B` an LBA 11.518.965 von Generation 4 auf 6.
Direkt vor `RB INSTALLER RESTART BOOT` erschien
`RB INSTALLER CD FLOPPY RELEASED`. Eine Sekunde nach der Übergabe
ersetzte die Windows-CD die RetroBoot-CD. Windows schloss die
Hardwareerkennung ab und startete neu.

Außerhalb von P3 gab es zwei Schreibzugriffe. Der erste änderte sechs
Bytes im vorgesehenen Statussektor. Der zweite betraf LBA 0. Nur die
Positionen 220–223 änderten sich. Die Bytefolge `80 13 46 15` steht
für Laufwerk `0x80` um 15:46:13 Uhr. Beide Konfigurations- und beide
Statussektoren stimmten bytegenau mit der Vorhersage überein.

Die Binärdateien für Assistent, Neustart, zweite Startstufe, Rettung und
Freigabe der CD-Emulation blieben beim F6-Update in beiden Sprachen
bytegleich. Beim zweiten Neustart zeigte die englische CD mit der
aktualisierten F6-Prüfung Generation 6 an. **Eingabe** setzte das Setup
nach Freigabe des emulierten Diskettenlaufwerks fort.

Nach Bestätigung der Zeitzone richtete das Setup die Verknüpfungen
im Startmenü ein und aktualisierte die Systemeinstellungen. Alle
141.417 Schreibzugriffe lagen auf P3. Beim Ausschalten unterschieden
sich 38.462 Sektoren vom Ausgangsstand. Der gesamte MBR, die drei
EBRs und die vier Datensätze auf L2 blieben unverändert.

### NDIS beim dritten Start

Vor der ersten Anmeldung meldete das deutsche Setup beim Initialisieren
von NDIS einen Windows-Schutzfehler. Jeder der folgenden Versuche
begann mit einer frischen Kopie der Platte nach dem zweiten Neustart.
Die VM hatte keine Netzwerkkarte.

| Startweg | QEMU-Zeitsteuerung | Beobachtung |
| --- | --- | --- |
| Deutsches F5, danach Windows-CD | TCG-Standard | NDIS-Schutzfehler |
| Direkt über den Windows-MBR ohne CD | TCG-Standard | Gleicher NDIS-Schutzfehler |
| Deutsches F5, danach Windows-CD | `-icount shift=3,align=off,sleep=on` | Anmeldung |

Die Schreibprotokolle der beiden abgebrochenen Läufe sind identisch.
Je 194 Schreibzugriffe betrafen 71 verschiedene Sektoren. In beiden
Fällen waren 70 Sektoren auf P3 am Ende
verändert. LBA 0, alle EBRs und die vier Datensätze auf L2 blieben
bytegleich. Beide Versuchskopien blieben von der weiteren Installation
ausgeschlossen. Die Windows-Dateien erhielten keinen Patch.

[Microsoft KB 312108 im Archiv](https://www.betaarchive.com/wiki/index.php/Microsoft_KB_Archive/312108)
beschreibt einen Fehler der NDIS-Zeitkalibrierung auf schnellen Rechnern.
Mit der [QEMU-Befehlszählung](https://www.qemu.org/docs/master/system/invocation.html)
und `shift=3` vergehen pro Gastbefehl 8 ns virtueller Zeit. Der
Vergleich zeigt eine Zeitabhängigkeit in dieser VM. Eine reale
Taktfrequenz lässt sich daraus nicht ableiten.

Beim dritten F5-Start mit Befehlszählung gab RetroBoot das emulierte
Diskettenlaufwerk erneut frei. Nach der Anmeldung wählte der
Monitorassistent bei eingelegter Windows-CD die Datei
`C:\WINDOWS\INF\MONITOR.INF` aus.

Nach dem Schließen des Begrüßungsfensters öffnete sich die
MS-DOS-Eingabeaufforderung in `C:\WINDOWS\Desktop`.

```dos
cd ..
ver
vol
echo retroboot p3 98fe>rb98.txt
type rb98.txt
```

`VER` meldete `4.10.1998` und `VOL` die ursprüngliche Seriennummer
`5222-5EB9`.

Nach dem regulären Herunterfahren enthielt die Testdatei eine Zeile
mit CRLF. Beide FATs stimmten überein und das Clean-Bit war gesetzt.
`IO.SYS`, `MSDOS.SYS`, `COMMAND.COM` und `KERNEL32.DLL` stimmten mit
den Dateien nach der Kopierphase überein.

Der erste Vergleich von `USER.EXE` schlug fehl. Beim ersten F5-Start
ersetzte das Setup neun Leerzeichen an den Dateipositionen
538.700–538.708 durch den neutralen Testnamen `RetroBoot`. Alle übrigen
Bytes der 550.503 Byte großen Datei stimmten überein. Die Version blieb
`4.10.0.1998`. Für die weiteren Starts prüft der Vergleich genau diese
neun Bytes und den gesamten Rest der Datei. Dieser Befund gilt für
die hier geprüfte Installation.

## Probestart und Freigabe

Die deutsche CD erreichte die Vorschau zum Probestart ohne Schreibzugriff.
Die englische CD startete eine frische Kopie über **F5 → V**. Der
angezeigte Code stimmte mit einer unabhängigen Berechnung überein.
Unmittelbar vor `RB INSTALLER TRIAL BOOT` meldete das Protokoll die
Freigabe der emulierten Diskette.

Nach Auswerfen der CD öffnete der Editor `C:\WINDOWS\RB98.TXT` und
zeigte `retroboot p3 98fe` an. Der einzige Schreibzugriff außerhalb
von P3 brachte `RBSTATE.A` an LBA 11.518.961 von Generation 5 auf 7.

Nach regulärem Herunterfahren akzeptierte die englische CD den erneut
berechneten Code. Beim Abbruch vor der Bestätigung blieb die gesamte
VDI bytegleich. Die Bestätigung auf der deutschen CD änderte 48 Bytes
in zwei Sektoren in der folgenden Reihenfolge.

1. `RBCFG.A` an LBA 11.518.953 wechselte von Generation 1 auf 3.
2. `RBSTATE.B` an LBA 11.518.965 wechselte von Generation 6 auf 8.

Beim Kaltstart erkannte die englische CD die Freigabe. Die Prüfung
verzeichnete keinen Schreibzugriff und die gesamte VDI blieb bytegleich.
Der Windows-MBR blieb erhalten.

## Festplattenstart und Versionsvergleich

Beim Probestart und bei allen drei Festplattenstarts blieb die
erfolgreiche Einstellung für `-icount` aktiv. Jeder Festplattenstart
erfolgte auf einer eigenen Kopie der freigegebenen Installation ohne
CD und Diskette.

Der Windows-MBR startete direkt bis zum Desktop. Der Editor öffnete
die Testdatei. Nach dem Herunterfahren unterschieden sich 80 Sektoren,
alle auf P3.

| Fundstelle | Ergebnis |
| --- | --- |
| `VER` im DOS-Fenster | `4.10.1998` |
| Systemeigenschaften, Allgemein | Microsoft Windows 98, `4.10.1998` |
| Dateiversionen in `KERNEL32.DLL` und `USER.EXE` | `4.10.0.1998` |

### Installation und Reparatur mit F6

Auf beiden Platten sicherte F6 zuerst den vollständigen Windows-MBR
an LBA 11.518.969 und den Vergleichsdatensatz an LBA 11.518.970.
Eine unabhängige Berechnung aus MBR, Konfiguration, Bootsektor,
Fortsetzungssektoren und drei DOS-Startdateien ergab denselben
Datensatz. F6 schrieb LBA 0 zuletzt und erhielt die Bytes 440–511.
In beiden Sprachen stimmten alle 8 GB mit der Vorhersage überein.

| Prüfung | Schreibzugriffe DE | Schreibzugriffe EN | Ergebnis |
| --- | ---: | ---: | --- |
| Installation | 77 | 76 | Menü installiert |
| Prüfung nach Kaltstart | 0 | 0 | Intakt |
| Erste 440 Bytes nach Installation genullt | 0 | 0 | Gesperrt |
| Windows-MBR mit anderer gültiger Uhrzeit zurückgeschrieben | 0 | 0 | Gesperrt |
| Gesicherter Windows-MBR exakt zurückgeschrieben | 1 | 1 | LBA 0 repariert, gesamte Platte wie vorhergesagt |
| Uhrzeit in der Sicherung geändert | 0 | 0 | Gesperrt |

Die geänderten Stempelbytes lauteten `80 51 33 09`. Bei der Reparatur
blieben die ursprünglichen Bytes `80 13 46 15` im gesicherten MBR
erhalten.

Vor der Installation erreichten drei gültige Uhrzeiten auf der
englischen CD die Bestätigung, darunter Mitternacht und 23:59:59 Uhr.
Der Wechsel auf eine andere gültige Uhrzeit **nach** der Vorschau
sperrte den Schreibzugriff. Dieselbe CD lehnte Laufwerk `0x81`,
60 Sekunden, ungültiges BCD, 24 Stunden, einen fehlenden Stempel,
ein verändertes Präfix und einzelne Bitänderungen an den Positionen
0, 217, 224 und 439 ab. Auch der Startcode von Windows 95 B mit exakt
dem FE-Stempel wurde abgelehnt. Alle diese Gegenproben blieben
schreibfrei.

### Start über das RetroBoot-Menü

Beide Festplattenmenüs zeigten ausschließlich **Windows 98 FE** auf
P3, FAT32, VBR `0x00601788`. Beim Warten auf die Eingabe lief der
BIOS-Zähler im deutschen Menü um 806 Ticks weiter, im englischen um
862. Während dieser Zeit gab es weder einen Schreibzugriff noch einen
automatischen Windows-Start.

**Enter** startete in beiden Fällen Windows. Der Editor zeigte die
erwartete Zeile aus `C:\WINDOWS\RB98.TXT`. Nach regulärem
Herunterfahren waren im deutschen Lauf 75 Sektoren verändert, im
englischen 74. Alle lagen auf P3. MBR, EBRs, L2 und alle übrigen
Bytes außerhalb von P3 stimmten mit der jeweiligen Ausgangsplatte
überein. Beide FATs waren identisch, das Clean-Bit war gesetzt.
Der P3-Bootsektor, die drei DOS-Startdateien und die Testdatei
waren unverändert.

Der Befund gilt für eine deutsche OEM-Installation als erstes System
auf P3 FAT32 unter QEMU. FAT16, P1, P2, die Installation neben einem
bereits freigegebenen System und andere BIOS-Implementierungen bleiben
offen.

## Plattenvergleiche

Das IDE-Protokoll zählt alle geschriebenen Sektoren einschließlich Wiederholungen. Die letzten beiden Spalten erfassen die Unterschiede zwischen der jeweiligen Ausgangsplatte und dem ausgeschalteten Endstand über alle 8 GB. Jeder reine Festplattenstart lief auf einer eigenen Kopie mit dem angegebenen Startcode.

| Sitzung | Geschriebene Sektoren | Zugriffe außerhalb P3 (Schreiben) | Geänderte Sektoren | Geänderte Bytes |
| --- | ---: | --- | ---: | ---: |
| CD-Setup | 305.088 | MBR × 4, EBR 1 × 2, EBR 2 × 2, EBR 3 × 2 | 274.205 | 117.470.983 |
| Erstes F5 | 49.884 | RBSTATE.B, MBR | 28.145 | 13.212.149 |
| Zweites F5 | 141.417 | – | 38.462 | 16.686.220 |
| Drittes F5 und Testdatei | 15.439 | – | 11.350 | 5.043.234 |
| F5 → V | 1.718 | RBSTATE.A | 555 | 170.233 |
| Freigabe | 2 | RBCFG.A, RBSTATE.B | 2 | 48 |
| Windows-MBR | 1.174 | – | 80 | 9.646 |
| DE-Menü | 1.162 | – | 75 | 8.216 |
| EN-Menü | 1.163 | – | 74 | 8.209 |

### SHA-256

| Bereich | SHA-256 |
| --- | --- |
| P1 unverändert | `8274dfceb620fbf219a21ab0048d337d15289bde695db85791ae1c73afd15164` |
| P2 unverändert | `11a2a413f83f8a1331f691fcd1e7dfdc1a711eca0774a771a42db93521fc4b23` |
| L1 unverändert | `2a80b36faeef7ab375bc06ea9b526d0ffd2d5bc96ab94fc822bfc20dd84c94f4` |
| L3 unverändert | `9ac245ddadae15642d85bc398858ad1e993f3f0cd3794b1d168ef340d1fc1812` |
| P3 bei Übergabe | `2a34c321e784d80c3dd271c2c7db00d410924c4a5b101e1228072323bbea7b6a` |
| L2 bei Übergabe | `1895c6e62bf99c16e390039bc69e5f5383c9d73b8cd620a6d5a7d1e64ebd4932` |
| P3 nach Freigabe | `6df71571f6f4ac37c00833c99402d6080494f6bda715e79504cfbff184f056fc` |
| L2 nach Freigabe | `d406a05cbecb3b384bd989580e9aba75cc8e2c63a310c2b2747eb3c225363e23` |
| LBA 0 nach CD-Setup | `8d78d132c9e11f06b025dbe9e7de89d0286f3315e4049632aa6bafaae4626413` |
| LBA 0 nach Erstes F5 | `9bcb8da45e69873ce0ea6083dc7cf1f379dcc32cd7ddce129cdd3e5da0fc09e7` |
| LBA 0 nach Freigabe | `9bcb8da45e69873ce0ea6083dc7cf1f379dcc32cd7ddce129cdd3e5da0fc09e7` |
| LBA 0 nach DE-Menü | `64e3c6a32a5144d2f0b5cbbbc558a80b359fc4c812b4d796412dfb56e2a5e9a4` |
| LBA 0 nach EN-Menü | `64e3c6a32a5144d2f0b5cbbbc558a80b359fc4c812b4d796412dfb56e2a5e9a4` |
| P3-Bootsektor nach Freigabe | `bcc44920a268283f9f523666bea36d75d5232a30f49bcf40777502df499afde1` |
