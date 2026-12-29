# Windows Me auf P3

[English](InstallerWinME.md) · [Versionsmatrix](WindowsIdentification.de.md) · [Installationsmatrix](InstallerCompatibility.md)

**29. Dezember 2026.** Das [mitgelieferte Profil](../profiles/os/winme.json)
verwendet die Taste **7** und den Profilcode 7. Der
[zweite Durchlauf](#mitgeliefertes-profil) verwendete eine frische P3
und dieselbe deutsche CD wie die frühere Versionsmessung. Beide
Versuche haben eigene Testplatten und Installationsdatensätze.

## Versuch mit privatem Profil

Der erste Versuch mit einem [eigenen Profil](InstallerProfiles.md#saved-identities-and-compatibility)
diente der Versionsbestimmung und fand vor der Aufnahme ins Menü statt.

### Testplatte und Profil

QEMU 10.0.13 lief mit TCG, `pc-i440fx-8.2`, SeaBIOS, Standard-VGA,
einer IDE-Platte und ohne Netzwerkkarte. Der Assistent lief mit einem
486er und 16 MiB, Windows mit einem Pentium II und 64 MiB. Auf der
[8-GB-Referenzplatte](../profiles/rb-8g-chs255.json) umfasst P3 die
LBAs 6.297.480 bis einschließlich 10.474.379. Das Dateisystem ist
FAT32 mit Typ `0x0B` und 4-KiB-Clustern. P1, P2 und die drei logischen
Laufwerke waren während der Installation versteckt.

Diese Befehle beziehen sich auf den Stand `0804422`. Der Editor
legte damals Kataloge im Format 4 an. In neuen Katalogen ist `winme`
heute reserviert. Im damaligen Versuch wählte **3**, **7** die Kopie.

```sh
python3 tools/profile_editor.py init
python3 tools/profile_editor.py copy win98se winme --code 490 --title "Windows Me"
python3 tools/profile_editor.py set winme --allow 32 --prefer 32
python3 tools/build_profile_kit.py --file build/PROFILES.JSN
```

Der Assistent speicherte das Profil intern als `win98se/winme` mit
dem Code 490. Im Menü stand `Windows Me`. Der Code kennzeichnet die
Auswahl im privaten Katalog. Er hat für die Versionsbestimmung keinen
eigenen Beweiswert.

#### Plattenvergleich vor dem Start von Setup

Parallel zum Assistenten entstand aus den erwarteten Sektoren ein
zweites Abbild mit der gespeicherten Schreibweise `base/id`. Windows
Setup startete von einer Kopie dieses rekonstruierten Übergabestands.
Nach jedem der drei Schritte stimmten alle 8.000.000.000 Byte beider
virtueller Platten überein. Verglichen wurde der logische Inhalt.
Die Zähler enthalten auch wiederholte Zugriffe.

| Schritt im Assistenten | Sprache | Gelesene Sektoren | Schreibbefehle |
| --- | --- | ---: | ---: |
| Entwurf und Plan speichern | DE | 8.456.948 | 2 |
| P3 vorbereiten | DE | 8.662.675 | 13 |
| An das Installationsmedium übergeben | EN | 4.230.705 | 1 |

### Start von CD

CD 1 umfasste 392.679.424 Byte mit dem SHA-256-Wert
`358fd40c7e3c14a2a5fca0ac4d66d2cf2a76624315debe62ca13f84c4df22937`.

**2 → 1** startete Setup von der CD. Wie schon bei
[Windows 98](InstallerWin98FE.de.md) meldete das Text-Setup auf dem
leeren Ziel „MS-DOS-fremde Betriebssystemdateien“. Die Vorauswahl war
**Dateien entfernen**. Zweimal **F3** führte zurück nach `D:\WIN9X`.
Bis dahin gab es keinen Schreibzugriff auf die Festplatte.
In diesem Verzeichnis folgten die Prüfung von Ziel und Quelle und der
manuelle Start.

```dos
DIR C:
DIR SETUP.EXE
SETUP /IE
```

Das Hauptverzeichnis war leer. Die Seriennummer lautete `5222-5EB9`,
der freie Speicher betrug 2.134.372.352 Byte. Nach ScanDisk startete
der grafische Assistent. Gewählt waren `C:\WINDOWS`, Standard,
Standardkomponenten und Deutschland. Es wurde weder ein Löschen noch
eine Partitionierung oder Formatierung bestätigt.

### Vor dem ersten Neustart

Beim angeforderten Neustart hielt QEMU an. Die IDE-Aufzeichnung zählte
914.383 Schreibbefehle. Zehn davon lagen außerhalb von P3. Zweimal lief
dieselbe Folge aus fünf Schreibbefehlen ab. Zuerst schrieb Setup
LBA 0, dann die drei EBRs an den LBAs 10.474.380, 11.518.605 und
11.647.125 und zuletzt erneut LBA 0.

Gegenüber dem Übergabestand hatten sich 859.434 Sektoren geändert.
Außerhalb von P3 unterschied sich nur **LBA 0**. Die drei EBRs waren
unverändert. Im MBR änderten sich 348 Byte, alle vor Offset 440.
Platten-ID, reservierte Bytes, Partitionstabelle und Signatur blieben
erhalten. Die Bytes 218–223 lauteten noch `00 00 00 00 00 00`.

| Sektor nach dem Kopieren | SHA-256 über 512 Byte |
| --- | --- |
| MBR | `8d78d132c9e11f06b025dbe9e7de89d0286f3315e4049632aa6bafaae4626413` |
| Bootsektor von P3 | `b963d661282d195d817ac7964e7c18d6bada10a36b007afa0974e4443640ee13` |

Der MBR stimmt mit den Werten direkt nach dem Kopieren bei
[98 FE](InstallerWin98FE.de.md) und [98 SE](InstallerWin98SE.de.md)
überein. Für deren Bootsektor auf P3 ist ein anderer Hash dokumentiert,
obwohl alle drei die Kennung `MSWIN4.1` tragen. Der MBR allein kann
diese drei Ausgaben nicht unterscheiden.

In den reservierten Sektoren von P3 änderten sich 0, 1, 2, 6, 7 und 8.
Die BPB-Bytes 11–64 und die Seriennummer blieben erhalten. Beide FATs,
die Bootsektoren und ihre jeweiligen Fortsetzungssektoren stimmten
paarweise überein. Die zwei FSInfo-Sektoren meldeten unterschiedliche
Werte für den freien Speicher.

### Dateien auf CD und auf der Festplatte

Bei diesen vier Dateien aus `WIN9X` lauteten Datei- und Produktversion
jeweils `4.90.0.3000`. Das galt für die entpackten Dateien und für die
Installation vor dem ersten Neustart. Die Pfade beziehen sich auf
`C:\WINDOWS`.

| Quelle | Installierter Pfad | Byte | SHA-256 der entpackten Datei von CD |
| --- | --- | ---: | --- |
| `WIN_12.CAB` | `SYSTEM\KERNEL32.DLL` | 552960 | `7d713a0624699420d1b4ba3d4e952f1efd3d1a13447708b25b1f51627ba4d8c9` |
| `WIN_16.CAB` | `SYSTEM\KRNL386.EXE` | 127427 | `415f1694ff6ea0644d2ca00b80c0492d387ca17d1edb6e048c9858b448018e96` |
| `WIN_17.CAB` | `SYSTEM\USER.EXE` | 558447 | `d67c3c28941e2fb1897220be0f3ad89b485c52a3834c31c3de573b1af7c28be9` |
| `WIN_17.CAB` | `WINVER.EXE` | 3747 | `67355f55fe15e5d123baf13074916593f704ffbe3f5840426b739335d2c4fe50` |

Beide Kernel und `WINVER.EXE` stimmten bytegenau mit ihren Quellen
überein. Bei `USER.EXE` wichen 53 Byte in drei Zeichenketten ab (IDs
514, 515 und 518 in der NE-Zeichenkettentabelle 33). Die Versionsressource
blieb gleich. Eine Suche nur nach dem Hash der Datei von CD hätte die
installierte Datei von genau dieser CD also übersehen.

Eine zweite `KRNL386.EXE` in `MINI.CAB` stimmte mit der 75.490 Byte
großen Datei aus dem [englischen WfW 3.1](WindowsIdentification.de.md#ein-installiertes-verzeichnis-vergleichen)
überein. Der installierte Kernel kam aus `WIN_16.CAB`. Selbst auf einer
einzelnen CD kann die Suche nach dem Dateinamen den falschen Kernel
liefern.

### Erster Neustart über F5

Die deutsche Installations-CD zeigte `P3  Windows Me  FAT32`, den
Partitionsbootsektor an LBA `0x00601788` und die Platten-ID
`0x52424931`. F5 setzte `RBSTATE.B` auf L2 an LBA 11.518.965 von
Generation 4 auf 6. Das Protokoll erreichte `RB INSTALLER RESTART BOOT`.
Eine Sekunde später ersetzte CD 1 die Installations-CD von RetroBoot.
Windows aktualisierte die Konfigurationsdateien, richtete die
Treiberdatenbank ein und startete die Plug-and-Play-Erkennung.

Ein erster Versuch hielt bei der Schlüsseleingabe an. Das ermöglicht
einen Vergleich vor Abschluss des Assistenten. Zwei vollständige
Vergleiche bei unveränderten E/A-Zählern bestätigten die Kopie der
ruhenden Platte. In diesem Versuch waren bereits die drei unten
aufgeführten Registry-Werte und der W4-Container vorhanden.

Der weitere Test begann auf einer neuen Kopie der Platte vom Stand
vor dem ersten Neustart. Die deutsche CD führte denselben F5-Schritt
aus. Mit einem passenden Produktschlüssel schloss der Assistent die
Eingabe ab und Windows forderte einen weiteren Neustart an.
Die rechte Spalte zeigt den Stand an diesem zweiten Neustart.

| Messwert | Vor dem ersten Neustart | Nach dem ersten F5 |
| --- | --- | --- |
| MBR-Bytes 218–223 | `00 00 00 00 00 00` | `00 00 80 05 29 01` |
| `SYSTEM\VMM32.VXD` | W3, 464.878 Byte | W4, 1.044.620 Byte |
| `SYSTEM\VMM32\NTKERN.VXD` | `4.90.0.3000`, 203.994 Byte | Keine einzelne Datei mehr |
| Separate `VMM.VXD` in `SYSTEM` oder `SYSTEM\VMM32` | Fehlt | Fehlt |

Von den 31.724 IDE-Schreibbefehlen nach dem Neustart lagen zwei
außerhalb von P3. Der erste änderte `RBSTATE.B`. Befehl 7.934 schrieb
auf LBA 0. Von 10.890 veränderten Sektoren lagen ebenfalls nur diese
zwei außerhalb von P3. Im MBR änderten sich ausschließlich die Offsets
220–223. Sie passen zum [Muster für Laufwerksnummer und Uhrzeit](InstallerWin98SE.de.md).
Der Partitionsbootsektor, beide Kernel und
`WINVER.EXE` blieben gegenüber dem Stand nach dem Kopieren bytegleich.
In `USER.EXE` änderten sich weitere 32 Bytes in den Zeichenketten 514
und 518. Die Dateiversion blieb unverändert. Eine Prüfsumme über diese
Datei kann also bereits vom Stand des Assistenten abhängen.

### Zweiter Neustart über F5

Die englische RetroBoot-CD zeigte Generation 6. Nach der Übergabe an
P3 ersetzte die Windows-CD wieder die RetroBoot-CD. Das private Profil
löst die [Freigabe der Diskettenemulation](InstallerWin98SE.de.md)
für die integrierten Windows-98-Profile nicht aus. Dennoch schloss
Setup die Einrichtung der Startmenü-Verknüpfungen ab. Nach der
Aktualisierung der Systemeinstellungen forderte es einen Neustart an.

Alle 199.781 IDE-Schreibbefehle lagen innerhalb von P3. Der vollständige
Plattenvergleich ergab 68.711 veränderte Sektoren, alle auf P3.
MBR und Partitionsbootsektor blieben unverändert. Beide Kernel,
`USER.EXE`, `WINVER.EXE` und der W4-Container stimmten bytegenau mit
dem Stand nach dem ersten F5 überein.

### Dritter Neustart über F5 und Kaltstarts

Die deutsche RetroBoot-CD zeigte weiterhin Generation 6. Nach der
Übergabe wurde wieder CD 1 eingelegt. Windows erreichte den Desktop.
Die Systemeigenschaften zeigten `Microsoft Windows Me` und `4.90.3000`.
In der DOS-Box meldete `VER` den Text `Windows Millennium [Version 4.90.3000]`.
Die mit `VOL` ermittelte Seriennummer des Volumes stimmte mit der
vorbereiteten P3 überein.

Nach dem regulären Herunterfahren starteten zwei getrennte Kopien direkt
von Festplatte ohne eingelegte CD. Die erste Kopie war vor dem Start
unverändert. Desktop, `VER` und `VOL` bestätigten die vorherigen Befunde.
Auf die zweite Kopie kamen im ausgeschalteten Zustand zwei Prüfprogramme
nach `C:\`. Jeder Vergleich beginnt mit dem jeweiligen Ausgangsstand.
Das vorherige Hinzufügen der Prüfprogramme zählt somit nicht mit.

| Lauf bis zum Herunterfahren | IDE-Schreibbefehle | Veränderte Sektoren | Schreibzugriffe oder Unterschiede außerhalb von P3 |
| --- | ---: | ---: | ---: |
| Dritter Start über F5 | 49.823 | 37.332 | 0 |
| Nur Festplatte | 2.354 | 254 | 0 |
| Festplatte mit Prüfprogrammen | 2.586 | 484 | 0 |

In allen drei Läufen blieben MBR und P3-Bootsektor auf dem Stand nach
dem ersten F5. Die abschließende SHA-256-Prüfsumme des MBR war
`d53a0c69b140a06daee03dcf731b410143072b01d998eab0f0affe1ac9318115`.

### Registry und Laufzeitmessungen


Die Auswertung von `WINDOWS\SYSTEM.DAT` folgte nach dem Kopieren und
nach jedem der drei F5-Neustarts
dem Schlüsselpfad `HKLM\Software\Microsoft\Windows\CurrentVersion`
anhand der [Beschreibung des CREG-Formats](https://github.com/libyal/libcreg/blob/main/documentation/Windows%209x%20Registry%20File%20%28CREG%29%20format.asciidoc).
Die Datei wurde nur gelesen. Alle drei Zeichenketten waren bereits
vor F5 vorhanden und blieben unverändert.

| Eintrag | Gemessener Wert |
| --- | --- |
| `Version` | `Windows Millennium Edition` |
| `VersionNumber` | `4.90.3000` |
| `SubVersionNumber` | Ein Leerzeichen, Byte `20` |

Die [beiden Prüfprogramme](Win16VersionProbe.md#windows-me-cross-check)
liefen in derselben Windows-Sitzung. Das 32-Bit-Programm las die drei
obigen Registry-Werte zusätzlich über die Windows-API aus.

| Schnittstelle | Rohwert | Auswertung |
| --- | --- | --- |
| Win16 `GetVersion`, AX, zweimal gestartet | `0x5F03` | 3.95 |
| Win32 `GetVersion`, EAX | `0xC0005A04` | 4.90 aus dem unteren Wort |
| Win32 `GetVersionExA` | Hauptversion 4, Nebenversion 90, Build `0x045A0BB8`, Plattform 1 | Build 3000 aus `0x0BB8` |

Bei `GetVersion` liefert das niedrigste Byte die Hauptversion, das
nächste die Nebenversion. `0x5F` entspricht dezimal 95 und `0x5A`
dezimal 90. Wer nur den Win16-Wert ausliest, ordnet das System falsch
ein. Die [Matrix](WindowsIdentification.de.md#windows-95-98-und-me)
führt Laufzeitwerte und Dateiversionen getrennt auf.

### Grenzen dieses Versuchs

Nach dem dritten Start über F5 meldete der Geräte-Manager Code 24 beim
Plug-&-Play-BIOS und ein Warnsymbol beim Grafikadapter. Im Arbeitsplatz
fehlte das CD-ROM-Laufwerk. Die Ursache blieb offen. Bei den Kaltstarts
bootete der Windows-MBR mit aktiver P3. Hier endete der Versuch mit dem
privaten Profil. Probestart, Freigabe und F6 gehören zum zweiten Durchlauf.

## Mitgeliefertes Profil

### Auswahl und Übergabe

Der zweite Durchlauf verwendete dieselbe Plattenaufteilung, virtuelle
Hardware und CD 1 wie der [erste Versuch](#versuch-mit-privatem-profil).
Der [Katalog im Format 5](InstallerProfiles.md#file-format) enthielt
bereits `winme`. Ein privates Profil kam nicht zum Einsatz. Der deutsche
Assistent lehnte **1**, **7** auf FAT16 ab. **3**, **7** wählte P3 mit
FAT32. Der Plan enthielt eine Installation mit ID 1, Revision 1 und
Profilcode 7. Die Beschränkung auf FAT32 beschreibt den Prüfumfang
dieses Profils.

Der Assistent schrieb zwei Sektoren für Entwurf und Plan, 13 für die
Vorbereitung und einen für die Übergabe. Die Lesezahlen entsprachen
denen des ersten Versuchs. Nach jedem Schritt stimmten alle 8 GB mit
der unabhängigen Berechnung für die neue Profilkennung überein.
Die Sicherungsplatte blieb unverändert. Setup startete auf einer
Kopie des unabhängig berechneten Übergabestands.

**2 → 1** und zweimal **F3** führten wieder ohne Schreibzugriff
nach `D:\WIN9X`. Zielprüfung und `SETUP /IE` folgten dem
Ablauf des ersten Versuchs. Setup schrieb viermal auf LBA 0 und je
zweimal auf die drei EBRs. Außerhalb von P3 änderte sich nur LBA 0.
MBR und P3-Bootsektor waren nach dem Kopieren bytegleich mit den
entsprechenden Sektoren im ersten Versuch.

### Neustarts während der Installation

Beim ersten Start über **F5** setzte der erste Schreibbefehl
`RBSTATE.B` von Generation 4 auf 6. Schreibbefehl 7.934 änderte
wieder ausschließlich die MBR-Bytes 220–223. Die Bytes 218–223
lauteten nun `00 00 80 57 08 14`. Die Uhrzeit wich vom ersten Versuch
ab. Die festen Bytes entsprachen dem [Startcode von Windows 98 und
Me](../core/installer_mbr.c). Diese Prüfung bestätigt, dass der
Startcode zum ausgewählten Profil passt. Die beiden Windows-98-Ausgaben
und Windows Me lassen sich allein daran nicht unterscheiden.

Den zweiten **F5**-Start übernahm die englische CD. Alle 181.056
IDE-Schreibbefehle betrafen P3. Setup entfernte aus `MSDOS.SYS`
genau die Zeile `DoubleBuffer=2` einschließlich CRLF. Damit schrumpfte
die Datei von 1.676 auf 1.660 Bytes. MBR und P3-Bootsektor blieben
bytegleich. Der unabhängig berechnete Prüfcode wechselte dennoch von
`0x19D6981A` auf `0x360A6BCE`. Der erste Wert stimmte auch mit der
deutschen Vorschau vor diesem Neustart überein. F6 sperrte zu diesem
Zeitpunkt ohne Schreibzugriff.

Der dritte **F5**-Start von der deutschen CD erreichte den Desktop.
Das Debug-Protokoll bestätigte bei allen drei Neustarts, dass RetroBoot
das emulierte Diskettenlaufwerk vor der Übergabe freigab. Danach
erfolgte jeweils der Wechsel zu CD 1 von Windows Me. Die DOS-Box meldete
`Windows Millennium [Version 4.90.3000]` und für C: die Datenträgernummer
`5222-5EB9`. Für die späteren Starts kam eine Testdatei hinzu.

```dos
CD \WINDOWS
ECHO retroboot p3 me>RBME.TXT
TYPE RBME.TXT
```

### Prüfstart und Freigabe

Die deutsche Vorschau und der englische Prüfstart mit **F5**, **V**
zeigten übereinstimmend `0x360A6BCE`. Die englische CD blieb beim
Prüfstart im Laufwerk. RetroBoot schrieb Generation 7 in `RBSTATE.A`.
Windows erreichte den Desktop. Nach dem Herunterfahren blieben drei
Versuche ohne Schreibzugriff. Dazu gehörten der frühere Prüfcode,
ein um eine Stelle veränderter aktueller Code und der Abbruch vor
der Zustimmung. F6 sperrte weiterhin ohne Schreibzugriff.

Die Freigabe von der deutschen CD änderte nur `RBCFG.A` und
`RBSTATE.B` (Generation 8). Der Vergleich der gesamten Platte mit
den beiden unabhängig berechneten Datensätzen ergab keine Abweichung.
Ein Kaltstart von der englischen CD bestätigte die Freigabe ohne
Schreibzugriff.

### Installation und Reparatur des Festplattenmenüs

Beide Sprachfassungen starteten mit je einer Kopie der freigegebenen
Platte. Die folgenden F6-Prüfungen bestanden auf beiden CDs.

- Änderungen an den Bytepositionen 0, 217, 219, 220, 224 und 439,
  ein fehlender Zeitstempel, ungültige BCD-Ziffern sowie unzulässige
  Stunden, Minuten oder Sekunden sperrten die Installation ohne
  Schreibzugriff. Die Uhrzeiten `00 00 00` und `59 59 23` (Sekunden,
  Minuten, Stunden) erreichten die Vorschau. Ein Wechsel zu einer
  anderen gültigen Zeit zwischen Vorschau und Bestätigung stoppte
  die Installation vor dem ersten Schreibzugriff.
- F6 sicherte zuerst den vollständigen Windows-MBR auf L2 und schrieb
  zuletzt LBA 0. Die 77 Schreibbefehle folgten der erwarteten Reihenfolge.
  Die gesamte Platte entsprach der unabhängigen Berechnung. Die Bytes
  440–511 blieben erhalten. Ein erneuter F6-Aufruf las die Platte nur.
- Zwei Kopien simulierten einen zurückgespielten Windows-MBR und einen
  nach 119 Bytes unterbrochenen Wechsel. Beide Reparaturen schrieben
  nur LBA 0 und stellten die installierte Platte bytegenau wieder her.
  Eine abweichende gültige Windows-Uhrzeit, leerer Startcode oder ein
  veränderter gesicherter MBR sperrten die Reparatur ohne Schreibzugriff.

### Startergebnis und Grenzen

Beide Festplattenmenüs zeigten **P3 · Windows Me · FAT32** mit LBA
`0x00601788`. **Enter** führte ohne eingelegte CD bis zum Desktop.
Eine weitere Kopie vom Ende des dritten Setup-Neustarts startete
direkt über den Windows-MBR. Alle drei Starts bestätigten die Version,
die Datenträgernummer von C: und den Inhalt von `C:\WINDOWS\RBME.TXT`.
Alle Schreibzugriffe des Gasts blieben auf P3.

Beide FAT-Kopien stimmten überein. Das Dateisystem war nach dem
Herunterfahren als sauber markiert. Die folgenden zehn Dateien blieben
gegenüber dem dritten Neustart bytegleich. Das galt für Prüfstart,
Freigabe, F6 und beide Menüstarts sowie für die Kopie mit Direktstart.

- Stammverzeichnis — `IO.SYS`, `MSDOS.SYS`, `COMMAND.COM`
- `WINDOWS` — `WIN.COM`, `WINVER.EXE`, `RBME.TXT`
- `WINDOWS\SYSTEM` — `KRNL386.EXE`, `KERNEL32.DLL`, `USER.EXE`, `VMM32.VXD`

**Prüfumfang.** Damit ist die Einzelinstallation auf P3 mit FAT32 in
QEMU bis zum Festplattenstart geprüft. Beim dritten F5-Start und beim
Direktstart über den Windows-MBR meldete der Geräte-Manager Code 24
für das Plug-and-Play-BIOS und Code 23 für Standard-VGA. Im Arbeitsplatz
fehlte das CD-ROM-Laufwerk. Die Meldungen traten bereits vor F6 auf.
QEMU meldete unter TCG außerdem eine fehlende Datei `kvmvapic.bin`.
Die Ursache der Gerätewarnungen bleibt offen. Andere Ziele, mehrere
aufeinanderfolgende Installationen und physische Hardware erfordern
eigene Tests.

### Schreibzugriffe und Plattenvergleich

Jede Zeile vergleicht die gesamte Platte mit ihrem eigenen Ausgangsstand.
Die IDE-Spalte zählt auch wiederholte Schreibbefehle. Die letzte Spalte
nennt nur die außerhalb von P3 geänderten Sektoren. Die beiden
Menüstarts verwenden je eine Kopie der mit F6 eingerichteten Platte.
Der Start mit dem Windows-MBR verwendet eine eigene Kopie.

| Durchlauf | IDE-Schreibbefehle | Geänderte Sektoren | Davon außerhalb von P3 |
| --- | ---: | ---: | --- |
| Setup von CD | 914.279 | 859.354 | MBR |
| F5 Nr. 1 · DE | 30.784 | 10.844 | MBR, `RBSTATE.B` |
| F5 Nr. 2 · EN | 181.056 | 68.279 | – |
| F5 Nr. 3 · DE und Testdatei | 43.400 | 31.166 | – |
| Prüfstart · EN | 2.254 | 257 | `RBSTATE.A` |
| Freigabe · DE | 2 | 2 | `RBCFG.A`, `RBSTATE.B` |
| Windows-MBR | 2.996 | 606 | – |
| F6 · DE | 77 | 77 | L2 und MBR |
| F6 · EN | 77 | 77 | L2 und MBR |
| Festplattenmenü · DE | 2.211 | 103 | – |
| Festplattenmenü · EN | 2.370 | 104 | – |

### Prüfsummen

P1, P2, L1 und L3 hatten bei der Übergabe, nach der Freigabe und nach
beiden Menüstarts dieselben Prüfsummen. Die angegebenen MBR-Werte
umfassen jeweils den vollständigen Sektor von 512 Bytes.

| Bereich | SHA-256 |
| --- | --- |
| P1 | `8274dfceb620fbf219a21ab0048d337d15289bde695db85791ae1c73afd15164` |
| P2 | `11a2a413f83f8a1331f691fcd1e7dfdc1a711eca0774a771a42db93521fc4b23` |
| L1 | `2a80b36faeef7ab375bc06ea9b526d0ffd2d5bc96ab94fc822bfc20dd84c94f4` |
| L3 | `9ac245ddadae15642d85bc398858ad1e993f3f0cd3794b1d168ef340d1fc1812` |
| P3 bei Übergabe | `2a34c321e784d80c3dd271c2c7db00d410924c4a5b101e1228072323bbea7b6a` |
| L2 bei Übergabe | `cc8676be91361d2e596a20e97857597bcb6d5b3532ef260adcc859ee606cc884` |
| P3 nach Freigabe | `2426c55635e89ab0bb9e58744e3fb51a0414e7a6c54c9f89b97da197f40f3cd2` |
| L2 nach Freigabe | `ef15da5c08b8129b287829d2e4f8ff5953ca74cf7155ce5a38d372d635bc5e57` |
| Windows-MBR ab dem ersten F5-Start | `6da3c6785d900d51950dfb83493f0d54583dfc8687d4b87a26e2cfe8bd38e7e7` |
| P3-Bootsektor ab Ende der Kopierphase | `b963d661282d195d817ac7964e7c18d6bada10a36b007afa0974e4443640ee13` |
| MBR nach F6 · DE | `64e3c6a32a5144d2f0b5cbbbc558a80b359fc4c812b4d796412dfb56e2a5e9a4` |
| MBR nach F6 · EN | `64e3c6a32a5144d2f0b5cbbbc558a80b359fc4c812b4d796412dfb56e2a5e9a4` |
