# Windows Me auf P3

[English](InstallerWinME.md) · [Versionsmatrix](WindowsIdentification.de.md) · [Installationsmatrix](InstallerCompatibility.md)

**29. Dezember 2026.** Die deutsche Windows Millennium Edition lief in
einer privaten QEMU-VM ohne Netzwerk. P3 war das einzige Ziel. Der
Versuch mit einem [eigenen Profil](InstallerProfiles.md#saved-identities-and-compatibility)
dient der Versionsbestimmung. Das mitgelieferte Auswahlmenü bleibt
unverändert.

## Testplatte und Profil

QEMU 10.0.13 lief mit TCG, `pc-i440fx-8.2`, SeaBIOS, Standard-VGA,
einer IDE-Platte und ohne Netzwerkkarte. Der Assistent lief mit einem
486er und 16 MiB, Windows mit einem Pentium II und 64 MiB. Auf der
[8-GB-Referenzplatte](../profiles/rb-8g-chs255.json) umfasst P3 die
LBAs 6.297.480 bis einschließlich 10.474.379. Das Dateisystem ist
FAT32 mit Typ `0x0B` und 4-KiB-Clustern. P1, P2 und die drei logischen
Laufwerke waren während der Installation versteckt.

Diese Befehle beschreiben den privaten Katalog im Format 4 in einer
frischen Arbeitskopie. Im Menü wählte **3** die Partition P3 und
anschließend **7** das Profil Windows Me.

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

### Plattenvergleich vor dem Start von Setup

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

## Start von CD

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

## Vor dem ersten Neustart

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

## Dateien auf CD und auf der Festplatte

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

## Erster Neustart über F5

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

## Zweiter Neustart über F5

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

## Dritter Neustart über F5 und Kaltstarts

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

## Registry und Laufzeitmessungen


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

## Grenzen

Nach dem dritten Start über F5 meldete der Geräte-Manager Code 24 beim
Plug-&-Play-BIOS und ein Warnsymbol beim Grafikadapter. Im Arbeitsplatz
fehlte das CD-ROM-Laufwerk. Die Ursache blieb offen. Bei den Kaltstarts
bootete der Windows-MBR mit aktiver P3. RetroBoot-Probestart, Freigabe,
F6 und Start über ein installiertes RetroBoot-Menü stehen für Me noch aus.
