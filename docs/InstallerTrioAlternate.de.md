# Windows 98 SE vor DOS und Windows 95 B installieren

[English](InstallerTrioAlternate.md) · [Kompatibilität](InstallerCompatibility.md) · [Erster Durchlauf](InstallerTrio.de.md)

**31. Dezember 2026.** Bei diesem Versuch ändert sich die Reihenfolge
auf derselben [8-GB-Referenzplatte](../profiles/rb-8g-chs255.json).
Jedes Betriebssystem behält seine Partition und sein Dateisystem.
Alle drei wechseln den Platz im Plan. Dieser Platz bestimmt die Taste
für den Neustart von der CD und die Nummer im Festplattenmenü.

| Platz | System | Ziel | CD-Neustart | Festplattentaste |
| --- | --- | --- | --- | --- |
| 1 | Windows 98 SE | P3 FAT32 | F5 | 1 |
| 2 | MS-DOS 6.22 | P1 FAT16 | F3 | 2 |
| 3 | Windows 95 B OSR2.1 | P2 FAT32 | F10 | 3 |

## P3 zuerst

Der deutsche Assistent lief in derselben Offline-VM mit dem
[Prüfverfahren des ersten Durchlaufs](InstallerTrio.de.md).
Gezählt sind übertragene 512-Byte-Sektoren, auch bei Mehrfachzugriffen.
Planung, Vorbereitung und Übergabe lasen 21.117.952, 8.662.675 und
4.230.705 Sektoren. Sie schrieben 2, 13 und 1. Die vollständigen Abbilder
stimmten mit den Vorhersagen des Hosts überein. Die Sicherungsplatte
blieb unverändert und wurde vor der Übergabe getrennt.

