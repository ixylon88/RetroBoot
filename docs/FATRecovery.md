# RetroBoot · Stage 2 FAT recovery

## English

A cold HDD boot that stops at `RB FAT COPIES ERROR` can result from a damaged link in the cluster chain of `RBSTG2.BIN`. This recovery floppy supports the installed three-system shared menu on the 8 GB reference disk. Its management volume L2 uses FAT16.

1. With the VM powered off, attach the installed disk as the only hard disk at the primary IDE master. Boot `fat-repair.img` in the language of the installed shared menu.
2. At the prompt, insert the `mbr-rettung.img` previously enrolled on this installation and press **Enter**. Both floppies can be write-protected.
3. Check the serial, BIOS drive, disk ID, capacity and backup comparison. Verify the active partition, L2 range, source FAT, destination FAT and target LBA. **Y** on the English floppy or **J** on the German floppy confirms copying one 512-byte sector. **Esc** exits.
4. After `RB FAT REPAIR PASS`, eject the floppy and cold-boot the HDD. A repeat recovery with both FATs intact reports `RB FAT REPAIR INTACT` and writes zero sectors. A refusal shows its cause above `RB FAT REPAIR BLOCKED`.

The healthy FAT must match the released allocation. Only entries for the installed Stage 2 may differ in the other copy. All of those entries lie in the first sector of that FAT. The program also checks the Stage 2 payload, directory, remaining FAT sectors, saved boot records, partition layout and both GPT header locations. After confirmation it checks the disk and recovery medium again, compares the destination with the sector reviewed, copies the healthy on-disk sector, flushes the write and reads it back through BIOS and ATA. Damage to both copies or other allocations requires separate diagnosis. The external Stage 2 file recovery covers a damaged program with both FATs intact. [Stage 2 recovery guide](https://github.com/ixylon88/RetroBoot/blob/historical/docs/Stage2Recovery.md).

## Deutsch

Ein beschädigter Verweis in der Clusterkette von `RBSTG2.BIN` kann den Festplattenstart mit `RB FAT COPIES ERROR` anhalten. Die Rettungsdiskette unterstützt das installierte Dreiermenü mit freigegebenen Datenlaufwerken auf der 8-GB-Referenzplatte. Das Verwaltungslaufwerk L2 verwendet FAT16.

1. Bei ausgeschalteter VM die installierte Platte als einzige Festplatte am primären IDE-Master anschließen. Von der `fat-repair.img` in der Sprache des installierten Dreiermenüs starten.
2. Auf Aufforderung die für diese Installation erstellte `mbr-rettung.img` einlegen und **Eingabe** drücken. Beide Disketten dürfen schreibgeschützt sein.
3. Seriennummer, BIOS-Laufwerk, Disk-ID, Kapazität und Sicherungsabgleich prüfen. Aktive Partition, L2-Bereich, Quell-FAT, Ziel-FAT und Ziel-LBA abgleichen. **J** auf der deutschen Diskette oder **Y** auf der englischen bestätigt das Kopieren eines Sektors von 512 Byte. **Esc** beendet den Vorgang.
4. Nach `RB FAT REPAIR PASS` die Diskette auswerfen und von der Festplatte kalt starten. Sind beide FAT-Kopien intakt, meldet ein weiterer Durchlauf `RB FAT REPAIR INTACT` und schreibt keinen Sektor. Bei einer Sperre steht die Ursache über `RB FAT REPAIR BLOCKED`.

Die gesunde Kopie muss zur Belegung des installierten Menüs passen. In der zweiten Kopie dürfen ausschließlich Einträge der Clusterkette von Stage 2 abweichen. Sind beide Kopien beschädigt oder weichen weitere Einträge, das Verzeichnis oder die Startdatei ab, endet die Prüfung ohne Schreibzugriff.
