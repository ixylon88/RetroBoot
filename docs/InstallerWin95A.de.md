# Windows 95 A (OSR1) auf P1

[English](InstallerWin95A.md) · [Kompatibilitätsmatrix](InstallerCompatibility.md) · [Vergleich mit RTM](InstallerWin95RTM.de.md)

Die deutsche CD `GER_CDFULL` führte auf P1 bis zum Windows-Desktop.
**Die Systemeigenschaften zeigten `4.00.950a`.** Der Befehl `VER` und der
MBR-Startcode lieferten dieselben Ergebnisse wie bei RTM.
Der Assistent führt beide Ausgaben als eigene Profile. F6 kann den
Startcode beider Ausgaben mit derselben Prüfung erkennen.

## Datenträger und Installation

Die Referenzplatte umfasste 8.000.000.000 Byte. **1**, **6** wählten
P1 und das eingebaute Profil `win95osr1`. Nur P1 war zugewiesen, mit
CHS-FAT16, Typ `0x06`, LBA 63–3.148.739. Beide Sprachfassungen
sperrten die Auswahl von P2 mit FAT32 ohne Schreibzugriff.

Die private Offline-VM lief unter QEMU 10.0.13 mit TCG, SeaBIOS 1.16.3,
`pc-i440fx-8.2`, CPU `486`, 32 MiB RAM, Standard-VGA, IDE und ohne
Netzwerkkarte. Jeder Neustart beendete den Emulatorprozess. Der nächste
Lauf verwendete eine separate Kopie der stillstehenden Platte.

Der deutsche Assistent speicherte den Entwurf und übernahm den Plan
mit zwei Schreibzugriffen. Die Vorbereitung von P1 benötigte sieben
weitere. Nach dem Abtrennen der Sicherung schrieb die englische CD
bei der Übergabe nur RBSTATE.A mit Generation 5. Nach jedem Schritt
stimmte die gesamte Platte mit der unabhängigen Berechnung überein.
Die Sicherung blieb unverändert. Die Installation begann auf einer
bytegleichen Kopie des Übergabestands. Die Rettungsfunktion **F8** und
die gesperrten **F5**- und **F6**-Pfade auf dem leeren Ziel schrieben
nichts. Auch der Abbruch des ersten englischen F5-Neustarts nach der
Kopierphase ließ die gesamte Platte unverändert.

Die CD hatte keinen El-Torito-Starteintrag. Eine temporäre,
schreibgeschützte Diskette enthielt WINBOOT.SYS als IO.SYS, COMMAND.COM
und SMARTDRV von der OSR1-CD sowie HIMEM.SYS, OAKCDROM.SYS und MSCDEX
von einer Windows-98-Startdiskette. C: war leer und hatte 1.611.890.688
Byte frei. D: trug den Namen `GER_CDFULL`. Die Kopierphase lief mit der
Standardeinstellung von TCG.

```dos
A:\SMARTDRV
D:
CD \WIN95
SETUP
```

Nach ScanDisk folgte die Standardinstallation in `C:\WINDOWS`. Mail, Fax,
Onlinedienst und die Erstellung einer Startdiskette entfielen. Das
Testpaket enthält weder Windows-Dateien noch Installationsmedien des
Gastsystems oder eine fertig installierte Platte.

## MBR und Partitionsstartsektor

