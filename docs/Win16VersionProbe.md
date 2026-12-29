# Repeating the Win16 GetVersion measurement

[Version matrix](WindowsIdentification.md) · [Deutsche Matrix](WindowsIdentification.de.md) · [Offline measurements](Windows3Files.csv)

A single 16-bit Windows executable ran on separate copies of the eight
DOS CD installations. The dialog displays AX immediately returned by
`KERNEL.GetVersion`, formatted as a four-digit hexadecimal number. AL is
the Windows major version and AH the decimal minor version. The probe
ignores DX. It neither examines the disk nor requests network services.

| Dialog value | AL | AH | Observed on |
| --- | ---: | ---: | --- |
| `0x0003` | 3 | 0 | Windows 3.0 and 3.0a |
| `0x0A03` | 3 | 10 | All six Windows and WfW 3.1 and 3.11 installations |

The second result reproduces the behaviour in [Microsoft KB113998](https://www.betaarchive.com/wiki/index.php/Microsoft_KB_Archive/113998).
The Win16 import is ordinal 3 of KERNEL. No DOS version call, version
resource or About string enters the result.

## Build and run

The two listings below are the complete test source. With the
[repository toolchain](../tools/toolchain-lock.json) installed and the
listings saved as `version.asm` and `version.lnk` in the working directory,
the commands from the repository root are

```sh
build/toolchain/nasm-2.16.01/nasm -f obj version.asm -o version.obj
build/toolchain/watcom/wlink @version.lnk
```

The measured build produced a 482-byte NE executable targeting Windows
3.00. SHA-256 of that build was
`adfba3aab64ce69a2398e6d5e1768ebc5b809f6261e60616809c3ea15863800a`.

1. With the guest off, place `RBVER.EXE` in the root of a disposable copy
   of the installed DOS volume. Boot the copy from the HDD via P1.
2. Run `WIN RBVER.EXE` from `C:\`. Acknowledge the WfW 3.1 network warning
   in an offline guest. Record the value in the RetroBoot message box.
3. Dismiss the dialog, exit Program Manager and run `SMARTDRV /C` in DOS
   before power-off. The original measurements used independent copies
   for the desktop checks and this probe.

## version.asm

```nasm
bits 16
cpu 8086
extern InitTask, WaitEvent, InitApp, GetVersion, MessageBox
group DGROUP _DATA
segment _DATA word public use16 class=DATA
times 16 db 0
caption db 'RetroBoot',0
mesg db 'Win16 GetVersion, low word = 0x'
val db '0000',0
digits db '0123456789ABCDEF'
segment _TEXT word public use16 class=CODE
..start:
    call far InitTask
    or ax,ax
    jz done
    xor ax,ax
    push ax
    call far WaitEvent
    push di
    call far InitApp
    or ax,ax
    jz done
    call far GetVersion
    mov dx,ax
    mov di,val wrt DGROUP
    mov bx,digits wrt DGROUP
    mov cx,4
more:
    times 4 rol dx,1
    mov al,dl
    and al,15
    xlat
    mov [di],al
    inc di
    loop more
    xor ax,ax
    push ax
    push ds
    mov ax,mesg wrt DGROUP
    push ax
    push ds
    mov ax,caption wrt DGROUP
    push ax
    xor ax,ax
    push ax
    call far MessageBox
done:
    mov ax,0x4c00
    int 0x21
```

## version.lnk

```text
format windows
option quiet, stack=4096, heapsize=2048
name rbver.exe
file version.obj
import InitTask KERNEL.91
import WaitEvent KERNEL.30
import InitApp USER.5
import GetVersion KERNEL.3
import MessageBox USER.1
```

## Comparing files without starting Windows

The following example uses Python 3 on the host. It opens the five
reference files for reading and never executes guest code. From the
repository root, `python3 match3.py /path/to/WINDOWS` runs the listing
saved as `match3.py` against an extracted directory with uppercase DOS
filenames. The argument is the actual installation directory, even if its
name differs from `WINDOWS`.

```python
import csv
import hashlib
import sys
from pathlib import Path

root = Path(sys.argv[1])
samples = {}
with Path("docs/Windows3Files.csv").open(newline="", encoding="utf-8") as data:
    for row in csv.DictReader(data):
        path = row["installed_path"].split("/", 1)[1]
        samples.setdefault(row["source"], {})[path] = row["sha256"]

actual = {}
for path in sorted({p for sample in samples.values() for p in sample}):
    file = root / path
    if file.is_file():
        actual[path] = hashlib.sha256(file.read_bytes()).hexdigest()
    else:
        print("Missing:", path)

for source, expected in samples.items():
    hits = [p for p, digest in expected.items() if actual.get(p) == digest]
    print(source, f"{len(hits)}/{len(expected)}", *hits)
```

In the German `WIN311` test, the complete set matched only `WIN311`.
Three files also matched `WFW311D` (kernel, GDI and Program Manager).
Two matched `WIN31` (WINVER and Program Manager).

Missing files, conflicting matches or a
different language can leave the result inconclusive. The counts measure
agreement with these eight samples and do not estimate probabilities.
