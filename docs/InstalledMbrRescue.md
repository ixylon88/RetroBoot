# Windows 95 mit dem gesicherten Festplatten-Startsektor starten

Die Rettungsdiskette startet das bereits installierte Windows 95 OSR2 auf P2. Beim ersten Durchlauf sichert sie den ursprünglichen Startsektor der Festplatte auf Diskette. Bei jedem Rettungsstart führt sie diese Kopie aus dem Arbeitsspeicher aus. Windows und seine Systemdateien liegen weiterhin auf der Festplatte.

## Einmalig in VirtualBox

Vorausgesetzt sind der bereits bestätigte Kaltstart von der Festplatte und der erfolgreiche Start mit der benutzten **p2-start.img**. Diese Diskette enthält den Vergleichswert für genau diese Installation. Eine neu entpackte p2-start.img enthält ihn noch nicht.

1. Windows regulär herunterfahren. Als einzige Festplatte die installierte **OSR2-Setupziel.vdi** am primären IDE-Master lassen. **Deutsch/mbr-rettung.img** aus dem ZIP entpacken, beschreibbar als Diskette A: einlegen und die VM von Diskette starten.
2. Bei der ersten Aufforderung in der **laufenden VM** die Diskette in Laufwerk A: gegen die **bereits benutzte p2-start.img** austauschen. **Eingabe** liest den gespeicherten Vergleichswert.
3. Bei der nächsten Aufforderung **mbr-rettung.img wieder einlegen**, dann **S** drücken. Die Meldung über den gesicherten und zurückgelesenen Startsektor abwarten.
4. **Eingabe** startet Windows. Der **Windows-95-Desktop** bestätigt den ersten Rettungsstart.

## Kaltstart mit der fertigen Rettungsdiskette

Windows regulär herunterfahren. Die VM mit derselben **mbr-rettung.img** in A: einschalten und **Eingabe** drücken. Der Desktop bestätigt, dass die Diskette den gesicherten Startsektor auch nach dem Ausschalten verwenden kann. Für weitere Starts kann diese Diskette schreibgeschützt werden.

Bei einem Halt steht der Grund über `RB SAVED MBR BLOCKED`. Bei einer unvollständigen Sicherung eine frische Kopie von **mbr-rettung.img** und dieselbe benutzte **p2-start.img** verwenden. Der Test in VirtualBox benötigt keine Beschädigung oder Änderung der Festplatte.

## English

The installed Windows 95 OSR2 on P2 must already have reached the desktop both on a direct cold boot and through the enrolled **p2-start.img**. Keep this used floppy. A freshly extracted launcher has no saved reference.

1. Shut Windows down normally. Leave the installed **OSR2-Setupziel.vdi** as the only HDD at primary IDE master. Extract **English/mbr-rettung.img** and boot it as writable floppy A:.
2. At the first prompt, exchange the floppy in A: for the **previously used p2-start.img** while the VM is running. Press **Enter** to read the reference.
3. At the next prompt reinsert **mbr-rettung.img** and press **S**. After the sector has been saved and read back, press **Enter**. Reaching the Windows desktop confirms the first rescue boot.
4. Shut Windows down normally. Cold-boot with the same rescue floppy and press **Enter**. This second test uses the saved copy after a power cycle. The completed rescue floppy can be write-protected.

## Technical scope

The saved reference covers the original 512-byte MBR, the three EBRs, the FAT32 boot records and IO.SYS. The rescue program checks the same single disk, partition layout and system-file chains as the P2 launcher. Capture requires the live boot data to match the enrolled reference. The original MBR is written to floppy sector 2878 and read back before the record in sector 2879 commits the backup. An interrupted capture can resume if the entire saved sector matches. Either floppy can be removed at a prompt. The destination is checked again before saving and before handoff.

On rescue boot, the first 440 bytes of the live MBR may differ. The remaining 72 bytes, which include the disk signature, partition table and boot signature, must still match. The checks recompute the enrolled reference using the saved MBR and current disk data. The program runs the saved sector at physical address `0x7C00` with BIOS drive `0x80`. The original boot code selects the active partition. RetroBoot's writes in this workflow are confined to the rescue floppy. Windows takes control after the handoff.

`make installed-mbr-test` exercises both packaged language editions, the floppy exchanges and interrupted saves. It starts a real FreeDOS kernel through an independent active-partition MBR, also with all 440 live boot-code bytes erased on a disposable disk. The Windows desktop check uses the local OSR2 installation.
