# Windows 95 OSR2 über RetroBoot starten

Voraussetzung ist eine abgeschlossene Installation auf P2. Windows muss nach dem Herunterfahren und einem Kaltstart von der Festplatte den Desktop erreicht haben.

## In VirtualBox

1. Windows regulär herunterfahren. Als einzige Festplatte bleibt die bereits installierte **OSR2-Setupziel.vdi** am primären IDE-Master angeschlossen. Die Startdiskette aus dem ZIP entpacken. Die Windows-CD und die bisherige Setup-Diskette können herausgenommen werden.
2. Die beschreibbare **Deutsch/p2-start.img** als Diskette A: einlegen und die VM von Diskette starten. Beim ersten Start mit **2** den zuvor beobachteten Festplattenstart bestätigen. RetroBoot speichert den Vergleichswert auf dieser Diskette und liest ihn zurück.
3. **Eingabe** startet Windows von P2. Das Ergebnis des Tests ist der **Windows-95-Desktop**. Anschließend Windows regulär herunterfahren. Bei einem weiteren Kaltstart mit derselben Diskette genügt **Eingabe**. Dieser zweite Start prüft auch, ob der gespeicherte Vergleichswert nach der Windows-Sitzung noch passt.

**Bei einem Halt** gibt die erste Meldung über `RB P2 BLOCKED` den Grund an. Die optionale LBA zeigt, bei welchem Sektor die Prüfung angehalten hat. Mit **Esc** endet eine angebotene Auswahl. Nach einem beabsichtigten Austausch von Bootcode oder Partitionstabellen kann nach einem erfolgreichen direkten Kaltstart eine frisch entpackte Startdiskette den neuen Stand aufnehmen. Die Diskette enthält die RetroBoot-Startfunktion. Die Installation und die Windows-Dateien liegen auf der Festplatte.

## English

A completed OSR2 installation on P2 must first reach the desktop on a direct cold boot from the hard disk. After a clean shutdown, keep the installed **OSR2-Setupziel.vdi** as the only HDD at primary IDE master. The setup media can be removed.

1. Extract **English/p2-start.img** and boot it as writable floppy A:. Press **2** once to confirm the previously observed direct boot. The floppy stores and reads back the boot reference.
2. **Enter** starts P2. Reaching the Windows desktop is the manual result. Shut Windows down normally and cold-boot again with the same floppy. **Enter** repeats the start with the saved reference. The floppy can now be write-protected.
3. A blocked start displays a reason above `RB P2 BLOCKED` and, where available, the sector address. After an intentional boot-code or table change, a new reference can be enrolled on a fresh copy following a successful direct cold boot.

## What RetroBoot checks

The launcher identifies the single enrolled IDE disk, checks P2's exact isolated partition map, FAT32 geometry and volume serial, and walks the FAT32 root and the complete cluster chains of IO.SYS, MSDOS.SYS and COMMAND.COM. The links used must agree in both FATs. The three files and the root must have distinct chains. The reference also binds the complete IO.SYS loader, its byte length and occupied sectors. The contents of the Windows directory and the DOS configuration file are outside this check.

The floppy stores a CRC-based change detector for the complete MBR, all three EBRs and the primary and backup FAT32 boot records (relative sectors 0–2 and 6–8). It masks the two mutable allocation hints in each FSInfo sector. Enrollment accepts the reference disk ID or a cleared ID on the independently identified disk. Each launch revalidates the disk via BIOS and ATA and transfers the checked primary boot sector with its P2 partition entry. RetroBoot's only write is one private floppy sector at enrollment. The operating system takes control after handoff.

`make installed-boot-test` builds the two language editions, boots the packaged floppies in QEMU, checks the real-mode handoff and starts a FreeDOS kernel from P2. Reaching the Microsoft Windows desktop through this floppy is a separate manual test with locally supplied media.
