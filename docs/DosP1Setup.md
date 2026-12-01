# MS-DOS 6.22 auf P1 / MS-DOS 6.22 on P1

## Deutsch

Voraussetzung ist die geprüfte OSR2-Platte mit Windows 95 auf P2 und wiederhergestelltem Original-MBR. Die bereits verwendete MBR-Rettungsdiskette gehört zu genau dieser Installation. Ein VirtualBox-Sicherungspunkt vor dem ersten DOS-Setup bewahrt auch den Inhalt von P1.

1. Die VM mit `Deutsch/dos-p1.img` starten. Bei der ersten Aufforderung zur geprüften `mbr-rettung.img` wechseln und die Eingabetaste drücken. Die Rettungsdiskette bleibt bis zur Abschlussmeldung eingelegt.
2. Mit **D** MS-DOS wählen und mit **1** bestätigen. RetroBoot prüft P1 vollständig. Der bekannte Prüfmarker aus der Setup-Platte darf vorhanden sein. Andere Daten stoppen die Vorbereitung. Nach Erfolg erscheint „P1 ist bereit“.
3. Die eigene erste MS-DOS-6.22-Setupdiskette einlegen und die VM neu starten. Installationsziel ist das vorhandene Laufwerk **C:** auf P1. Bei einer Aufforderung zur Neupartitionierung das Setup abbrechen. Die weiteren Originaldisketten nach Aufforderung wechseln.
4. Nach der Installation die Diskette auswerfen und von der Festplatte starten. Am DOS-Prompt mit `VER` die Version prüfen.
5. Für Windows erneut mit `dos-p1.img` starten, zur geprüften Rettungsdiskette wechseln und die Eingabetaste drücken. **W**, dann **2** stellt den ursprünglichen Windows-Start auf P2 wieder her. Diskette auswerfen und neu starten. Für einen späteren Wechsel zu DOS dieselben Disketten mit **D**, dann **1** verwenden. Bei erkanntem DOS prüft RetroBoot die Systemdateien und schaltet nur den MBR um.

Die Auswahl über die Diskette gilt bis zum nächsten Wechsel. Der Rückweg zu Windows steht auch bei abgebrochenem DOS-Setup zur Verfügung. Die Windows-Rettungsdiskette allein erwartet die Windows-Partitionssicht. Das Paket enthält die beiden Sprachfassungen von RetroBoot. Die Betriebssysteme kommen von separaten Originalmedien.

## English

The starting point is the enrolled disk with Windows 95 OSR2 on P2, its original MBR restored, and its previously verified MBR rescue floppy. A VirtualBox snapshot before DOS Setup preserves P1 as well.

1. Boot `English/dos-p1.img`, change to the verified `mbr-rettung.img` at the prompt and press Enter. Leave that rescue floppy inserted through the final message.
2. Choose **D**, then **1**. RetroBoot scans all of P1 before preparing FAT16. Only the known test marker or a verified prefix of the preparation is accepted. Wait for “P1 is ready”.
3. Boot the first original MS-DOS 6.22 Setup disk. Install on the existing **C:** drive (P1). Stop if Setup requests repartitioning. Change the remaining original media as prompted.
4. Eject the floppy, boot the hard disk and check the version with `VER` at the DOS prompt.
5. To return to Windows, boot the selector, insert the verified rescue floppy, press Enter, then **W** and **2**. Eject the floppy and reboot. The same selector can reactivate installed DOS with **D**, then **1**, after validating the system files.

The selected native disk startup persists across reboots. Windows restoration also works after an incomplete DOS installation. Direct boot from the older Windows rescue floppy requires the Windows partition view.

## On-disk changes and automated checks

The selector accepts only the enrolled disk and verifies its saved MBR, EBRs and existing P2 boot reference. A new preparation checks every P1 sector. It writes up to four sectors on P1 (first FAT header, cleared test marker, second FAT header, boot sector). The MBR is published last and selects P1 while hiding P2. Each write uses a fixed destination, ATA flush and independent BIOS/ATA readback. Restoring Windows writes the original 512-byte MBR from the external backup. It preserves the contents of both volumes.

`make dos-p1-test` boots the packaged floppies against disposable images, checks the write trace, boots real FreeDOS test kernels on both primaries and queries the volume serial for C:. Original MS-DOS 6.22 Setup and Windows 95 require separate licensed media.
