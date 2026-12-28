# Windows 95 RTM auf P1

[English](InstallerWin95RTM.md) · [Kompatibilitätsmatrix](InstallerCompatibility.md)

## Ziel und Installationsmedium

Die deutsche OEM-CD von Windows 95 (Datenträger `WINDOWS95`, August
1995) lief als einziges System. Im Assistenten steht **1** für P1 und
**5** für das eingebaute Profil `win95rtm`. Die Partition belegt die LBAs
63–3.148.739 und verwendet CHS-FAT16 vom Typ `0x06`. P2 und P3 blieben
frei. In beiden Sprachen erlaubte die Vorschau P1 und sperrte P2 mit
FAT32. Beide Prüfungen blieben jeweils ohne Schreibzugriff.

Die Offline-VM verwendete QEMU 10.0.13 mit TCG, SeaBIOS 1.16.3,
`pc-i440fx-8.2`, CPU `486`, 32 MiB RAM, Standard-VGA und IDE. Eine
Netzwerkkarte war nicht eingerichtet. Die virtuelle Platte umfasste
8.000.000.000 Byte. Das erste Setup lief mit der normalen TCG-Uhr.
Jeder Neustart beendete den Prozess. Der nächste Lauf begann mit einer
Kopie des vorherigen Plattenstands.

Der CD fehlte ein El-Torito-Starteintrag. Eine temporäre schreibgeschützte
Startdiskette enthielt WINBOOT.SYS als IO.SYS, COMMAND.COM und SMARTDRV
von der CD sowie OAKCDROM.SYS und MSCDEX für den CD-Zugriff. Vor dem
Setup meldete `VER` die Version 4.00.950. C: war leer, die Seriennummer
des Dateisystems lautete `0x5242490E`. Frei waren 1.611.890.688 Byte.
Die CD erschien als D:.

```dos
A:\SMARTDRV
D:
CD \WIN95
SETUP
```

Setup führte ScanDisk und die Standardinstallation in C:\WINDOWS aus.
Online-Dienst, Mail, Fax und die Erstellung einer Startdiskette blieben
abgewählt. Das Testpaket enthält weder Windows-Dateien noch die
Startdiskette oder die installierte Platte.

## Änderungen vor dem ersten Windows-Start

Der deutsche Assistent speicherte den Entwurf und bestätigte den Plan
mit angeschlossener Sicherungsplatte. Die Vorbereitung schrieb sieben
Sektoren. Nach dem Abtrennen der Sicherung schrieb die englische CD
bei der Übergabe den Zustand A mit Generation 5. Die Sicherung blieb
unverändert. Der Diskettenstart lief parallel auf einer vom Host erzeugten
Kopie des erwarteten Übergabestands. Der vollständige Vergleich mit der
vom Assistenten vorbereiteten Platte bestätigte jedes Byte. F8 ließ die
Platte unverändert. F5 und F6 sperrten die leere Übergabe ohne Schreibzugriff.

Außerhalb von P1 durchlief Setup zweimal dieselbe Folge von fünf
Schreibzugriffen.

1. LBA 0
2. Die EBRs an den LBAs 10.474.380, 11.518.605 und 11.647.125
3. Erneut LBA 0

Alle drei EBRs stimmten am Ende bytegenau mit dem Ausgangsstand überein.
Vom 440 Byte langen Startcode änderten sich **202 Byte**, bei
[Windows 95 B waren es 349](InstallerWin95B.de.md). Die Bytes 440–511
einschließlich Plattenkennung und Partitionstabelle blieben erhalten.
Im Startsektor von P1 stand danach `MSWIN4.0`. FAT16-Aufteilung und
Seriennummer blieben gleich. Beide FAT-Kopien stimmten überein.
Die CRC32 des Partitionsstartsektors betrug `0x237222CE`.

## Kaltstarts vom gleichen Plattenstand

Ein Abbruch nach der Prüfung mit F5 auf der englischen CD ließ die
Platte unverändert. Die folgenden drei Läufe begannen jeweils auf einer
Kopie vom Ende der Kopierphase. F5 schrieb den Zustand B mit Generation 6
und startete P1. Die Windows-CD ersetzte die RetroBoot-CD. Danach schrieb
Windows pro Lauf einmal auf LBA 0.

