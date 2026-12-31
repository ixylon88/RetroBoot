# Windows von 3.0 bis Me bestimmen

[English](WindowsIdentification.md) · [Installationsmatrix](InstallerCompatibility.md) · [Dateimessungen](Windows3Files.csv)

**Die Kernelversion allein reicht zur Bestimmung der Ausgabe nicht aus.**
Windows 3.11 und Windows für Workgroups 3.11 verwenden in den deutschen
Tests sogar eine bytegleiche `KRNL386.EXE`. Dasselbe gilt für die beiden
deutschen 3.1-Installationen.

Für die Zuordnung zählen vier getrennte Befunde. Welcher Datenträger lag
vor? Welche Dateien liegen im aktiven Windows-Verzeichnis? Was zeigt das
laufende System an? Welche Updates sind nachweislich installiert? Ein
vollständiger Treffer belegt einen **Vergleichsstand**. Unbekannte oder
widersprüchliche Merkmale bleiben offen. Eine abweichende Versionsanzeige
allein rechtfertigt bei einer [Neuerkennung][rescan] keine Änderung von
Startprofil, Installations-ID oder Revision.

## Windows 3.x auf der DOS-CD

**29. Dezember 2026.** Alle acht Varianten durchliefen Setup, Kaltstart
von der Festplatte, Programm-Manager im erweiterten 386-Modus und Rückkehr
zu MS-DOS 6.22. `WINVER` lief einmal am DOS-Prompt und einmal über
**Datei → Ausführen** in Windows. „Info“ steht für **Hilfe → Info** im
Programm-Manager. WfW bezeichnet Windows für Workgroups. Die letzte Spalte
zeigt das untere Wort des Rückgabewerts desselben
[Win16-Prüfprogramms](Win16VersionProbe.md) in acht separaten Starts.

| CD-Verzeichnis | Ausgabe | Sprache | DOS `WINVER` | Info | Windows `WINVER` | `GetVersion` |
| --- | --- | --- | --- | --- | --- | --- |
| `WIN30` | Windows 3.0 | DE | 3.00 | 3.0 | 3.00 | `0x0003` |
| `WIN30A` | Windows 3.0a | DE | 3.00a | 3.00a | 3.00a | `0x0003` |
| `WIN31` | Windows 3.1 | DE | 3.10 | 3.1 | 3.10 | `0x0A03` |
| `WIN311` | Windows 3.11 | DE | 3.10 | 3.11 | 3.10 | `0x0A03` |
| `WFW31DA` | WfW 3.1 | DE | 3.10 | 3.1 | 3.10 | `0x0A03` |
| `WFW31E` | WfW 3.1 | EN | 3.10 | 3.1 | 3.10 | `0x0A03` |
| `WFW311D` | WfW 3.11 | DE | 3.11 | 3.11 | 3.10 | `0x0A03` |
| `WFW311E` | WfW 3.11 | EN | 3.11 | 3.11 | 3.10 | `0x0A03` |

- **3.0 und 3.0a.** In `WIN30A\SETUP.INF` steht direkt vor
  `[win.upd.drivers]` der Hinweis auf die Aktualisierung von 3.00 auf
  3.00a. Von 252 gemeinsamen Dateinamen hatten 224 identische Inhalte.
  28 unterschieden sich, darunter `DOSX.EXE` und beide Kernel für den
  geschützten Modus. In beiden Verzeichnissen fehlen `MMSYSTEM`, `MPLAYER`
  und `MCI*`. Der Befund spricht für die [Wartungsausgabe 3.0a][update].
  Die [Multimedia Extensions][mme] bildeten eine eigene Variante auf dieser Basis.
- **Deutsches WfW 3.1.** Das deutsche Windows 3.1 liegt auf dieser CD unter
  `WIN31`. Bei `WFW31DA` erkannte Setup auf einer Kopie das vorhandene
  `C:\WINDOWS` und aktualisierte es an Ort und Stelle. Das englische
  `WFW31E` ließ sich direkt auf DOS installieren. Beide Info-Dialoge
  nannten Windows für Workgroups.