Nach der Kontrolle des leeren Laufwerks `C:` startete die
Standardinstallation mit `SETUP /IE` aus `D:\WIN98`. Bis zum ersten
Neustart schrieb Setup 398.319 Sektoren auf P3, viermal LBA 0 und
sechsmal die EBRs. Auf P3 blieben 360.609 veränderte Sektoren zurück.
Die EBRs waren danach bytegleich mit dem Ausgangszustand. Der MBR
entsprach dem Stand vor dem ersten Windows-98-SE-Neustart in der
[anderen Reihenfolge](InstallerTrio.de.md#p3).

| F5-Prüfung | MBR-Bytes 220–223 in Plattenreihenfolge | MBR-CRC32 | DoubleBuffer |
| --- | --- | --- | ---: |
| Vor dem ersten Neustart | `00 00 00 00` | `0x60D382C0` | 1 |
| Nach dem ersten Neustart | `80 49 06 00` | `0x11DC7C18` | 2 |
| Nach dem zweiten Neustart | `80 49 06 00` | `0x11DC7C18` | 1 |

Im MBR änderten sich nur die Offsets 220–222. Das letzte Byte eines
vollständigen [Windows-Eintrags](InstallationState.md#windows-stamp-on-the-first-guest-boot)
kann null sein. In `MSDOS.SYS` änderte sich nur das Byte an Offset 119.
Nach dem zweiten Neustart waren alle drei DOS-Startdateien wieder
bytegleich mit dem ersten Stand. Alle 224.063 Schreibzugriffe dieses
Neustarts blieben auf P3.

Der dritte Start erreichte den Desktop. Ein DOS-Fenster bestätigte
`4.10.2222` und die Seriennummer `5222-5EB9`. Dort entstand
`C:\WINDOWS\RB98.TXT` und ließ sich wieder lesen. **F5 → V** zeigte den
unabhängig berechneten Prüfcode `0xECFC643C`. Beim Prüfstart öffnete der
Editor die Datei. Nach dem regulären Neustart stimmten beide FAT-Kopien
überein und das Volume war sauber. Die Freigabe nach Kaltstart schrieb
nur `RBCFG.A` und `RBSTATE.B`.

## P1 an zweiter Stelle

**F7** schrieb das Wechseljournal an LBA 11.518.966 und danach LBA 0.
Im MBR änderten sich nur die Offsets 446, 450, 478 und 482. Der
Windows-Eintrag blieb erhalten. **F4** und **H** schrieben drei Sektoren
auf P1 und zwei auf L2. Alle 8.000.000.000 Bytes entsprachen der
unabhängigen Vorhersage.

Die selbst erstellte deutsche CD mit MS-DOS 6.22 zeigte ein leeres
`C:` mit der Seriennummer `5242-490E`.
Setup verwendete `C:\DOS`, Deutschland und eine US-Tastatur.

Die IDE-Aufzeichnung ergab 12.714 Schreibzugriffe auf P1 und einen auf
LBA 0. Danach stimmten alle 512 Bytes des MBR einschließlich des
Windows-Startcodes mit dem Stand vor DOS-Setup überein. Auf P1 blieben
11.716 Sektoren verändert. **F3** zeigte beide Seriennummern und
verlangte vor der Platten-ID die ausdrückliche Bestätigung von
`5D9F-0455`. Der erste Neustart erreichte die DOS-Eingabeaufforderung.
`VER` meldete 6.22 und `VOL` zeigte `MS-DOS_6` mit der neuen Seriennummer.

**F3 → V** zeigte den erwarteten Prüfcode `0x48ECCB4D`. Version,
Bezeichnung und Seriennummer stimmten erneut. Beide DOS-Sitzungen
endeten nach `SMARTDRV /C`. Der erste Neustart, der Prüfstart und die
Freigabe nach Kaltstart schrieben jeweils einen Sektor auf L2, der
Reihe nach `RBRUN201`, `RBTRY201` und `RBAPP201`. Der Hash über die
gesamte P3 blieb von ihrer Freigabe über alle sechs Schritte auf P1
unverändert.

## P2 zuletzt

**F1** schrieb `RBNEXT02` an LBA 11.518.958 und danach LBA 0. Nur die
Offsets 446, 450, 462 und 466 änderten sich. Die 440 Bytes Startcode
stammten weiterhin von Windows 98 SE. Die unabhängig rekonstruierten
Journale von **F7** und **F1** stimmten jeweils in allen 512 Bytes
überein, einschließlich der F1-Verweise auf `RBNEXT01` und `RBAPP201`.

**F9** und **H** lasen zusammen 7.110.524 Sektoren. Sie schrieben acht
Sektoren auf P2 und zwei auf L2. Die gesamte Platte entsprach der
Vorhersage. Die [Startdiskette](InstallerWin95B.de.md) meldete
`4.00.1111`. Das leere `C:` zeigte die Seriennummer `5272-42F5` und
1.608.982.528 freie Bytes. Nach `SMARTDRV` startete `SETUP /IE` im
Verzeichnis `D:\WIN95` der deutschen OSR2.1-CD. Die Standardinstallation
verwendete `C:\WINDOWS`. Das optionale USB-Paket blieb unbenutzt.

Setup schrieb 169.912 Sektoren auf P2, vier an LBA 0 und sechs in die
EBRs. Wie im [Einzeltest](InstallerWin95B.de.md) blieben 154.917 Sektoren
auf P2 verändert. Diesmal enthielt der MBR zuvor schon Startcode von
Windows 98 SE. Nach Setup unterschieden sich nur 61 Bytes, alle innerhalb
der ersten 440 Bytes. Bei der ersten Stichprobe nach den beiden frühen
Schreibzugriffen war der MBR unverändert. Nach den beiden letzten
Zugriffen war der neue Startcode sichtbar.

Ab dem ersten **F10**-Start lief Windows 95 in QEMU mit
`-icount shift=3,align=off,sleep=on`. Der erste Neustartbeleg bindet
den MBR mit vier Nullbytes. Anschließend trug Windows Laufwerk und
Uhrzeit ein. Wieder änderten sich nur die Offsets 220–222.

| Beobachtung | MBR-Bytes 220–223 in Plattenreihenfolge | MBR-CRC32 |
| --- | --- | --- |
| Erste F10-Prüfung und `RBRUN301` | `00 00 00 00` | `0xC874FBB7` |
| Nach dem ersten F10-Start | `80 54 55 00` | `0xCA1D4E53` |

Beim ersten Neustart schrieb RetroBoot `RBRUN301`. Windows schrieb einmal
an LBA 0 und 29.927 Sektoren auf P2. Nach der Hardwareerkennung blieb
die voreingestellte Zeitzone erhalten. Der Druckerassistent wurde abgebrochen.

Der zweite F10-Start erreichte bei ausgeworfener CD den Desktop. Alle
5.131 Schreibzugriffe betrafen P2. Im DOS-Fenster erschienen `4.00.1111`
und `5272-42F5`. Dort wurde `C:\WINDOWS\RB95.TXT` geschrieben und gelesen.
Nach der Anzeige von `0xE6CC10F8` mit **F10 → V** öffnete der Editor
die Datei. Beim Prüfstart schrieb RetroBoot `RBTRY301` und der Gast 2.309
Sektoren auf P2. Nach dem normalen Neustart war das Volume sauber und
beide FATs stimmten überein. Die Freigabe nach Kaltstart schrieb nur
`RBAPP301`.

Die unabhängige Rekonstruktion bestätigte alle sechs Sektoren für
Neustart, Prüfstart und Freigabe auf P1 und P2. Bei P2 bindet der
Neustartbeleg den früheren MBR. Prüfstart und Freigabe binden den MBR
mit Zeitstempel. Die Prüfsummen der beiden vollständigen Partitionen
P1 und P3 blieben in allen sieben Schritten auf P2 gleich.

### Windows-Versionen

Alle zehn Paare aus Datei- und Produktversion entsprachen dem ersten
Durchlauf. Acht Dateien stimmten auch bytegenau überein. Die beiden
Ausnahmen waren die [personalisierten Kopien von USER.EXE](WindowsIdentification.de.md#warum-die-prüfsumme-von-userexe-abweichen-kann).
Bei beiden Windows-Ausgaben änderte sich beim ersten Start die
[Signatur von VMM32.VXD](WindowsIdentification.de.md#wann-sich-vmm32vxd-ändert).
Auf keiner der beiden Partitionen lag bei der Freigabe eine separate
`VMM.VXD` in `SYSTEM` oder `SYSTEM\VMM32`.

## Gemeinsames Festplattenmenü

Nach den drei Freigaben installierte Taste **3** auf der deutschen CD
das Menü. Alle 94 Schreibzugriffe entsprachen der erwarteten Abfolge,
93 auf L2 und zuletzt LBA 0. Der Vergleich umfasste alle 8.000.000.000
Bytes. Die Offsets 440–511 im MBR blieben unverändert. Die angezeigte
CRC32 gilt für die ersten 440 Bytes. Die Neustartbelege beziehen sich
auf den gesamten Sektor.

| Bereich | Vor dem Einbau | Nach dem Einbau |
| --- | --- | --- |
| Startcode, Bytes 0–439 | `0x38A59201` | `0x569DE34A` |
| Sektor 0, Bytes 0–511 | `0xCA1D4E53` | `0xBE8F38FF` |

### Sieben Kaltstarts nur von Festplatte

**Enter** startete den aktiven dritten Eintrag Windows 95 B. Die
nächsten sechs Starts deckten jede Wechselrichtung einmal ab. Die
Ziffern wählen den Platz im Plan. Mit **2** startete daher aus beiden
Windows-Installationen heraus DOS auf P1.

| Von → nach | Tasten | Folge | Menü schreibt | Gast schreibt | Im Gast geprüft |
| --- | --- | ---: | ---: | ---: | --- |
| P2 → P2 | Enter | 1 | 0 | 2.032 | `RB95.TXT` |
| P2 → P3 | 1 → Enter → J | 2 | 7 | 1.185 | `RB98.TXT` |
| P3 → P1 | 2 → Enter → J | 3 | 7 | 0 | `MS-DOS_6` |
| P1 → P2 | 3 → Enter → J | 4 | 7 | 2.038 | `RB95.TXT` |
| P2 → P1 | 2 → Enter → J | 5 | 7 | 0 | `MS-DOS_6` |
| P1 → P3 | 1 → Enter → J | 6 | 7 | 1.010 | `RB98.TXT` |
| P3 → P2 | 3 → Enter → J | 7 | 7 | 2.038 | `RB95.TXT` |

Gezählt sind geschriebene 512-Byte-Sektoren einschließlich mehrfacher
Zugriffe. Bei jedem Wechsel schrieb das Menü zuerst drei Sektoren für
die Vorbereitung, dann LBA 0 und zuletzt drei Sektoren für den Abschluss.
Beide Journalkopien und der MBR entsprachen bytegenau der Vorhersage.
Der Gast schrieb nur auf die eigene Partition. Die Prüfsummen beider
inaktiven Partitionen und alle drei Volume-Bootsektoren blieben gleich.
Auf jeder Partition stimmten beide FAT-Kopien überein.

Vor jedem Windows-Neustart zeigte der Editor den erwarteten Dateiinhalt.
DOS meldete beide Male Version 6.22 und `5D9F-0455`. Beide DOS-Sitzungen
endeten nach `SMARTDRV /C`. Bei jeder Kontrolle waren alle Dateisysteme
als sauber markiert.

Ein früherer Versuch brach im laufenden Windows 95 ab. P2 war dabei
als unsauber markiert. Alle sieben Starts wurden vom geprüften Abbild
nach dem Menüeinbau wiederholt. Die Tabelle enthält ausschließlich die
Werte der vollständigen Serie.

### Warum die CD den erneuten Einbau sperrte

Beim ersten und letzten Festplattenstart war P2 das Ziel. Der MBR
entsprach danach wieder bytegenau dem Stand nach dem Menüeinbau
(`0xBE8F38FF`). Im Journal stand weiterhin der letzte Wechsel von P3
nach P2 mit der Folgenummer 7.

| Prüfung | Ergebnis | Gelesene Sektoren | Geschriebene Sektoren |
| --- | --- | ---: | ---: |
| Taste **3** auf der CD vor dem ersten Festplattenstart | `RB INSTALLER HDD INTACT` | 16.637 | 0 |
| Taste **3** auf der CD nach den sechs Wechseln | `RB INSTALLER BLOCKED` bei LBA `0x00AFC4A2` | 9.783 | 0 |
| Festplattenmenü, dann **Esc** | Drei Einträge, P2 aktiv | 9.917 | 0 |

Die CD erkannte das geänderte Journal und ließ den Wechselverlauf
unangetastet. Das [Festplattenmenü](Installer.md#festplattenmenü-für-drei-systeme)
akzeptierte dasselbe Journal. Vollständige Plattenvergleiche bestätigten
alle drei Leseprüfungen. Auch die zehn geprüften Windows-Dateien behielten
von der letzten Freigabe bis zur Abschlusskontrolle ihre Prüfsummen.

Die [beiden Versuche](InstallerCompatibility.md#consecutive-installations)
belegen zwei Installationsreihenfolgen bei fester Partitionsbelegung.
Andere Belegungen, physische Hardware und die Wiederherstellung nach
echten Stromausfällen erfordern eigene Tests.
