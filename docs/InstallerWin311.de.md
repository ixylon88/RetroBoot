# Windows 3.11 auf MS-DOS 6.22

[English](InstallerWin311.md) · [Kompatibilität](InstallerCompatibility.md) · [DOS-Installation](InstallerDos622.de.md#festplattenstart)

**28. Dezember 2026.** Die deutsche Ausgabe von Windows 3.11 lief auf
der vorhandenen DOS-Partition P1. **Enter** im RetroBoot-Menü startete
MS-DOS 6.22. Am DOS-Prompt öffnete `WIN` den Programm-Manager im erweiterten
386-Modus. Auf einer separaten Kopie gelang auch der Start im Standardmodus
mit `WIN /S`.

## Erkennung der Ausgabe

Die CD enthält getrennte Verzeichnisse für `WIN31`, `WIN311` und Windows
for Workgroups. Die Installation aus `WIN311` lieferte auf drei Bildschirmen
desselben Starts unterschiedliche Versionsangaben. Diese Kombination
wiederholte sich im Standardmodus.

| Anzeige | Version |
| --- | --- |
| Begrüßung und Abschluss des Setups, Startlogo von Windows | 3.1 |
| Programm-Manager unter **Hilfe → Info** | 3.11 |
| `WINVER` aus dem Programm-Manager | 3.10 |

Auch die Versionsressourcen der installierten Dateien unterscheiden sich.

| Dateien | Dateiversion |
| --- | --- |
| `KRNL386.EXE`, `GDI.EXE` | 3.11.0.300 |
| `SETUP.EXE`, `USER.EXE`, `SHELL.DLL` | 3.11.0.2 |
| `PROGMAN.EXE`, `WINVER.EXE` | 3.10.0.103 |

Der Programm-Manager meldete 3.11, obwohl seine eigene Dateiversion
mit 3.10 beginnt. Für dieses Medium stützen die Anzeige und mehrere
zentrale Komponenten gemeinsam die Einordnung als Windows 3.11. Für die
[geplante Neuerkennung](https://github.com/ixylon88/RetroBoot/issues/152)
reicht weder ein Verzeichnisname noch ein Logo, `WINVER` oder eine einzelne
Dateiversion aus. Eine abweichende Versionsanzeige allein rechtfertigt
keine Änderung der Installations-ID oder der Revision.

## Ablauf

1. Ausgangspunkt war die abgeschaltete [8-GB-Testplatte](../profiles/rb-8g-chs255.json)
   nach dem DOS-Setup. Der erneute Ablauf mit F5, Prüfstart, Freigabe und F6
   ergab dieselbe VDI wie in [#154](https://github.com/ixylon88/RetroBoot/pull/154).
   Getestet wurde `15095dc` auf `historical` in QEMU 10.0.13 mit TCG,
   `pc-i440fx-8.2`, 486, 16 MiB, VGA, SeaBIOS 1.16.3 und einer IDE-Platte
   mit logischer Geometrie 973/255/63.
2. Auf einer Arbeitskopie startete die selbst erstellte DOS-CD mit
   Treiberoption 5. MSCDEX ordnete der CD das Laufwerk D: zu. Nach der
   Binärkopie von `D:\WIN311` nach `C:\WIN311` und dem Ausschalten stimmten
   alle 496 Dateien mit insgesamt 8.609.476 Bytes mit der CD überein.
3. Ohne CD startete P1 über das Festplattenmenü. Unter MS-DOS 6.22
   installierte `C:\WIN311\SETUP.EXE` Windows per Express-Setup mit VGA
   und ohne Drucker in `C:\WINDOWS`. Nach der Rückkehr zu DOS folgten
   `SMARTDRV /C` und das Ausschalten. Die weiteren Tests liefen auf Kopien.
4. Die passende deutsche RetroBoot-CD erkannte mit **F6** den vollständigen
   Festplattenstart. Das IDE-Protokoll verzeichnete keinen Schreibbefehl.
   Die VDI blieb bytegleich.
5. Zwei Kaltstarts allein von der Festplatte erreichten über DOS und
   `WIN` den Programm-Manager. Im ersten Durchlauf speicherte der
   Windows-Editor eine Textdatei mit 46 Bytes. DOS las sie nach dem
   Beenden von Windows. Beim zweiten Start öffneten DOS und der
   Windows-Editor dieselbe Datei erneut. Alle Bytes stimmten überein.
6. Auf einer getrennten Kopie bestätigten der Programm-Manager und
   `WINVER` den Standardmodus. Beide Betriebsarten kehrten zu DOS zurück.
   `CHKDSK C:` meldete nach dem zweiten Start im erweiterten Modus und
   nach dem Test im Standardmodus keine Fehler.

## Änderungen auf der Festplatte

Setup ergänzte `STACKS=9,256` in `CONFIG.SYS` und setzte `C:\WINDOWS` an den
Anfang des Suchpfads in `AUTOEXEC.BAT`. Die beiden Sicherungen mit der
Endung `.OLD` entsprachen den ursprünglichen Dateien. Der Startsektor von
P1 sowie Inhalt und Clusterketten von `IO.SYS`, `MSDOS.SYS` und
`COMMAND.COM` blieben erhalten.

Jede Zeile vergleicht alle 8.000.000.000 Bytes der Gastplatte mit dem
Eingangsstand dieses Schritts. Die letzte Zeile beginnt wieder direkt
nach dem Express-Setup. Das IDE-Protokoll zählt auch wiederholte
Schreibzugriffe. Der Vergleich zählt jeden veränderten Sektor einmal.

| Schritt | Schreibzugriffe zu 512 Bytes | Geänderte Sektoren | Geänderte Bytes |
| --- | ---: | ---: | ---: |
| Installationsdateien von CD kopieren | 19.099 | 17.073 | 8.591.001 |
| Express-Setup | 18.604 | 15.767 | 6.619.575 |
| Erster Start im erweiterten Modus mit Schreibtest | 98 | 7 | 984 |
| Zweiter Start im erweiterten Modus | 91 | 3 | 8 |
| Separater Start im Standardmodus | 67 | 3 | 7 |

Alle Schreibzugriffe lagen innerhalb von P1 hinter dem Startsektor. MBR,
P2, P3, L1, L2 und L3 blieben unverändert. Beide Konfigurations- und
Zustandskopien auf L2 entsprachen der freigegebenen Platte. P1 behielt
die FAT16-Seriennummer `0x5D9B9C0F`, die Installations-ID
`0x0000000200010001` und die Revision 1. Der Menüeintrag hieß weiterhin
MS-DOS 6.22. Eine weitere primäre Partition, ein Profilwechsel oder eine
Reparatur waren nicht erforderlich.

[SHA-256-Werte der Volumes](InstallerWin311.md#sha-256-measurements)

Der Test gilt für diese deutsche Windows-3.11-Ausgabe auf dem bestehenden
Eintrag `dos622`. Für [Windows für Workgroups 3.11](InstallerWfw311.de.md)
liegt ein eigener Test auf derselben DOS-Basis vor. Der
[Vergleich der DOS-CD](WindowsIdentification.de.md) umfasst auch das
deutsche Windows 3.1. Eine neue Installation mit benutzerdefiniertem Profil,
P2/P3, VirtualBox und echte Hardware bleiben eigenständige Tests unter
[#54](https://github.com/ixylon88/RetroBoot/issues/54) und
[#56](https://github.com/ixylon88/RetroBoot/issues/56).
