# Windows 95 B auf P2 mit dem Installationsassistenten

[English](InstallerWin95B.md) · [Kompatibilität](InstallerCompatibility.md) · [Installation](Installer.md#festplattenstart-und-mbr-reparatur)

Dieser Lauf verwendete die deutsche OSR2.1-CD ohne Installation des
USB-Zusatzes. Der [Vergleich mit OSR2.0](InstallerWin95B20.de.md)
beschreibt die frühere CD, beide Fassungen von `IO.SYS` und das
optionale Update.

**28. Dezember 2026.** Auf einer frischen Kopie der
[8-GB-Referenzplatte](../profiles/rb-8g-chs255.json) war Windows 95 B
das erste und einzige System. Es nutzte P2 als Laufwerk `C:`.
Im früheren [T12-Lauf](T12.de.md#freigabe-von-p2-nach-ms-dos-622) folgte Windows 95 B auf MS-DOS.
Damals kamen andere Werkzeuge zur Vorbereitung der Platte zum Einsatz.

**Ergebnis.** Beide Setup-Neustarts über **F5**, der Prüfstart und die
Freigabe gelangen. Bei `4222208` blieb **F6** ohne Schreibzugriff gesperrt.
Im [Folgetest](#f6-und-das-retroboot-menü) prüften beide CDs den Windows-MBR
und installierten das Menü. Über beide Menüs startete Windows von P2.

## Aufbau und Installation

Der erste Test verwendete `4222208` auf `historical`. QEMU 10.0.13 nutzte TCG,
`pc-i440fx-8.2`, einen 486er, VGA, SeaBIOS 1.16.3 und eine IDE-Platte
mit der eingestellten logischen Geometrie 973/255/63. Der Assistent meldete
972/255/63. Die VM hatte keinen Netzwerkadapter. Für separate Läufe des
Assistenten und der CD-Prüfungen standen 16 MiB zur Verfügung, in den
Windows-Sitzungen 32 MiB.

1. Der Assistent der deutschen RetroBoot-CD speicherte einen einzigen
   Eintrag für `win95osr2` auf P2 und den zugehörigen Plan. Das benötigte
   zwei Schreibzugriffe auf L2. Nach einem Kaltstart bereitete er FAT32
   in 13 Schreibzugriffen vor. Davon entfielen zwei auf Zustandsdaten,
   acht auf das Dateisystem und drei auf Partitionstabellen. Der SHA-256-Wert
   der angeschlossenen Sicherungsplatte blieb gleich.
2. Nach dem Abtrennen der Sicherungsplatte übergab die englische CD P2
   an das externe Setup. Der Assistent schrieb dafür einmal auf L2.
   Nach jedem der drei Schritte stimmte die gesamte Platte mit dem
   unabhängig erzeugten Sollbild überein. **F8** auf der deutschen CD
   blieb auf einer beschreibbaren Kopie ohne Schreibzugriff.
   Zwei weitere Kopien zeigten das Verhalten vor dem Windows-Setup.
   **F5** sperrte den Neustart am noch leeren Ziel (LBA `0x00300BC4`).
   **F6** verlangte zuerst die Freigabe über F5. Beide Abbilder blieben
   bytegleich, beide Protokolle zeigten null Schreibzugriffe.
3. P2 belegte die LBAs 3.148.740–6.297.479 mit Typ `0x0B` und 4 KiB
   je Cluster. P1, P3 und alle drei logischen Laufwerke waren verborgen.
   Eine private Startdiskette kombinierte die DOS-Systemdateien von
   Windows 95 B mit HIMEM, CD-Treiber und MSCDEX aus der
   Startdiskette von Windows 98 SE. Das leere Laufwerk `C:` meldete
   `5272-42F5` und 1.608.982.528 freie Bytes. `D:` meldete `DEW95_FULL`.
4. Nach `SMARTDRV` führte `D:\WIN95\SETUP.EXE` von der deutschen CD
   ScanDisk aus und installierte die Standardkomponenten in `C:\WINDOWS`.
   Die Erstellung einer weiteren Startdiskette wurde abgewählt.
   OSR 2.1 bezeichnet das bereitgestellte Medium. Die optionale
   USB-Erweiterung `OTHER\USB\USBSUPP.EXE` lag auf der CD und wurde
   nicht installiert.

## Schreibzugriffe vor dem ersten Neustart

Die IDE-Spur zeigt außerhalb von P2 zweimal dieselbe Folge. Windows
schrieb den MBR, dann die drei erweiterten Partitionssektoren (EBRs)
in ihrer Verkettungsreihenfolge und erneut den MBR. Der Vergleich aller
8.000.000.000 Bytes nach dem Ausschalten zeigt, welche Änderungen blieben.

| Bereich | Geschriebene Sektoren mit Wiederholungen | Verbleibende Änderung |
| --- | ---: | --- |
| MBR an LBA 0 | 4 | 349 der ersten 440 Bytes änderten sich. Platten-ID, Partitionstabelle und Signatur blieben gleich |
| EBRs an LBA 10.474.380, 11.518.605 und 11.647.125 | 6 | Alle drei Sektoren zu je 512 Bytes blieben bytegleich |
| P2 | 169.912 | 154.917 Sektoren änderten sich |
| Übrige Sektoren | 0 | Keine |

Alle 6.387.844.608 Bytes außerhalb von MBR und P2 stimmten mit der
Übergabeplatte überein. Das schließt die EBRs und beide Paare von
L2-Datensätzen ein. Aus dem Endzustand lässt sich der Inhalt der
einzelnen zwischenzeitlichen Schreibvorgänge nicht ermitteln.

P2 behielt die Seriennummer `0x527242F5` und die BPB-Bytes 11–64.
Von den 32 reservierten Sektoren änderten sich nur die relativen
Sektoren 0, 1, 2, 6, 7 und 8. Die Bootsektoren 0 und 6 stimmten
überein, ebenso die Erweiterungen 2 und 8. Die FSInfo-Sektoren 1 und 7
unterschieden sich nur in den Feldern für die Anzahl freier Cluster
und den Suchbeginn für den nächsten freien Cluster. Beide FAT-Kopien
waren gleich und meldeten einen sauberen Zustand.

## Zwei Setup-Neustarts über F5

Die erste Sitzung von Diskette nutzte die normale TCG-Zeitsteuerung.
Ab dem ersten Windows-Neustart lief QEMU mit
`-icount shift=3,align=off,sleep=on`. Jeder Start erfolgte auf einer
Kopie des zuletzt ausgeschalteten Systems.

1. Ein Abbruch auf der englischen CD nach Eingabe der Platten-ID ließ
   die gesamte Platte unverändert. Mit der deutschen CD schrieb **F5**
   Zustandsgeneration 6 auf L2 und startete P2 direkt. Nach der Übergabe
   wurde die RetroBoot-CD durch die Windows-CD ersetzt. Windows beendete
   die Plug-and-Play-Konfiguration. Die Zeitzone wurde bestätigt und
   der Druckerassistent abgebrochen.
2. Der zweite Neustart über **F5** erfolgte mit der englischen CD. Nach
   der Übergabe wurde die CD ausgeworfen. Windows erreichte den Desktop.
   Im DOS-Fenster meldete `VER` die Version `4.00.1111` und `VOL` die
   Kennung `5272-42F5`. Mit `ECHO` und `TYPE` ließ sich die Prüfdatei
   `C:\WINDOWS\RB95.TXT` schreiben und lesen. Nach dem regulären
   Herunterfahren enthielt sie die erwarteten 18 Bytes einschließlich
   CRLF. Sämtliche Schreibzugriffe dieser Sitzung lagen in P2.

### Zwei verschiedene MBRs aus demselben Ausgangszustand

Beim ersten Neustart verzeichnete die Aufzeichnung zunächst einen
Schreibzugriff auf L2 und später einen auf den MBR. Im MBR änderten
sich nur die Bytes 220–223, gezählt ab null. Bei einer Wiederholung
mit einer identischen Kopie nach der ersten Setup-Phase änderten sich
dieselben vier Bytes. Die beiden resultierenden MBRs unterschieden
sich voneinander nur an den Positionen **221 und 222**. Platten-ID
und Partitionstabelle stimmten überein.

Der Bootsektor von P2, beide Booterweiterungen sowie Inhalt und
Clusterketten von `IO.SYS`, `MSDOS.SYS` und `COMMAND.COM` waren gleich.
Von allen Eingaben der unabhängigen Prüfcodeberechnung unterschied
sich allein der MBR. Die beiden Prüfcodes waren verschieden. Für die
Freigabe zählt deshalb der Code des tatsächlichen Prüfstarts auf
derselben Platte. Die späteren Versuche mit der Echtzeituhr grenzen
die Ursache der Abweichung ein.

## Prüfstart, Freigabe und F6

**F5 → V** auf der englischen CD erreichte mit der fertigen Installation
die letzte Eingabeaufforderung. **Esc** brach ohne Schreibzugriff ab.
Die deutsche CD startete den Prüflauf vom gleichen Ausgangszustand.
Der angezeigte Code stimmte mit der unabhängigen Berechnung überein.
Nach der Übergabe wurde die CD ausgeworfen. Windows erreichte den
Desktop und der Editor zeigte den gespeicherten Text. Nach dem
Herunterfahren galt derselbe Prüfcode. Prüfdatei und Startdateien
stimmten bytegenau mit den vorherigen Dateien überein.

| Kaltstart mit eigener Kopie | Ergebnis | Geschriebene Sektoren |
| --- | --- | ---: |
| Deutsche CD, Rückkehr vom Prüfstart | Richtiger Code, dann Esc vor der Freigabe | 0 |
| Deutsche CD, F6 vor Freigabe | Freigabe erforderlich | 0 |
| Englische CD, ausdrückliche Freigabe | Konfiguration A, Generation 3, dann Zustand B, Generation 8 | 2 |
| Deutsche CD, F5 nach Freigabe | P2 freigegeben, CRC32 des Bootsektors `0x6191CE30` | 0 |
| Deutsche und englische CD, F6 nach Freigabe | Unbekannter MBR-Code, Einbau gesperrt | je 0 |

Alle reinen Leseprüfungen hinterließen bytegleiche Abbilder. Die Freigabe
betraf nur die LBAs 11.518.953 und 11.518.965. Die Installation behielt
die ID `0x0000000000000001` und Revision 1.

Die F6-Meldung nannte LBA `0x00AFC3F9`. Dieser für die MBR-Sicherung
reservierte Sektor enthielt 512 Nullbytes. Deshalb prüfte
die damalige F6-Version den aktuellen MBR. Der Windows-Code
passte zu keinem der drei zugelassenen Fälle. F6 führte keine Reparatur
durch und installierte keinen Loader.

## Start allein von Festplatte

Eine weitere Kopie der freigegebenen Platte startete ohne CD und
Diskette über den unveränderten Windows-MBR. Der Desktop erschien.
Der Editor öffnete die Prüfdatei mit dem erwarteten Text.
**Eigenschaften für System** zeigte `4.00.950 B`. Diese Anzeige und
die DOS-Versionsnummer `4.00.1111` stammen von derselben Installation.
Dieser erste Lauf prüfte nur den Start über den Windows-MBR.

## Schreibzugriffe und Endzustand

Jede Zeile vergleicht den Gastdatenträger mit dem Zustand unmittelbar
vor diesem Schritt. Die IDE-Spur zählt auch mehrfache Zugriffe auf
denselben Sektor. Die letzten beiden Spalten zählen nur bleibende
Änderungen über die gesamten 8 GB.

| Sitzung | Sektoren geschrieben | Zugriffe außerhalb P2 | Sektoren geändert | Bytes geändert |
| --- | ---: | --- | ---: | ---: |
| Setup von CD | 169.922 | MBR, 3 EBRs | 154.918 | 66.634.157 |
| F5, erster Neustart | 29.064 | L2 B, MBR | 18.883 | 7.222.731 |
| F5, Wiederholung¹ | 29.638 | L2 B, MBR | 19.712 | 7.472.257 |
| F5, Desktop und Datei | 5.057 | – | 3.880 | 1.227.384 |
| F5 → V, Prüfstart | 2.233 | L2 A | 1.480 | 468.713 |
| Freigabe | 2 | L2 A + B | 2 | 50 |
| Windows-Festplattenstart | 2.110 | – | 1.430 | 450.139 |

¹ Die Wiederholung begann ebenfalls nach dem Setup von CD. Nur der
erste Lauf führte zum Desktop-Test. Die L2-Verweise stehen für den
Zustand B (11.518.965), den Zustand A (11.518.961) sowie bei der
Freigabe für Konfiguration A und Zustand B.

Beide FATs stimmten nach jedem Schritt überein und meldeten ein sauber
abgeschlossenes Volume. Beide Konfigurations- und beide Zustandssektoren
auf L2 entsprachen jeweils dem unabhängig berechneten Sollzustand.

### SHA-256

| Bereich | SHA-256 |
| --- | --- |
| P1 unverändert | `8274dfceb620fbf219a21ab0048d337d15289bde695db85791ae1c73afd15164` |
| P3 unverändert | `a130db24a7ef58a3c5e8df5e1576d83cc106b3d54a30eba4b306b8a16232e3d9` |
| L1 unverändert | `2a80b36faeef7ab375bc06ea9b526d0ffd2d5bc96ab94fc822bfc20dd84c94f4` |
| L3 unverändert | `9ac245ddadae15642d85bc398858ad1e993f3f0cd3794b1d168ef340d1fc1812` |
| P2 nach Übergabe | `c05767ac46d36779f08a68972726f9b0966d0843420ea2578538a290e380832b` |
| P2 nach Setup von CD | `806ac8109fa6e54ee4f01c6fbb1142f26823a70c3d1601015c9634775caad000` |
| P2 nach erstem F5 | `4d3dca49657b6dfe5ca7b08df4eeb7eebf23d4590acca43d81e06b76f1a89d89` |
| P2 nach Desktop-Test | `aa02683d8ada920102349bd8d5c2a5409e3b64341e50155c0c59f61333940116` |
| P2 nach Prüfstart und Freigabe | `4713a5992f80fd21dbb82d34543def2553fa59bd251dff47c3913c3b9b8dc53a` |
| P2 nach Festplattenstart | `2e7f66e2e35eca968cde5835d18d2c14e80ac7e666e43099432bb202eabfdc72` |
| L2 nach Freigabe und Festplattenstart | `e867feb2d51bd1c43feaa8bd9b398f1ac31efd9de9764a4f38c70e7e46c8d8bf` |
| P2-Bootsektor nach Setup | `256ca4dbc8882df5ad4049f3d5f29082f0777f25095f1ba959be188b2bf85ada` |
| MBR-Bytes 0–439, Setup von CD | `6607f7b50753db32939576cd1f1e232a0809f82228c95ac789101ea23944a6d2` |
| MBR-Bytes 0–439, erster F5-Start | `9f0a9f7a9f9abd3fb5c62516a4531706e5ec01e39dde18eceb1d36f4e0f6f9c3` |
| MBR-Bytes 0–439, Wiederholung | `c0c02613feb12d026e773d408b4cac00c3f25c7aa648fc1de7945dd78c9d7874` |

## Kontrollversuche mit der Echtzeituhr

Vier weitere Kopien der freigegebenen Platte starteten mit dem Windows-MBR
vom Ende des CD-Setups. Als Eingabe variierten nur die sechs Bytes an den
Positionen 218–223. QEMU verwendete eine feste RTC-Startzeit und `clock=vm`.
Bei sechs Nullbytes betraf jeweils der dritte IDE-Schreibzugriff LBA 0.
Nur die Bytes 220–223 änderten sich. Beide Kontrollläufe ließen LBA 0
unberührt.

| RTC-Startzeit | Bytes vor dem Start | Bytes nach dem Start | MBR-Schreibzugriffe |
| --- | --- | --- | ---: |
| 14:16:05 | `00 00 00 00 00 00` | `00 00 80 07 16 14` | 1 |
| 19:47:05 | `00 00 00 00 00 00` | `00 00 80 07 47 19` | 1 |
| 14:16:05 | `7C B9 00 00 00 00` | `7C B9 00 00 00 00` | 0 |
| 14:16:05 | `7C B9 00 01 31 D2` | `7C B9 00 01 31 D2` | 0 |

Werden ausschließlich für den Vergleich die vier Bytes für Laufwerk und
Uhrzeit auf null gesetzt, ergibt sich bei beiden Setup-Neustarts derselbe
SHA-256-Wert wie nach dem CD-Setup. [F6 prüft diese vier Bytes
gesondert](InstallationState.md#recognition-before-the-first-write).
F5 startet weiterhin direkt über den Partitionsbootsektor.

## F6 und das RetroBoot-Menü

Ausgangspunkt waren getrennte Kopien der freigegebenen P2-Installation
(A7/B8). Beide Sprachversionen sicherten zuerst den vollständigen Windows-MBR
auf L2 und danach den Vergleichsdatensatz. Der letzte Schreibzugriff
stellte LBA 0 um. Die Bytes 440–511 stimmten mit dem aktuellen MBR vor
dem Einbau überein. Beide Platten entsprachen über alle 8.000.000.000 Bytes
dem jeweils separat berechneten Ergebnis. Die sprachabhängigen Startdateien
erforderten unterschiedlich viele Schreibzugriffe.

| Schritt | Geschriebene Sektoren | Ergebnis |
| --- | ---: | --- |
| F6 auf Deutsch / Englisch | 78 / 76 | Windows-MBR und Vergleichsdaten an LBA 11.518.969 und 11.518.970, Startdateien, Metadaten, zuletzt LBA 0 |
| F6 nach Kaltstart, beide CDs | je 0 | Einbau intakt |
| Exakter Windows-MBR zurück auf einer Testkopie, beide CDs | je 1 | Nur LBA 0, Ergebnis identisch mit der Platte nach dem Einbau |
| Nach Byte 119 unterbrochener Wechsel, Englisch | 1 | Gleiches Ergebnis |
| Beide Menüs, Enter, ohne CD und Diskette | je 2.109 | Desktop, Prüfdatei im Editor, reguläres Herunterfahren. Alle Schreibzugriffe innerhalb von P2 |

In beiden Läufen wichen nach dem Herunterfahren jeweils 450.139 Bytes in 1.430 Sektoren ab. Beide
FATs waren gleich und zeigten einen sauberen Abschluss an. Die Startdateien,
die Prüfdatei, der MBR, L2 und alle weiteren Bytes außerhalb von P2 blieben
unverändert.

| Vollständiger Sektor oder Datenträgerbereich | SHA-256 |
| --- | --- |
| Ursprünglicher MBR im Paket vor der Vorbereitung | `9039f019d5b6d91a18a0027c162df4fccf5b1b9428f9be600fc6859cfbab30e8` |
| Gesicherter Windows-MBR mit den Bytes `00 00 80 34 29 09` | `fed3488127a13ed6bf792c2cc7f8c0a0596a283c97d7747ab6f39c397465fa0c` |
| Eingebauter RetroBoot-MBR, beide Sprachen | `acc22cd4bb7f31e45af7105f4812dd3c968597c730978e1e677a642a50a438a8` |
| P2 nach dem Start über das deutsche Menü | `951ee716a138b9debc68859a0e1cfa339e64c07f173c2eff1740320e84f754f5` |
| P2 nach dem Start über das englische Menü | `446f3a80afa12cec53a6734e6f7f938a47ec5b1d1a763682fada5a9aae08c149` |

Bei falschem Laufwerk, fehlendem Stempel, 60 Sekunden, ungültigem BCD-Wert,
Stunde 24 und Änderungen an den Positionen 0, 217, 219, 224 und 439 blieb F6
ohne Schreibzugriff gesperrt. Mitternacht, 23:59:59 und eine weitere gültige
Uhrzeit erreichten die Rückfrage. Dort endeten diese Versuche ohne Schreiben.
Eine nach der Vorschau geänderte gültige Uhrzeit sperrte den Einbau. Auch
eine abweichende Uhrzeit im zurückgekehrten oder im gesicherten Windows-MBR
sowie ein leerer Ersatzcode führten zur Sperre.

Geprüft wurde das deutsche Windows 95 B als einziges System auf P2 FAT32
in QEMU. Weitere Steckplätze, FAT16, andere Startcodes und eine zweite
Installation bleiben unter [#51](https://github.com/ixylon88/RetroBoot/issues/51)
und [#54](https://github.com/ixylon88/RetroBoot/issues/54) offen.
