# Windows 95 B OSR2.0 auf P2 und die Unterschiede zu OSR2.1

[English](InstallerWin95B20.md) · [Kompatibilität](InstallerCompatibility.md) · [OSR2.1](InstallerWin95B.de.md)

**28. Dezember 2026.** Die deutsche OSR2.0-CD schloss die Installation
auf P2 mit FAT32 ab. Über den Windows-MBR und beide RetroBoot-Menüs
startete Windows bis zum Desktop. Die bisherige Auswahl **2**, **2**
funktioniert für beide deutschen B-CDs. Beide installierten denselben
MBR-Startcode, aber unterschiedliche Fassungen von `IO.SYS`. Nach
einem Austausch der Datei galt der bisherige Prüfcode nicht mehr.

## Zwei deutsche CDs

Die Ausgaben bezeichnen hier die vorliegenden Datenträger. Die Datumsangaben
stammen aus ISO 9660. Auf der ersten CD fehlt der USB-Zusatz. Beim
[OSR2.1-Test](InstallerWin95B.de.md) blieb er ungenutzt. Keine der CDs
hatte einen El-Torito-Starteintrag.

| Inhalt | OSR2.0 | OSR2.1 |
| --- | --- | --- |
| Bezeichnung und Datum | `WINDOWS95B`, 05.09.1996 | `DEW95_FULL`, 01.05.1997 |
| Dateien insgesamt / unter `WIN95` | 2.462 / 54 | 2.463 / 56 |
| Nur auf dieser CD außerhalb von `WIN95` | `AUTORUN.INF`, `AUTORUN/AUTORUN.EXE`, zwei Dateien in `OTHER/IE30` | `OTHER/IE302/MSIE302.EXE`, zwei Dateien in `OTHER/USB` |
| Nur auf dieser CD unter `WIN95` | Keine | `WINBOOT.SYS`, `RMM.PDR` |

Alle 2.458 gemeinsamen Dateien stimmten in Länge und SHA-256 überein,
darunter alle 30 CAB-Archive unter `WIN95`. Die beiden zusätzlichen
Einzeldateien wirkten sich auch ohne Aufruf von `USBSUPP.EXE` aus.

## Identische Ausgangslage

Auf der [8-GB-Referenzplatte](../profiles/rb-8g-chs255.json) gab es eine
Zuordnung. **2**, **2** wählte P2 und `win95osr2`. Nur P2 war sichtbar,
mit FAT32, Typ `0x0B`, LBAs 3.148.740–6.297.479 und 4 KiB je Cluster.
In getrennten Kaltstarts schrieb der deutsche Assistent zwei Sektoren für
Entwurf und Plan, danach 13 für die Vorbereitung. Bei abgetrennter
Sicherung schrieb die englische CD zur Übergabe einen Zustandssektor.
Der Hash der Sicherung blieb gleich. Alle drei Plattenstände stimmten
vollständig mit den unabhängig berechneten Sollwerten überein.

Die Installation begann mit einer Kopie des berechneten Übergabestands.
Der Vergleich mit der tatsächlichen Übergabe und der früheren Übergabe
an OSR2.1 ergab auf der ganzen Platte **null abweichende Bytes**. Die
Rettung über F8, der gesperrte F5-Neustart und der verfrühte F6-Aufruf
blieben jeweils ohne Schreibzugriff.

Die private Offline-VM verwendete QEMU 10.0.13, TCG, `pc-i440fx-8.2`, CPU
`486`, SeaBIOS 1.16.3, IDE, Standard-VGA und keine Netzwerkkarte. Windows
lief mit 32 MiB RAM. Die schreibgeschützte Startdiskette nutzte
`WINBOOT.SYS` als `IO.SYS` und `COMMAND.COM` aus `PRECOPY1.CAB` der
OSR2.0-CD. `SMARTDRV` kam von derselben CD, HIMEM, OAKCDROM und MSCDEX
von einer Windows-98-Startdiskette. Das leere `C:` meldete `5272-42F5`
und 1.608.982.528 freie Bytes. Nach `SMARTDRV` lief `D:\WIN95\SETUP.EXE`
mit ScanDisk, Standardauswahl und normaler TCG-Zeitsteuerung bis zum
ersten Neustart. Ziel war `C:\WINDOWS`. Die zusätzliche Startdiskette
entfiel. Jeder weitere Start nutzte eine eigene Kopie eines ausgeschalteten Gasts.

