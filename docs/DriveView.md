# Laufwerkssicht auf der VDI mit drei installierten Systemen

Die Prüfdiskette wird im bereits gestarteten System als Datendiskette in A: eingelegt. Für diese Ausbaustufe ist von den Festplattenvolumes nur die gewählte Systempartition als C: vorgesehen. Die beiden anderen primären Partitionen, die Verwaltung auf L2 und die späteren gemeinsamen Datenvolumes L1 und L3 sind verborgen. Ein CD-Laufwerk darf einen weiteren Buchstaben haben.

| Auswahl beim Festplattenstart | Befehl im gestarteten System | Erwartete Schlusszeile |
| --- | --- | --- |
| D – MS-DOS 6.22 | `A:\RBVIEW D` | `RB DRIVE P1 PASS` |
| W – Windows 95 OSR2 | `A:\RBVIEW W` | `RB DRIVE P2 PASS` |
| 8 – Windows 98 SE | `A:\RBVIEW 8` | `RB DRIVE P3 PASS` |

1. Die VM von Festplatte starten und den gewünschten Menüeintrag wählen.
2. Sobald der DOS-Prompt oder der Windows-Desktop erscheint, in VirtualBox `Deutsch/laufwerkssicht.img` als Diskette in A: einlegen. Den passenden Befehl am DOS-Prompt bzw. in der **MS-DOS-Eingabeaufforderung des laufenden Windows** eingeben.
3. Die Ausgabe mit den Laufwerksbuchstaben und der Schlusszeile festhalten. Vor dem nächsten Festplattenstart die Diskette auswerfen und das System regulär neu starten.

`RB DRIVE FAIL` bezeichnet eine beobachtete Abweichung. `RB DRIVE UNVERIFIED` bedeutet, dass DOS die Zuordnung mindestens eines Laufwerks nicht eindeutig bestätigt hat. Die Zeilen davor nennen das Laufwerk und gegebenenfalls den DOS-Fehlercode. In beiden Fällen genügt ein Bildschirmfoto. Der Test liest die Laufwerkssicht und gibt das Ergebnis auf der Konsole aus.

## English

Boot the existing reference VDI from its HDD menu. After the selected system starts, insert `English/laufwerkssicht.img` as a data floppy in A:. Use the command in the table at the DOS prompt or in an MS-DOS Prompt window on the Windows desktop. Record the drive list and final marker, eject the floppy and restart the guest normally before testing the next system.

The check asks DOS for its boot drive, scans C: through Z:, and identifies local filesystems using the mounted BIOS Parameter Block and the reference partition extents. The menu key in the command identifies the expected partition. A recognised network or CD-ROM letter beyond C: is reported separately. A substituted letter or unreadable local drive keeps the result unverified. Results describe the DOS drive namespace in the tested guest on the sole reference VDI.

This tests system-drive isolation in the installed menu under roadmap #53. Access to shared data volumes after they are enabled and full-volume hashes before and after guest writes are separate acceptance checks.

The QEMU regression boots FreeDOS from each of the three primaries and executes the command from each packaged floppy. It also exposes a second primary on a disposable disk, checks the legacy FAT16 query and models a CD-ROM and a block driver that rejects the query. The test checks the DOS exit codes, the VGA output and the block trace for writes to either attached disk.
