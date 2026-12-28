# RetroBoot · Alternative Testplatten

Die drei Zahlen im ZIP-Namen geben die FAT-Breite für **P1, P2 und P3**
in dieser Reihenfolge an. Die Platten enthalten zunächst drei leere
Systempartitionen. `layout.json` dokumentiert die geplante Aufteilung.
Die CDs und beide Platten gehören zusammen. Jede Variante hat eigene
VirtualBox-Kennungen. Die Kopie in diesem Paket ist eine zweite leere
Testplatte und enthält keine Sicherung eines vorhandenen Rechners.
`RetroBoot-Original.mbr` enthält den 512-Byte-Startsektor beider leeren
Testplatten. Die Datei getrennt aufbewahren. Ein Zurückschreiben nach
der Vorbereitung würde auch die alte Partitionstabelle einspielen.

1. Eine leere BIOS-VM mit IDE-Controller verwenden. Nur die Testmedien
   dieses Pakets anschließen. Zielplatte `RetroBoot-Setup.vdi` an (0, 0),
   `RetroBoot-Backup.vdi` an (1, 0) und `Deutsch/RetroBoot.iso` an (1, 1).
2. Von CD starten und **Enter** drücken. Die angezeigten FAT-Typen prüfen.
   Die erste Taste wählt die Partition, die zweite das System.
3. Bei dreimal FAT16 wählt **3, 1** DOS auf P3, **1, 1** DOS auf P1 und
   **2, 1** DOS auf P2. Jede Auswahl hat eine eigene Installations-ID.
4. Mit **Enter** die Schritte durchsehen und mit **R** prüfen.
   Bis hierhin bleibt die Platte unverändert. **S** speichert nach
   Bestätigung einen Entwurf. Nach einem Kaltstart lädt **L** den Entwurf.

Das Paket dient dem Test der Planung. Die Vorbereitung mit **F** würde
das erste Ziel formatieren. Weitere Installationen, echte Setup-Medien
und Festplattenstarts sind auf den alternativen Platten noch offen.
Die mitgelieferten CDs enthalten keine Microsoft-Betriebssysteme.

# RetroBoot · Alternate test disks

The three numbers in the ZIP name specify the FAT widths of **P1, P2
and P3** in order. All three system partitions start empty. The bundled
`layout.json` describes the planned geometry. Each kit has its own pair
of VirtualBox identities and matching CDs. The backup VDI is a second
blank test disk. It contains no backup of an existing machine.
`RetroBoot-Original.mbr` holds the first 512 bytes common to both blank
test disks. Keep the file separately. Restoring it after preparation
would also restore the old partition table.

1. Use a fresh BIOS VM with an IDE controller and only this kit's media.
   Attach `RetroBoot-Setup.vdi` at (0, 0), `RetroBoot-Backup.vdi` at (1, 0)
   and `English/RetroBoot.iso` at (1, 1).
2. Boot from CD and press **Enter**. Check the FAT widths. The first
   digit selects the primary and the second the operating system.
3. With three FAT16 primaries, **3, 1** selects DOS on P3, **1, 1** on P1
   and **2, 1** on P2. Each selection has its own installation ID.
4. **Enter** advances through the review. **R** checks the choices.
   No disk writes occur through this step. **S** saves a draft after
   confirmation. **L** reloads the draft after a cold start.

This kit exercises planning. Preparation with **F** would format the first
target. Later installations, original media and installed HDD boots remain
unqualified on alternate disks. No Microsoft operating systems are included.