## Woran lässt sich die Installation erkennen?

| Beobachtung vor einem USB-Update | OSR2.0-CD | OSR2.1-CD |
| --- | --- | --- |
| Systemeigenschaften | `4.00.950 B` | `4.00.950 B` |
| DOS-Fenster, `VER` | `4.00.1111` | `4.00.1111` |
| `SYSTEM.DAT`, `VersionNumber` | `4.00.1111` | `4.00.1111` |
| `SYSTEM.DAT`, `SubVersionNumber` | Leerzeichen + `B` | Leerzeichen + `B` |
| Quelle von `IO.SYS`, je 214.836 Bytes | `WINBOOT.SYS` aus `PRECOPY1.CAB` | Einzeln vorliegende `WINBOOT.SYS` |
| `RMM.PDR` | 13.229 Bytes, `4.0.0.950` | 13.294 Bytes, `4.0.0.1112` |

Beide Registrierungsdateien enthielten dieselben Zeichenketten mit
passenden Längenfeldern. Beide installierten Fassungen von `IO.SYS`
stimmten bytegenau mit der jeweiligen Quelle überein. Die spätere
`RMM.PDR` entsprach der Einzeldatei auf der zweiten CD. Zehn weitere
Dateien waren auf beiden Platten identisch. Dazu zählten `MSDOS.SYS`,
`COMMAND.COM`, `WIN.COM`, `EXPLORER.EXE`, `KERNEL32.DLL`, `SHELL32.DLL`,
`USER.EXE` und die drei unten aufgeführten Treiber.

### Woher 4.03.1214 kommt

Dieser Befund stammt aus der **Prüfung des Pakets**. Der USB-Zusatz
wurde auf keinem der beiden Systeme installiert. In `OTHER/USB/USBSUPP.EXE` auf der
zweiten CD steckt `WDMUSB.EXE` mit der Datei `DETROIT.INF`.
Die Standardinstallation ruft dort `DetroitVersion_add.reg` auf und
setzt `VersionNumber` unter `HKLM\Software\Microsoft\Windows\CurrentVersion`
auf **`4.03.1214`**. Zur Deinstallation sieht `RestoreVersion.reg`
wieder `4.00.1111` vor, dazu in `SubVersionNumber` ein Leerzeichen
und ein kleines `b`.

Das Paket enthält auch Programmdateien. `KERNEL32.DLL`, `NTKERN.VXD`
und `VMM.VXD` tragen die Dateiversion `4.3.0.1212`. Bei `USBD.SYS`,
`USBHUB.SYS`, `UHCD.SYS` und `OPENHCI.SYS` ist es `4.3.0.1214`.
Laut [Microsoft KB158238][ver] zeigen die Systemeigenschaften auch mit
dem Zusatz weiterhin B. Als Merkmale nennt Microsoft den Eintrag
**USB Supplement to OSR2** unter Software und die Version von
`NTKERN.VXD`. [KB181661][files] führt die Dateien des Pakets auf.
CD-Ausgabe, installierter USB-Zusatz und einzelne Dateiversionen
lassen sich somit getrennt dokumentieren.

[ver]: https://www.betaarchive.com/wiki/index.php/Microsoft_KB_Archive/158238
[files]: https://www.betaarchive.com/wiki/index.php/Microsoft_KB_Archive/181661

## Der erste Neustart und der IOS-Fehler

| OSR2.0 ab demselben Kopierstand | Direkt über den Windows-MBR | Deutsche CD, F5 |
| --- | --- | --- |
| Normale TCG-Zeitsteuerung | IOS-Schutzfehler | IOS-Schutzfehler |
| `-icount shift=3,align=off,sleep=on` | Konfiguration abgeschlossen | Konfiguration abgeschlossen |

Das CPU-Modell blieb `486`. Es kamen keine Windows-Patches zum Einsatz.
Die fehlgeschlagenen Starts hatten den MBR bereits beschrieben. Für
jeden weiteren Versuch diente eine frische Kopie. Die geänderte
Zeitsteuerung reichte auf beiden Startwegen für die Konfiguration aus.

