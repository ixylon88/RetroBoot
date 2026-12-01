# Windows 98 SE – P3 für die Installation vorbereiten

## VirtualBox

Ausgangspunkt ist die Referenz-VDI mit dem bereits getesteten Festplattenmenü für MS-DOS 6.22 auf P1 und Windows 95 OSR2 auf P2. P3 enthält ab Werk einen RetroBoot-Testsektor. Dieser Schritt legt dort ein leeres FAT32-Dateisystem an. P3 bleibt verborgen. Der Start des Windows-98-Setups folgt in einem späteren Schritt.

1. VM ausschalten. Nur die bisherige Ziel-VDI als Festplatte anschließen (primärer IDE-Master). Ein Sicherungspunkt bewahrt den getesteten Dualboot-Zustand.
2. Von `Deutsch/win98-p3.img` starten. Auf Aufforderung die **bereits benutzte** `mbr-rettung.img` dieser VDI einlegen und **Eingabe** drücken. Die Rettungsdiskette bleibt bis zum Ende eingelegt.
3. **F**, dann **3** bereitet P3 vor. RetroBoot prüft die gesamte Partition und zeigt den Fortschritt an. Bei Erfolg erscheint **`RB WIN98 P3 FAT32 READY`**.
4. Diskette auswerfen und von der Festplatte neu starten. Es erscheint wieder das DOS/Windows-95-Menü. Im Fall von `RB WIN98 P3 BLOCKED` zeigen die Zeilen darüber den Grund und gegebenenfalls die betroffene Sektoradresse.

**Rückweg.** Solange P3 leer ist, stellt derselbe Ablauf mit **R**, dann **3** den ausgelieferten P3-Testsektor und die ursprünglichen Daten aller acht betroffenen Sektoren wieder her. Erfolgsmeldung **`RB WIN98 P3 RESTORED`**. Nach einem Abbruch zwischen zwei Sektorschreibvorgängen kann die Vorbereitung oder der Rückweg fortgesetzt werden.

## English

The target is the enrolled VirtualBox reference disk with the working DOS/Windows 95 HDD menu. This floppy prepares the hidden third primary partition for a later Windows 98 SE installation.

1. With the VM powered off, attach only the tested HDD as primary IDE master. A snapshot preserves the dual-boot installation.
2. Boot `English/win98-p3.img`. At the prompt insert the previously verified `mbr-rettung.img` for this disk, press **Enter** and leave it in drive A.
3. **F**, then **3** checks all of P3 and prepares an empty FAT32 volume. Wait for **`RB WIN98 P3 FAT32 READY`**. Eject the floppy and reboot to the DOS/Windows 95 menu.
4. While the volume is empty, **R**, then **3** reverses the preparation. A successful restore ends with **`RB WIN98 P3 RESTORED`**.

The floppy checks the external MBR backup, the enrolled partition map, the menu's MBR boot code and both OS boot references. It accepts the exact original P3 header and the completed prefixes of its own eight FAT32 sectors. It reads every other P3 sector and stops on unexpected data. Both the formatter and rollback use the same eight fixed ATA write addresses, all inside P3. Each write is flushed and read back, and the primary volume boot record is published last during preparation. The volume serial is `5222-5EB9`.

`make win98-p3-test` builds both language editions and checks the packaged floppies in QEMU, including interruption, rollback and subsequent HDD boots.
