# Gemeinsame Laufwerke im Dreiermenü

Die Referenz-VDI enthält das funktionierende Dreiermenü und die mit
`datenlaufwerke.img` vorbereiteten Volumes L1 und L3. Die VDI bleibt die
einzige Festplatte am primären IDE-Master.

1. Das Gastbetriebssystem regulär herunterfahren und die VM von
   `Deutsch/datenfreigabe.img` starten. Auf Aufforderung die bereits benutzte
   `mbr-rettung.img` dieser VDI einlegen und **Eingabe** drücken.
2. **A**, dann **Eingabe** wählen. Nach `RB SHARED MENU READY` die Diskette
   auswerfen und von Festplatte starten. Im Dreiermenü erscheint eine
   zusätzliche Zeile für L1 (FAT16) und L3 (FAT32).
3. Die Systeme in der Reihenfolge **D**, **W**, **8** starten. Bei DOS am
   Prompt, bei Windows in der MS-DOS-Eingabeaufforderung des laufenden
   Desktops jeweils die neue `Deutsch/laufwerkssicht.img` in A: einlegen
   und den Befehl aus der Tabelle ausführen. Vor dem nächsten Start die
   Diskette auswerfen und das System regulär herunterfahren.

| Menü | Befehl | Erwartete Festplattenlaufwerke | Schlusszeile |
| --- | --- | --- | --- |
| D · MS-DOS 6.22 | `A:\RBVIEW D /T` | C: P1, D: L1 | `RB SHARE FILE P1 PASS` |
| W · Windows 95 OSR2 | `A:\RBVIEW W /T` | C: P2, D: L1, E: L3 | `RB SHARE FILE P2 PASS` |
| 8 · Windows 98 SE | `A:\RBVIEW 8 /T` | C: P3, D: L1, E: L3 | `RB SHARE FILE P3 PASS` |

`/S` prüft nur die Laufwerksbuchstaben. `/T` prüft zuerst dieselbe Zuordnung.
Bei Erfolg legt der DOS-Test `D:\RB13DOS.TXT` an. Windows 95 liest diese
Datei und legt `E:\RB13WIN.TXT` an. Windows 98 liest beide und prüft ihren
vollständigen Inhalt. Bereits vorhandene Prüfdateien werden gelesen. Ein
abweichender Inhalt oder ein DOS-Fehler ergibt `RB SHARE FILE FAIL`. Bei
einer Abweichung die Laufwerksliste und die letzte Meldung festhalten.

**Rückweg bei Bedarf.** Von derselben `datenfreigabe.img` starten, zur
passenden Rettungsdiskette wechseln und **Eingabe**, **R**, **Eingabe**
drücken. Nach `RB SHARED MENU RESTORED` startet das vorherige Dreiermenü
mit verborgenen Datenlaufwerken. Auf L1 und L3 gespeicherte Dateien sind
nach erneuter Freigabe wieder zugänglich. Nach einer Unterbrechung
zwischen vollständigen Sektoränderungen kann derselbe Einbau mit **A**
fortgesetzt oder mit **R** rückgängig gemacht werden.

## English

Boot `English/datenfreigabe.img` on the prepared three-system reference VDI.
At the prompt, insert the previously used `mbr-rettung.img` for this disk,
press **Enter**, then **A** and **Enter**. At `RB SHARED MENU READY`, eject
the floppy and boot the HDD. Select **D**, **W**, then **8** on successive
boots. After each system starts, insert the new `English/laufwerkssicht.img`
in A: and run the corresponding command above. Use the DOS prompt or an
MS-DOS Prompt window in the running Windows desktop. Eject the floppy and
shut down the guest normally between boots. Each pass reads the preceding
witness where applicable. A different file with the same name is preserved.
The read-only option is `/S`. The earlier command without a switch checks
the original hidden layout.

The external upgrade checks the original three boot references and the
complete partition tables. It stages the new HDD program in a separate
FAT16 chain on L2, reserves the chain in both FATs and publishes its
directory entry. The previous stage stays at cluster 64 as `RBTHREE.BIN`.
Two final writes change only the type byte in each shared EBR. During
normal OS selection the installed HDD stage requires the visible types
`0x06` and `0x0B` and checks the other bytes against the enrolled layout.
The HDD stage can write only LBA 0. L2 retains its hidden type `0x16`.

For recovery, boot the same upgrade floppy, insert the matching rescue,
then press **Enter**, **R**, **Enter**. At `RB SHARED MENU RESTORED`, the
original HDD menu and hidden EBRs have been restored. The shared files
survive this operation. A refusal shows the reason above
`RB SHARED MENU BLOCKED`.

`make shared-menu-test` exercises both language editions with a FAT16-only
FreeDOS kernel on P1 and FAT32-capable FreeDOS kernels on P2 and P3. The
native DOS and Windows results are collected separately in acceptance issue #53.