Ein zweiter Direktstart mit normalem Takt bestätigte den IOS-Fehler
bei OSR2.0. Bei OSR2.1 blieb ein Versuch nach der Aktualisierung der
Konfigurationsdateien stehen, ein weiterer meldete den IOS-Fehler.
Je ein zusätzlicher Direktstart mit QEMU `-d int` zeigte bei beiden
Ausgaben den IOS-Fehler und genau **einen x86-Divisionsfehler**
(`v=00`, `i=0`). Mit Befehlszählung erreichten beide protokollierten
Starts die Hardwareerkennung ohne einen solchen Eintrag. Dort endeten
die Diagnoseversuche.

Bei zwei weiteren Kaltstarts vom jeweiligen Kopierstand ohne CD zeichnete
QEMU mit `-d int,in_asm` auch den auslösenden Befehl auf. Beide Starts
zeigten die IOS-Meldung. Die Ausnahme trat an derselben Gastadresse
auf wie zuvor. Der Befehl
`DIV` teilte jeweils den vorzeichenlosen Wert 10.000.000.000 in
`EDX:EAX` durch 2 in `ECX`. Der Quotient 5.000.000.000 überschreitet
das 32-Bit-Maximum von 4.294.967.295. Damit löste ein
[Überlauf des Quotienten][div] bei einem Divisor ungleich null die
Ausnahme aus. Die früheren Protokolle zeigten an derselben Stelle
die Divisoren 1 und 2.

Die Beobachtung passt zu der in [Microsoft KB192841][kb] beschriebenen
Zeitschleife beim AMD K6-2 ab 350 MHz. Beide CDs lieferten identische
Versionen von `IOS.VXD`, `ESDI_506.PDR` und `SCSIPORT.PDR`, jeweils
`4.0.0.1111`. Das Update nennt dafür `4.00.1113`, `4.00.1118` und
`4.00.1112`. Die IOS-Meldung und der Rechenfehler passen zu diesem Befund.
Eine Zuordnung der Adresse über Treibersymbole steht aus. Die Ursache
der früheren Ausfälle von RTM und OSR1 bleibt offen. Eine Entsprechung
in MHz lässt sich daraus nicht ableiten.

[kb]: https://www.betaarchive.com/wiki/index.php/Microsoft_KB_Archive/192841
[div]: https://eun.github.io/Intel-Pentium-Instruction-Set-Reference/data/div.html

## Vom Kopieren bis zur Freigabe

1. Beim Kopieren mit normaler Zeitsteuerung schrieb Setup außerhalb von
   P2 **zweimal** dieselbe Folge von Sektoren. Die dezimalen LBAs waren
   `0, 10474380, 11518605, 11647125, 0`.
   Alle drei EBRs blieben im Ergebnis unverändert. Von den ersten 440
   Bytes in LBA 0 änderte Windows 349. Die Bytes 440–511 einschließlich
   Plattenkennung, Partitionstabelle und Signatur blieben erhalten.
   MBR und P2-Sektoren +0, +1, +2, +6, +7 und +8 stimmten bytegenau
   mit dem Kopierstand von OSR2.1 überein.
2. Mit Befehlszählung schrieb der erste **F5**-Neustart über die deutsche
   CD Zustand B, Generation 6. Anschließend änderte Windows die Bytes
   220–223 im MBR. Beim zweiten **F5**-Start über die englische CD
   blieben alle Schreibzugriffe in P2. Nach Erreichen des Desktops
   entstand die Prüfdatei `C:\WINDOWS\RB95.TXT`.
3. **F5 → V** auf der deutschen CD zeigte den unabhängig berechneten
   Prüfcode und speicherte Zustand A, Generation 7. Nach der Übergabe
   zeigte der Windows-Editor die erwartete Zeile. Nach dem Herunterfahren
   stimmte der Code weiterhin. Ein Abbruch vor dem Neustart, dem Prüfstart
   oder der Freigabe sowie F6 vor der Freigabe ließen die jeweiligen
   Testkopien unverändert.
