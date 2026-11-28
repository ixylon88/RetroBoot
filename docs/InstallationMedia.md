# Windows 95 OSR2 auf P2 – Übergabe an das Startmedium

Der Versuch endet beim ersten Start des externen Mediums. Auf der Testplatte
ist P2 als FAT32-Partition eingetragen. Ihr Bootbereich ist leer. Die Anleitung
führt bis zur DOS-Eingabeaufforderung oder zur ersten Setup-Seite. Formatierung,
Partitionierung und Windows-Installation gehören zu einem späteren Versuch.

## In VirtualBox

1. Die BIOS-VM ausschalten. Die beiden VDIs aus dem Versuch zur
   Partitionssicht können weiterverwendet werden. Für einen neuen Versuch
   enthält das ZIP dasselbe Paar. Bereits in VirtualBox registrierte VDIs
   am bisherigen Pfad verwenden. Die Startreihenfolge ist Diskette, optisches
   Laufwerk. Alle folgenden Medienwechsel geschehen bei ausgeschalteter VM.
2. `Setup-Ziel.vdi` am primären IDE-Master und `Setup-Sicherung.vdi` am
   sekundären IDE-Master anschließen. Von `Deutsch/install-view.img` starten.
   Bei **0** geänderten Sektoren **A**, dann **2** drücken. Bei
   `RB INSTALL VIEW ACTIVE` ist die Sicht bereits vorbereitet. VM ausschalten.
3. Die Sicherungs-VDI aus den Anschlüssen der VM **aushängen**. Ihre Datei
   für den Rückweg behalten. In der Speicheransicht darf ausschließlich
   `Setup-Ziel.vdi` als Festplatte stehen. Ein optisches IDE-Laufwerk ist
   zulässig. Von einer **beschreibbaren Arbeitskopie**
   von `Deutsch/install-media.img` starten. Die Zielseriennummer endet auf
   `1001-11111111`. **H**, dann **2** drücken. Erst nach
   **`RB MEDIA HANDOFF ARMED`** die VM ausschalten.
4. Die Kontrolldiskette aus A: nehmen und aufbewahren. Einen Weg wählen.

   | Medium | Belegung beim nächsten Kaltstart | Beobachtung |
   | --- | --- | --- |
   | Eigene Windows-95-OSR2-Startdiskette und CD | Originale bzw. Kopien als Datenträger einlegen, Diskette in A:, CD im optischen Laufwerk. Für eine Daten-CD muss die Startdiskette den CD-ROM-Zugriff bereitstellen. | DOS-Eingabe oder erster Setup-Bildschirm. Bei DOS mit CD-Treiber zeigt `DIR X:\` das CD-Verzeichnis. Für X den vom Treiber gemeldeten Buchstaben einsetzen. |
   | Eigene bootfähige Windows-95-OSR2-CD/ISO | A: leer lassen, von CD starten. | DOS-Eingabe oder erster Setup-Bildschirm. |
   | Mitgelieferte FreeDOS-Probe | `Deutsch/medientest.img` in A: **oder** A: leer und `Deutsch/medientest.iso` im optischen Laufwerk. | `RB EXTERNAL DOS PASS` nach dem FreeDOS-Kernelstart. |

   Beim Originalmedium den ersten Bildschirm festhalten und die VM ausschalten.
   Aufforderungen zum Partitionieren, Formatieren oder Installieren abbrechen.
   **`RB EXTERNAL DOS PASS` erscheint ausschließlich bei der FreeDOS-Probe.**
5. Das externe Startmedium entnehmen. Mit der verwendeten Kontrolldiskette
   und weiterhin nur der Ziel-VDI kalt starten. **`RB MEDIA HANDOFF PENDING`**
   zeigt den gespeicherten Übergabestatus. Die anschließende Meldung zur
   aktiven P2-Sicht bestätigt die erneute Prüfung. Zum Rückbau die VM
   ausschalten, die Sicherungs-VDI wieder als sekundären Master anschließen,
   `Deutsch/install-view.img` starten und **R**, dann **2** drücken.
   Erwartet wird **`RB INSTALL VIEW RESTORE PASS`**.

Der gespeicherte Status belegt die Freigabe vor dem Kaltstart. Den
tatsächlichen Start des Originalmediums belegt dessen eigener Bildschirm.
Die Kontrolldiskette bleibt als Protokoll erhalten. Für einen neuen
Versuch dient eine frische Arbeitskopie aus dem ZIP.

## English

With the BIOS VM powered off, set floppy and optical boot ahead of the HDD.
The target and backup VDIs are identical to those in the setup visibility
kit. Existing registered disks can be reused. Attach the target at primary
IDE master and the backup at secondary master. Boot `English/install-view.img`;
**A**, **2** applies the view, or `RB INSTALL VIEW ACTIVE` confirms it is
already applied. Power off and detach the backup from the VM. Retain its file.

1. Check that the target is the only attached HDD. Boot a writable working
   copy of `English/install-media.img`. **H**, **2** saves the phase on that
   floppy. Wait for `RB MEDIA HANDOFF ARMED` and power off.
2. Remove the control floppy. For a bootable original OSR2 CD, leave A: empty
   and boot the CD. For a data CD, boot a matching original startup floppy
   with the CD driver and the CD attached. The first DOS prompt or setup
   screen is the endpoint. Record the screen and power off before any
   partitioning, formatting or installation. The supplied P2 has an empty
   boot area. An accessible CD directory can be listed from DOS with
   `DIR X:\`, using the drive letter reported by the CD driver.
3. The included alternative boots FreeDOS kernel 2046. Select
   `English/medientest.img` in A: or `English/medientest.iso` with A: empty.
   The DOS test reads the physical MBR, checks P2 and displays
   `RB EXTERNAL DOS PASS`. Source and license for FreeDOS are under `FreeDOS/`.
4. Boot the same control floppy again with the backup still detached.
   `RB MEDIA HANDOFF PENDING` identifies the recorded phase. The next line
   about the complete active view follows fresh disk checks. Power off,
   reattach the backup, boot the visibility floppy and use **R**, **2** to
   restore the original tables. A fresh copy of the control floppy starts
   another rehearsal.

### What the control floppy records

The supported configuration is a BIOS VM with legacy IDE, one enrolled
VirtualBox HDD at primary master and optional CD/DVD. The guest checks
BIOS disk enumeration, the other three IDE positions, the target's ATA
identity and capacity, and the BIOS geometry. All four MBR/EBR sectors must
match the approved applied view through both BIOS and ATA reads. The six
checked P2 boot sectors must be empty. These checks run again at confirmation.

The control floppy's FAT12 volume ends at LBA 2877. Two private sectors
follow. A retains the prepared generation 1. Only B can advance to generation
2, phase 3 (`media_handoff`), in the standard RBSTATE record format. Both
sectors are read back before media exchange. A foreign or torn record blocks
the operation. A completed record remains pending across cold starts,
including when power was lost before the external medium booted. The kit's
disk and installation IDs identify its reproducible fixture. The normal HDD
installation-state files are separate. The control program contains no HDD
writer. P2 visibility restoration operates on the partition tables.

`make toolchain` followed by `make install-media-test` builds the bilingual
kit and runs the cold boots in QEMU. Original Microsoft media are supplied
locally for the manual test.
