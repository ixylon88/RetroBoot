# Start von Festplatte / Hard-disk boot

## Deutsch

Diese Ausgabe von RetroBoot startet ein bereits eingerichtetes Windows 95 OSR2 auf P2 von der Festplatte. Das Einbauprogramm benötigt die zum Ziel gehörende Sicherung des ursprünglichen Startsektors. Es prüft die Platte, richtet den verborgenen FAT16-Bereich L2 ein und aktiviert den neuen Startcode nach erfolgreicher Rückleseprüfung. Das Festplattenmenü bietet einen Start von P2 mit der Eingabetaste.

Die externe Sicherung ermöglicht sowohl einen direkten Start mit dem ursprünglichen MBR als auch seine dauerhafte Wiederherstellung. Die Wiederherstellung behält die Startdateien auf L2. Ein erneuter Einbau kann bereits geprüfte Daten verwenden. Die deutschen und englischen Disketten im Paket führen jeweils durch die Auswahl.

## English

The RetroBoot installer expects an enrolled OSR2 disk with Windows on P2 and its external MBR backup. It validates the target, stages the HDD loader in the hidden L2 FAT16 volume and switches startup after readback. The HDD menu offers one P2 entry. External recovery can boot the original MBR or restore it to disk. The German and English media display the available actions.

## Disk format

L2 holds RBBOOT.SYS, RBSTG2.BIN and RBP2SAVE.BIN. The last file contains the native boot sector and the enrolled P2 reference. The read-only HDD stage repeats the disk, partition, FAT32 boot-area and system-file checks before handoff. The package distributes only RetroBoot software.

The entire L2 volume is checked before installation. Sectors outside the release must be zero. An uninterrupted prefix of matching release sectors may resume after a power loss. Unexpected data blocks the operation. Writes use a fixed LBA list, ATA flush and independent BIOS/ATA readback. The L2 boot sector is written after the files and the MBR is switched last. Bytes 440 through 511 retain the disk identity, partition entries and boot signature.

Restoration uses the external backup even when L2 is unreadable. A partial MBR switch in either direction can be rolled back if a prefix of one known code version is followed by the other and the protected tail remains intact.

## Emulator checks

`make osr2-hdd-test` builds both language editions and boots the packaged media on disposable FreeDOS fixtures. The tests cover HDD-only startup, independent rescue, rollback, interrupted writes, changed media, foreign disk contents and write traces. Checking a Windows desktop requires a separate licensed installation.
