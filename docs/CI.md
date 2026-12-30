# Was die Windows-/Linux-CI prüft

CI bedeutet *Continuous Integration*: GitHub baut und prüft den Code
automatisch auf vorübergehend bereitgestellten Rechnern. Ein Pull Request
bekommt so Prüfergebnisse, bevor sein Code in `historical` übernommen wird.
Diese Prüfungen laufen bei Änderungen am PR erneut.

Die Anweisungen dafür stehen lesbar in `.github/workflows/`. Ein **Workflow**
ist ein Prüfablauf, ein **Job** läuft auf einem Rechner, und dessen **Steps**
sind die einzelnen Befehle. Die Dateien beschreiben dieselben Befehle, die
auch lokal ausführbar sind.

| Workflow | Rechner | Was passiert? |
| --- | --- | --- |
| [Host checks](../.github/workflows/host-checks.yml) | Ubuntu und Windows | Hosttests, acht FAT-Belegungen und VirtualBox-Snapshots |
| [Installer and disk layouts](../.github/workflows/installer.yml) | Ubuntu | Assistent, Zielprüfung, Installation der Starthilfe, Neustart und alternative Testplatten |
| [FAT formatting and DOS file access](../.github/workflows/filesystems.yml) | Ubuntu | Vorschau, Sicherung, Formatierung, Wiederherstellung und Dateizugriffe unter FreeDOS |
| [System isolation and recovery](../.github/workflows/system-isolation.yml) | Ubuntu | Sichtbarkeit und Isolation, vorbereitete Testsysteme, Menüs für zwei und drei Systeme, gemeinsame Daten und Reparatur |
| [BIOS ABI and Rescue](../.github/workflows/abi-probe.yml) | Ubuntu | BIOS-Schnittstelle, unabhängige Diagnose, MBR-Sicherung und Rettungsmedien |
| [HDD BIOS boot](../.github/workflows/hdd-boot.yml) | Ubuntu | Startkette von Festplatte, Profile, Transaktionen und Übergabe an den Bootsektor |

Im Installer-Workflow prüft `installer` die bisherige Belegung 16/32/32.
`installer-layouts` prüft 16/16/16 und bereitet P2 und P3 auf je einer
eigenen Kopie vor. Der Job `installer-profiles` prüft mit Beispieldaten
eigene Profile, doppelte Installationen, geänderte Anzeigenamen und die
Zuordnung gespeicherter IDs nach dem Umsortieren. Er veröffentlicht keine
privaten Testmedien. Hosttests prüfen die übrigen Belegungen rechnerisch.
Die vier Läufe von `installer-switch` prüfen getrennt den Wechsel
zum zweiten Ziel (F7), die Vorbereitung mit Medienübergabe (F4),
Setup-Neustart, Prüfstart und Freigabe (F3) sowie das gemeinsame
Festplattenmenü (F2). Eine separate FreeDOS-CD
prüft nach F4 die Zuordnung von `C:` auf FAT16 und FAT32. Der F3-Lauf
prüft zusätzlich den Start eines FreeDOS-Kernels auf P2. Der F2-Lauf
prüft beide Startrichtungen ohne CD, den Schreibumfang, unterbrochene
Wechsel und einen FreeDOS-Start. Der Job `primary-isolation` führt weiterhin die
historische P3-Probe aus.
Die Bezeichnung von Testmedien wie `retroboot-win98-p3` beschreibt dieses
Szenario. Die [Kompatibilitätsmatrix](InstallerCompatibility.md) führt
Tests mit Originalmedien getrennt auf.

Die **Matrix** in `host-checks.yml` startet denselben Job zweimal mit
unterschiedlichem `os`. So werden beispielsweise Unterschiede bei Pfaden,
Zeilenenden und Textkodierung sichtbar. `fail-fast: false` sorgt dafür, dass
das Ergebnis des anderen Systems auch bei einem Fehler noch ermittelt wird.

