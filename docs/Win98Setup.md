# Windows 98 SE auf P3 / Windows 98 SE on P3

## VirtualBox

Ausgangspunkt ist die getestete DOS/95-VDI mit der Meldung `RB WIN98 P3 FAT32 READY` aus der P3-Vorbereitung. Die VM verwendet diese VDI als einzige Festplatte am primären IDE-Master. Ein Sicherungspunkt vor dem Windows-Setup bewahrt den getesteten Stand.

1. Von `Deutsch/win98-setup.img` starten. Auf Aufforderung die **bereits benutzte** `mbr-rettung.img` dieser VDI einlegen und **Eingabe** drücken. Mit **S**, dann **3** die Umschaltung bestätigen. Bei `RB WIN98 SETUP P3 READY` ist P3 aktiv. DOS und Windows 95 sind verborgen.
2. Von `Deutsch/laufwerkstest.img` neu starten. FreeDOS prüft die Zuordnung von `C:` und das leere Stammverzeichnis. Erwartet sind die Seriennummer **5222-5EB9** und **`RB WIN98 P3 DRIVE PASS`**.
3. Die Prüfdiskette auswerfen und vom eigenen Windows-98-SE-Installationsmedium starten. Auf dem vorbereiteten Laufwerk in `C:\WINDOWS` installieren. Bei den folgenden Neustarts **von Festplatte** starten. P3 bleibt aktiv und die Installation kann bis zum Desktop weiterlaufen.

**Falls das Textsetup eine Formatierung vorschlägt**, abbrechen. Bei der getesteten deutschen CD `WIN98 SE` im ersten Menü **2. Von CD-ROM starten** und im zweiten Menü **2. Computer mit CD-ROM-Unterstützung starten** wählen. Mit `DIR C:\` das leere Ziel und die Nummer `5222-5EB9` prüfen. Bei einer Abweichung anhalten. MSCDEX meldete die CD als `D:`. In diesem Fall startet die folgende Eingabe das Setup mit ScanDisk auf dem vorbereiteten Dateisystem.

```dos
D:
CD \WIN98
SETUP
```

**Rückweg zum DOS/95-Menü.** Erneut `win98-setup.img` starten, zur geprüften `mbr-rettung.img` wechseln und **Eingabe** drücken. **R**, dann **W** stellt das Menü mit Windows 95 als Standard wieder her. **R**, dann **D** wählt MS-DOS als Standard. Nach `RB WIN98 SETUP MENU RESTORED` Diskette auswerfen und von Festplatte starten. Der Rückweg bewahrt den Inhalt von P3, auch nach einem abgebrochenen oder abgeschlossenen Setup. Das bisherige Festplattenmenü bietet DOS und Windows 95 an. Für den ersten Windows-98-Desktop bleibt P3 aktiv.

Bei `RB WIN98 SETUP BLOCKED` oder `RB WIN98 P3 DRIVE BLOCKED` zeigen die vorhergehenden Zeilen den Grund. In diesem Zustand endet der Test vor der Windows-Installation.

## English

Use the tested DOS/95 reference VDI with an empty P3 prepared by the previous floppy. Connect it as the sole HDD on the primary IDE master. A snapshot before Windows Setup preserves the tested system.

1. Boot `English/win98-setup.img`. At the prompt insert the previously used `mbr-rettung.img` for this disk and press **Enter**. **S**, then **3** releases P3. Wait for `RB WIN98 SETUP P3 READY`.
2. Boot `English/laufwerkstest.img`. The FreeDOS drive check must report an empty `C:` with serial **5222-5EB9** and `RB WIN98 P3 DRIVE PASS`.
3. Eject the check floppy and boot the original Windows 98 SE installation medium. Install into `C:\WINDOWS` on the prepared volume. Boot the hard disk on subsequent restarts and leave P3 active through the first desktop.
4. To return, boot the selector, insert the same rescue floppy and press **Enter**. **R**, then **W** restores the DOS/95 menu with Windows as its default. **R**, then **D** restores the DOS default. After `RB WIN98 SETUP MENU RESTORED`, eject the floppy and boot the HDD. P3 becomes hidden and keeps its files.

**If text-mode Setup offers to format the drive**, cancel. On the tested German `WIN98 SE` CD, select **2** to boot from CD and **2** again to start with CD-ROM support. Run `DIR C:\` and stop unless the volume is empty and its serial is `5222-5EB9`. Use the CD letter reported by MSCDEX. With `D:` as in this run, the commands above start Setup from `D:\WIN98` with ScanDisk enabled.

## Disk changes and test coverage

The selector compares the independent MBR rescue with the installed L2 references and verifies both OS boot references and the partition map, including the EBRs. Activation also checks the prepared P3 boot regions, both complete FATs and the entire root cluster against the formatter. The only writable HDD sector is LBA 0. Its enrolled native bootstrap starts the active primary during Setup reboots. The shared logical volumes already have their hidden types in the enrolled map.

Recovery accepts the P3 partition table after Setup has replaced the bootstrap, including a cleared disk signature. An interrupted switch offers menu recovery after verification. Recovery checks the two enrolled installations independently of the contents of P3 and reconstructs the selected DOS/95 menu sector from the release bootstrap and the enrolled table. Neither floppy writes to the independent rescue.

`make win98-setup-test` builds both editions and exercises the packaged floppies in QEMU with FreeDOS. FreeDOS kernel source and licensing accompany the read-only drive check in the ZIP. The separate T12 installation test covers the original CD and the installed desktop.
