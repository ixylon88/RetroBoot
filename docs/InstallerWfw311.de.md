# Windows für Workgroups 3.11 auf MS-DOS 6.22

[English](InstallerWfw311.md) · [Kompatibilität](InstallerCompatibility.md) · [Windows 3.11](InstallerWin311.de.md)

**28. Dezember 2026.** Die deutsche Ausgabe von Windows für Workgroups
(WfW) 3.11 lief auf P1 über den vorhandenen Eintrag `dos622`. Schreiben
und Lesen gelangen mit 16- und 32-Bit-Dateizugriff. Bei aktivem
32-Bit-Dateizugriff auf C: nutzte Windows für den Laufwerkszugriff das
BIOS. Der direkte 32-Bit-Laufwerkszugriff blieb gesperrt.

## Zwei Einstellungen, drei beobachtete Zustände

Die Systemsteuerung zeigt unter **386 erweitert → Virtueller Speicher**
den laufenden Betrieb an. Jede Zeile wurde nach einem Kaltstart von
Festplatte geprüft. Unter **Ändern** stehen die gewünschten Einstellungen.
Das Häkchen allein belegt noch keinen aktiven Treiber.

| Konfiguration | Angezeigte Auslagerungsdatei | Laufwerkszugriff | Dateizugriff auf C: |
| --- | --- | --- | --- |
| Express-Setup | Temporär, 51.440 KB | Verwendet MS-DOS | 16-Bit |
| Nur Auslagerungsdatei geändert | Permanent, 20.475 KB | Verwendet BIOS | 16-Bit |
| 32-Bit-Dateizugriff mit 4.096 KB Cache | Permanent, 20.475 KB | Verwendet BIOS | 32-Bit |

Mit temporärer Auslagerungsdatei lehnte WfW den 32-Bit-Dateizugriff ab.
Für die permanente Datei übernahm der Dialog 20.480 KB. Nach dem Neustart
zeigte er 20.475 KB an. Beim Einschalten des 32-Bit-Dateizugriffs ergänzte
WfW unter anderem `device=vfat.386` und `minfilecache=4096` in der
`SYSTEM.INI`. Der Startbefehl in der `AUTOEXEC.BAT` änderte sich von
`SMARTDRV.EXE /X` auf `SMARTDRV.EXE /X 2048 128`. Das Dateisystem blieb
FAT16 mit 32 KiB je Cluster.

