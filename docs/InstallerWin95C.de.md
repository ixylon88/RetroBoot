# Windows 95 C auf P2 mit dem mitgelieferten IE 4.01

[English](InstallerWin95C.md) · [Kompatibilität](InstallerCompatibility.md) · [OSR2.0 und OSR2.1](InstallerWin95B20.de.md)

Die deutsche OSR2.5-CD schloss die Installation mit der bestehenden
Auswahl **2**, **2** auf P2 FAT32 ab. Das C stand schon vor dem ersten
Windows-Start fest. Der erste F5-Start schrieb die Uhrzeit in den MBR.
Der zweite installierte IE 4.01 und RealPlayer ohne Schreibzugriff
außerhalb von P2. Prüfstart, Freigabe, beide F6-Reparaturfälle und
alle drei Festplattenstarts gelangen in QEMU.

## Welche CD wurde geprüft?

Das deutsche OSR2.5-Abbild trägt den Namen `WIN95_ARK25`, umfasst
673.884.160 Byte und enthält keinen El-Torito-Starteintrag. Die SHA-256-Prüfsumme
lautet `decb4ea782b92e903304d5ccd44c412fccf4679e91ca5890b8cb91d732d99b6f`.
Beim [früheren T12-Test](T12.md#dos-first-installation-on-the-reference-disk)
kam ein anderes Abbild mit demselben Namen zum Einsatz. Die Ergebnisse
sind getrennt dokumentiert.

Der Vergleich mit der deutschen [OSR2.1-CD](InstallerWin95B.de.md)
ergab 2.370 bytegleiche Dateien unter 2.374 gemeinsamen Pfaden. Direkt
unter `WIN95` stimmten 51 der 55 gemeinsamen Dateien überein, darunter
alle 30 CAB-Dateien der älteren CD, `WINBOOT.SYS` und `RMM.PDR`.
Die C-CD bringt dort 134 weitere Dateien mit. Schon die zusätzlichen
Steuerdateien ändern den Installationsablauf.

| Datei unter `WIN95` | Wirkung bei dieser Installation |
| --- | --- |
| `SETUPPP.INF` | Setzt `SubVersionNumber` unter Windows CurrentVersion auf ein Leerzeichen gefolgt von `C`. |
| `OHARE.INF` | Trägt unter Microsoft Active Setup den Wert `OSRInstall` ein. Der Befehl startet `IE4SETUP.EXE` mit `IE4WZD.EXE /P:WC /M:2 /S:#e`. |
| `IE4SETUP.INI` | Fordert mit `Shell_Integration=1` die Desktop-Integration an. |
| `IE4SETUP.INF` in `IE4SETUP.EXE` | Wählt RealPlayer für Modus 2 aus. `R32MSIE4.EXE` trägt die Dateiversion `4.0.20.49`. |

Die `SETUP.TXT` der CD nennt IE 4.01 und Online-Dienste als Bestandteile
der Installation. INI-Datei und Komponentenauswahl blieben unverändert.

## Was änderte sich wann?

Schon nach der DOS-Kopierphase und vor dem ersten Windows-Start
enthielt der längencodierte Eintrag in `SYSTEM.DAT` ein Leerzeichen
und `C`. Der Wert `VersionNumber` lautete `4.00.1111` und blieb auch
nach IE 4.01 gleich. Der Auftrag für Active Setup war bereits vorhanden.
Der erste F5-Start schloss die Hardwarekonfiguration ab. An beiden
Haltepunkten stimmten alle 16 geprüften Dateien bytegenau mit der
installierten OSR2.1-Fassung überein.

| Dateiversion | Nach dem Kopieren und nach F5 Nr. 1 | Nach F5 Nr. 2 mit IE |
| --- | --- | --- |
| `EXPLORER.EXE` | `4.0.0.950` | `4.72.2106.4` |
| `SHELL32.DLL` | `4.0.0.1111` | `4.72.2106.4` |
| `MSHTML.DLL` | `4.70.0.1156` | `4.72.2106.6` |
| `SHDOCVW.DLL` | `4.70.0.1158` | `4.72.2106.7` |
| `WININET.DLL` | `4.70.0.1157` | `4.72.2106.5` |
| `IEXPLORE.EXE` | `4.70.0.1155` | `4.72.2106.1` |

Zu den 16 Dateien gehören `IO.SYS`, `MSDOS.SYS`, `COMMAND.COM`,
`WIN.COM`, `KERNEL32.DLL`, `USER.EXE`, `RMM.PDR`, `IOS.VXD`,
`ESDI_506.PDR`, `SCSIPORT.PDR` sowie die sechs Dateien der
Tabelle. `IO.SYS` und `RMM.PDR` stimmten auch mit den einzeln auf der
C-CD vorliegenden Dateien `WINBOOT.SYS` und `RMM.PDR` überein. Die
Dateiversionen stammen aus den Versionsressourcen. Der Vergleich der
Dateiinhalte erfolgte separat.

### IE 4.01 und RealPlayer

Beim zweiten F5-Start gab die englische RetroBoot-CD die emulierte
Diskette frei. Nach der Übergabe lag wieder die deutsche Windows-CD
im Laufwerk. Bei 77 % zeigte der IE-Assistent RealPlayer an. Sechs
Sekunden später war bereits DirectAnimation bei 78 % zu sehen.
Ein Prozessabbruch war nicht erforderlich. Noch im selben Start
erschien der Active Desktop mit der deutschen Kanalleiste.

Für RealPlayer finden sich mehrere Versionsangaben. Der Abschnitt
für RealPlayer in `IE40.CIF` aus `IE40CIF.CAB` nennt `4,0,20,155`
und ruft `R32MSIE4.EXE` auf. Darin stecken `PNSETUP.EXE`
(`4.0.20.214`) und `RVPLAYER.EXE` (`4.0.20.158`). Die installierte Datei
`PROGRA~1\REAL\PLAYER\RVPLAYER.EXE` stimmte in allen 89.600 Bytes
mit der Programmdatei im Paket überein. Die Wiedergabe wurde nicht geprüft.

Die Systemeigenschaften zeigten **4.00.950 C** und **IE 4.0 4.72.2106.8**.
Im DOS-Fenster meldete `VER` **4.00.1111**. Der Zusatz C stand bereits
vor der Aktualisierung der Oberfläche auf der Platte.

### Gleiche Treiberversion, anderer Inhalt

Bei sieben der 16 geprüften Dateien änderte sich der Inhalt bis zum
Desktop mit IE 4.01. Zusätzlich zu den sechs Dateien der Tabelle
ersetzte das Setup auch `WINDOWS\SYSTEM\IOSUBSYS\RMM.PDR`.
Beide Varianten melden **4.0.0.1112**. Die kleinere Datei enthält an
der Stelle der deutschen Fehlermeldung englischen Text.

| Bytegleiche Quelle auf der CD | Länge in Byte | SHA-256 |
| --- | ---: | --- |
| `WIN95\RMM.PDR` | 13.294 | `4edbfff40c9a72cdeaed22ffd428b33e4b6d4af773861c6aecf97cc37fc6ebcf` |
| `WIN95\IE4_S2.CAB` → `IE4_2.CAB` → `rmm.pdr` | 13.290 | `f1bae623855a5030aaaab41b57cef7e6e31c77c8dbd1c8401a88202f242306b1` |

Für den Vergleich wurde der zweite Datenordner des inneren CAB mit
seinen vollständigen, zusammenhängenden Blöcken entpackt. Die Startdateien
`IO.SYS`, `MSDOS.SYS` und `COMMAND.COM` blieben bytegleich.

### Die beiden USB-Pakete

Die `1216` aus dem Archivnamen taucht in einem Treiber auf der CD auf.
Die beiden optionalen Pakete unter `OTHER\UPDATES\USB` wurden offline
ausgewertet. Eine Installation der Pakete erfolgte nicht.

| Datei | `USBSUPP.EXE` | `USBUPD2.EXE` |
| --- | --- | --- |
| `VMM.VXD` | `4.3.0.1212` | `4.3.0.1216` |
| `USBHUB.SYS` | `4.3.0.1214` | `4.3.0.1215` |
| `USBD.SYS` | `4.3.0.1214` | `4.3.0.1214` |

`USBSUPP.EXE` ist bytegleich mit dem OSR2.1-Zusatz. Die darin
verpackte `DETROIT.INF` weist `VersionNumber` den Wert `4.03.1214` zu.
Die `PATCH.INF` des weiteren Updates kopiert Dateien ohne Zuweisung
an dieses Feld. Treiberversion, Registry-Wert und die angezeigte
Ausgabe lassen sich also getrennt belegen.

## Der erste Neustart im Vergleich

Auf der [8-GB-Referenzplatte](../profiles/rb-8g-chs255.json) war genau
eine Installation vorgesehen. **2**, **2** wählte P2 und `win95osr2`.
Nur P2 war sichtbar, FAT32 vom Typ `0x0B`, LBAs 3.148.740–6.297.479,
4 KiB je Cluster. Bei getrennten Kaltstarts schrieb die deutsche CD
zwei Sektoren für Entwurf und Plan, danach 13 für die Vorbereitung.
Nach dem Abziehen der Sicherung schrieb die englische CD einen
Zustandssektor für die Übergabe. Jede Platte entsprach der unabhängigen
Vorhersage. Die Rettungsprüfung mit F8 sowie die verfrühten Versuche
mit F5 und F6 blieben jeweils ohne Schreibzugriff. Die Ausgangsplatte
für Setup stimmte über alle 8 GB mit der OSR2.1-Übergabe überein.

Die private Offline-VM lief unter QEMU 10.0.13 mit TCG, `pc-i440fx-8.2`,
CPU `486`, 32 MiB RAM, SeaBIOS 1.16.3, IDE, Standard-VGA und ohne
Netzwerkkarte. Die schreibgeschützte [OSR2.1-Startdiskette](InstallerWin95B.de.md)
ermöglichte den CD-Zugriff. Das leere Laufwerk C: meldete `5272-42F5`
und 1.608.982.528 freie Byte. Nach `SMARTDRV` führte `D:\WIN95\SETUP.EXE`
ScanDisk aus und kopierte die Standardauswahl unter normaler TCG-Zeitsteuerung
nach `C:\WINDOWS`. Die zusätzliche Startdiskette entfiel. Jeder weitere
Start erfolgte mit einer eigenen Kopie der zuvor gestoppten VM.

| Erster Neustart vom selben Stand | Schreibfolge außerhalb von P2 | Ergebnis |
| --- | --- | --- |
| Standard-TCG, Windows-MBR, nur Festplatte | LBA 0 | IOS-Schutzfehler |
| Standard-TCG, DE F5 | `RBSTATE.B`, LBA 0 | IOS-Schutzfehler |
| DE F5 mit `-icount shift=3,align=off,sleep=on` | `RBSTATE.B`, LBA 0 | Hardware eingerichtet |

Die Fehlversuche schrieben 7.073 bzw. 7.074 Sektoren. In beiden Fällen
hatte Windows die MBR-Bytes 220–223 bereits vor dem Fehler geändert.
Ein neuer Zeitstempel allein belegt also keinen erfolgreichen Windows-Start.
Beide fehlerhaften Kopien wurden verworfen. Alle weiteren Windows-Starts
nutzten die Zeitsteuerung der dritten Zeile. Es kam kein CPU-Patch zum Einsatz.

## Wann änderte sich der MBR?

1. In der DOS-Phase erschien dieselbe Folge zweimal im IDE-Protokoll.
   Die LBAs lauteten der Reihe nach 0, 10.474.380, 11.518.605, 11.647.125
   und 0. Am Ende waren alle drei EBRs unverändert. Windows ersetzte
   349 der ersten 440 Bytes in LBA 0. Die Bytes 440–511 einschließlich
   der Partitionstabelle blieben erhalten.
2. Nach dem Kopieren stimmte der gesamte MBR mit dem Ergebnis von
   OSR2.1 überein. Unter den 32 reservierten Sektoren auf P2 wich nur
   der aktuelle FSInfo-Sektor bei P2 + 1 an den Positionen 488, 489,
   492 und 493 von OSR2.1 ab.
3. Der erste F5-Start schrieb Zustand B in LBA 11.518.965. Danach
   trug Windows die Uhrzeit in LBA 0 ein. Aus den Bytes 218–223
   `00 00 00 00 00 00` wurde in Plattenreihenfolge `00 00 80 03 16 23`
   (Laufwerk `0x80`, 23:16:03 Uhr). Nur die Positionen 220–223 änderten
   sich. Ein Abbruch der englischen Prüfung ließ die VDI unverändert.
4. Der zweite F5-Start nutzte erneut Zustand B in Generation 6.
   Sämtliche 494.937 Sektorschreibvorgänge einschließlich IE-Setup,
   Testdatei und Herunterfahren lagen innerhalb von P2. Der Windows-MBR
   blieb bis zur Freigabe bytegleich.

### Ein geändertes Byte während der F5-Prüfung

Auf zwei weiteren Kopien des Windows-Stands nach dem ersten F5-Start
erreichten beide Sprachfassungen die erneute Bestätigung mit Zustand B
in Generation 6. Nach Eingabe der Platten-ID und vor der Eingabetaste
änderte der Test das Sekundenbyte an Position 221 von `0x03` auf `0x02`.
Beide Werte sind gültig. Beide CDs meldeten die Änderung und stoppten
**ohne Schreibzugriff**. Nach dem externen Zurücksetzen dieses Bytes
war die gesamte Platte wieder identisch.

Der [automatisierte Neustarttest](../tools/test_installer_restart.py)
nutzt eine synthetische P2 mit demselben Profil. Die Wiederholung mit
23:59:59 erreicht den Gast. Eine Änderung der Sekunden auf 58 während
der Prüfung verhindert die Übergabe. In beiden Fällen bleibt der
Zustandssektor unverändert.

## Prüfstart, Freigabe und F6

Nach dem zweiten F5-Start schrieb und las das DOS-Fenster die Datei
`C:\WINDOWS\RB95.TXT` (18 Byte einschließlich CRLF). Die englische
Vorschau zeigte den unabhängig berechneten Prüfcode und schrieb
nichts. **F5**, **V** auf der deutschen CD schrieb Zustand A in
Generation 7 auf LBA 11.518.961. Windows erreichte den Desktop ohne
Windows-CD. Im Editor stand `retroboot p2 95c`. Nach regulärem
Herunterfahren stimmte der Prüfcode weiterhin. Ein Abbruch der
Freigabe auf der deutschen CD und ein Versuch mit F6 vor der Freigabe
ließen die gesamte VDI jeweils unverändert.

Die englische CD schrieb Konfiguration A in Generation 3 auf
LBA 11.518.953 und Zustand B in Generation 8 auf LBA 11.518.965.
Beim Kaltstart mit der deutschen CD erkannte F5 die Freigabe ohne
Schreibzugriff. Beide F6-Fassungen installierten das Festplattenmenü
auf getrennten Kopien. Die jeweils 77 Sektorschreibvorgänge erfolgten
in der erwarteten Reihenfolge. Am Anfang standen der vollständige
Windows-MBR mit Uhrzeit in LBA 11.518.969 und der Prüfsatz im nächsten
Sektor. LBA 0 kam zuletzt. Beide Platten stimmten vollständig mit dem
jeweils unabhängig erzeugten Sollabbild überein.

| Einzelversuch mit beiden F6-Sprachfassungen | Ergebnis |
| --- | --- |
| Gesicherter Windows-MBR vollständig in LBA 0 zurückgeschrieben | Reparatur, nur ein Schreibzugriff auf LBA 0 |
| Erste 119 Bytes des Laders, danach Windows-Bytes | Reparatur, nur ein Schreibzugriff auf LBA 0 |
| OSR2.1-MBR in LBA 0 mit abweichender gültiger Uhrzeit | Gesperrt, kein Schreibzugriff |
| Erste 440 Bytes auf null gesetzt | Gesperrt, kein Schreibzugriff |
| Gesicherter Sektor durch den OSR2.1-MBR ersetzt | Gesperrt, kein Schreibzugriff |

Das OSR2.1-Muster enthielt an den Positionen 218–223 die Bytes
`00 00 80 34 29 09`. Die Uhrzeit war gültig. Jede erfolgreiche Reparatur
stellte das gesamte Sollabbild wieder her. Vor dem Einbau akzeptierte
die englische F6-Prüfung Mitternacht und 23:59:59 Uhr. Sie sperrte
Laufwerk `0x81`, 60 Sekunden, das Minutenbyte `0x3C`, 24 Stunden,
eine fehlende Zeitmarke, einen Wert ungleich null an Position 219
und einzelne Bitänderungen bei 0, 217, 224 und 439. Eine andere gültige
Uhrzeit nach der Prüfung verhinderte ebenfalls den Schreibvorgang.
Alle diese Kontrollen blieben ohne Gastschreibzugriff.

## Drei Starts von Festplatte

Ohne Diskette und CD erreichten der Windows-MBR und die Eingabetaste
in beiden RetroBoot-Menüs den Active Desktop. Der Editor zeigte jedes
Mal die Testdatei an. Nach dem Herunterfahren stimmten alle 16 geprüften
Systemdateien, die Testdatei, RealPlayer und der P2-Bootsektor mit dem
freigegebenen Stand überein.

Gegenüber dem direkten Windows-Start blieben auf P2 nur die folgenden
Byteunterschiede. Die Zahlen beschreiben die drei Läufe. Der jeweilige
Startweg als Ursache der Unterschiede ist damit nicht belegt.

| Menü | Zeitfelder in Verzeichnissen | `USER.DAT` | `SYSTEM.DAT` | Gesamt |
| --- | ---: | ---: | ---: | ---: |
| DE | 17 | 20 | 8 | 45 |
| EN | 17 | 27 | 8 | 52 |

## Sektorzählung

Das IDE-Protokoll zählt auch wiederholte Schreibzugriffe. Die letzten
beiden Spalten vergleichen jeweils die gesamte Platte von 8.000.000.000
Byte mit ihrem Ausgangsstand. Die letzten drei Zeilen beginnen nach der
Freigabe bzw. nach F6. Die 77 Schreibzugriffe für den Einbau zählen separat.

| Phase | Sektoren geschrieben | Außerhalb von P2 | Sektoren geändert | Bytes geändert |
| --- | ---: | --- | ---: | ---: |
| DOS-Kopierphase | 197.153 | 4 MBR, 6 EBR | 182.211 | 80.626.203 |
| Erster F5-Start, DE | 28.821 | 1 RBSTATE.B, 1 MBR | 18.936 | 7.244.021 |
| Zweiter F5-Start, EN | 494.937 | 0 | 270.117 | 113.143.286 |
| Prüfstart, DE | 4.873 | 1 RBSTATE.A | 3.426 | 1.470.821 |
| Freigabe, EN | 2 | 1 RBCFG.A, 1 RBSTATE.B | 2 | 50 |
| Windows-MBR | 4.659 | 0 | 3.362 | 1.446.701 |
| Festplattenmenü DE | 4.536 | 0 | 3.361 | 1.446.697 |
| Festplattenmenü EN | 4.536 | 0 | 3.362 | 1.446.702 |

Nach jedem Schritt waren beide FATs gleich und meldeten ein sauber
abgeschlossenes Volume ohne E/A-Fehler. Der P2-Bootsektor behielt
CRC32 `0x6191CE30`. P1, P3, L1 und L3 blieben unverändert. Geprüft wurde
ein einzelnes System auf P2 FAT32 in QEMU. FAT16, P1/P3, Mehrfachinstallationen,
physische Rechner und die Installation der USB-Updates bleiben offen.

### SHA-256 dieses Prüflaufs

| Bereich | SHA-256 |
| --- | --- |
| P1 unverändert | `8274dfceb620fbf219a21ab0048d337d15289bde695db85791ae1c73afd15164` |
| P3 unverändert | `a130db24a7ef58a3c5e8df5e1576d83cc106b3d54a30eba4b306b8a16232e3d9` |
| L1 unverändert | `2a80b36faeef7ab375bc06ea9b526d0ffd2d5bc96ab94fc822bfc20dd84c94f4` |
| L3 unverändert | `9ac245ddadae15642d85bc398858ad1e993f3f0cd3794b1d168ef340d1fc1812` |
| P2 bei Übergabe | `c05767ac46d36779f08a68972726f9b0966d0843420ea2578538a290e380832b` |
| L2 bei Übergabe | `d6025f36700075899cd2a11324ec4d75ff21f3f6fbc1579a4c6aa4c688b94a8a` |
| P2 nach Freigabe | `ee95cadb7d7338486f7ecd992169146e9f062d8977ee949037de6863bc07f0e9` |
| L2 nach Freigabe | `e867feb2d51bd1c43feaa8bd9b398f1ac31efd9de9764a4f38c70e7e46c8d8bf` |
| LBA 0 nach dem Kopieren | `6aaab1e2b8fbf0f61f5defe67d11f1718a5230927a28d0616fc804d71816b923` |
| LBA 0 nach Freigabe | `7817cb5dc255144c7dca80de6b1c526a8ddeb11b31e4a62e0e3dc9bbe3f74af3` |
| LBA 0 nach F6, DE und EN | `acc22cd4bb7f31e45af7105f4812dd3c968597c730978e1e677a642a50a438a8` |
| P2-Bootsektor nach Freigabe | `256ca4dbc8882df5ad4049f3d5f29082f0777f25095f1ba959be188b2bf85ada` |
| RetroBoot-Installer.zip | `8c86d69e552e7bcd55885e3ddff8fc2d0ec1e10949f10324ab660f9b2d8966e0` |
