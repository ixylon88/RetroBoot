# MS-DOS 6.22 auf P1 / MS-DOS 6.22 on P1

## Deutsch

`RetroBoot-DOS-P1.zip` enthält eine frische Testplatte und drei Disketten auf Deutsch und Englisch. Die Betriebssysteme kommen von eigenen Installationsmedien.

| Ausgangslage | Erste Auswahl in `dos-p1.img` | Bestätigung |
| --- | --- | --- |
| Frische Testplatte | **D** | **1** bereitet P1 für DOS vor |
| DOS installiert, P2 noch leer | **W** | **2** gibt P2 für Windows 95 frei |
| P2 freigegeben, Windows-Setup noch nicht gestartet | **W** | **1** stellt den DOS-Start wieder her |
| Windows 95 installiert und gesichert | Geprüfte Rettungsdiskette einlegen und **Eingabe** drücken | Auswahl entsprechend der aktiven Partition |

### DOS zuerst auf der frischen Testplatte

1. Eine frische Kopie der mitgelieferten `OSR2-Setupziel.vdi` als **einzige Festplatte** am primären IDE-Master der BIOS-Test-VM anschließen. Der Name bezeichnet den bisherigen Ausgangszustand mit leerem FAT32 auf P2. Ein CD-Laufwerk am sekundären IDE-Master ist möglich.
2. Von `Deutsch/dos-p1.img` starten. **D** wählt die Erstinstallation ohne Windows-Rettungsdiskette. Die Seriennummer `VB52421201-11111111` und den Bereich von P1 prüfen. **Esc** beendet die Auswahl ohne Schreibzugriff.
3. **1** bestätigt die Vorbereitung. RetroBoot prüft ganz P1, legt FAT16 an und schreibt zuletzt den MBR mit dem Startcode für P1. P1 ist dann aktiv, P2, P3 und alle logischen Laufwerke sind verborgen. Die Prüfung kann mehrere Minuten dauern.
4. Bei „P1 ist bereit“ die Diskette auswerfen und vom eigenen MS-DOS-6.22-Medium starten. Das vorhandene **C:** ist P1. Bei einer Aufforderung zur Neupartitionierung das Setup abbrechen. Das Standardverzeichnis ist `C:\DOS`.
5. Nach Abschluss alle Startmedien entfernen und von Festplatte starten. Am Prompt `C:\>` prüft `VER` die DOS-Version.

Nach einer Unterbrechung **der Vorbereitung** kann dieselbe Diskette mit **D**, **1** erneut starten. Nur erkannte Zwischenstände werden fortgesetzt. Sobald das DOS-Setup Dateien angelegt hat, bleibt die Erstvorbereitung gesperrt.

### Windows 95 nach DOS

