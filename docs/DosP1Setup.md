# MS-DOS 6.22 auf P1 / MS-DOS 6.22 on P1

## Deutsch

`RetroBoot-DOS-P1.zip` enthält eine leere Testplatte und die Diskette `dos-p1.img` auf Deutsch und Englisch. Die erste Auswahl hängt davon ab, ob Windows 95 bereits auf P2 installiert ist. Die Betriebssysteme kommen von eigenen Installationsmedien.

### DOS zuerst auf der frischen Testplatte

1. Eine frische Kopie der mitgelieferten `OSR2-Setupziel.vdi` als **einzige Festplatte** am primären IDE-Master der BIOS-Test-VM anschließen. Der Name bezeichnet den bisherigen Ausgangszustand mit leerem FAT32 auf P2. Ein CD-Laufwerk am sekundären IDE-Master ist möglich.
2. Von `Deutsch/dos-p1.img` starten. **D** wählt die Erstinstallation ohne Windows-Rettungsdiskette. Die Seriennummer `VB52421201-11111111` und den Bereich von P1 prüfen. **Esc** beendet die Auswahl ohne Schreibzugriff.
3. **1** bestätigt die Vorbereitung. RetroBoot prüft ganz P1, legt FAT16 an und schreibt zuletzt den MBR mit dem Startcode für P1. P1 ist dann aktiv, P2, P3 und alle logischen Laufwerke sind verborgen. Die Prüfung kann mehrere Minuten dauern.
4. Bei „P1 ist bereit“ die Diskette auswerfen und vom eigenen MS-DOS-6.22-Medium starten. Das vorhandene **C:** ist P1. Bei einer Aufforderung zur Neupartitionierung das Setup abbrechen. Das Standardverzeichnis ist `C:\DOS`.
5. Nach Abschluss alle Startmedien entfernen und von Festplatte starten. Am Prompt `C:\>` prüft `VER` die DOS-Version.

Nach einer Unterbrechung **der Vorbereitung** kann dieselbe Diskette mit **D**, **1** erneut starten. Nur erkannte Zwischenstände werden fortgesetzt. Sobald das DOS-Setup Dateien angelegt hat, bleibt die Erstvorbereitung gesperrt. Der Startcode auf der Testplatte lädt nur P1. Die spätere Freigabe von P2 für ein neues Windows-Setup ist ein eigener Schritt.

### Windows 95 bereits auf P2

Voraussetzung ist die geprüfte OSR2-Platte mit Windows 95 auf P2 und wiederhergestelltem Original-MBR. Die bereits verwendete MBR-Rettungsdiskette gehört zu genau dieser Installation. Ein VirtualBox-Sicherungspunkt vor dem ersten DOS-Setup bewahrt auch den Inhalt von P1.

1. Die VM mit `Deutsch/dos-p1.img` starten. Bei der ersten Aufforderung zur geprüften `mbr-rettung.img` wechseln und die Eingabetaste drücken. Die Rettungsdiskette bleibt bis zur Abschlussmeldung eingelegt.
2. Mit **D** MS-DOS wählen und mit **1** bestätigen. RetroBoot prüft P1 vollständig. Der bekannte Prüfmarker aus der Setup-Platte darf vorhanden sein. Andere Daten stoppen die Vorbereitung. Nach Erfolg erscheint „P1 ist bereit“.
3. Die eigene erste MS-DOS-6.22-Setupdiskette einlegen und die VM neu starten. Installationsziel ist das vorhandene Laufwerk **C:** auf P1. Bei einer Aufforderung zur Neupartitionierung das Setup abbrechen. Die weiteren Originaldisketten nach Aufforderung wechseln.
4. Nach der Installation die Diskette auswerfen und von der Festplatte starten. Am DOS-Prompt mit `VER` die Version prüfen.
5. Für Windows erneut mit `dos-p1.img` starten, zur geprüften Rettungsdiskette wechseln und die Eingabetaste drücken. **W**, dann **2** stellt den ursprünglichen Windows-Start auf P2 wieder her. Diskette auswerfen und neu starten. Für einen späteren Wechsel zu DOS dieselben Disketten mit **D**, dann **1** verwenden. Bei erkanntem DOS prüft RetroBoot die Systemdateien und schaltet nur den MBR um.

