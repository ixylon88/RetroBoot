# RetroBoot · Recovery of RBSTG2.BIN

## English

The boot sector loads `RBSTG2.BIN` from the management volume L2. A damaged file header can stop the HDD with `RB HEADER ERROR`. Changed program bytes can produce `RB CRC ERROR`. The external recovery floppy restores the released file for the installed three-system shared menu on the 8 GB reference disk.

1. With the VM powered off, attach the installed disk as the only HDD, at the primary IDE master. Boot `stage-repair.img` in the language of the installed menu.
2. At the prompt, insert the previously enrolled `mbr-rettung.img` for this installation and press **Enter**. Both floppies may be write-protected.
3. Check the disk identity, backup comparison and active primary. Below the file range and sector count, the list shows exactly which LBAs will be written, in order. A changed header comes last. **Y** in English or **J** in German confirms. **Enter** and **Esc** both cancel.
4. After `RB STAGE REPAIR PASS`, eject the floppy and cold-boot the HDD. A repeat on a healthy file reports `RB STAGE REPAIR INTACT`. A refusal reports its cause above `RB STAGE REPAIR BLOCKED`.

The rescue image supplies the release bytes. The diskette checks the enrolled disk, saved boot records, current partition layout, Stage 2 directory entry and both FAT copies. It snapshots the complete file sectors and compares them again after confirmation. It overwrites only sectors with changed file bytes, preserves bytes after end of file, and publishes the header sector last. It flushes and reads back each write, then verifies the complete file. If interrupted, another boot reviews the remaining changes. A different Stage 2 with a valid header and checksum, a conflicting allocation, or a permanent read error blocks the repair.

## Deutsch

Der Festplattenstart lädt `RBSTG2.BIN` vom Verwaltungslaufwerk L2. Bei einem beschädigten Dateikopf kann `RB HEADER ERROR` erscheinen, bei veränderten Programmbytes `RB CRC ERROR`. Die Rettungsdiskette stellt die freigegebene Startdatei des installierten Dreiermenüs mit gemeinsamen Datenlaufwerken auf der 8-GB-Referenzplatte wieder her.

1. Bei ausgeschalteter VM die installierte Platte als einzige Festplatte am primären IDE-Master anschließen. Von der `stage-repair.img` in der Sprache des installierten Menüs starten.
2. Auf Aufforderung die zu dieser Installation gehörende, bereits eingerichtete `mbr-rettung.img` einlegen und **Eingabe** drücken. Beide Disketten dürfen schreibgeschützt sein.
3. Plattenkennung, Sicherungsabgleich und aktive Primärpartition prüfen. Unter dem Dateibereich und der Sektorzahl stehen die einzelnen Ziel-LBAs in Schreibreihenfolge. Ein beschädigter Dateikopf kommt zuletzt. **J** bestätigt auf Deutsch, **Y** auf Englisch. **Eingabe** und **Esc** brechen ab.
4. Nach `RB STAGE REPAIR PASS` die Diskette auswerfen und von der Festplatte kalt starten. Eine intakte Datei ergibt `RB STAGE REPAIR INTACT`. Bei einer Sperre steht die Ursache über `RB STAGE REPAIR BLOCKED`.

Die Reparatur verwendet die geprüfte Dateikopie der Rettungsdiskette. Nach der Bestätigung prüft sie Datenträger, Verzeichnis, beide FAT-Kopien und die zuvor gelesenen Dateisektoren erneut. Sie schreibt die abweichenden Sektoren, erhält alle Bytes hinter dem Dateiende und schreibt den Dateikopf zuletzt. Nach einer Unterbrechung prüft ein neuer Durchlauf, welche Sektoren noch fehlen. Eine andere Startdatei mit gültigem Kopf und passender eigener Prüfsumme bleibt erhalten. Bei einem dauerhaften Lesefehler oder einer abweichenden FAT-Belegung endet die Prüfung.