4. Die Freigabe auf der englischen CD schrieb Konfiguration A, Generation 3
   (LBA 11.518.953), danach Zustand B, Generation 8 (LBA 11.518.965).
   Die deutsche CD erkannte beim Kaltstart mit F5 die freigegebene P2
   mit VBR-CRC32 `0x6191CE30` und schrieb nichts.

Nach der Freigabe unterschieden sich die beiden Windows-MBRs nur an den
Positionen 221–223. Die sechs Bytes ab Position 218 lauteten bei OSR2.0
`00 00 80 30 56 21` und bei OSR2.1 `00 00 80 34 29 09`. Die
Laufwerksnummer stimmte überein, die Uhrzeit wich ab. Von den sechs
genannten P2-Sektoren unterschied sich lediglich Byte 493 im aktiven
FSInfo-Sektor (+1), innerhalb des Zählers freier Cluster. Uhrzeit und
freier Platz eignen sich nicht zur Bestimmung der Ausgabe.

### Nur IO.SYS ausgetauscht

Auf einer Kopie vor der Freigabe änderte der Austausch des Inhalts von
`IO.SYS` gegen die Fassung von OSR2.1 genau **628 Bytes in drei Sektoren**.
Die erste Abweichung lag an Dateiposition 20.982, die letzte bei 21.685.
Der Vergleich der gesamten Platte bestätigte, dass alles andere gleich
blieb, einschließlich MBR-Uhrzeit, Verzeichniseintrag und FAT-Kette.
F5 lehnte den bisherigen Prüfcode ab und schrieb **keinen Sektor**.

Der [Regressionstest](../tools/test_installer_verify.py) verwendet eine
synthetische Datei mit 214.836 Bytes. Er prüft die Position 20.982, das
letzte Dateibyte bei 214.835 und das erste Byte hinter dem Dateiende bei
214.836. Beide Änderungen innerhalb der Datei sperren die Bestätigung.
Eine Änderung hinter dem Dateiende lässt den Freigabedialog weiterhin zu.

## F6-Einbau und Reparatur

F6 sicherte in beiden Sprachen zuerst den vollständigen Windows-MBR
und den Prüfnachweis auf L2 bei LBA 11.518.969 und 11.518.970. Der
letzte der 77 Schreibzugriffe betraf LBA 0. Beide 8-GB-Platten stimmten
vollständig mit den unabhängig berechneten Ergebnissen überein. F6
schrieb bei der Prüfung nach dem Kaltstart nichts.

| Änderung nach dem Einbau, in beiden Sprachen geprüft | Ergebnis |
| --- | --- |
| Exakt gesicherter Windows-MBR wiederhergestellt | Reparatur schrieb nur LBA 0 |
| Unterbrochener Wechsel mit 119 Bytes RetroBoot vor dem Rest des Windows-MBR | Reparatur schrieb nur LBA 0 |
| Windows-MBR mit gültiger Uhrzeit der anderen Installation | Abgelehnt, kein Schreibzugriff |
| Alle 440 Bytes des Startcodes auf null gesetzt | Abgelehnt, kein Schreibzugriff |
| Gesicherter MBR durch den MBR der anderen Installation ersetzt | Abgelehnt, kein Schreibzugriff |

Beide Reparaturen stellten den erwarteten Stand bytegenau wieder her.
Vor dem Einbau ließ die englische CD Mitternacht und 23:59:59 zur
Prüfung zu. Sie lehnte einen fehlenden Stempel, Laufwerk `0x81`,
ungültige BCD-Ziffern, 60 Sekunden, 24 Stunden, ein geändertes Byte
an Position 219 und einzelne Bitänderungen an den Positionen 0, 217,
224 und 439 ab. Auch der Wechsel zu einer anderen gültigen Uhrzeit
nach der Prüfung sperrte den Einbau. Alle Kontrollfälle blieben ohne
Schreibzugriff.

## Drei Starts allein von Festplatte

Auf je einer eigenen Kopie startete Windows über den freigegebenen
Windows-MBR sowie mit **Enter** im deutschen und englischen
RetroBoot-Menü. Alle drei Starts erreichten ohne CD und Diskette den
Desktop. Der Editor zeigte jeweils die erwartete Zeile. Nach dem
Herunterfahren entsprachen die zwölf oben verglichenen Dateien, die
18 Bytes lange Prüfdatei und der Startsektor dem freigegebenen Stand.
Die beiden FAT-Kopien stimmten überein und meldeten einen sauberen
Abschluss ohne E/A-Fehler.