1. Nach dem erfolgreichen DOS-Kaltstart die VM ausschalten und einen Sicherungspunkt anlegen. **Die Platte mit der DOS-Installation bleibt als einzige Festplatte angeschlossen.** Die gleichnamige VDI im ZIP ist eine leere Ausgangskopie.
2. Von `Deutsch/dos-p1.img` starten und **W** drücken. RetroBoot prüft die DOS-Systemdateien auf P1 und das leere FAT32-Dateisystem auf P2. **Esc** bricht ab. **2** schaltet ausschließlich den MBR um. P2 ist jetzt aktiv, P1 bleibt verborgen.
3. Optional von `Deutsch/zieltest.img` starten und `RB SETUP TARGET PASS` prüfen. Danach von einer **beschreibbaren Kopie** der `Deutsch/startfreigabe.img` starten. **H**, dann **2** speichert die Freigabe auf der Diskette. Bei `RB MEDIA HANDOFF ARMED` die VM ausschalten.
4. Von einer eigenen FAT32-fähigen OSR2-Diskette mit `HIMEM.SYS` und CD-Treiber starten. `VOL C:` muss **5272-42F5** melden und `DIR C:\` ein leeres Stammverzeichnis zeigen. Bei abweichendem Ergebnis anhalten. Auf der CD das Setup starten, bei Laufwerk D: etwa mit `D:\WIN95\SETUP.EXE`. Die Startdiskette vor dem ersten Festplattenstart entfernen.

**Rückkehr zu DOS vor dem Setup** ist mit `dos-p1.img`, **W**, **1** möglich. Eine unterbrochene Umschaltung lässt sich nur in der begonnenen Richtung abschließen. Bei veränderten P2-Metadaten sperrt RetroBoot diesen Weg. Nach erfolgreichem Windows-Kaltstart zuerst die [Startreferenz](https://github.com/ixylon88/RetroBoot/blob/historical/docs/InstalledBoot.md) und die passende [MBR-Rettungsdiskette](https://github.com/ixylon88/RetroBoot/blob/historical/docs/InstalledMbrRescue.md) erstellen und prüfen.

**QEMU 10.0.13** meldete beim ersten Festplattenstart von Windows 95 B einen Windows-Schutzfehler beim Initialisieren von `IOS`. Mit `-icount shift=3,align=off,sleep=on` und der Startmenüwahl **1. Normal** setzte Windows die Hardware-Erkennung fort. Dafür war kein Patch der Windows-Dateien erforderlich.

### Windows 95 bereits auf P2

Voraussetzung ist die geprüfte OSR2-Platte mit Windows 95 auf P2 und wiederhergestelltem Original-MBR. Die bereits verwendete MBR-Rettungsdiskette gehört zu genau dieser Installation. Ein VirtualBox-Sicherungspunkt vor dem ersten DOS-Setup bewahrt auch den Inhalt von P1.

1. Die VM mit `Deutsch/dos-p1.img` starten. Bei der ersten Aufforderung zur geprüften `mbr-rettung.img` wechseln und die Eingabetaste drücken. Die Rettungsdiskette bleibt bis zur Abschlussmeldung eingelegt.
2. Mit **D** MS-DOS wählen und mit **1** bestätigen. RetroBoot prüft P1 vollständig. Der bekannte Prüfmarker aus der Setup-Platte darf vorhanden sein. Andere Daten stoppen die Vorbereitung. Nach Erfolg erscheint „P1 ist bereit“.
3. Die eigene erste MS-DOS-6.22-Setupdiskette einlegen und die VM neu starten. Installationsziel ist das vorhandene Laufwerk **C:** auf P1. Bei einer Aufforderung zur Neupartitionierung das Setup abbrechen. Die weiteren Originaldisketten nach Aufforderung wechseln.
4. Nach der Installation die Diskette auswerfen und von der Festplatte starten. Am DOS-Prompt mit `VER` die Version prüfen.
5. Für Windows erneut mit `dos-p1.img` starten, zur geprüften Rettungsdiskette wechseln und die Eingabetaste drücken. **W**, dann **2** stellt den ursprünglichen Windows-Start auf P2 wieder her. Diskette auswerfen und neu starten. Für einen späteren Wechsel zu DOS dieselben Disketten mit **D**, dann **1** verwenden. Bei erkanntem DOS prüft RetroBoot die Systemdateien und schaltet nur den MBR um.

Die Auswahl über die Diskette gilt bis zum nächsten Wechsel. Der Rückweg zu Windows steht auch bei abgebrochenem DOS-Setup zur Verfügung. Die Windows-Rettungsdiskette allein erwartet die Windows-Partitionssicht.

## English

`RetroBoot-DOS-P1.zip` contains a fresh test disk and three floppies in German and English. The operating systems require separate installation media.

| Starting point | First choice on `dos-p1.img` | Confirmation |
| --- | --- | --- |
| Fresh test disk | **D** | **1** prepares P1 for DOS |
| DOS installed, P2 still empty | **W** | **2** releases P2 for Windows 95 |
| P2 released, Windows Setup has not started | **W** | **1** restores DOS startup |
| Windows 95 installed and backed up | Insert the verified rescue floppy and press **Enter** | Options depend on the active partition |

### DOS first on the fresh test disk

1. Attach a fresh copy of the included `OSR2-Setupziel.vdi` as the **only hard disk** on the primary IDE master of the BIOS test VM. The filename refers to the initial empty FAT32 volume on P2. An optical drive can remain on the secondary IDE master.
2. Boot `English/dos-p1.img`. Press **D** for a first installation without a Windows rescue floppy. Check the serial `VB52421201-11111111` and P1 extent. **Esc** cancels without writing.
3. Confirm with **1**. RetroBoot scans all of P1, prepares FAT16, then writes the MBR with P1 boot code. Only P1 is active. P2, P3 and all logical drives stay hidden. The scan can take several minutes.
4. At “P1 is ready”, eject the floppy and boot the original MS-DOS 6.22 installation medium. The existing **C:** is P1. Stop if Setup requests repartitioning. The default installation directory is `C:\DOS`.
5. Remove all boot media after Setup. Boot the hard disk and run `VER` at the `C:\>` prompt.

After an interruption **during preparation**, boot the same floppy and repeat **D**, **1**. Only recognised intermediate states can resume. Preparation stops if DOS Setup has already written files.

### Windows 95 after DOS

1. After a successful DOS cold boot, power off and take a snapshot. **Keep the disk with the installed DOS system attached as the only hard disk.** The identically named VDI in the ZIP is a fresh copy.
2. Boot `English/dos-p1.img` and press **W**. RetroBoot checks the installed DOS system files on P1 and the empty FAT32 volume on P2. **Esc** cancels. **2** changes the MBR only. P2 becomes active and P1 stays hidden during Setup.
3. Optionally boot `English/zieltest.img` and check for `RB SETUP TARGET PASS`. Boot a **writable copy** of `English/startfreigabe.img`. Press **H**, then **2** to store the handoff on the floppy. Power off at `RB MEDIA HANDOFF ARMED`.
4. Boot a separate FAT32-capable OSR2 startup floppy with `HIMEM.SYS` and a CD driver. Check that `VOL C:` reports **5272-42F5** and `DIR C:\` shows an empty root. Stop on any mismatch. Run Setup from the CD, for example `D:\WIN95\SETUP.EXE` if the CD is D:. Remove the startup floppy before the first hard disk restart.

**To return to DOS before Setup**, boot `dos-p1.img` and press **W**, **1**. An interrupted switch can only finish in its original direction. Changes to the checked P2 metadata block this route. After a successful Windows cold boot, create and verify the [boot reference](https://github.com/ixylon88/RetroBoot/blob/historical/docs/InstalledBoot.md) and matching [MBR rescue floppy](https://github.com/ixylon88/RetroBoot/blob/historical/docs/InstalledMbrRescue.md).

**QEMU 10.0.13** showed a Windows protection error while initialising `IOS` on the first Windows 95 B hard disk boot. With `-icount shift=3,align=off,sleep=on` and **1. Normal** in the startup menu, Windows resumed hardware detection without a patch to the Windows files.

### Windows 95 already installed on P2

The starting point is the enrolled disk with Windows 95 OSR2 on P2, its original MBR restored, and its previously verified MBR rescue floppy. A VirtualBox snapshot before DOS Setup preserves P1 as well.

1. Boot `English/dos-p1.img`, change to the verified `mbr-rettung.img` at the prompt and press Enter. Leave that rescue floppy inserted through the final message.
2. Choose **D**, then **1**. RetroBoot scans all of P1 before preparing FAT16. Only the known test marker or a verified prefix of the preparation is accepted. Wait for “P1 is ready”.
3. Boot the first original MS-DOS 6.22 Setup disk. Install on the existing **C:** drive (P1). Stop if Setup requests repartitioning. Change the remaining original media as prompted.
4. Eject the floppy, boot the hard disk and check the version with `VER` at the DOS prompt.
5. To return to Windows, boot the selector, insert the verified rescue floppy, press Enter, then **W** and **2**. Eject the floppy and reboot. The same selector can reactivate installed DOS with **D**, then **1**, after validating the system files.

The selected native disk startup persists across reboots. Windows restoration also works after an incomplete DOS installation. Direct boot from the older Windows rescue floppy requires the Windows partition view.

## On-disk changes and automated checks

All workflows check disk identity, geometry and isolation. Before the first installation the selector checks the reference MBR, all three EBRs and the empty FAT32 metadata on P2. With Windows installed it verifies the saved MBR, EBRs and existing P2 boot reference against the rescue floppy.

A new preparation checks every P1 sector. It writes up to four sectors on P1 in order (first FAT header at LBA 64, cleared test marker at 72, second FAT header at 257, boot sector at 63). The MBR at LBA 0 comes last. Each write uses a fixed destination, ATA flush and independent BIOS/ATA readback. The disk signature, partition extents and EBRs remain intact.

MS-DOS Setup can replace the P1 boot sector while leaving the MBR untouched. On the fresh disk the selector therefore replaces the inert bootstrap with a 440-byte P1 loader. It checks the primary selection, P1 start address, boot signature and BPB hidden-sector count, and refuses the empty format stub. It uses the existing BIOS reader with EDD and CHS support. With Windows already installed, the selector keeps its original bootstrap. Restoring Windows copies the saved 512-byte MBR from the external backup.

Between installations, **W** checks the P1 boot sector, FAT chains and file contents of `IO.SYS`, `MSDOS.SYS` and `COMMAND.COM` twice, comparing the results across confirmation. The selector also rechecks the live MBR, EBRs and P2 metadata including both FATs and the root cluster. Releasing P2 restores the original setup MBR, including its inert bootstrap. The next boot therefore requires external media. Returning to P1 restores the DOS bootstrap. Neither operation formats a volume.

`make dos-p1-test` boots the packaged floppies against disposable images, checks the exact write trace and exercises interrupted preparation and refusal cases. FreeDOS probes check the volume serial for C: in each view. The tests boot a FreeDOS fixture from P1, release P2, exercise the setup handoff and cold-boot P1 again after restoring all 512 original MBR bytes.
