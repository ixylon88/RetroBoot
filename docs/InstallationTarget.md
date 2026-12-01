# Windows 95 OSR2 – das vorbereitete Installationsziel prüfen

Original-DOS erkennt die vorbereitete Partition P2 als
**C:** und kann das Installationsprogramm auf der eigenen CD auflisten.
Der Versuch endet vor dem Aufruf von `SETUP.EXE`.

## In VirtualBox

1. Das ZIP in einen eigenen Ordner entpacken und die BIOS-Test-VM ausschalten.
   Die bisherigen VDIs aushängen. **Nur `OSR2-Setupziel.vdi`** als Festplatte
   am primären IDE-Master anschließen. Das optische Laufwerk kann am sekundären
   Master bleiben. Die neue Platte enthält das leere FAT32-Dateisystem und
   die aktive P2-Sicht bereits. Eine Sicherungsplatte wird für diesen Versuch
   nicht benötigt.
2. Die **beschreibbare** `Deutsch/startfreigabe.img` in A: einlegen und von
   Diskette starten. Nach der Prüfung erscheint **„P2 ist als leeres
   FAT32-Volume für Windows 95 OSR2 bereit.“** Mit **H**, dann **2** die
   Übergabe auf der Diskette speichern. Bei **`RB MEDIA HANDOFF ARMED`**
   die VM ausschalten.
3. Die Startfreigabe-Diskette durch die eigene FAT32-fähige OSR2-Startdiskette
   ersetzen, die eigene CD einlegen und kalt starten. Am DOS-Prompt genügt:

   | Befehl | Erwartetes Ergebnis |
   | --- | --- |
   | `VOL C:` | Die Datenträgernummer von P2 lautet **5272-42F5**. |
   | `DIR C:\` | DOS kann das leere Stammverzeichnis lesen. Je nach DOS-Ausgabe erscheint „Datei nicht gefunden“. |
   | `DIR D:\WIN95\SETUP.EXE` | DOS zeigt den Verzeichniseintrag von `SETUP.EXE` auf der CD. |

   Für die letzte Zeile gilt der von MSCDEX gemeldete CD-Buchstabe.
   Liegt das Setup an einem anderen Ort, sucht z. B. `DIR D:\SETUP.EXE /S`
   auf der CD. Die Datenträgernummer und der gefundene Setup-Pfad sind die
   beiden Ergebnisse des Handtests. Bei abweichender Nummer endet der Versuch
   vor weiteren Aktionen auf C:.
4. VM ausschalten. Optional zeigt dieselbe Startfreigabe-Diskette beim
   nächsten Start **`RB MEDIA HANDOFF PENDING`** und prüft P2 erneut. Für
   einen neuen Durchlauf stehen im ZIP die ursprünglichen Arbeitskopien
   bereit. Die beiden VDIs des früheren Tests haben eigene Kennungen.

**Probe ohne Microsoft-Medium.** Anstelle von Schritt 3 startet
`Deutsch/zieltest.img` direkt in FreeDOS. **`RB SETUP TARGET PASS`**
bestätigt die DOS-Zuordnung von C: und das leere Stammverzeichnis. Die Probe
enthält keine Windows-CD und kann deshalb deren Setup-Pfad nicht bestätigen.

## Anschließender Installationstest

Im manuellen Test erreichte das OSR2-Setup auf P2 den Windows-95-Desktop.
Der reguläre Start von der Festplatte wurde bestätigt. Der nächste Versuch
startet genau dieses System mit der Diskette aus dem Paket
`RetroBoot-OSR2-Start.zip`.

## English

The target of this rehearsal is a readable, empty FAT32 **C:** and a directory
entry for the installer on a locally supplied Windows 95 OSR2 CD.

1. Extract the kit into a separate folder. With the BIOS VM powered off,
   detach the previous disk pair. Attach **`OSR2-Setupziel.vdi`** as the
   only HDD, at primary IDE master. An optical drive at secondary master is
   supported. P2 is already formatted, active and isolated.
2. Boot a writable copy of `English/startfreigabe.img`. After the message
   that P2 is ready, **H**, then **2** records the handoff on the floppy.
   Power off after **`RB MEDIA HANDOFF ARMED`**.
3. Cold-boot the original FAT32-capable OSR2 startup floppy with the local
   CD attached. `VOL C:` should show **5272-42F5**. `DIR C:\` reads the
   empty root. `DIR D:\WIN95\SETUP.EXE` should list the installer. Use the
   optical letter reported by MSCDEX and the path on the actual CD.
   `DIR D:\SETUP.EXE /S` can locate another path. Stop before running Setup.
4. As an alternative, `English/zieltest.img` boots FreeDOS and displays
   **`RB SETUP TARGET PASS`** after checking C:. The same control floppy
   shows **`RB MEDIA HANDOFF PENDING`** on a subsequent cold boot and
   checks the target again.

## How the target is built and checked

The build starts with two disposable, separately enrolled IDE disks. The
RetroBoot FAT32 formatter publishes P2 on the original layout. The BIOS
visibility writer then hides the other system and shared volumes and activates
P2. Each writer runs through its own bootable entry point. A separate reference
image verifies every logical sector after both operations. The build also
restores the tables and then the original FAT sectors on its working disk and
checks both source and backup against their initial contents.

The handoff floppy binds the prepared disk's ATA serial and a distinct pair
of phase records to this rehearsal. It checks the complete MBR/EBR sectors
and compares the full FAT32 metadata span, including both FATs and the entire
root cluster, against the formatter's canonical empty image through BIOS and
ATA. It repeats these checks after confirmation. Unallocated data clusters lie
outside this check. The published handoff writes one sector on the **floppy**.
The earlier blank-target handoff retains its own enrollment and boot-area check.

The DOS probe separately reads the physical P2 entry, asks DOS for the FAT32
volume serial on logical drive C: and enumerates its root, including hidden
and system entries. The release includes the FreeDOS kernel source and
licence. On Linux, `make toolchain` followed by `make install-target-test`
builds and boots the kit. Running Windows Setup and following its reboots are later
installation steps.
