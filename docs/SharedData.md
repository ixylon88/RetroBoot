# Gemeinsame Datenlaufwerke vorbereiten

Die Startdiskette ist für die Referenz-VDI mit dem funktionierenden Dreiermenü für MS-DOS 6.22, Windows 95 OSR2 und Windows 98 SE bestimmt. Sie legt auf L1 ein leeres FAT16-Dateisystem und auf L3 ein leeres FAT32-Dateisystem an. Beide Datenlaufwerke sind während dieser Vorbereitung verborgen. Ihre Freigabe in den einzelnen Systemen folgt in einem eigenen Schritt.

## VirtualBox

1. Das laufende System regulär herunterfahren. Die bisherige VDI als einzige Festplatte am primären IDE-Master verwenden.
2. Von `Deutsch/datenlaufwerke.img` starten. Bei der Aufforderung die **bereits benutzte `mbr-rettung.img` dieser VDI** einlegen und **Eingabe** drücken. Die Rettungsdiskette bis zum Ende im Laufwerk lassen.
3. **F**, dann **Eingabe** wählen. Die Prüfung läuft erst für L1, dann für L3 bis jeweils 100 %. Sie kann einige Minuten dauern. Erst danach beginnt das Schreiben.
4. Bei Erfolg erscheinen `RB SHARED DATA READY` und `RB SHARED DATA END`. Die Diskette auswerfen und von Festplatte starten. Das Dreiermenü erscheint wieder. In diesem Schritt erhalten L1 und L3 noch keine Laufwerksbuchstaben.
5. Bei `RB SHARED DATA BLOCKED` die Begründung und gegebenenfalls die angezeigte LBA festhalten. Bei einer Unterbrechung zwischen abgeschlossenen Sektorschreibvorgängen kann derselbe Ablauf fortgesetzt werden.

## English

The existing three-system HDD menu and the previously used external MBR rescue floppy for this reference disk are required. Boot `English/datenlaufwerke.img` with the reference VDI as the only hard disk, on the primary IDE master. At the prompt, insert the used `mbr-rettung.img` and press **Enter**. Leave it in drive A. Press **F**, then **Enter**. Progress is shown separately for L1 and L3. At `RB SHARED DATA READY` and `RB SHARED DATA END`, eject the floppy and boot the HDD menu. If preparation stops, record the reason and LBA above `RB SHARED DATA BLOCKED`.

The formatter verifies the three enrolled system boot references, partition tables and external MBR backup. It checks both complete data extents before writing. A nonzero byte outside the expected metadata blocks preparation. The metadata must be zero or an exact completed prefix of this formatter's writes. The ATA writer can address three sectors on L1 and eight on L3. Each write is flushed and read back. The primary volume boot sector for each filesystem is written last. A second successful run on empty, prepared volumes issues zero writes.

`make shared-data-test` builds both language editions and boots the packaged images under QEMU. Drive-letter and shared-file access under the three original operating systems follow after the shared volumes are enabled.