Schon Windows 3.1 konnte mit FastDisk einen passenden Controller direkt
ansprechen. WfW 3.11 ergänzte die Verarbeitung von FAT-Dateizugriffen
und den Cache im geschützten Modus. Microsoft beschreibt beide Ebenen im
[Resource Kit zu WfW 3.11, Kapitel 1](https://ftpmirror.your.org/pub/misc/bitsavers/pdf/microsoft/resource_kits/0030-54303_Windows_for_Workgroups_3.11_Resource_Kit_1993.pdf#page=35)
und die Grenzen der Geometrieübersetzung in [KB 126855](https://www.betaarchive.com/wiki/index.php?title=Microsoft_KB_Archive%2F126855).

Auf der 8-GB-Platte mit übersetzter Geometrie blieb das Kästchen für
den 32-Bit-Laufwerkszugriff grau. Ein separater Versuch ohne RetroBoot
verwendete eine frisch eingerichtete WfW-Installation auf einer einzelnen
IDE-Platte mit 472,5 MiB und identischer physischer und logischer Geometrie
von 960/16/63. Auch dort blieb das Kästchen grau. Dieser Vergleich lässt
die genaue Ursache offen. Es wurde kein Treiber erzwungen. Der Nachweis
eines aktiven FastDisk-Treibers auf passender Hardware steht aus.

## Versionsanzeigen

Begrüßung und Abschluss des WfW-Setups, Startbild und Programm-Manager
zeigten 3.11. Bei `WINVER.EXE` hing die Anzeige vom Aufruf ab. Für beide
Ausgaben wurden im jeweiligen Verzeichnis `C:\WINDOWS` nacheinander
`WINVER.EXE` und `WIN WINVER.EXE` aufgerufen. Der zweite Aufruf ergab
jeweils dieselbe Anzeige wie der Start über den Programm-Manager.

| Deutsche Ausgabe | Startbild | Programm-Manager | WINVER in DOS | WINVER in Windows | Dateiversion von WINVER |
| --- | --- | --- | --- | --- | --- |
| [Windows 3.11](InstallerWin311.de.md) | 3.1 | 3.11 | 3.10 | 3.10 | 3.10.0.103 |
| Windows für Workgroups 3.11 | 3.11 | 3.11 | 3.11 | 3.10 | 3.11.0.300 |

Im Fenstertitel von `WINVER` war die Workgroups-Ausgabe erkennbar.
`PROGMAN.EXE` (3.10.0.103), `KRNL386.EXE` und `GDI.EXE` (beide 3.11.0.300)
waren in beiden Installationen bytegleich. Die beiden `WINVER.EXE`
unterschieden sich. Die geplante [Neuerkennung](https://github.com/ixylon88/RetroBoot/issues/152)
sollte Ausgabe, Dateiversion und Laufzeitanzeige getrennt betrachten.
Eine einzelne Nummer oder eine andere Cache-Einstellung belegt keinen
Austausch des Betriebssystems.

## Ablauf und Grenzen

1. Ausgangspunkt war die ausgeschaltete [DOS-Installation](InstallerDos622.de.md#festplattenstart)
   auf der [Referenzplatte](../profiles/rb-8g-chs255.json) aus
   [#155](https://github.com/ixylon88/RetroBoot/pull/155). Der Stand
   `4222208` auf `historical` verwendete die unveränderten Startprogramme
   von `15095dc`. QEMU 10.0.13 lief mit TCG, `pc-i440fx-8.2`, 486,
   16 MiB, VGA, SeaBIOS 1.16.3 und einer IDE-Platte mit konfigurierter
   logischer Geometrie 973/255/63. F6 zeigte 972/255/63 an.
   Die VM hatte keine Netzwerkkarte.
2. Startoption 5 der DOS-CD band das CD-Laufwerk als D: ein. Der
   Binärvergleich nach dem Ausschalten bestätigte alle 613 Dateien mit
   12.311.157 Byte aus `D:\WFW311D` in `C:\WFW311D`. Nach Entfernen
   der CD startete **Enter** auf P1 das bestehende DOS. Das Express-Setup
   installierte WfW unter `C:\WINDOWS` mit VGA, ohne Drucker und ohne
   Netzwerk. Das Setup kehrte vor dem Kaltstart zu DOS zurück.
3. Das Setup wählte `C:\WINDOWS\HIMEM.SYS` und ergänzte
   `C:\WINDOWS\IFSHLP.SYS` sowie `STACKS=9,256` in der `CONFIG.SYS`.
   Im Suchpfad stand `C:\WINDOWS` nun an erster Stelle. Beide
   `.OLD`-Sicherungen entsprachen den ursprünglichen DOS-Dateien.
4. Drei getrennte Kopien begannen unmittelbar nach dem Setup. **A** behielt
   die Vorgaben. **B** änderte Auslagerungsdatei und Dateizugriff zusammen.
   **C** änderte erst die Auslagerungsdatei und aktivierte den
   32-Bit-Dateizugriff nach dem nächsten Kaltstart. Beim Öffnen von
   **386 erweitert** meldete die VM ohne serielle und parallele Anschlüsse
   einen Initialisierungsfehler der Anschlüsse. Die Speichereinstellungen
   blieben zugänglich.
5. Auf A und B speicherte der Windows-Editor je eine 48 Byte lange Datei.
   DOS las beide nach dem Beenden von Windows. Nach einem weiteren Kaltstart
   auf B las DOS den Text erneut und der Editor öffnete dieselbe Datei.
   Beide Inhalte stimmten bytegenau. Vor dem Ausschalten lief `SMARTDRV /C`.
   `CHKDSK C:` meldete bei den Abschlussprüfungen auf A, B und C keine Fehler.
6. **F6** auf der deutschen RetroBoot-CD erkannte auf separaten Kopien
   nach dem Setup sowie nach B und C die vollständige Einrichtung. Bei
   allen drei Prüfungen blieb die VDI bytegleich. Die Aufzeichnung enthielt
   jeweils null Schreibzugriffe auf die Festplatte.

Alle Schreibzugriffe lagen auf P1 hinter dem Bootsektor. MBR, P1-Bootsektor,
beide Kopien der Konfiguration und des Zustands sowie Inhalt und Clusterketten
von `IO.SYS`, `MSDOS.SYS` und `COMMAND.COM` blieben unverändert. P2, P3,
L1, L2 und L3 entsprachen der DOS-Ausgangsplatte. Der Menüeintrag MS-DOS 6.22
behielt die Seriennummer `0x5D9B9C0F`, die Installations-ID
`0x0000000200010001` und Revision 1.

[Schreibzugriffe und Sektorvergleich](InstallerWfw311.md#reproduction-and-isolation) · [SHA-256-Werte](InstallerWfw311.md#sha-256-measurements)

Die Prüfung gilt für diese deutsche Ausgabe auf P1. Netzwerk, FastDisk
an einem kompatiblen Controller, P2/P3, VirtualBox und echte Hardware
bleiben offen unter [#54](https://github.com/ixylon88/RetroBoot/issues/54)
und [#56](https://github.com/ixylon88/RetroBoot/issues/56).