- **3.1 und 3.11.** Alle sechs 3.1x-Installationen lieferten `0x0A03`
  (Hauptversion 3, Unterversion 10). [Microsoft KB113998][kb113998]
  erläutert die Kompatibilitätsentscheidung. Beim deutschen Windows 3.11
  zeigen sogar Setup und Startlogo 3.1 an. Die Einzelberichte zu
  [3.11](InstallerWin311.de.md) und [WfW 3.11](InstallerWfw311.de.md)
  behandeln zusätzlich den Standardmodus bzw. den Dateizugriff.

### Ein installiertes Verzeichnis vergleichen

Die Tabelle zeigt die festen **Dateiversionen** aus den NE-Versionsressourcen.
Ein Strich bedeutet, dass eine solche Ressource fehlte. Die
[CSV](Windows3Files.csv) enthält für fünf Dateien je Installation
einschließlich `GDI.EXE` die Pfade, Längen, Datei- und Produktversionen
sowie die vollständigen SHA-256-Werte.

| Quelle | Kernel in Byte | `KRNL386.EXE` | `USER.EXE` | `WINVER.EXE` | `PROGMAN.EXE` |
| --- | ---: | --- | --- | --- | --- |
| `WIN30` | 60480 | — | — | — | — |
| `WIN30A` | 60512 | — | — | — | — |
| `WIN31` | 75634 | — | `3.10.0.103` | `3.10.0.103` | `3.10.0.103` |
| `WIN311` | 76848 | `3.11.0.300` | `3.11.0.2` | `3.10.0.103` | `3.10.0.103` |
| `WFW31DA` | 75634 | — | `3.10.2.102` | `3.10.2.102` | `3.10.0.103` |
| `WFW31E` | 75490 | — | `3.10.2.102` | `3.10.2.102` | `3.10.0.103` |
| `WFW311D` | 76848 | `3.11.0.300` | `3.11.0.300` | `3.11.0.300` | `3.10.0.103` |
| `WFW311E` | 76400 | `3.11.0.300` | `3.11.0.300` | `3.11.0.300` | `3.10.0.103` |

1. Im aktiven Windows-Verzeichnis die SHA-256-Werte von
   `SYSTEM\KRNL386.EXE` und `WINVER.EXE` mit den Einträgen **derselben
   Quelle** vergleichen. Die Kombination unterscheidet alle acht Proben.
   Der Kernel allein liefert sechs verschiedene Prüfsummen, `WINVER.EXE` sieben.
2. `SYSTEM\USER.EXE` und die Produktbezeichnung im Info-Dialog gegenprüfen.
   `USER.EXE` lieferte in dieser Stichprobe acht verschiedene Prüfsummen.
   Schon ein Austausch oder eine andere Sprache kann den Treffer verhindern.
   Bei allen vier deutschen 3.1x-Installationen war `PROGMAN.EXE` trotz der
   unterschiedlichen Info-Dialoge bytegleich.
3. Zusätzliche Hinweise auf WfW liefern `SYSTEM\WFWSETUP.CPL` und
   `WFWNET.DRV` bei 3.1 sowie `SYSTEM\WFWSETUP.DLL` bei 3.11. Bei beiden
   WfW-3.11-Installationen blieb `network.drv` ohne eingerichtetes Netzwerk
   leer. Ein fehlender Netzwerktreiber schließt WfW also nicht aus.

