# RetroBoot · Interrupted partition switch on the installed three-system menu

## English

The released shared-drive menu on the 8 GB reference disk selects MS-DOS 6.22 (P1), Windows 95 OSR2 (P2) or Windows 98 SE (P3) with a single write to MBR sector zero. This version has no on-disk record of the last menu key. An incomplete write can leave two active primaries or none. The external recovery compares the live MBR against the three independently verified boot profiles.

1. With the VM powered off, attach the installed disk as the only HDD at the primary IDE master. Boot the matching language of `switch-repair.img`.
2. At the prompt, insert the previously enrolled `mbr-rettung.img` for the installation and press **Enter**. Both floppies can be write-protected. The BIOS must reach the last disk sector for the backup GPT check. The reference VM uses BIOS LBA (EDD).
3. Check the disk serial and disk ID, proposed operating system and partition range, and the current and proposed flags and types for P1, P2 and P3. **Y** confirms the displayed profile. **Esc** exits.
4. After `RB SWITCH REPAIR PASS`, eject the floppy and cold-boot the HDD. Enter in the restored menu starts the indicated profile. A complete profile reports `RB SWITCH REPAIR INTACT` and needs no write.

The supported fault is a prefix of one enrolled MBR followed by the remainder of another. If every matching switch leads to the same profile, recovery offers to finish there. If several destinations fit but every switch started from the same profile, recovery offers to return there. If neither endpoint is certain, the disk stays untouched and `RB SWITCH REPAIR BLOCKED` appears. Other damage or an unreadable sector also blocks repair. The confirmation covers one sector write. Only active flags and type bytes in P1–P3 may differ. Disk identity, geometry, the extended partition, the EBRs and all files retain their contents. A second interruption is assessed from the resulting bytes and can make the endpoint ambiguous. The earlier journaled profile menu has a separate [transaction recovery procedure](https://github.com/ixylon88/RetroBoot/blob/historical/docs/TransactionJournal.md).

## Deutsch

Das installierte Dreiermenü mit gemeinsamen Datenlaufwerken wählt MS-DOS 6.22 (P1), Windows 95 OSR2 (P2) oder Windows 98 SE (P3) mit einem Schreibzugriff auf MBR-Sektor null. Diese Version der 8-GB-Referenzinstallation speichert die letzte Menütaste nicht. Bricht der Schreibvorgang mittendrin ab, können zwei Primärpartitionen oder gar keine aktiv erscheinen.

1. Bei ausgeschalteter VM die installierte Festplatte als einzige Platte am primären IDE-Master anschließen. Von der zur Menüsprache passenden `switch-repair.img` starten.
2. Auf Aufforderung die bereits eingerichtete `mbr-rettung.img` dieser Installation einlegen und **Eingabe** drücken. Beide Disketten dürfen schreibgeschützt sein. Für die Prüfung auf einen GPT-Sicherungskopf muss der letzte Plattensektor erreichbar sein. Die Referenz-VM verwendet dafür BIOS-LBA (EDD).
3. Seriennummer und Disk-ID, vorgeschlagenes Betriebssystem und Partitionsbereich sowie die aktuellen und geplanten Aktivflags und Typen für P1, P2 und P3 prüfen. **J** bestätigt das angezeigte Profil. **Esc** beendet den Vorgang.
4. Nach `RB SWITCH REPAIR PASS` die Diskette auswerfen und von Festplatte kalt starten. Die Eingabetaste startet das angezeigte System. Ein bereits vollständiges Profil ergibt `RB SWITCH REPAIR INTACT` ohne Schreibzugriff.

Die Rettung prüft alle sechs Wechselrichtungen. Dabei vergleicht sie den Anfang des gelesenen Sektors mit dem jeweiligen Ziel und den Rest mit dem jeweiligen Ausgangsprofil. Haben alle passenden Wechsel dasselbe Ziel, kann die Rettung den Wechsel dorthin abschließen. Ist nur der Ausgang eindeutig, bietet sie die Rückkehr dorthin an. Sind beide mehrdeutig, bleibt die Platte unverändert. Bei fremden Daten oder Lesefehlern erscheint ebenfalls `RB SWITCH REPAIR BLOCKED`. Die Bestätigung gilt für einen Schreibzugriff auf Sektor null. Nur die Aktivflags und Typbytes der ersten drei Primärpartitionen dürfen sich ändern. Auch nach einer zweiten Unterbrechung entscheidet der erneut gelesene Sektor. Ist die Zuordnung dann mehrdeutig, bleibt die Reparatur gesperrt.