| CD und Zeitsteuerung | MBR-Bytes 218–223 in Speicherreihenfolge | Beobachtung |
| --- | --- | --- |
| Vor F5 | `00 00 00 00 00 00` | Kopierphase beendet |
| Deutsch, TCG-Standard | `00 00 80 28 48 17` | Stillstand bei „Windows wird geladen“ |
| Englisch, TCG-Standard | `00 00 80 00 49 17` | Gleicher Stillstand |
| Deutsch, Instruktionszählung | `00 00 80 50 50 17` | Hardware, Zeitzone und Druckerassistent |

Die ersten beiden Versuche blieben nach den gleichen 7.953
Sektorschreibvorgängen stehen. Beide Kopien schieden aus der weiteren
Prüfung aus. Mit `-icount shift=3,align=off,sleep=on` lief die Einrichtung
weiter. Die Zeitzone wurde übernommen, der Druckerassistent abgebrochen.

Ein Kontrolllauf startete denselben Kopierstand mit dem Windows-MBR
und eingelegter Windows-CD direkt von der Festplatte. Beim TCG-Standard
blieb auch er bei „Windows wird geladen“ stehen. Nach Abzug des ersten
F5-Zugriffs auf L2 waren die verbleibenden 7.952 Schreibzugriffe in
beiden F5-Läufen und im Kontrolllauf in Reihenfolge, LBA und Länge
identisch. Der Kontrolllauf änderte 5.209 Sektoren, davon außerhalb von
P1 allein LBA 0. Die Bytes 218–223 lauteten `00 00 80 14 05 18`.
Damit lässt sich der Stillstand auch ohne RetroBoot reproduzieren. Die
genaue Ursache bleibt offen.