[Ein kurzer Python-Vergleich](Win16VersionProbe.md#comparing-files-without-starting-windows)
prüft alle fünf Dateien auf dem Host, ohne Windows zu starten. Beim
deutschen Windows 3.11 passten alle fünf zu `WIN311`, drei auch zu
`WFW311D` (Kernel, GDI und Programm-Manager) und zwei zu `WIN31`
(WINVER und Programm-Manager).

## Windows 95, 98 und Me

`VER` lief jeweils in einer DOS-Box unter Windows. Die nächste Spalte
gibt die Anzeige der Systemeigenschaften wieder. Dateiversionen behalten
alle vier Zahlenfelder, Anzeigen ihre jeweiligen Zusätze.

| Ausgabe | `VER` | Systemeigenschaften | `KERNEL32.DLL` | Weiteres Merkmal |
| --- | --- | --- | --- | --- |
| [95 RTM](InstallerWin95RTM.de.md) | `4.00.950` | `4.00.950` | `4.0.0.950` | `SHELL32.DLL` `4.0.0.950` |
| [95 A / OSR1](InstallerWin95A.de.md) | `4.00.950` | `4.00.950a` | `4.0.0.950` | `SHELL32.DLL` `4.0.0.951` |
| [95 B / OSR2.0](InstallerWin95B20.de.md) | `4.00.1111` | `4.00.950 B` | `4.0.0.1111` | `RMM.PDR` `4.0.0.950` (13229 B) |
| [95 B / OSR2.1](InstallerWin95B.de.md) | `4.00.1111` | `4.00.950 B` | `4.0.0.1111` | `RMM.PDR` `4.0.0.1112` (13294 B) |
| [95 C / OSR2.5][c] | `4.00.1111` | `4.00.950 C` | `4.0.0.1111` | `SHELL32.DLL` `4.72.2106.4` (IE 4.01) |
| [98 FE](InstallerWin98FE.de.md) | `4.10.1998` | `4.10.1998` | `4.10.0.1998` | `USER.EXE` `4.10.0.1998` |
| [98 SE](InstallerWin98SE.de.md) | `4.10.2222` | `4.10.2222 A` | `4.10.0.2222` | `USER.EXE` `4.10.0.2222` |
| [Me auf P3](InstallerWinME.de.md) | `4.90.3000` | `4.90.3000` | `4.90.0.3000` | `GetVersion` meldete unter Win16 3.95, unter Win32 4.90 |

- **RTM und A.** Die Produktversion der Shell blieb bei OSR1 auf
  `4.0.0.950`. Die Dateiversion änderte sich. Nach Updates belegt das
  angezeigte A allein keine OEM-Herkunft. [KB158238][kb158238] führt
  950A auch für die Handelsversion mit SP1 auf.
- **B und C.** Bei allen drei Grundinstallationen stand unter
  `HKLM\Software\Microsoft\Windows\CurrentVersion` der Wert
  `VersionNumber=4.00.1111`. `SubVersionNumber` enthielt ein Leerzeichen
  vor `B` bzw. `C`. Das C stand bereits vor dem ersten Windows-Start fest.
  Bei den [beiden B-Installationen](InstallerWin95B20.de.md) unterschieden
  sich 628 Bytes der gleich langen `IO.SYS` sowie die Datei `RMM.PDR`.
  Das sind Merkmale der geprüften Ausgangsstände. Bei [C][c] ersetzte das
  IE-Setup die 13294 Byte große `RMM.PDR` durch eine 13290 Byte große
  Datei mit derselben Version. Auch der Stand der Shell kann sich
  unabhängig von der Windows-Ausgabe ändern.
- **98 und Me.** Bei FE und SE unterscheiden sich beide Kerndateien.
  [KB158238][kb158238] nennt `4.90.3000` für Me. Die gemessenen Versionen
  auf CD 1 stammen aus `WIN9X\WIN_12.CAB` (KERNEL32), `WIN_16.CAB`
  (KRNL386) und `WIN_17.CAB` (USER). Die 75490 Byte große `KRNL386.EXE`
  in `MINI.CAB` ist bytegleich mit der aus dem englischen WfW 3.1.
  Die für Me vorgesehene Datei in `WIN_16.CAB` hat 127427 Byte.
  Genau diese Datei lag nach dem Kopieren im Systemverzeichnis.
  [Bei Me](InstallerWinME.de.md) stand `VersionNumber=4.90.3000` schon
  vor dem ersten Neustart fest, sogar bei einem Versuch, der an der
  Schlüsseleingabe endete. Die fertige Installation erreichte den Desktop
  beim Kaltstart von Festplatte. In [derselben Sitzung](InstallerWinME.de.md#registry-und-laufzeitmessungen)
  lieferte Win16 den Wert `0x5F03` und Win32 den Wert `0xC0005A04`.
  Das untere Wort des Build-Feldes von `GetVersionExA` war `0x0BB8` (3000).

### Unterschiedliche Dateiversionen innerhalb einer Installation

Der [Versuch mit drei Systemen](InstallerTrio.de.md) erlaubt eine
Gegenprobe an zwei abgeschlossenen deutschen Installationen. Die Tabelle
zeigt jeweils die **Dateiversion** aus `VS_FIXEDFILEINFO` der installierten
Datei. Die Pfade beziehen sich auf `C:\WINDOWS\SYSTEM` der jeweiligen
Primärpartition. Auf P2 war kein USB-Zusatz installiert.

| Datei | P2 · 95 B OSR2.1 | P3 · 98 SE |
| --- | --- | --- |
| `KERNEL32.DLL` | `4.0.0.1111` | `4.10.0.2222` |
| `KRNL386.EXE` | `4.0.0.1111` | `4.10.0.1998` |
| `USER.EXE` | `4.0.0.950` | `4.10.0.2222` |
| `SHELL32.DLL` | `4.0.0.1111` | `4.72.3612.1700` |
| `IOSUBSYS\RMM.PDR` | `4.0.0.1112` | `4.10.0.1998` |

- Unter **95 B** meldet `USER.EXE` noch 950. Selbst innerhalb einer Datei
  können zwei Werte voneinander abweichen. Die 13294 Byte große `RMM.PDR`
  trägt die Dateiversion `4.0.0.1112` und die Produktversion `4.0.0.1111`.
  Die 950 allein belegt keine RTM-Installation.
- Unter **98 SE** melden `KRNL386.EXE` und die 13242 Byte große `RMM.PDR`
  noch 1998. `VER`, `KERNEL32.DLL` und `USER.EXE` stimmen bei Build 2222
  überein. Eine einzelne Komponente mit 1998 belegt keine Erstausgabe.

Bei den übrigen vier Dateien auf P2 und bei allen fünf auf P3 stimmen
Datei- und Produktversion innerhalb der jeweiligen Datei überein. Für
eine Bestandsaufnahme sind Pfad, beide Versionsfelder und die beobachtete
Systemversion getrennt zu erfassen. Auch `MSDOS.SYS` kann sich während
des Setups vorübergehend ändern. Die [Änderung von `DoubleBuffer`](InstallerTrio.de.md#p3)
war nach dem nächsten Neustart derselben Ausgabe wieder verschwunden.

Auf beiden Partitionen war `SYSTEM\VMM32.VXD` ein W4-Container
(710253 Byte auf P2 und 936653 Byte auf P3). Eine separate `VMM.VXD`
fehlte jeweils in `SYSTEM` und `SYSTEM\VMM32`. Aus der Containergröße
oder den fünf anderen Dateien lässt sich die Version des eingebetteten
VMM-Moduls nicht ablesen.

### Wann sich VMM32.VXD ändert

Beim [zweiten Dreifachtest](InstallerTrioAlternate.de.md) änderten sich
Signatur und Größe des Containers während des ersten Windows-Starts.
Die Signatur besteht hier aus den zwei Bytes am Dateioffset, der im
DOS-Kopf bei `0x3C` steht. Die SHA-256-Prüfsumme der gesamten W4-Datei
blieb bis zur Freigabe gleich.

| Partition | Vor dem ersten Neustart | Nach dem ersten Windows-Start |
| --- | --- | --- |
| 95 B, P2 | W3, 411132 Byte | W4, 710253 Byte |
| 98 SE, P3 | W3, 475084 Byte | W4, 936653 Byte |

Für den Vergleich der Prüfsummen ist neben der Ausgabe auch die
Installationsphase wichtig. Der Wechsel erfolgte ohne USB-Zusatzpaket.

### Warum die Prüfsumme von USER.EXE abweichen kann

Beim [zweiten Durchlauf](InstallerTrioAlternate.de.md) hatte
`SYSTEM\USER.EXE` bei beiden Windows-Ausgaben eine andere Prüfsumme als
beim [ersten Durchlauf](InstallerTrio.de.md). Die vier übrigen Dateien
je Ausgabe stimmten überein. Beide Versionsfelder von `USER.EXE` behielten
jeweils die oben aufgeführten Werte.

Der Vergleich mit den frisch von den deutschen CDs entpackten Dateien
grenzte alle Unterschiede auf drei Felder ein. Die Platzhalter waren auf
beiden CDs identisch. Die **Dateioffsets** zählen ab null und gelten für
genau diese Dateien. Gezählt sind die Abweichungen zur jeweiligen CD.

| Feld | Geprüfte Bytes | Offset 95 B | Geänderte Bytes | Offset 98 SE | Geänderte Bytes |
| --- | ---: | --- | ---: | --- | ---: |
| Name | 30 | `0x0006C64C` | 11 | `0x0008388C` | 11 |
| Organisation | 30 | `0x0006C66B` | 19 | `0x000838AB` | 19 |
| Produkt-ID | 23 | `0x0006C734` | 20 | `0x00083975` | 23 |
| Insgesamt geändert | | | **50** | | **53** |

- **95 B** (`WIN95_04.CAB` und `WIN95_05.CAB`, 521344 Byte). Schon bei der ersten
  F10-Prüfung enthielt die Datei den neun Byte langen Testnamen, eine
  leere Organisation und eine Produkt-ID im OEM-Format.
- **98 SE** (`WIN98_44.CAB` und `WIN98_45.CAB`, 550567 Byte). Bei der ersten F5-Prüfung
  enthielten die drei Felder Leerzeichen. Bis zur zweiten Prüfung
  änderten sich nur neun Bytes im Namen. Die anderen beiden Felder
  enthielten auch bei der Freigabe noch Leerzeichen.

Beim Vergleich **zweier Installationen** derselben Ausgabe reichte es
jeweils aus, die Großschreibung des Testnamens in einer Kopie im
Arbeitsspeicher anzupassen. Damit stimmte die SHA-256-Prüfsumme exakt mit
der früheren Installation überein. Eine abweichende Prüfsumme allein
belegt kein Update. Eine Bestandsaufnahme kann Versionen und Bereiche
angeben, ohne Namen, Produkt-IDs oder installierte Dateien offenzulegen.

### Welche USB-Version meldet VMM?

Die deutsche `OTHER\USB\USBSUPP.EXE` von OSR2.1 stimmt mit der Datei unter
`OTHER\UPDATES\USB` auf [OSR2.5][c] bytegenau überein. Auf der zweiten
CD liegt zusätzlich `USBUPD2.EXE`. Die Tabelle beschreibt die **Paketinhalte**.
Beide optionalen Updates blieben in diesen Tests uninstalliert.

| Merkmal | `USBSUPP.EXE` → `WDMUSB.EXE` | `USBUPD2.EXE` |
| --- | --- | --- |
| `VMM.VXD` | `4.3.0.1212` | `4.3.0.1216` |
| `USBD.SYS` | `4.3.0.1214` | `4.3.0.1214` |
| `USBHUB.SYS` | `4.3.0.1214` | `4.3.0.1215` |
| Zuweisung an `VersionNumber` | `4.03.1214` in `DETROIT.INF` | Keine in `PATCH.INF` |

Das erste Paket enthält auch `KERNEL32.DLL` und `NTKERN.VXD` mit
`4.3.0.1212`. Der Installationsabschnitt ruft `DetroitVersion_add.reg`
auf. Die Endung **1214** beim Registry-Wert und die **1212** der gelieferten
`VMM.VXD` gehören also zum selben Paket. **1216** bezeichnet hier die
VMM-Datei der späteren Aktualisierung. Eine allgemeingültige Zuordnung
aller OSR2.x-Stände über die VMM-Version scheidet damit aus.

Auf der freigegebenen OSR2.1-Platte ohne USB-Zusatz war `SYSTEM\VMM32.VXD`
ein W4-Container mit 710253 Byte. Einzeldateien unter `SYSTEM\VMM.VXD`,
`SYSTEM\VMM32\VMM.VXD` und `SYSTEM\VMM32\NTKERN.VXD` fehlten.
[KB158238][kb158238] empfiehlt die Kontrolle des installierten Eintrags
**USB Supplement to OSR2** und von `NTKERN.VXD`. [KB181661][kb181661] nennt
die Paketdateien. Ein Zeitstempel oder ein Installationspaket auf CD
belegt keinen installierten Treiberstand.

## Versuchsaufbau und Grenzen für Windows 3.x

- QEMU 10.0.13, TCG, `pc-i440fx-8.2`, 486, 16 MiB, VGA, keine Netzwerkkarte,
  eine [8-GB-Referenzplatte](../profiles/rb-8g-chs255.json) mit logischer
  Geometrie 973/255/63. Ausgangspunkt war jeweils eine Kopie der freigegebenen
  [DOS-Installation auf P1 FAT16](InstallerDos622.md#hdd-startup).
  Das WfW-Addon baute auf der installierten deutschen 3.1-Kopie auf.
- Die Quellverzeichnisse wurden vor dem Start auf FAT16 bereitgestellt
  und mit der angepassten DOS-CD byteweise verglichen. Setup lief ohne CD
  aus `C:\<Verzeichnis>`. Drucker und Netzwerkadapter blieben abgewählt.
  Beide WfW-3.1-Ausgaben meldeten beim Start das fehlende Netzwerk.
  Nach Bestätigung erschien der Desktop. Netzwerkbetrieb und andere
  Partitionsplätze bleiben offen.
- Nach `SMARTDRV /C` und Ausschalten blieben auf den Setup- und Desktop-Kopien
  die LBAs 0–63 einschließlich MBR und P1-Bootsektor unverändert. Die beiden
  FAT-Kopien stimmten überein. `IO.SYS`, `MSDOS.SYS` und `COMMAND.COM`
  entsprachen dem DOS-Ausgangsstand. Alle fünf untersuchten Windows-Dateien
  pro Fall blieben beim Desktop-Start bytegleich. Die 24 IDE-Schreibprotokolle
  (Setup, Desktop, Prüfprogramm) erfassten ausschließlich Schreibzugriffe
  innerhalb von P1. Die kleinste LBA betrug 66, die größte 170722.
- Angepasste DOS-CD, 67262464 Byte, SHA-256
  `2a547f04a010dbe017c1206e40ec22a5d6dbb2d57477288af4d8674b4fbba134`.

[c]: https://github.com/ixylon88/RetroBoot/blob/ec6588ad965ba666163afa037b0f00662e5928af/docs/InstallerWin95C.de.md
[kb113998]: https://www.betaarchive.com/wiki/index.php/Microsoft_KB_Archive/113998
[kb158238]: https://www.betaarchive.com/wiki/index.php/Microsoft_KB_Archive/158238
[kb181661]: https://jeffpar.github.io/kbarchive/kb/181/Q181661/
[update]: https://bitsavers.trailing-edge.com/pdf/microsoft/windows_3.1/Livingston_-_Windows_3.1_Secrets_1992.pdf#page=187
[mme]: https://github.com/joncampbell123/dosbox-x/wiki/Guide:Installing-Windows-3.0
[rescan]: https://github.com/ixylon88/RetroBoot/issues/152
