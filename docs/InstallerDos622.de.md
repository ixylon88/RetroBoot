# MS-DOS 6.22 mit dem Assistenten auf P1 installieren

[English](InstallerDos622.md) · [Kompatibilität](InstallerCompatibility.md) · [Installationsassistent #51](https://github.com/ixylon88/RetroBoot/issues/51)

**27. Dezember 2026 · Setup und zwei F5-Neustarts mit MS-DOS 6.22 erfolgreich.**
Das deutsche Setup von der selbst erstellten CD vergab eine neue
Seriennummer für die vom [Assistenten](Installer.md) vorbereitete
FAT16-Partition. Der erste F5-Neustart speicherte die bestätigte Änderung
auf L2. Der zweite erreichte DOS ohne Schreibzugriff. Die Arbeitskopie
steht auf `setup_in_progress`. Prüfstart, Freigabe und F6 sind für diese
Installation noch offen.

## Testumgebung und Ablauf

- Standardpaket aus [#149](https://github.com/ixylon88/RetroBoot/pull/149),
  auf `historical` als `b4efca7` zusammengeführt. Ein einziger Planeintrag
  für `dos622` auf P1. Die [8-GB-Referenzplatte](../profiles/rb-8g-chs255.json)
  sieht FAT16, FAT32 und FAT32 für P1, P2 und P3 vor. Nur P1 war sichtbar
  und aktiv.
- QEMU 10.0.13 mit TCG, `pc-i440fx-8.2`, 486, 16 MiB und SeaBIOS
  `1.16.3-debian-1.16.3-2`. IDE-Ziel mit logischer Geometrie 973/255/63.
  Der Test gilt für diese VM. VirtualBox und echte Hardware sind offen.
- Die deutsche RetroBoot-CD speicherte Entwurf und Plan. Nach dem Kaltstart
  bereitete **F** das Ziel vor. Nach dem Abtrennen der Sicherungsplatte
  merkte **H** die Übergabe vor. Nach jedem dieser drei Schritte entsprach
  der vollständige Platteninhalt dem Sollbild. Die Sicherung blieb
  unverändert. **F8** und der erneute Kaltstart des Assistenten schrieben
  keinen Sektor.
- Die selbst erstellte CD `MSDOS622` startete mit El-Torito-Diskettenemulation
  auf `A:`. Option **5** lud den ATAPI-Treiber von Oak. MSCDEX 2.23 band die
  CD als `D:` ein. Eine separate Diskette war nicht erforderlich.
  `VER` meldete 6.22. `VOL C:` bestätigte die erwartete Seriennummer,
  `DIR C:\` das leere Hauptverzeichnis.
- `D:\SETUP.EXE` legte `C:\DOS` mit der Ländereinstellung Deutschland und
  der US-Tastaturbelegung an. Setup verlangte weder eine neue Partition
  noch eine Formatierung. Beim abschließenden Neustart stoppte die VM vor
  dem nächsten Bootvorgang. Die Messung umfasst nur diesen Setup-Lauf.

## Änderungen auf der Festplatte

Das IDE-Protokoll verzeichnete 12.723 einzelne Sektorschreibvorgänge auf
12.158 verschiedene Sektoren. Der einzige Zugriff mit Schreibbefehl
außerhalb von P1 betraf LBA 0. Nach dem Abschalten waren alle 512 Bytes
des MBR unverändert, einschließlich der 440 leeren Startcode-Bytes und der
Platten-ID `0x52424931`. Die Tabelle zeigt die **verbliebenen Änderungen**
beim Vergleich aller 8.000.000.000 Bytes. Beide FAT-Kopien waren identisch.

| Bereich | Geänderte Sektoren | Geänderte Bytes |
| --- | ---: | ---: |
| P1-Startsektor, LBA 63 | 1 | 436 |
| Erste FAT, LBA 64–65 | 2 | 397 |
| Zweite FAT, LBA 257–258 | 2 | 397 |
| Hauptverzeichnis, LBA 450 | 1 | 147 |
| Datenbereich ab LBA 482 | 11.710 | 5.375.737 |
| Außerhalb von P1 einschließlich MBR, EBRs, P2, P3 und L1–L3 | 0 | 0 |
| **Gesamt** | **11.716** | **5.377.114** |

Die FAT16-Geometrie blieb bei 3.148.677 Sektoren zu 512 Bytes, 64 Sektoren
pro Cluster, einem reservierten Sektor, zwei FATs zu 193 Sektoren, 512
Hauptverzeichniseinträgen und 63 vorangestellten Sektoren. Setup ersetzte
den Startcode, die OEM-Kennung (`RETROBT1` → `MSDOS5.0`), die Bezeichnung
im Startsektor (`NO NAME` → `MS-DOS_6`) und die Seriennummer des Volumes
(`0x5242490E` → `0x5D9B9C0F`). Vollständig lesbar waren `IO.SYS`
(41.055 Bytes), `MSDOS.SYS` (38.186) und `COMMAND.COM` (57.377).
Die Generationen A/B blieben bei 1/2 für RBCFG und 5/4 für RBSTATE.

[SHA-256-Werte der sechs Volumes](InstallerDos622.md#sha-256-measurements)

## Ursache der F5-Sperre in [#150](https://github.com/ixylon88/RetroBoot/pull/150)

Beide Sprachversionen lasen auf jeweils frischen Kopien 29.997 Sektoren
und hielten bei LBA `0x0000003F` mit `WZ_RESTART_VOLUME` an. Es gab keinen
Schreibbefehl. Beide Kopien entsprachen weiterhin vollständig dem Stand
nach Setup. Die damalige FAT16-Prüfung erwartete die mit dem
Start-LBA per XOR verknüpfte Platten-ID, hier `0x5242490E`.

Bei einer künstlichen P1-Testplatte boten beide CDs mit der vorbereiteten
Seriennummer die Bestätigung an. Allein der Austausch der Bytes 39–42
im Partitionsstartsektor gegen den gemessenen Wert löste dieselbe
Sperre in beiden Sprachen aus. Der [Regressionstest](../tools/test_installer_restart.py)
prüft diesen Fall zusätzlich zur Seriennummer null. Beim [früheren Test
mit dem P1-Startprogramm](T12.md#first-installation-using-the-p1-selector)
hatte Setup eine andere Seriennummer vergeben. Eine allgemeine Freigabe
anhand des hier gemessenen Werts wäre daher ungeeignet.

## Unabhängiger Kaltstart

Ausschließlich eine separate Kopie erhielt die 440 Bytes des früheren
P1-Startcodes `dos-p1-mbr.bin`. Ab Byte 440 stimmte der gesamte Inhalt
mit dem gesicherten Stand überein. Beim Kaltstart allein von der
Festplatte meldete `VER` MS-DOS 6.22 und `VOL C:` das Volume `MS-DOS_6`
mit der Nummer `5D9B-9C0F`. `C:\DOS\EDIT.COM` war vorhanden. Nach
`SMARTDRV /C` und dem Ausschalten stimmte die gesamte Kopie weiterhin
mit dem Stand vor dem Start überein. Damit ist der DOS-Start unabhängig
bestätigt. Ein vollständiger T12-Lauf mit drei Systemen steht für diese
Platte noch aus.

## Bestätigter Setup-Neustart von der CD

Die [neue F5-Prüfung](InstallationState.md#changed-dos-volume-serial)
lief auf frischen Kopien des gesicherten Stands nach Setup aus #150,
ohne den früheren P1-Startcode. Beide Sprachversionen zeigten den
Wechsel von `0x5242490E` auf `0x5D9B9C0F`. Beim Abbruch direkt an der
Seriennummernabfrage auf Englisch und nach vollständiger Eingabe der
Platten-ID auf Deutsch blieben die Kopien identisch zum Original.
Beide Durchläufe lasen jeweils 31.135 Sektoren ohne Schreibzugriff.

Auf einer weiteren Kopie führten **J** auf der deutschen CD, die
Platten-ID `0x52424931` und **Enter** zur DOS-Eingabeaufforderung.
Der einzige Schreibvorgang betraf einen Sektor mit 512 Bytes auf L2
bei LBA `0x00AFC3F5`. Der Vergleich aller 8.000.000.000 Bytes bestätigte,
dass sich nur `RBSTATE.B` änderte. Der MBR, P1 einschließlich Startsektor,
beide Konfigurationen und der ursprüngliche Eintrag A5 blieben unverändert.
A5 (v1) und B6 (v3) enthalten dieselbe Installations-ID
`0x0000000200010001`. B6 hält die implizite Revision 1 des alten
Entwurfs fest.

Beim Kaltstart mit **F5** von der englischen CD waren wieder die
Platten-ID und **Enter** erforderlich. Die Seriennummernabfrage entfiel.
Bei beiden Starts meldete `VER` MS-DOS 6.22 und `VOL` das Volume
`MS-DOS_6` mit der Nummer `5D9B-9C0F`. Im Verzeichnis stand
`C:\DOS\EDIT.COM`. Nach `SMARTDRV /C` und Ausschalten war die gesamte
Platte beim zweiten Durchlauf unverändert. Das Protokoll verzeichnete
keinen Schreibzugriff.
