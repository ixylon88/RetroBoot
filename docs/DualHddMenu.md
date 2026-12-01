# Festplattenmenü / Hard-disk menu

## Deutsch

Das Menü startet das vorhandene MS-DOS 6.22 auf P1 oder Windows 95 OSR2 auf P2. Voraussetzungen sind die bereits geprüften Installationen auf derselben RetroBoot-Referenzplatte und die zugehörige, zuvor verwendete MBR-Rettungsdiskette.

1. Die VM mit `Deutsch/festplattenmenue.img` starten. Auf Aufforderung die geprüfte `mbr-rettung.img` einlegen und die Eingabetaste drücken. Sie bleibt bis zum Abschluss eingelegt.
2. **I**, dann **2** installiert das Menü auf L2. Nach „Menü eingebaut“ die Diskette auswerfen und von Festplatte starten.
3. **D** startet DOS, **W** startet Windows. Die Eingabetaste startet das zuletzt gewählte System. Das Menü erscheint bei jedem Festplattenstart. **Esc** beendet die Auswahl ohne Schreibzugriff.
4. Für den Ausbau erneut die Einbaudiskette starten und zur geprüften Rettungsdiskette wechseln. Nach der Eingabetaste stellt **R**, dann **2** den ursprünglichen Windows-Start auf P2 wieder her. Diskette auswerfen und neu starten. DOS auf P1 bleibt installiert.

## English

The installed menu boots the existing MS-DOS 6.22 system on P1 or Windows 95 OSR2 on P2. It requires the enrolled reference disk, both verified installations and the MBR rescue floppy previously used with that disk.

1. Boot `English/festplattenmenue.img`. At the prompt, insert the verified `mbr-rettung.img` and press Enter. Leave it inserted until installation finishes.
2. Press **I**, then **2** to install the menu on L2. Eject the floppy when “Menu installed” appears and boot the hard disk.
3. Press **D** for DOS, **W** for Windows or **Enter** for the last selection. The menu returns on every hard-disk boot. **Esc** exits without writing.
4. To remove the menu, boot the installer again, change to the verified rescue and press Enter. **R**, then **2** restores the original Windows MBR. Eject the floppy and reboot. The DOS installation on P1 is preserved.

## Disk format and recovery

The menu keeps both operating-system volumes intact. On a change of system, it modifies only the active and visible type fields for P1 and P2 in sector zero. Each choice verifies the disk, the complete enrolled MBR/EBR map and the selected system’s boot reference. DOS validation covers its P1 boot sector and all three system files. Windows validation uses the original P2 rescue reference. Either healthy system can boot if the other system’s files are damaged. Selecting the same system takes no disk write.

The independent external backup supplies the original Windows MBR and P2 reference. Both a blank L2 and either language of the earlier P2 menu are supported. The new RBSTG2.BIN occupies a separate cluster chain. An existing P2-only stage stays in place as RBP2ONLY.BIN. RBP2SAVE.BIN adds a sector for the P1 reference. Installation checks the entire L2 volume, verifies every staged sector and publishes the MBR last. If replacing an active older menu, installation first restores native startup for the current system. An interrupted installation can resume from its verified prefix. External removal works even with damaged L2 files or an unusable P1. It restores all 512 bytes of the saved Windows MBR and keeps the L2 files available for reinstallation.

The package contains RetroBoot software. `make dual-hdd-menu-test` tests cold boots, drive letters, switches, upgrades and recovery using disposable FreeDOS fixtures.