Windows und Linux sind hier **Entwicklungsrechner**. RetroBoot selbst startet
im BIOS vor einem Betriebssystem. Der Windows-Job testet deshalb weder einen
Windows-9x-Start noch die Kompatibilität eines späteren Windows-Bootloaders.
Die native Toolchain ist bisher für Linux x86_64 festgelegt; ihre Binärdateien
laufen anschließend im emulierten klassischen PC.

## Ergebnisse lesen

Im PR unter **Checks** einen Job öffnen. Grüne Schritte sind erfolgreich;
ein roter Schritt zeigt seinen ausgeführten Befehl und dessen Ausgabe.
Ein Buildfehler unterscheidet sich dort von einem fehlgeschlagenen Hosttest
oder einem unerwarteten Bootergebnis. Ein Abbruch durch Zeitlimit ist ebenfalls
kein bestandener Test.

Für Zeitlimits gelten die jeweiligen Workflow-Dateien. Der BIOS-Job hat
30 Minuten, der HDD-Job 35 Minuten und der vollständige Installer-Job
60 Minuten. GitHub berechnet die tatsächliche Laufzeit.

Im Workflow-Lauf unter **Artifacts** liegen die erzeugten Dateien:

| Workflow | Artifacts |
| --- | --- |
| [BIOS ABI and Rescue](https://github.com/ixylon88/RetroBoot/actions/workflows/abi-probe.yml) (formerly BIOS ABI probe) | `retroboot-abi-probe`, `retroboot-rescue-diagnostics`, `retroboot-rescue-cd` |
| HDD BIOS boot | `retroboot-hdd-bios` |
| Installer and disk layouts | `retroboot-installer`, `retroboot-installer-16-16-16` |
| FAT formatting and DOS file access | `retroboot-fat-format-plan`, `retroboot-fat-target-review`, `retroboot-fat16-format`, `retroboot-fat32-format`, `retroboot-dos-guest` |
| System isolation and recovery | Setup- und Menümedien, z. B. `retroboot-install-plan`, `retroboot-win98-p3`, `retroboot-three-hdd-menu`, `retroboot-shared-menu` |

The rescue workflow keeps the `bios-probe` job name. Rescue target HDDs belong to the rescue artifact.

- `retroboot-abi-probe`: Testdiskette, Binärdateien und Prüfnachweise.
- `retroboot-rescue-cd`: four normal/demo ISOs and manifests under `rescue-iso/`
  and `rescue-iso-de/`; CD evidence under `rescue-iso-test/`,
  `rescue-iso-test-de/`, `rescue-iso-test-bare/` and `rescue-iso-test-bare-de/`.
  The matching HDD remains in `retroboot-rescue-diagnostics`.
- `retroboot-rescue-diagnostics`: independent FAT12 floppies in `rescue/` and
  `rescue-de/`, with binaries, manifests and evidence in `rescue-test/` and
  `rescue-test-de/`. Both normal floppies, both synthetic demo floppies and the
  matching `retroboot-rescue-target-hdd.img` (identical in both language folders)
  are published, together with the deliberately damaged
  `retroboot-rescue-bad-fsinfo-hdd.img` and `retroboot-rescue-bad-reference-hdd.img`.
  The standalone `backup-plan-model.img`, `backup-encode-model.img`,
  `backup-payload-model.img`, `backup-stream-model.img` and `backup-live-model.img`
  are included in both language folders. F6 evidence is under
  `rescue-plan-test*` and `rescue-plan-iso-test*`. F5 evidence is under `rescue-match-test/` and
  `rescue-match-test-de/`, including `match-results.json`.
- `retroboot-hdd-bios`: englisches und deutsches HDD-Testimage, Binärdateien, Manifeste,
  Linkerkarten, Bootprotokolle und I/O-Traces; zusätzlich Menü-Screenshots,
  VGA-/RAM-Abzüge, `menu-results.json`, `scan-results.json`, `volume-results.json`,
  `handoff-results.json`, `config-results.json`, `state-results.json`,
   `visibility-results.json`, `profile-results.json` and `audit-results.json`; zusätzlich die separaten 128-MiB-Übergabetestimages.

Im HDD-Artefakt liegen Image und Bootnachweise unter `hdd/`, die
allgemeinen Bildschirm- und Tastaturnachweise unter `menu/`, die Scanner-
Fehler- und Blätternachweise unter `scan/` und die FAT-Headernachweise unter
`volume/`. Übergabenachweise liegen unter `handoff/`, Konfigurationsnachweise unter `config/`. F6/F7/F9/F10 evidence is under `state/`, `visibility/`, `profile/` and `audit/`. Die deutschen Entsprechungen
liegen unter `hdd-de/`, `menu-de/`, `scan-de/`, `volume-de/`, `handoff-de/`, `config-de/`, `state-de/`, `visibility-de/`, `profile-de/`, `audit-de/` and `journal-de/`. Sprache, CP437-Kodierung
und Kataloghash sind in den Manifesten und UI-Berichten vermerkt.
Die [Sprachanleitung](Languages.md) beschreibt die getrennten Builds.
Die 104 gemeinsamen Bootfälle laufen einmal mit Englisch; ihre Protokolle
liegen unter `hdd/`. Beide Sprachen erhalten die vollständigen UI-Prüfungen.

## Rescue build inputs

Rescue `manifest.json` files contain `build_inputs`: relative POSIX paths and
SHA-256 hashes of the source bytes. The conservative set includes shared native
code, headers, assembly/linker inputs, fixtures, host build/test tools, pinned
dependency definitions, profiles, language catalogs and `Makefile`.
Documentation, generated output and Python caches are excluded. Absolute
checkout paths and modification times do not enter the snapshot.

The builder captures inputs before compilation and checks them again before
writing its manifest. `test_rescue.py`, `test_rescue_match.py` and
`test_rescue_plan.py` check that snapshot before booting and before publishing
their result JSON. ISO packaging checks before work and before publishing the
generated files. Successful reports and ISO manifests carry the same input
map. Existing artifact hashes, media checks and repeat-build comparisons remain
required. An older manifest without this map is rejected; a fresh
`make rescue-check RB_LANGUAGE=en` or `RB_LANGUAGE=de` rebuilds the matching
inputs. This is a stale-input check, not an authenticity or atomicity claim.

Issue [#41](https://github.com/ixylon88/RetroBoot/issues/41) traced the old local
stream-model difference to a build made before the final
`rb_check_backup_stream_result` typedef was added. The typedef asserts the
16-byte result size without adding runtime storage. Watcom's global-symbol
ordering nevertheless changes the addresses of three static test buffers.
The [pinned compiler's symbol handling](https://github.com/open-watcom/open-watcom-v2/blob/2026-11-01-Build/bld/cc/c/csym.c)
groups symbols by internal symbol-table buffers and size; source-level
declarations can therefore change BSS order without adding runtime data.

| Stream model image | SHA-256 |
| --- | --- |
| Old local test bundle, before the size assertion | `d8b5bd32124856f32c3d3c758a6e499c8f2ec7487dc5085c60adcb1418e0625e` |
| Fresh merged sources and hosted PR #38/#39 | `d575404a3837fe735cd26334e898959d28b25bda53fb964a8e19e33077e224ef` |

An isolated build omitting only that typedef reproduced the old object's
records except the absolute source filename; relinking and packaging reproduced
the exact old image hash. Fresh unmodified builds reproduced the hosted hash.
The old binary differs in 62 address-operand bytes and four header-CRC bytes;
file size, BSS size and the 199 scenarios / 995 assertions agree. The assertion
is retained. The input check prevents a repeat of this stale-artifact comparison;
no compiler workaround or guest-code change is needed.

## Campaign details

The journal reports, screenshots and read traces are under `journal/` and
`journal-de/`; the [diagnosis guide](JournalDiagnosis.md) describes the campaign.

The base [external rescue campaign](ExternalRescue.md) has 74 boots per language,
including 58 seven-state UI campaigns and sixteen terminal model/failure boots.
Each successful full run writes `rescue-results.json`. Evidence checks exact
reads, VGA/RAM, source and disposable-media hashes, and absence of disk writes.
The existing ABI job shares its toolchain setup with these checks; there is
no additional runner job. Both host jobs install the hash-pinned PyCdlib
dependency and run 215 tests. The
[target-comparison model](BackupTarget.md) adds 178 native assertions and an
independently checked 542-address acquisition trace per language.
The [capture-plan model](BackupCapturePlan.md) has 710 native assertions and
a 2,188-address oracle per language. Its standalone `backup-plan-model.img`
is included under both language directories in the rescue artifact. It uses
in-memory metadata and performs no actual HDD reads or writes.

The [metadata-encoder model](BackupEncoding.md) adds one terminal boot per
language, included in the base total above. Its 64 scenarios / 1,266 assertions
compare complete encoded sectors with independent Python wire images, check
input/output guards and clearing, and feed synthetic payloads through the
complete container reader. No HDD, file output or menu action is involved.
Its `H=04F2` and `RB BACKUP ENCODE PASS` must appear on VGA and in the debug
log; it shares the 60-second model deadline.

The [payload observer model](BackupPayloads.md) adds one terminal boot per
language, included above. Its 202 scenarios / 1,014 assertions compare streamed
extent CRCs with Python oracles, test each payload-sector read failure in both
passes, and reject transient resealed changes. `I=03F6` and
`RB BACKUP PAYLOAD PASS` must appear on VGA; the 2,266-address trace remains
in the debug log. It shares the 60-second model deadline.

The [stream assembler model](BackupStreaming.md) adds one terminal boot per
language. Its 199 scenarios / 995 assertions check every emitted byte against
Python wire oracles, strict source/sink order, failure clearing and late
resealed changes. `J=03E3` and `RB BACKUP STREAM PASS` must appear on VGA and
in the log. Code/BSS/stack guards, unchanged media and zero writes are checked;
the model shares the 60-second deadline. Its image is included under both
language folders in `retroboot-rescue-diagnostics`.

The separate [F5 campaign](RescueTargetCheck.md) adds 26 boots and 234 states
per language. A successful comparison requires two live acquisitions totaling
1,058 HDD reads and two full saved-file validations totaling 267 floppy reads.
The campaign checks discovery calls, exact reads, VGA/RAM, stale-field clearing,
source hashes and zero guest writes. Two tests deliberately mutate disposable
host fixtures after a first success; their reports distinguish those host
changes from guest writes. `match-results.json` is written after all requested
cases pass. Base plus F5 totals 100 boots / 640 states per language, 200 / 1,280 across
both. The [getting-started guide](GettingStarted.md) identifies the exact
matching image pair and separates rescue F5 from HDD-menu F5/F10.

The [CD campaign](RescueCD.md) adds 22 boots / 198 states per language without
an attached floppy: twelve with BIOS-call instrumentation, ten without it.
Both check actual optical startup, exact HDD reads, VGA/RAM and zero block
writes; only the instrumented cases observe virtual-floppy BIOS calls.
Published ISOs contain byte-identical existing floppies. Packaging repeats and
host tests verify catalog routing, directory mapping and fixed timestamps.
These F4/F5 and model campaigns total 244 boots / 1,676 states before live F6.
The current F6 campaign adds 86 floppy/CD boots / 884 states across both
languages, including full reserved-area checks and bad-FSInfo CD boots with
and without the BIOS observation ROM. CRC32 columns are checked against
independent live-fixture bytes. A reserved-byte change after success produces
a fresh CRC on repeat, including CD boots; a transient second-pass payload
change injected by ROM mode 19 clears all results. Total rescue scope is
**330 boots / 2,560 states**. The expanded native planner has a 60-second model deadline;
ordinary startup/UI deadlines remain 15 seconds. This reuses the ABI runner;
no additional job or physical-hardware coverage is implied.

Die Artefakte werden 30 Tage aufgehoben. Weil der Upload auch nach einem
Fehler versucht wird, beweist ein vorhandenes Artefakt allein keinen grünen
Lauf. Maßgeblich sind der Jobstatus und die Ergebnisse. `manifest.json`
enthält Größen und SHA-256-Werte; `boot-results.json` wird nur nach einem
vollständig erfolgreichen Boot-Testlauf neu geschrieben.
The reports `menu-results.json`, `scan-results.json`,
`volume-results.json`, `handoff-results.json`, `config-results.json`,
`state-results.json`, `visibility-results.json`, `profile-results.json` and `audit-results.json`
are written only after all five, 32, 43, 43, 63, 65, 37, 37 and 37 respective
campaigns succeed. Ein erwarteter,
korrekt behandelter Scanfehler gilt dabei als bestandener Test.
Screenshots allein ersetzen diese Prüfungen nicht.

## Warum zweimal bauen?

Zwei getrennte Ausgabeordner müssen dieselben Binärdateien und Images ergeben.
Das findet unbeabsichtigte Zeitstempel oder andere wechselnde Build-Eingaben.
Compiler-/Assembler-Versionen und Downloads sind zusätzlich festgelegt und
mit Prüfsummen abgesichert. QEMU und BIOS stammen dagegen derzeit aus den
Ubuntu-Paketen; ihre tatsächlichen Versionen beziehungsweise Hashes werden
pro Lauf protokolliert. Die VM-Prüfumgebung ist also nicht vollständig eingefroren.

Ein kleines eigenes **Test-Option-ROM** kann dem Lader fehlende EDD-Funktionen
oder fehlerhafte BIOS-Antworten vorspiegeln. Dadurch wird der unveränderte MBR
zur echten automatischen CHS-Auswahl veranlasst. Die Tests protokollieren die
BIOS-Aufrufe, vergleichen die gelesenen Sektorfolgen und lesen Stage 2 zur
Byteprüfung aus dem VM-Speicher zurück. Für das normale Image werden auch
C-Bootkontext, BSS und Stack-Schutzwort geprüft. Das ROM gehört nur zum Testaufbau;
für den manuellen Start des Images wird es nicht benötigt.

Die Menüprüfung startet das normale Image auf dem kompakten und dem großen
Referenzlayout, jeweils mit EDD und CHS. Ein weiterer Lauf prüft eine für den
gesamten Container zu kleine CHS-Geometrie. Sie sendet Pfeile, Enter, Esc, F2,
F8 und eine unbekannte Taste an QEMUs emulierte PS/2-Tastatur. Nach jeder
Aktion liest sie die echte VGA-Textseite und kontrolliert Texte, Zahlen und
Auswahlfarben. Dies läuft für beide Sprachen, einschließlich Umlauten und `ß`.
The menu, scanner, volume, handoff, configuration, installation-state,
visibility, checked-profile, allocation-audit and journal campaigns total 7,362 screen states.
RAM-Prüfung und Schreibüberwachung bleiben dabei aktiv.
Die Countdownlogik wird zusätzlich im tatsächlich gebauten C/16-Code mit
vorgegebenen Zeitwerten geprüft; im normalen Menü ist Autostart ausgeschaltet.

Die Scannerprüfung ergänzt echte MBR-/EBR-Fehler, Lesewiederholungen und
mehrseitige Tabellen. Die 51 nativen C/16-Parserbedingungen prüfen unter
anderem andere Disk-ID, Überläufe und nicht aufsteigende EBR-Ketten.
Die Menütests müssen auch nach Fehlern bedienbar bleiben; ein 17. EBR wird
vor seinem Lesezugriff abgewiesen. Alle diese Nachweise sind ausschließlich lesend.
Die Volume-Prüfung ergänzt F3, Links/Rechts und Fehlerpfade für FAT-Header;
114 native C16-Bedingungen prüfen zusätzlich BPB-Grenzen und die verwendeten
32-Bit-Rechenhelfer. Ein plausibler Header bleibt ohne Startfreigabe.
Der separate T07-Test ergänzt 29 native Vorprüfungen und eine echte Übergabe
an den eigenen Test-VBR. Register, Stack, unveränderte Zielbytes und
Partitionszeiger werden im Ziel und im Gast-RAM geprüft; neun Fehlerzustände
werden absichtlich injiziert. Die normalen Images starten weiterhin kein Ziel.

F5 ergänzt 84 native C16-Prüfungen und 63 Kampagnen je Sprache mit 678
Zuständen für Records, FAT-Zuordnung, Identität, Ersatzkopie und Konflikte.
Details stehen in der [Konfigurationsanleitung](Configuration.md).

F6 adds 86 native C16 assertions and 65 campaigns with 650 states per language.
Evidence is uploaded from `build/state/` and `build/state-de/`; only the four
normal/handoff images are published. The HDD job has a 35-minute limit. Details are in the [state guide](InstallationState.md).

F7 adds 52 native C16 assertions and 37 campaigns with 370 states per language.
Evidence is uploaded from `build/visibility/` and `build/visibility-de/`.
The [visibility guide](Visibility.md) describes the exact read-only boundary.

Ein grüner Lauf besagt: **Dieser Commit besteht die beschriebenen Prüfungen
in diesen Umgebungen.** Der Test auf echter Hardware bleibt eine zusätzliche
Prüfung. Der gemeldete erfolgreiche Diskettentest mit `RB ABI PASS` ergänzt die CI um
genau diesen praktischen Startnachweis; genaue Rechner-/BIOS-Daten sind dazu
noch nicht protokolliert.
Auch ein erfolgreicher manueller HDD-Start in VirtualBox wurde für PR #3
zurückgemeldet. VirtualBox ist bislang kein zusätzlicher automatischer CI-Job.
Die vier C-HDD-Erfolgsmeldungen aus PR #5 wurden ebenfalls manuell bestätigt;
auch Menü (PR #6) und Scanner (PR #7) wurden am 10. November manuell bestätigt.
Auch die Sprachvarianten aus PR #8 wurden manuell bestätigt; zusätzliche
Plattformdaten liegen dafür nicht vor. Auch F3 aus PR #9 wurde manuell bestätigt.
Auch T07 aus PR #10 wurde manuell bestätigt, ohne zusätzliche Plattformdaten.
The F5 test from merged PR #11 was reported complete, without added coverage details.
F6 and German/English F7 were subsequently confirmed, as were F9 and the
F10 status. The PR #17 procedure was reported checked and confirmed without
additional image/language or platform details. German external floppy
diagnosis and F4 were subsequently confirmed. English F5 and then the German
numeric/byte display were also confirmed; the linked rescue guides record
their exact scope. English CD F4/F5 and the German F6 preview were subsequently
confirmed; the CD and F6 guides retain their precise manual coverage limits.

## Workflow triggers and compute usage

All six workflows run for pull requests targeting `historical`, `dev` or
`master` and remain available through `workflow_dispatch`. PR updates rerun the complete checks.
They do not start automatically on a push or merge to `historical`, avoiding a
second full campaign after an already checked PR.

A direct push to `historical` also has no automatic CI. Exceptional direct
updates require a manual run on that revision. Manual runs also provide a
fresh check or fresh artifacts when needed. Normal development uses PRs.

Each job builds or obtains its own inputs. The separate filesystem and
alternate layout jobs need their own toolchain setup. No test depends on
another workflow finishing first. Test downloads and evidence come from
the successful PR run or a manual run for the same revision.

All workflows use `contents: read`, require no private keys, modify no branches
and perform no merge or installation.
