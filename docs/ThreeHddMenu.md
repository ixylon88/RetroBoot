# Festplattenmenü für DOS, Windows 95 und Windows 98

Voraussetzung ist die RetroBoot-Referenz-VDI als einzige Festplatte am primären IDE-Master. MS-DOS 6.22 liegt auf P1, Windows 95 OSR2 auf P2. Windows 98 SE ist auf P3 installiert und startet bereits direkt von Festplatte. Ein VirtualBox-Sicherungspunkt bei ausgeschalteter VM kann diesen funktionierenden Stand vor dem ersten Menütest festhalten.

1. Von `Deutsch/dreiermenue.img` starten. Auf Aufforderung zur **bereits benutzten MBR-Rettungsdiskette dieser VDI** (`mbr-rettung.img`) wechseln und **Eingabe** drücken.
2. **I** wählt den Einbau. **3** bestätigt die Sicherung des aktuellen Windows-98-MBR und den Einbau des Menüs. Auf `RB THREE MENU READY` warten, die Diskette auswerfen und von Festplatte starten.
3. Beim ersten Start wählt **Eingabe** Windows 98. Nach jedem Test das gestartete System regulär herunterfahren und erneut von Festplatte starten. **D** startet MS-DOS auf P1, **W** Windows 95 auf P2 und **8** Windows 98 auf P3. **Eingabe** übernimmt anschließend die letzte Auswahl. **Esc** beendet das Menü vor der Auswahl.

**Rückweg zum Windows-98-Direktstart.** Wieder von `dreiermenue.img` starten, zur benutzten Rettungsdiskette wechseln, **Eingabe**, **R**, dann **3** drücken. Nach `RB THREE MENU NATIVE` die Diskette auswerfen. Der gespeicherte Windows-98-MBR wird bytegenau wiederhergestellt. Die Menüdateien auf L2 bleiben für einen späteren Einbau verfügbar.

Bei `RB THREE MENU BLOCKED` oder `RB HDD MENU BLOCKED` geben die vorhergehende Meldung und gegebenenfalls die LBA den Grund an. Nach einer Unterbrechung vor der Umschaltung startet die Festplatte weiterhin Windows 98. Ein erneuter bestätigter Einbau mit derselben Einbaudiskette kann bereits vollständig geschriebene Sektoren übernehmen.

## English

1. Start with the reference VDI on the primary IDE master, with a working native Windows 98 SE boot on P3. Boot `English/dreiermenue.img`. At the prompt, insert the existing, previously enrolled `mbr-rettung.img` for that VDI and press **Enter**.
2. Press **I**, then **3**. After `RB THREE MENU READY`, eject the floppy and boot the HDD. **D** selects MS-DOS 6.22, **W** selects Windows 95 OSR2, and **8** selects Windows 98 SE. **Enter** starts the last selected system. On the first boot, the default is Windows 98.
3. For native Windows 98 boot, start the same install floppy and insert the matching rescue at the prompt. **Enter**, **R**, then **3** restores the exact pre-installation MBR. After `RB THREE MENU NATIVE`, eject the floppy and restart.

## Disk format and verification

The two original system references and the DOS/95 stage stay on L2. The FAT16 directory lists the previous stage as `RBDUAL.BIN`. The new `RBSTG2.BIN` occupies a separate chain starting at cluster 64. `RB98SAVE.BIN` at cluster 63 holds the native P3 MBR and a record bound to its CRC, the P2 rescue, the complete partition map and the measured P3 loader. Checks use the installed FAT32 BPB, mirrored chains for the root and the three DOS system files, and a fingerprint of the boot region and the complete IO.SYS. The installed Windows edition is checked separately on the desktop.

The installer compares the external rescue, the on-disk references and the staged sectors before publishing the MBR. Only the reserved L2 sectors and LBA 0 are writable. The HDD menu can write only LBA 0. Each boot checks the selected OS, marks its primary active and visible, hides the other two, and transfers control to the selected VBR. A damaged OS volume can be diagnosed independently of the others. The regression test uses bootable FreeDOS fixtures on all three partitions. The separate T12 follow-up in QEMU reached the installed DOS prompt and both Windows desktops, then checked the drive letters with `RBVIEW` in each system.
