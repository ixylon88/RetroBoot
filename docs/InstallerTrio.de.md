# Drei Installationen nacheinander auf der Referenzplatte

[English](InstallerTrio.md) · [Kompatibilität](InstallerCompatibility.md) · [Assistent](Installer.md#festplattenmenü-für-drei-systeme)

**30. Dezember 2026.** Der deutsche Assistent hat drei Systeme auf
der [8-GB-Referenzplatte](../profiles/rb-8g-chs255.json) eingerichtet.
Jedes System sah die eigene primäre Partition als `C:`. Das
Festplattenmenü folgt der Installationsreihenfolge. Für andere
Reihenfolgen sind eigene Nachweise erforderlich.

| Nr. | System | Volume | Start-LBA | `VER` | Seriennummer bei Übergabe | Nach Setup |
| --- | --- | --- | ---: | --- | --- | --- |
| 1 | [MS-DOS 6.22](InstallerDos622.de.md) | P1 FAT16 | 63 | 6.22 | 5242-490E | 5D9E-99AE |
| 2 | [Windows 95 B OSR2.1](InstallerWin95B.de.md) | P2 FAT32 | 3.148.740 | 4.00.1111 | 5272-42F5 | 5272-42F5 |
| 3 | [Windows 98 SE](InstallerWin98SE.de.md) | P3 FAT32 | 6.297.480 | 4.10.2222 | 5222-5EB9 | 5222-5EB9 |

## Testaufbau

QEMU 10.0.13 emulierte mit TCG einen 486er auf `pc-i440fx-8.2` mit IDE,
16 MiB für DOS und den CD-Assistenten sowie 32 MiB für Windows.
Das BIOS meldete EDD und CHS 972/255/63. Die Zielplatte hatte
15.625.000 Sektoren zu je 512 Bytes. Die separate Sicherungs-VDI
blieb bei Planung und Vorbereitung bytegenau erhalten. Vor der ersten
Übergabe wurde sie getrennt. Die VM hatte keinen Netzwerkadapter.

Unabhängig berechnete Rohabbilder dienten zum Vergleich von Plan,
erster Vorbereitung und erster Übergabe. Während langer Prüfläufe
begann Setup teilweise schon auf vorberechneten Kopien. Für die
Wertung musste `qemu-img compare` anschließend alle 8.000.000.000
Bytes der Gastplatte gegen das Ergebnis des Assistenten bestätigen.
Die Abbilder für P2 und P3 enthielten jeweils die tatsächlichen
vorherigen Installationen. Es wurden keine einzeln installierten
Partitionen zusammengesetzt.

Die IDE-Protokolle zählen **geschriebene Sektoren** einschließlich
Wiederholungen. Vergleiche der abgeschalteten Platten erfassen
bleibende Änderungen auch außerhalb des aktiven Volumes. So lässt sich
etwa erkennen, dass Setup einen EBR beschrieben hat, obwohl dessen
Inhalt am Ende wieder mit dem Ausgangszustand übereinstimmt.

## P1 und P2

1. Von der deutschen DOS-CD lief `D:\SETUP` auf der leeren P1. Setup
   schrieb einmal auf LBA 0 und 12.722 Sektoren auf P1. Der MBR war
   am Ende unverändert. **F5** verlangte die Bestätigung der neuen
   Seriennummer. Neustart und **F5 → V** erreichten die DOS-Eingabe.
   `VOL` zeigte `MS-DOS_6`. Nach `SMARTDRV /C` und dem Kaltstart von
   CD änderte die Freigabe nur `RBCFG.A` und `RBSTATE.B`.
2. **F7** schrieb das L2-Journal und danach LBA 0. Nur die MBR-Offsets
   446, 450, 462 und 466 änderten sich. **F4** und **H** schrieben
   zusammen acht P2-Sektoren und zwei Belege auf L2. Die Startdiskette
   für die deutsche Windows-95-B-CD zeigte ein leeres `C:`. Die
   Standardinstallation lief aus `D:\WIN95` ohne den optionalen USB-Zusatz.
3. Bis zum ersten Neustart schrieb Setup 169.912 Sektoren auf P2,
   viermal auf LBA 0 und sechsmal in die EBRs. Bleibende Änderungen
   gab es nur auf P2 und im MBR. Die erste **F3**-Prüfung mit
   `7a0432f` lehnte den Startcode nach 18.759 gelesenen Sektoren ab.
   Der vollständige Plattenvergleich bestätigte den Stopp ohne
   Schreibzugriff. Die korrigierte CD setzte genau dieses Abbild fort.

### Warum der erste Neustart scheiterte

Windows hatte den Startcode bereits ersetzt. An den Offsets 220–223
standen aber noch vier Nullbytes. Erst während des ersten Starts
ergänzte Windows Laufwerksnummer und Uhrzeit. Der Fingerabdruck des
normalisierten Codes war vor und nach dem Neustart gleich.

| Zeitpunkt | Bytes 220–223 in Speicherreihenfolge | CRC32 über alle 512 Bytes |
| --- | --- | --- |
| Erste F3-Prüfung und `RBRUN201` | `00 00 00 00` | `0xC874FBB7` |
| Nächste F3-Prüfung, Prüfstart und Freigabe | `80 16 35 19` | `0x2835C095` |

Nur diese vier MBR-Bytes änderten sich. Die [Neustartregel](InstallationState.md#windows-stamp-on-the-first-guest-boot)
lässt bekannten Startcode in diesem Zwischenzustand für gewöhnliche
Setup-Neustarts zu. Der Prüfstart setzt den vollständigen Eintrag voraus.

Ab dem ersten Windows-95-Neustart lief QEMU mit
`-icount shift=3,align=off,sleep=on`. Nach dem zweiten F3-Start
bestätigte ein DOS-Fenster die Version und Seriennummer aus der Tabelle.
Dort entstand `C:\WINDOWS\RB95.TXT`. Beim ersten Prüfstart war die Datei
lesbar, doch das Herunterfahren blieb hängen. Die FAT war als unsauber
markiert. Diese Kopie wurde verworfen. Bei der Wiederholung ab dem
Stand vor dem Prüfstart öffnete der Editor die Datei, anschließend
gelang der reguläre Neustart. Nur dieser saubere Lauf zählte. Prüfstart
und Freigabe nach Kaltstart schrieben jeweils einen Sektor auf L2.
Die Schreibvorgänge von Windows auf P2 wurden getrennt gezählt.

### Gegenprobe mit zwei Systemen

Auf einer separaten Kopie nach der Freigabe von P2 installierte **F2**
das Zweiermenü. Die 80 L2-Schreibvorgänge und der abschließende
MBR-Schreibvorgang entsprachen in Reihenfolge und Platteninhalt der
Vorhersage. Bei den Festplattenstarts P2 → P1 → P2 waren die
DOS-Seriennummer und die Windows-95-Textdatei wieder vorhanden. Der dritte
Eintrag blieb geplant. Der Versuch mit drei Systemen setzte am Stand
vor F2 an.

## P3

**F1** schrieb `RBNEXT02` an LBA 11.518.958 und danach den MBR an
LBA 0. Dort änderten sich nur die Bytes an den Positionen 462, 466,
478 und 482. **F9** und **H** schrieben acht Sektoren auf P3 und die
beiden folgenden Sektoren auf L2. Beide Plattenstände entsprachen
den jeweiligen Vorhersagen. Die deutsche Windows-98-SE-CD zeigte ein
leeres `C:` mit 2.134.372.352 freien Bytes. Die Standardinstallation
startete mit `SETUP /IE` in `D:\WIN98`. Ziel war `C:\WINDOWS`.

Vor dem ersten Neustart schrieb Setup 398.312 Sektoren auf P3,
viermal LBA 0 und sechsmal in die EBRs. Dauerhafte Änderungen gab
es nur in 360.619 Sektoren auf P3 und im MBR. Wie bei P2 erkannte
**F10** den neuen Startcode mit vier Nullbytes. Die CD gab das
emulierte Diskettenlaufwerk vor der Übergabe frei. Eine Sekunde nach
der Übergabemeldung ersetzte die Windows-CD die Assistenten-CD.

Der erste F10-Lauf schrieb `RBRUN301` an LBA 11.518.954. Anschließend
schrieb Windows einmal LBA 0 und 52.333 Sektoren auf P3. Im MBR änderten
sich ausschließlich die Bytes 220–223. Beim zweiten Aufruf konnte F10
den ersten Beleg mit dem rekonstruierten Ausgangssektor prüfen.

| Zeitpunkt | Bytes 220–223 in Speicherreihenfolge | CRC32 über alle 512 Bytes |
| --- | --- | --- |
| Erste F10-Prüfung und `RBRUN301` | `00 00 00 00` | `0x60D382C0` |
| Zweite F10-Prüfung | `80 45 19 20` | `0xF26E6987` |

Nach dem ersten Neustart unterschied sich `MSDOS.SYS` in genau einem
Byte. Aus `DoubleBuffer=1` war `DoubleBuffer=2` geworden. Beim zweiten
Neustart gingen alle 229.359 Sektorschreibvorgänge auf P3. Am Ende
stand wieder `DoubleBuffer=1` in der Datei. `IO.SYS`, `MSDOS.SYS` und
`COMMAND.COM` stimmten wieder bytegenau mit dem Stand vor dem ersten
Neustart überein. Für die Wahl des Prüfzeitpunkts ist das entscheidend.
Setup darf die Dateien während der normalen Neustarts noch ändern.
Der Prüfstart hält ihren endgültigen Stand fest.

Der dritte F10-Start erreichte den Desktop. Alle 22.350 Schreibvorgänge
betrafen P3. Der Gast schrieb und las `C:\WINDOWS\RB98.TXT`. Nach einem
regulären Windows-Neustart erreichte auch **F10 → V** den Desktop.
Der Editor öffnete dieselbe Datei. Der Prüfstart schrieb einen Sektor
auf L2, Windows 1.929 Sektoren auf P3. Beide FAT-Kopien stimmten
überein und das Dateisystem war als sauber markiert. Der unabhängig
aus den Plattendaten berechnete Prüfcode entsprach der Anzeige.
Die Freigabe nach dem Kaltstart änderte nur LBA 11.518.956.

| Position | VBR-CRC32 | Neustartbeleg | Prüfcode | Freigabebeleg |
| --- | --- | --- | --- | --- |
| P2 | `0x6191CE30` | `0x89D0453B` | `0x810C45C2` | `0x4FAD3B5E` |
| P3 | `0xCF7BC589` | `0xEF6B234D` | `0x4B0812E4` | `0x85A96C78` |

### Versionsangaben der installierten Systeme

Die Dateiversionen stammen aus `VS_FIXEDFILEINFO` auf der abgeschalteten
Platte. Die Ausgabe des Gasts und die beiden Dateiversionen sind
getrennte Beobachtungen. Die Zuordnung zu OSR2.1 beruht auf dem
Installationsmedium.

| Volume | `VER` | `KERNEL32.DLL` | `USER.EXE` |
| --- | --- | --- | --- |
| P2 | 4.00.1111 | 4.0.0.1111 | 4.0.0.950 |
| P3 | 4.10.2222 | 4.10.0.2222 | 4.10.0.2222 |

Die [Windows-Erkennung](WindowsIdentification.de.md#unterschiedliche-dateiversionen-innerhalb-einer-installation)
vergleicht alle fünf Dateien je System und zeigt die beiden abweichenden
Angaben innerhalb der `RMM.PDR` auf P2.

## Gegenproben auf Kopien

F3 und F10 bestanden jeweils dieselben 16 Gegenproben. Jede endete
vor der Übergabe. Die IDE-Aufzeichnung zeigte keinen einzigen
Schreibvorgang. Der Plattenvergleich bestätigte die unveränderten
Testdaten.

| Gegenproben je Position | Ergebnis |
| --- | --- |
| Unvollständiger Stempel, falsches Laufwerk, ungültiges BCD, 60 Sekunden, 60 Minuten, 24 Stunden | Alle sechs gesperrt |
| Ein verändertes Byte an Position 0, 219, 224 oder 439 | Alle vier gesperrt |
| Nullstempel mit und ohne Neustartbeleg | Normaler Neustart möglich, Prüfstart gesperrt |
| Gültiger Stempel mit dem ursprünglichen vollständigen Neustartbeleg | Bestätigung des Prüfstarts erreichbar |
| Nach Freigabe gelöschter oder ersetzter Stempel oder gelöschter Stempel mit unvollständigem Prüfbeleg | Alle drei gesperrt |

## Gemeinsames Festplattenmenü

Nach der Freigabe zeigte **3** auf der Assistenten-CD alle drei Einträge
mit ihren Startsektoren. Nach Eingabe der Platten-ID und Bestätigung
schrieb der Assistent 93 Sektoren auf L2 und zuletzt LBA 0. Die
Schreibreihenfolge und die gesamten 8 GB entsprachen dem unabhängig
berechneten Ergebnis. Im MBR lagen alle Änderungen innerhalb der ersten
440 Bytes. Beim ersten Kaltstart ohne CD und Diskette wählte **Enter**
den aktiven Eintrag P3. Windows 98 SE öffnete seine Testdatei. Alle
1.215 Sektorschreibvorgänge stammten vom Gast auf P3.

Bei jedem Wechsel war ausschließlich die Zielplatte angeschlossen.
Das deutsche Menü verlangte Ziffer, **Enter** und **J**. Unter Windows
öffnete der Editor vor dem regulären Neustart die jeweilige Testdatei.
Unter DOS bestätigten `VER` und `VOL` die Version und die Seriennummer.
Anschließend leerte `SMARTDRV /C` den Schreibcache.

| Wechsel | Journalfolge | Menü-Schreibvorgänge | Gast-Schreibvorgänge | Im Gast geprüft |
| --- | ---: | ---: | ---: | --- |
| P3 → P1 | 2 | 7 | 0 | `MS-DOS_6` |
| P1 → P2 | 3 | 7 | 2.182 | `RB95.TXT` |
| P2 → P3 | 4 | 7 | 1.221 | `RB98.TXT` |
| P3 → P2 | 5 | 7 | 2.113 | `RB95.TXT` |
| P2 → P1 | 6 | 7 | 0 | `MS-DOS_6` |
| P1 → P3 | 7 | 7 | 1.216 | `RB98.TXT` |

Die sieben Sektorschreibvorgänge verteilten sich auf drei
Journalsektoren zur Vorbereitung, den MBR und drei Journalsektoren
zum Abschluss. Beide Journalkopien und der MBR entsprachen nach jedem
Wechsel bytegenau der Erwartung. Im MBR änderten sich nur die Bytes
für Aktivstatus und Partitionstyp der beiden beteiligten Partitionen.
Alle drei Volume-Bootsektoren blieben identisch. Keine der beiden
inaktiven Primärpartitionen erhielt einen Schreibzugriff. Auch der
SHA-256-Wert über die jeweils gesamte inaktive Partition blieb gleich.
Beide FAT32-Volumes waren nach jedem Durchlauf als sauber markiert.

### Was die CD nach dem Wechsel sieht

Bei Folge 7 entsprach der MBR wieder bytegenau dem frischen Einbau
(`0x03EBFB39`). Das Journal enthielt weiterhin den letzten Wechsel.
Die Ziffer **3** auf derselben deutschen CD lieferte deshalb je nach
Zeitpunkt zwei verschiedene Ergebnisse.

| Plattenzustand | Ergebnis | Gelesene Sektoren | Geschriebene Sektoren |
| --- | --- | ---: | ---: |
| Direkt nach dem Einbau, noch kein Wechsel | `RB INSTALLER HDD INTACT` | 15.899 | 0 |
| Nach allen sechs Wechseln | `RB INSTALLER BLOCKED` bei LBA `0x00AFC4A2` | 9.045 | 0 |
| Anschließender Festplattenstart und **Esc** | Drei Einträge, P3 aktiv | 9.179 | 0 |

Die Abweichung liegt im ersten Journalplatz. Ein erneuter Einbau mit
leerem Journal würde den letzten Wechsel löschen. Das [Festplattenmenü](Installer.md#festplattenmenü-für-drei-systeme)
erkannte das abgeschlossene Belegpaar. Vollständige Vergleiche bestätigten
für alle drei Kontrollen eine unveränderte Platte. Auch die Prüfsummen
der zehn Windows-Dateien aus der Versionsprüfung stimmten mit dem Stand
bei der dritten Freigabe überein.

Der [zweite Durchlauf](InstallerTrioAlternate.de.md) beginnt auf derselben
Referenzgeometrie mit Windows 98 SE. Danach folgen DOS und Windows 95 B.
Die [automatisierten Unterbrechungstests](../tools/test_installer_trio.py)
verwenden generierte Testplatten. Physische Hardware und echte
Stromausfälle erfordern eigene Tests.
