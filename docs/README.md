# Dokumentation

## Aktuell

| Dokument | Bedeutung |
| --- | --- |
| [Getting started](GettingStarted.md) | Beginner guide: correct build, image, screen and key; VirtualBox demo check |
| [Support matrix](Baseline.md) | Verified systems, drive letters and recovery on the 8 GB reference disk; open installation and compatibility tests |
| [Technische Spezifikation v0.2](spec/RetroBoot_Phase1_Technische_Spezifikation_v0.2.md) | Maßgebliche Architektur und Abnahmekriterien |
| [Entwicklung](Entwicklung.md) | Ausführbare Befehle, aktueller Nachweisstand und nächste Schritte |
| [BIOS-/ABI-Probe](ABI_Probe.md) | Werkzeugfixierung, Speichervertrag, Build und Emulatornachweise |
| [External rescue diagnosis](ExternalRescue.md) | Independent FAT12 floppy, read-only HDD metadata checks and manual test |
| [Rescue CD](RescueCD.md) | Bootable ISO with unchanged rescue floppy, VirtualBox setup and CD evidence |
| [External backup container](ExternalBackup.md) | Bounded metadata format, host inspector and native integrity model; no restore |
| [Rescue backup files](RescueBackupFile.md) | F4 file validation, bounded FAT12 access and synthetic demo procedure |
| [Rescue target comparison](RescueTargetCheck.md) | F5 file/HDD comparison, matching synthetic image pair and manual setup |
| [Target-claim comparison core](BackupTarget.md) | Independent current metadata acquisition, comparison codes and limits |
| [Preliminary capture plan](BackupCapturePlan.md) | Live ranges, size and complete FAT boot-area checks; no backup writer |
| [Live payload checksums](BackupPayloads.md) | F6 CRC32 column, two validated passes and standalone test floppy |
| [Provisional container output](BackupStreaming.md) | Sequential bytes from explicit sources, failure/discard contract and standalone model |
| [Saved FAT boot areas](BackupBootAreas.md) | Complete reserved regions, FAT32 copies/FSInfo and selected READY VBR CRCs |
| [Saved backup records](BackupRecords.md) | Native approved-layout, A/B record and installation-reference consistency |
| [Festplattenstart](HDD_Boot.md) | EDD-/CHS-Ladeweg, C-Startvertrag, VirtualBox-Anleitung und Fehlerfälle |
| [English/German builds](Languages.md) | Sprachwahl, CP437, Umlaute und Eszett; englische Anleitung |
| [Textmenü](Menue.md) | Bedienung, Informationsseiten und Tastatur-/Bildschirmnachweise |
| [Partitionsprüfung](Partitionen.md) | MBR-/EBR-Scanner, Grenzen, Fehlerseiten und Blättertests |
| [FAT volume headers](VolumeHeaders.md) | F3-BPB-Prüfung, unterstützte Formate, Grenzen und Nachweise; englische Anleitung |
| [Journal diagnosis](JournalDiagnosis.md) | F8/Enter, identity checks, bounded journal reads and manual test |
| [Transaction-journal model](TransactionJournal.md) | Three-sector records, conservative pair selection and current-MBR observations |
| [Management allocation](AdminAllocation.md) | F10 eight-file ownership, full FAT comparison and read-only diagnostics |
| [Checked-profile test](ProfileTest.md) | F9 from F7, fresh records and visibility, exact owned T07 target |
| [Partition visibility](Visibility.md) | F7 current/intended primary types and active flags; read-only preview |
| [Installationsassistent](Installer.md) | Bis zu drei Systeme einplanen, das erste Ziel vorbereiten und [die Übergabe an das Originalmedium vormerken](Installer.md#übergabe-an-das-originalmedium). |
| [Installer compatibility](InstallerCompatibility.md) | OS test status, disk dependencies, custom profiles and five tracked work items |
| [MS-DOS 6.22 mit dem Assistenten](InstallerDos622.de.md) | Installation von CD auf P1, Sektorvergleich, F5-Sperre und separater Festplattenstart |
| [Windows 3.0 bis Me bestimmen](WindowsIdentification.de.md) · [English](WindowsIdentification.md) | Acht Installationen von der DOS-CD, [Dateiprüfsummen](Windows3Files.csv), [Win16-Test](Win16VersionProbe.md) und Unterscheidung der Windows-9x-Ausgaben |
| [Windows 3.11 auf MS-DOS 6.22](InstallerWin311.de.md) | Versionsanzeigen, erweiterter 386-Modus, Standardmodus und Rückkehr zu DOS auf P1 |
| [Windows für Workgroups 3.11](InstallerWfw311.de.md) | WINVER unter DOS und Windows, 16- und 32-Bit-Dateizugriff auf C: und separater Laufwerksstatus |
| [Alternate test disks](InstallerLayouts.md) | Bilingual VirtualBox instructions for the generated FAT layouts |
| [Installer OS profiles](InstallerProfiles.md) | JSON templates, FAT compatibility, repeated installations and stable draft IDs |
| [Rettungsstart von der Installations-CD](Installer.md#unabhängiger-rettungsstart) | **F8** startet die Diagnose auch ohne Festplatte oder mit beschädigtem MBR. |
| [Kontrollierter Setup-Neustart](Installer.md#kontrollierter-setup-neustart) | **F5** prüft das erste isolierte Ziel. Jeder Start über den Partitionsbootsektor benötigt eine eigene Bestätigung. |
| [Prüfstart und Freigabe](Installer.md#prüfstart-und-freigabe) | **V** unter **F5** bietet einen Prüfstart an. Nach der Rückkehr zur CD sind Prüfcode und ausdrückliche Bestätigung erforderlich. |
| [Zweites Ziel vorbereiten](Installer.md#zweites-ziel-vorbereiten-und-übergeben) | **F4** prüft nach dem Wechsel das aktive Ziel und legt FAT16 oder FAT32 an. **H** öffnet die gesonderte Übergabe. |
| [Zum zweiten Ziel wechseln](Installer.md#auf-das-zweite-ziel-umschalten) | **F7** prüft die erste Freigabe, protokolliert den Wechsel und erkennt unterbrochene Schreibvorgänge nach einem Kaltstart. |
| [Festplattenstart der ersten Installation](Installer.md#festplattenstart-und-mbr-reparatur) | **F6** installiert den Loader beim freigegebenen Testsystem oder stellt den RetroBoot-Startcode im MBR wieder her. |
| [Windows 95 RTM auf P1](InstallerWin95RTM.de.md) · [English](InstallerWin95RTM.md) | Deutsche OEM-CD, FAT16 und Start über das Festplattenmenü |
| [Windows 95 A auf P1](InstallerWin95A.de.md) · [English](InstallerWin95A.md) | OSR1, Vergleich mit RTM und unterschiedliche Datei- und Produktversionen der Shell |
| [Windows 95 B OSR2.0 auf P2](InstallerWin95B20.de.md) | Vergleich mit OSR2.1, USB-Zusatz, IOS-Schutzfehler, geänderte `IO.SYS`, Freigabe und Festplattenstart |
| [Windows 95 B OSR2.1 auf P2](InstallerWin95B.de.md) | FAT32, zwei F5-Neustarts, Freigabe, Uhrzeit im MBR, F6-Einbau und Start über das RetroBoot-Menü |
| [Windows 95 C OSR2.5 auf P2](InstallerWin95C.de.md) · [English](InstallerWin95C.md) | Editionskennung vor dem ersten Start, IE 4.01 mit RealPlayer, USB-Pakete, MBR-Uhrzeit und F6-Reparatur |
| [Windows 98 Erstausgabe auf P3](InstallerWin98FE.de.md) · [English](InstallerWin98FE.md) | Deutsches OEM-Setup auf FAT32, Vergleich von MBR, Bootsektor und Dateiversionen mit der Zweiten Ausgabe |
| [Windows 98 SE auf P3](InstallerWin98SE.de.md) · [English](InstallerWin98SE.md) | FAT32, Start der deutschen CD ohne Löschabfrage, drei F5-Neustarts, Diskettenemulation, Prüfstart, Freigabe und F6-Reparatur |
| [Windows Me auf P3](InstallerWinME.de.md) · [English](InstallerWinME.md) | FAT32-Profil auf Taste 7, deutsches Setup, Prüfstart, Freigabe, F6-Reparatur und Start über beide Festplattenmenüs |
| [Installationsassistent in VirtualBox](Installer-VirtualBox.md) | Zehn Bildschirmfotos von der ersten Prüfung bis zum Beenden, mit Windows 95 OSR2 auf P2 an erster Stelle |
| [Installationsplanung](InstallationPlan.md) | Betriebssystem und Zielplatz wählen, temporäre Sicht auf primäre und logische Volumes prüfen |
| [Setup-Partitionssicht](InstallationView.md) | Geprüfte P2-Sicht anwenden und nach einem Kaltstart aus der Sicherung zurücknehmen |
| [Übergabe an das Startmedium](InstallationMedia.md) | Windows 95 OSR2 auf P2 vorbereiten und den Kaltstart mit FreeDOS oder eigenem Originalmedium prüfen |
| [Windows 95 von P2 starten](InstalledBoot.md) | Installiertes System mit der RetroBoot-Diskette prüfen und starten |
| [Rettungsstart für Windows 95 auf P2](InstalledMbrRescue.md) | Ursprünglichen Festplatten-Startsektor auf Diskette sichern und damit starten |
| [Festplattenstart für Windows 95 auf P2](InstalledHdd.md) | RetroBoot auf L2 einbauen, ohne Diskette starten und den Original-MBR wiederherstellen |
| [MS-DOS 6.22 auf P1 und Windows 95 OSR2 auf P2](DosP1Setup.md) | Beide Installationsreihenfolgen und Rückkehr zu DOS vor dem Windows-Setup |
| [Festplattenmenü für DOS und Windows](DualHddMenu.md) | Bei jedem Festplattenstart MS-DOS auf P1 oder Windows 95 OSR2 auf P2 wählen |
| [P3 für Windows 98 SE](Win98P3.md) | Das verborgene FAT32-Volume neben dem getesteten Dualboot vorbereiten und den Referenzzustand wiederherstellen |
| [Windows 98 SE installieren](Win98Setup.md) | P3 als einziges Systemlaufwerk C: freigeben, die Zuordnung prüfen und das Original-Setup starten |
| [T12 – Isolation während der Installation](T12.de.md) | Alle drei Systempartitionen vor und nach jedem Setup messen und die sechs Berichte vergleichen |
| [Dreiermenü auf der Festplatte](ThreeHddMenu.md) | Den Windows-98-MBR sichern und die drei installierten Systeme über D, W und 8 starten |
| [Laufwerkssicht prüfen](DriveView.md) | Im gestarteten DOS oder Windows mit RBVIEW prüfen, welche Partition als C: sichtbar ist |
| [Installation-state records](InstallationState.md) | F6, independent identities, current-VBR checks and the prepared DOS boot block |
| [Configuration records](Configuration.md) | F5-Diagnose, A/B-Auswahl und Profilformat; englische Anleitung |
| [Test-VBR handoff](Handoff.md) | T07-Übergabevertrag, separates F4-Testimage und Nachweise; englische Anleitung |
| [Arbeitsstand](Arbeitsstand.md) | Gesicherter Stand, offene Schritte und Wiederaufnahme nach einer Pause |
| [CI erklärt](CI.md) | Bedeutung der Windows-/Linux-Jobs, Ergebnisse und Artefakte |
| [Projektauftrag](Projektauftrag_RetroBoot.md) | Ursprüngliche Ziele; technische Korrekturen stehen in v0.2 |

## Archiv

| Dokument | Bedeutung |
| --- | --- |
| [Technische Spezifikation v0.1](archive/RetroBoot_Phase1_Technische_Spezifikation_v0.1.md) | Vorherige Revision; durch v0.2 abgelöst |
| [Gesprächsnotizen](archive/Gespraech_RetroBoot.md) | Redaktionell neutralisierte Ideensammlung mit den ursprünglichen Referenzbildern |
| [Referenzbilder](archive/images/) | Unveränderte Bilder 1–7 aus dem Gespräch |

Die Archivunterlagen bleiben als Entstehungsgeschichte erhalten. Insbesondere
die ursprünglichen 40-GB-Beispiele und der Vorschlag mit fünf primären
Partitionen sind keine Implementierungsvorgabe. V0.2 legt das 8.000.000.000-Byte-
Referenzmedium mit drei primären Systemplätzen und einem erweiterten Container
fest; RetroBoot selbst liegt auf einem verborgenen logischen FAT16-Volume.