Die Zahl der Schreibzugriffe war in allen drei Läufen gleich. Gegenüber
dem Direktstart wies P2 nach dem deutschen Menü 14 abweichende Bytes
in Zeitfeldern von Verzeichniseinträgen auf. Nach dem englischen Menü
waren es 22 Bytes, davon acht in `USER.DAT`. Alle Schreibzugriffe dieser
Starts blieben auf P2 beschränkt.

Der Befund gilt für die vorliegende deutsche OSR2.0-CD als einziges System
auf P2 mit FAT32 in QEMU. Offen bleiben FAT16, P1/P3, der Parallelbetrieb
mit anderen Systemen, echte Hardware sowie die tatsächliche Installation
und Entfernung des USB-Zusatzes.

## Plattenvergleich

Das IDE-Protokoll zählt alle geschriebenen Sektoren einschließlich
Wiederholungen. Die letzten beiden Spalten vergleichen jeweils alle
8.000.000.000 Bytes vor und nach dem Lauf. Die letzten drei Zeilen
beginnen jeweils mit einer eigenen Platte.

| Lauf | Sektoren geschrieben | Schreibzugriffe außerhalb P2 | Sektoren geändert | Bytes geändert |
| --- | ---: | --- | ---: | ---: |
| Kopieren | 169.927 | 4 MBR, 6 EBR | 154.918 | 66.633.981 |
| Erstes F5, DE | 30.578 | 1 RBSTATE.B, 1 MBR | 20.608 | 7.744.471 |
| Zweites F5, EN | 5.057 | 0 | 3.879 | 1.226.491 |
| Prüfstart, DE | 2.233 | 1 RBSTATE.A | 1.479 | 468.479 |
| Freigabe, EN | 2 | 1 RBCFG.A, 1 RBSTATE.B | 2 | 50 |
| Windows-MBR | 2.184 | 0 | 1.429 | 449.966 |
| DE-HDD-Menü | 2.184 | 0 | 1.429 | 449.966 |
| EN-HDD-Menü | 2.184 | 0 | 1.429 | 449.966 |

### SHA-256

| Bereich | SHA-256 |
| --- | --- |
| P1 unverändert | `8274dfceb620fbf219a21ab0048d337d15289bde695db85791ae1c73afd15164` |
| P3 unverändert | `a130db24a7ef58a3c5e8df5e1576d83cc106b3d54a30eba4b306b8a16232e3d9` |
| L1 unverändert | `2a80b36faeef7ab375bc06ea9b526d0ffd2d5bc96ab94fc822bfc20dd84c94f4` |
| L3 unverändert | `9ac245ddadae15642d85bc398858ad1e993f3f0cd3794b1d168ef340d1fc1812` |
| P2 bei Übergabe | `c05767ac46d36779f08a68972726f9b0966d0843420ea2578538a290e380832b` |
| L2 bei Übergabe | `d6025f36700075899cd2a11324ec4d75ff21f3f6fbc1579a4c6aa4c688b94a8a` |
| P2 nach Freigabe | `3ecf4c9bf4b5c56784af0fb9d0714687327ff1e169dc9594b6f0f90ca302e60f` |
| L2 nach Freigabe | `e867feb2d51bd1c43feaa8bd9b398f1ac31efd9de9764a4f38c70e7e46c8d8bf` |
| LBA 0 nach dem Kopieren | `6aaab1e2b8fbf0f61f5defe67d11f1718a5230927a28d0616fc804d71816b923` |
| LBA 0 nach Freigabe | `d61e95806cca2e58df590019b27ef62bdcec6cfc96d8d73dce5d44d93137d59e` |
| LBA 0 nach F6, DE und EN | `acc22cd4bb7f31e45af7105f4812dd3c968597c730978e1e677a642a50a438a8` |
| P2-Startsektor nach Freigabe | `256ca4dbc8882df5ad4049f3d5f29082f0777f25095f1ba959be188b2bf85ada` |
| RetroBoot-Installer.zip | `8c86d69e552e7bcd55885e3ddff8fc2d0ec1e10949f10324ab660f9b2d8966e0` |