Die Auswahl über die Diskette gilt bis zum nächsten Wechsel. Der Rückweg zu Windows steht auch bei abgebrochenem DOS-Setup zur Verfügung. Die Windows-Rettungsdiskette allein erwartet die Windows-Partitionssicht.

## English

`RetroBoot-DOS-P1.zip` contains a fresh test disk and German and English versions of `dos-p1.img`. The first choice depends on whether Windows 95 is already installed on P2. The operating systems require separate installation media.

### DOS first on the fresh test disk

1. Attach a fresh copy of the included `OSR2-Setupziel.vdi` as the **only hard disk** on the primary IDE master of the BIOS test VM. The filename refers to the initial empty FAT32 volume on P2. An optical drive can remain on the secondary IDE master.
2. Boot `English/dos-p1.img`. Press **D** for a first installation without a Windows rescue floppy. Check the serial `VB52421201-11111111` and P1 extent. **Esc** cancels without writing.
3. Confirm with **1**. RetroBoot scans all of P1, prepares FAT16, then writes the MBR with P1 boot code. Only P1 is active. P2, P3 and all logical drives stay hidden. The scan can take several minutes.
4. At “P1 is ready”, eject the floppy and boot the original MS-DOS 6.22 installation medium. The existing **C:** is P1. Stop if Setup requests repartitioning. The default installation directory is `C:\DOS`.
5. Remove all boot media after Setup. Boot the hard disk and run `VER` at the `C:\>` prompt.

After an interruption **during preparation**, boot the same floppy and repeat **D**, **1**. Only recognised intermediate states can resume. Preparation stops if DOS Setup has already written files. This bootstrap starts P1 only. Releasing P2 for a new Windows installation is a separate step.

### Windows 95 already installed on P2

The starting point is the enrolled disk with Windows 95 OSR2 on P2, its original MBR restored, and its previously verified MBR rescue floppy. A VirtualBox snapshot before DOS Setup preserves P1 as well.

1. Boot `English/dos-p1.img`, change to the verified `mbr-rettung.img` at the prompt and press Enter. Leave that rescue floppy inserted through the final message.
2. Choose **D**, then **1**. RetroBoot scans all of P1 before preparing FAT16. Only the known test marker or a verified prefix of the preparation is accepted. Wait for “P1 is ready”.
3. Boot the first original MS-DOS 6.22 Setup disk. Install on the existing **C:** drive (P1). Stop if Setup requests repartitioning. Change the remaining original media as prompted.
4. Eject the floppy, boot the hard disk and check the version with `VER` at the DOS prompt.
5. To return to Windows, boot the selector, insert the verified rescue floppy, press Enter, then **W** and **2**. Eject the floppy and reboot. The same selector can reactivate installed DOS with **D**, then **1**, after validating the system files.

The selected native disk startup persists across reboots. Windows restoration also works after an incomplete DOS installation. Direct boot from the older Windows rescue floppy requires the Windows partition view.

## On-disk changes and automated checks

Both workflows check disk identity, geometry and isolation. Before the first installation the selector checks the reference MBR, all three EBRs and the empty FAT32 metadata on P2. With Windows installed it verifies the saved MBR, EBRs and existing P2 boot reference against the rescue floppy.

A new preparation checks every P1 sector. It writes up to four sectors on P1 in order (first FAT header at LBA 64, cleared test marker at 72, second FAT header at 257, boot sector at 63). The MBR at LBA 0 comes last. Each write uses a fixed destination, ATA flush and independent BIOS/ATA readback. The disk signature, partition extents and EBRs remain intact.

MS-DOS Setup can replace the P1 boot sector while leaving the MBR untouched. On the fresh disk the selector therefore replaces the inert bootstrap with a 440-byte P1 loader. It checks the primary selection, P1 start address, boot signature and BPB hidden-sector count, and refuses the empty format stub. It uses the existing BIOS reader with EDD and CHS support. With Windows already installed, the selector keeps its original bootstrap. Restoring Windows copies the saved 512-byte MBR from the external backup.

`make dos-p1-test` boots the packaged floppies against disposable images, checks the exact write trace and exercises interrupted preparation and refusal cases. A FreeDOS probe checks the volume serial for C:. The cold-boot test installs a FreeDOS fixture into P1 and boots it with the MBR that the selector actually wrote.