Im MBR unterschieden sich gegenüber dem Kopierstand nur die Bytes
220–223. Laufwerksnummer und BCD-Uhrzeit folgen dem Muster von OSR2.1.
Der feste Startcode unterscheidet sich. [F6](InstallationState.md#recognition-before-the-first-write)
prüft die vier variablen Bytes gesondert. Nur für die Berechnung des
Prüfwerts über die ersten 440 Byte werden sie auf null gesetzt. Das
erste freigegebene Ziel muss das eingebaute RTM-Profil auf FAT16 sein.
Ein privater Eintrag mit demselben Namen oder Code reicht dafür nicht.

## Zweiter F5-Start und Versionsprüfung

Die englische CD startete P1 erneut und wurde nach der Übergabe
ausgeworfen. Der Desktop erschien. Ab der erfolgreichen Hardwareerkennung
liefen alle Windows-Starts mit derselben Einstellung für den virtuellen
Takt. In C:\WINDOWS liefen folgende Befehle.

```dos
ver
vol
echo retroboot p1 95rtm>rb95.txt
type rb95.txt
```

`VER` meldete `4.00.950`, `VOL` die Seriennummer `5242-490E`. Nach
dem regulären Herunterfahren enthielt die Datei genau die Testzeile mit
CRLF. Beide FAT-Kopien stimmten überein, das Clean-Bit war gesetzt.
Beim zweiten Neustart gab es nur Schreibzugriffe innerhalb von P1. Der
MBR und alle vier Kontrollsätze blieben unverändert.

| Quelle der Versionsangabe | Ergebnis |
| --- | --- |
| Eingabeaufforderung des installierten Windows, `VER` | `4.00.950` |
| Systemeigenschaften nach dem Start über beide HDD-Menüs | `4.00.950` |
| Dateiversionen von EXPLORER.EXE, KERNEL32.DLL, USER.EXE und SHELL32.DLL | `4.0.0.950` |
| Feste Versionsfelder in COMMAND.COM im Block ab Dateioffset 14.619 | `4.0.0.256` |

Der letzte Wert stammt aus dem Block mit den Anfangsbytes `BD 04 EF FE`
in der 95.382 Byte langen COMMAND.COM. Er steht dort sowohl im Feld für
die Datei- als auch für die Produktversion. Die Versionsmeldung des
laufenden Systems wurde separat erfasst. Alle fünf Dateien aus der
Tabelle sowie IO.SYS, MSDOS.SYS und WIN.COM waren nach dem Kopieren,
nach der Hardwareerkennung und nach dem zweiten Start bytegleich.

## Probestart und Freigabe

Die deutsche CD zeigte die Prüfseite unter **F5 → V**. Beim Abbruch
blieb die gesamte VDI bytegleich. Auf einer frischen Kopie stimmte der
angezeigte Prüfcode mit der unabhängig aus MBR, Konfiguration, Bootsektor
und Startdateien berechneten Zahl überein. Nach dem Auswerfen der CD
öffnete der Windows-Editor `C:\WINDOWS\RB95.TXT` und zeigte die Testzeile.
Außerhalb von P1 schrieb der Probestart nur RBSTATE.A, Generation 7.

Nach dem Herunterfahren blieb ein Abbruch vor der letzten Bestätigung
auch mit passendem Prüfcode ohne Schreibzugriff. F6 sperrte die
Installation weiterhin. Beide Tests ließen die gesamte VDI unverändert.
Die Freigabe auf der englischen CD änderte 47 Byte in zwei Sektoren.
RBCFG.A erreichte Generation 3 und RBSTATE.B Generation 8. Die deutsche
CD erkannte die Freigabe beim Kaltstart ohne Schreibzugriff.

## Windows-MBR und RetroBoot-Festplattenmenüs

Drei unabhängige Kopien der freigegebenen Platte starteten ohne
CD- oder Diskettenlaufwerk. Der Kontrolllauf nutzte den Windows-MBR.
Auf den beiden anderen Kopien lief zuvor F6 von der deutschen bzw.
englischen CD.

### Installation und Reparatur mit F6

Beide CDs prüften den Startcode, die Laufwerksnummer und die Uhrzeit.
Der normalisierte SHA-256-Wert lautete
`36645aa7246f89fbb5e50c3785e67a0df5d051bd75c43bdecd4338e5a7161da6`.
Die ersten beiden Schreibzugriffe sicherten den gesamten Windows-MBR
mit Zeitstempel an LBA 11.518.969 und den Vergleichsdatensatz an
LBA 11.518.970. Eine unabhängige Berechnung aus MBR, Konfiguration,
FAT16-Startsektor und drei Startdateien ergab denselben Datensatz.
Erst der letzte Schreibzugriff ersetzte den Startcode an LBA 0.
Die Bytes 440–511 blieben erhalten. Beide 8-GB-Abbilder stimmten
vollständig mit der jeweiligen Vorhersage überein.

| Prüfung | Schreibzugriffe DE | Schreibzugriffe EN | Ergebnis |
| --- | ---: | ---: | --- |
| Startcode von Windows 95 B mit RTM-Zeitstempel vor der Installation | 0 | 0 | Gesperrt |
| Installation auf der freigegebenen RTM-Kopie | 77 | 77 | Installiert |
| Kontrolle nach Kaltstart | 0 | 0 | Intakt |
| Erste 440 Byte nach Installation auf null gesetzt | 0 | 0 | Gesperrt |
| Windows-MBR mit anderer gültiger Uhrzeit zurückgeschrieben | 0 | 0 | Gesperrt |
| Exakt gesicherten Windows-MBR zurückgeschrieben | 1 | 1 | LBA 0 repariert, gesamte Platte wie erwartet |
| Uhrzeit in der Sicherung geändert | 0 | 0 | Gesperrt |

Die geänderten Stempelbytes lauteten `80 51 33 09`. Vor der Installation
erreichten Mitternacht, 23:59:59 und 09:33:51 auf der englischen CD die
Bestätigungsseite. Eine andere gültige Uhrzeit **nach** der Prüfung
sperrte die Installation. Das galt auch für Laufwerk `0x81`, 60 Sekunden,
ungültiges BCD, 24 Stunden, einen fehlenden Stempel, ein geändertes
Präfix und einzelne Bitänderungen an den Offsets 0, 217, 224 und 439.
Alle diese Kontrollen blieben ohne Schreibzugriff.

### Start von der Festplatte

Beide Menüs zeigten die einzige freigegebene Installation als
**Windows 95 RTM** auf P1 mit FAT16 und VBR `0x0000003F`.
**Enter** startete Windows. Bei allen drei Festplattenstarts zeigte
der Editor die Testzeile. Nach beiden Menüstarts öffneten sich auch
die Systemeigenschaften. Nach regulärem Herunterfahren waren
Testdatei, Startsektor und drei Startdateien unverändert. Die FATs
stimmten überein, das Clean-Bit war gesetzt. Der jeweilige MBR und
alle übrigen Bytes außerhalb von P1 blieben unverändert.

Der Nachweis gilt für die getestete deutsche OEM-CD als erstes System
auf P1 in QEMU. Andere Medien, P2/P3, eine Installation neben einem
bereits freigegebenen System, andere BIOS-Versionen und echte Hardware
bleiben offen.

## Plattenvergleiche

Die IDE-Spur zählt jeden geschriebenen Sektor einschließlich Wiederholungen. Die letzten beiden Spalten vergleichen jeweils alle 8 GB vor dem Start und nach dem Herunterfahren. Die drei Festplattenstarts nutzten getrennte Kopien. Die Tabelle zeigt den erfolgreichen Ablauf.

| Lauf | Geschriebene Sektoren | Schreibzugriffe außerhalb P1 | Geänderte Sektoren | Geänderte Byte |
| --- | ---: | --- | ---: | ---: |
| Kopierphase | 89.258 | 4 MBR, 6 EBR | 76.378 | 32.814.013 |
| Erster F5-Start, DE | 21.224 | 1 RBSTATE.B, 1 MBR | 10.792 | 5.098.078 |
| Zweiter F5-Start, EN | 2.105 | 0 | 895 | 371.332 |
| Probestart, DE | 1.326 | 1 RBSTATE.A | 762 | 304.080 |
| Freigabe, EN | 2 | 1 RBCFG.A, 1 RBSTATE.B | 2 | 47 |
| Windows-MBR | 1.180 | 0 | 722 | 286.170 |
| HDD-Menü DE | 1.312 | 0 | 722 | 286.281 |
| HDD-Menü EN | 1.312 | 0 | 722 | 286.281 |

### SHA-256

| Bereich | SHA-256 |
| --- | --- |
| P2 unverändert | `11a2a413f83f8a1331f691fcd1e7dfdc1a711eca0774a771a42db93521fc4b23` |
| P3 unverändert | `a130db24a7ef58a3c5e8df5e1576d83cc106b3d54a30eba4b306b8a16232e3d9` |
| L1 unverändert | `2a80b36faeef7ab375bc06ea9b526d0ffd2d5bc96ab94fc822bfc20dd84c94f4` |
| L3 unverändert | `9ac245ddadae15642d85bc398858ad1e993f3f0cd3794b1d168ef340d1fc1812` |
| P1 bei Übergabe | `8fb4c336072b56ed1cb35fee977e1214db917e657f4816cc0835a62aad6b49e4` |
| L2 bei Übergabe | `aaf6423c46ff1f18d726a35706cae7ba7723df3b4e03ab77924468d7ce75fb35` |
| P1 nach Freigabe | `b8db3da5b810b12196610284d342acaa60ecec0baa50b869e31fe73dd71c673e` |
| L2 nach Freigabe | `7cff11fe251ea57b75987e6e4fba5f9cd29a4b3e99c028c56970577fd8bf457c` |
| LBA 0 nach Kopierphase | `8a9a884dd143b7483853df90095d9fea50d922208ba2956711f496b3ad932939` |
| LBA 0 nach erstem F5-Start | `564b5570860136a3f13afdff0639157a2ae8b14eb6e6a8077400f15390428d72` |
| LBA 0 nach Freigabe | `564b5570860136a3f13afdff0639157a2ae8b14eb6e6a8077400f15390428d72` |
| LBA 0 nach Menü DE | `ef07a3d6bf750ed22d39925eb3c975107c336c9c173a53e23e5d84ef39319f8e` |
| LBA 0 nach Menü EN | `ef07a3d6bf750ed22d39925eb3c975107c336c9c173a53e23e5d84ef39319f8e` |
| P1-Startsektor nach Freigabe | `8980974ac9c5b0589319c907165938c86f5706a2bb7183c0b68360e1d59f8630` |