Setup schrieb **zweimal** dieselbe Folge außerhalb von P1. Auf LBA 0
folgten die EBRs an LBA 10.474.380, 11.518.605 und 11.647.125 und
danach erneut LBA 0. Alle drei EBRs waren am Ende bytegenau erhalten.
Im MBR änderten sich 202 Byte, alle im Bereich 0–439. Plattenkennung
und Partitionstabelle blieben erhalten. Der vollständige MBR und der
Startsektor von P1 stimmten nach der Kopierphase jeweils mit dem
[RTM-Ergebnis](InstallerWin95RTM.de.md#sha-256) überein. Das OEM-Feld
lautete `MSWIN4.0`, die VBR-CRC32 betrug `0x237222CE`. FAT16-Geometrie
und Seriennummer blieben erhalten.

## Erster Neustart mit drei Zeiteinstellungen

Alle fünf Versuche gingen von derselben Kopie nach der Dateiübertragung
aus. Die Direktstarts nutzten den Windows-MBR und die Windows-CD. F5
schrieb über die jeweilige RetroBoot-CD RBSTATE.B mit Generation 6 und
übergab an P1. Danach kam die Windows-CD ins Laufwerk. Jeder Lauf schrieb
den MBR einmal. Gegenüber dem Stand nach dem Kopieren änderten sich darin
ausschließlich die Bytes 220–223.

| Startweg | QEMU-Zeitsteuerung | MBR-Bytes 218–223 in Speicherreihenfolge | Geschriebene Sektoren | Ergebnis |
| --- | --- | --- | ---: | --- |
| Windows-MBR | Standard | `00 00 80 39 17 20` | 7.969 | Stillstand |
| F5, EN | Standard | `00 00 80 41 18 20` | 7.970 | Stillstand |
| Windows-MBR | `shift=3` | `00 00 80 35 23 20` | 15.191 | Registrierungsfehler |
| F5, DE | `shift=3` | `00 00 80 37 20 20` | 15.193 | Registrierungsfehler |
| F5, DE | `shift=4` | `00 00 80 11 23 20` | 21.237 | Hardware eingerichtet, Neustart angefordert |

Mit der Standardeinstellung stimmten nach dem F5-Statuseintrag alle
7.969 Schreibzugriffe in Reihenfolge, LBA und Länge mit dem Direktstart
überein. Mit der RTM-Einstellung `-icount shift=3,align=off,sleep=on`
unterschieden sich die beiden Schreibfolgen, doch beide Starts führten
zum selben Registrierungsfehler. Beide Fehlerbilder traten auch ohne
RetroBoot auf. Die genaue Ursache bleibt offen.

Der erfolgreiche Versuch verwendete `-icount shift=4,align=off,sleep=on`.
Nach der Bestätigung der Zeitzone endete der Druckerassistent per Abbruch.
Alle weiteren Windows-Starts behielten die Einstellung bei. Die Installation
lief von der unveränderten Kopie aus weiter, ohne Wiederherstellung der
Registrierung und ohne Windows-Patch. Die Änderung betraf allein QEMU.

## Zweiter Neustart und Versionsangaben

Die englische CD startete P1 über F5 und wurde nach der Übergabe
ausgeworfen. Windows erreichte den Desktop. `VOL` meldete `5242-490E`.
Im DOS-Fenster unter `C:\WINDOWS` legte `echo retroboot p1 osr1>rb95a.txt`
die Prüfdatei an. Nach dem regulären Herunterfahren enthielt die Datei
die erwartete Zeile mit genau einem CRLF. MBR und L2 blieben unverändert.
Beide FAT-Kopien stimmten überein, das Clean-Bit war gesetzt.

| Quelle | Messwert |
| --- | --- |
| `VER` auf der Startdiskette und im installierten Windows | `4.00.950` |
| Systemeigenschaften auf dem Desktop | `4.00.950a` |
| EXPLORER.EXE, KERNEL32.DLL und USER.EXE, Dateiversionen | `4.0.0.950` |
| SHELL32.DLL, Datei- und Produktversion | `4.0.0.951` und `4.0.0.950` |
| COMMAND.COM, Datei- und Produktversion | `4.0.0.256` |

Die festen Versionsblöcke beginnen mit der Bytefolge `BD 04 EF FE` an
Dateiposition 803.580 in SHELL32.DLL und 14.619 in COMMAND.COM. Diese
fünf Dateien sowie IO.SYS, MSDOS.SYS und WIN.COM waren nach Kopierphase,
Hardwareeinrichtung und zweitem Neustart jeweils bytegleich.

## Probestart und Freigabe

Der Abbruch des Probestarts über **F5**, **V** ließ die gesamte Platte
unverändert. Auf einer frischen Kopie stimmte der vom deutschen
Assistenten angezeigte Code mit der unabhängigen Berechnung überein.
Nach Bestätigung und Übergabe wurde die CD ausgeworfen. Windows
öffnete die Prüfdatei im Editor und fuhr regulär herunter. Außerhalb
von P1 wurde nur RBSTATE.A mit Generation 7 geschrieben.

Auch der Abbruch nach Eingabe des richtigen Codes ließ die gesamte
Platte unverändert. Bis zur Freigabe sperrte F6 die Installation.
Die englische CD schrieb zur Freigabe RBCFG.A mit Generation 3 und
RBSTATE.B mit Generation 8. Insgesamt änderten sich 48 Byte. Die
deutsche CD erkannte die Freigabe beim Kaltstart ohne Schreibzugriff.

## Installation und Reparatur mit F6

F6 prüft für die eingebauten Profile RTM und OSR1 auf FAT16 denselben
440 Byte langen Startcode. Die Laufwerksnummer `0x80` und die Uhrzeit
im BCD-Format werden gesondert geprüft. Ersetzt die Vergleichsrechnung
nur die Bytes 220–223 durch Nullen, ergibt sich bei beiden Ausgaben
derselbe SHA-256-Wert
`36645aa7246f89fbb5e50c3785e67a0df5d051bd75c43bdecd4338e5a7161da6`.
Private Ableitungen beider Vorlagen erben diese Freigabe nicht.

Beide CDs sicherten zuerst den vollständigen Windows-MBR samt
Zeitstempel an LBA 11.518.969. Es folgte der Vergleichsdatensatz an
LBA 11.518.970. Eine unabhängige Berechnung aus MBR, Konfiguration,
Startsektor von P1 sowie IO.SYS, MSDOS.SYS und COMMAND.COM ergab
denselben Datensatz. Der letzte Schreibzugriff schaltete LBA 0 um.
Die Bytes 440–511 blieben erhalten. Bei beiden Sprachen stimmten
alle 8.000.000.000 Byte mit der Vorhersage überein.

| Prüfung an einer Kopie | Schreibzugriffe DE | Schreibzugriffe EN | Ergebnis |
| --- | ---: | ---: | --- |
| Startcode von Windows 95 B mit OSR1-Zeitstempel | 0 | 0 | Gesperrt |
| Freigegebene OSR1-Installation | 77 | 77 | Bootloader installiert |
| Prüfung nach Kaltstart | 0 | 0 | Intakt |
| Erste 440 Byte nach Installation auf null gesetzt | 0 | 0 | Gesperrt |
| Windows-MBR mit anderer gültiger Uhrzeit zurückgespielt | 0 | 0 | Gesperrt |
| Exakter Windows-MBR zurückgespielt | 1 | 1 | LBA 0 repariert, gesamte Platte wie erwartet |
| Andere gültige Uhrzeit in der Sicherung | 0 | 0 | Gesperrt |

Vor der Installation erreichte die englische CD mit Mitternacht,
23:59:59 und 09:33:51 (Stempelbytes `80 51 33 09`) die Bestätigung.
Der Wechsel zu einer anderen gültigen Uhrzeit nach der Prüfung sperrte
das Umschalten. Auch Laufwerk `0x81`, 60 Sekunden, ungültige BCD-Ziffern,
24 Stunden, ein fehlender Stempel, eine Änderung an Position 219 und
einzelne Bitänderungen an den Positionen 0, 217, 224 und 439 führten
zur Sperre. Alle diese Prüfungen blieben ohne Schreibzugriff.

## Start allein von Festplatte

Drei getrennte Kopien starteten ohne Disketten- oder optisches Laufwerk.
Die erste startete direkt über den Windows-MBR der freigegebenen Platte.
Bei den anderen beiden startete **Enter** im deutschen und englischen
RetroBoot-Menü Windows 95 OSR1 von P1. Alle drei erreichten den Desktop
und zeigten die erwartete Zeile im Editor. Die Systemeigenschaften
meldeten nach beiden Menüstarts `4.00.950a`. Nach jedem Herunterfahren
stimmten Prüfdatei, acht Systemdateien und Startsektor von P1 mit der
Referenz überein. Beide FAT-Kopien waren gleich und das Clean-Bit
gesetzt. Kein Schreibzugriff erreichte MBR, EBRs oder andere Partitionen.

Das Ergebnis gilt für diese deutsche CD als erstes System auf P1 in
QEMU. Andere Medien, P2/P3, der Parallelbetrieb mit weiteren freigegebenen
Systemen, andere BIOS-Implementierungen und reale Hardware bleiben offen.

## Plattenvergleiche

Die IDE-Aufzeichnung zählt jeden geschriebenen Sektor einschließlich
Wiederholungen. Die letzten beiden Spalten vergleichen jeweils alle
8 GB vor und nach jedem Schritt des erfolgreichen Durchlaufs. Für die
drei Festplattenstarts gab es je eine eigene Ausgangskopie.

| Lauf | Geschriebene Sektoren | Schreibzugriffe außerhalb P1 | Geänderte Sektoren | Geänderte Byte |
| --- | ---: | --- | ---: | ---: |
| CD-Kopie | 95.417 | 4 MBR, 6 EBR | 81.729 | 34.979.567 |
| Erstes F5, DE | 21.237 | 1 RBSTATE.B, 1 MBR | 11.135 | 5.244.343 |
| Zweites F5, EN | 2.291 | 0 | 1.061 | 411.707 |
| Probestart, DE | 1.413 | 1 RBSTATE.A | 860 | 336.167 |
| Freigabe, EN | 2 | 1 RBCFG.A, 1 RBSTATE.B | 2 | 48 |
| Windows-MBR | 1.314 | 0 | 562 | 203.652 |
| HDD-Menü DE | 1.314 | 0 | 562 | 203.653 |
| HDD-Menü EN | 1.314 | 0 | 562 | 203.653 |

### SHA-256

| Bereich | SHA-256 |
| --- | --- |
| P2 unverändert | `11a2a413f83f8a1331f691fcd1e7dfdc1a711eca0774a771a42db93521fc4b23` |
| P3 unverändert | `a130db24a7ef58a3c5e8df5e1576d83cc106b3d54a30eba4b306b8a16232e3d9` |
| L1 unverändert | `2a80b36faeef7ab375bc06ea9b526d0ffd2d5bc96ab94fc822bfc20dd84c94f4` |
| L3 unverändert | `9ac245ddadae15642d85bc398858ad1e993f3f0cd3794b1d168ef340d1fc1812` |
| P1 bei Übergabe | `8fb4c336072b56ed1cb35fee977e1214db917e657f4816cc0835a62aad6b49e4` |
| L2 bei Übergabe | `fab6a5d01711931a1a921006f7d16ac83d1dc91a74bf5b3549f22d4e5b933568` |
| P1 nach Freigabe | `8feb7021b67780b8cef74c416ae81689a8e532369d6cdb97e386c1a268abfacc` |
| L2 nach Freigabe | `94c13ca798efe7e8197b34bce2a7bebb66606f01b298eb39fdf6b5adecf64b75` |
| LBA 0 nach CD-Kopie | `8a9a884dd143b7483853df90095d9fea50d922208ba2956711f496b3ad932939` |
| LBA 0 nach erstem F5 | `b7a64df90002987062f0e387292ff05db76aa4f0550164decd97c4da25e52d43` |
| LBA 0 nach Freigabe | `b7a64df90002987062f0e387292ff05db76aa4f0550164decd97c4da25e52d43` |
| LBA 0 nach DE-Menü | `ef07a3d6bf750ed22d39925eb3c975107c336c9c173a53e23e5d84ef39319f8e` |
| LBA 0 nach EN-Menü | `ef07a3d6bf750ed22d39925eb3c975107c336c9c173a53e23e5d84ef39319f8e` |
| Startsektor P1 nach Freigabe | `8980974ac9c5b0589319c907165938c86f5706a2bb7183c0b68360e1d59f8630` |
