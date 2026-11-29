; The supported BIOS VM has one legacy IDE controller and one fixed disk.
; In addition to BIOS enumeration, check both slaves and the secondary master.
bits 16
cpu 386
segment _TEXT public align=16 class=CODE use16
; Return the first failed check (0 = OK, 1 = INT 13h error, 2 = BIOS count,
; 3 = BDA count, 4..6 = primary slave, secondary master, secondary slave).
; The byte at the caller's pointer receives the count or status for display.
global _rb_media_check_devices
_rb_media_check_devices:
    push bp
    mov bp, sp
    pushf
    push ds
    push es
    pushad
    xor ax, ax
    mov es, ax
    xor di, di
    mov dl, 80h
    mov ah, 08h
    push ds
    push bp
    stc
    int 13h
    pop bp
    pop ds
    mov bl, 1
    mov ch, ah
    jc .done
    mov bl, 2
    mov ch, dl
    cmp ch, 1
    jne .done
    xor ax, ax
    mov es, ax
    mov bl, 3
    mov ch, [es:475h]
    cmp ch, 1
    jne .done
    cli
    in al, 0a1h
    mov bh, al
    or al, 0c0h                ; mask the two IDE IRQs during polled IDENTIFY
    out 0a1h, al
    sti
    mov bl, 4
    mov si, 1f0h
    mov al, 0b0h
    call .empty_or_cd
    jc .restore
    inc bl
    mov si, 170h
    mov al, 0a0h
    call .empty_or_cd
    jc .restore
    inc bl
    mov al, 0b0h
    call .empty_or_cd
    jc .restore
    xor bl, bl
    xor al, al
.restore:
    mov ch, al
    mov al, 0a0h               ; return both channels to their master
    mov dx, 1f6h
    out dx, al
    mov dx, 176h
    out dx, al
    cli
    mov al, bh
    out 0a1h, al
.done:
    mov si, [ss:bp+4]
    mov [si], ch
    movzx ax, bl
    mov [ss:bp-10], ax
    popad
    pop es
    pop ds
    popf
    pop bp
    ret

; SI = task-file base, AL = device select. On rejection CF is set and AL
; contains the observed status. Occupied positions must identify as CD/DVD.
.empty_or_cd:
    mov dx, si
    add dx, 6
    out dx, al
    mov dx, si
    add dx, 206h
    in al, dx
    in al, dx
    in al, dx
    in al, dx
    mov dx, si
    add dx, 7
    in al, dx
    test al, al
    jz .empty
    cmp al, 0ffh
    je .empty
    cmp al, 7fh
    je .check_empty_bus
    test al, 88h
    jnz .bad
    mov al, 0a1h
    out dx, al
    mov ecx, 100000h
.wait:
    in al, dx
    test al, 80h
    jnz .again
    ; ERR can also mean an ATA HDD rejected IDENTIFY PACKET. QEMU 8.2
    ; can report 41h here for a missing master with an optical slave.
    ; Neither response proves an empty position.
    test al, 21h
    jnz .bad
    test al, 8
    jnz .packet
.again:
    dec ecx
    jnz .wait
.bad:
    stc
    ret
.packet:
    mov dx, si
    in ax, dx
    mov di, ax
    mov cx, 255
.drain:
    in ax, dx
    loop .drain
    add dx, 7
    in al, dx
    and di, 0df00h
    cmp di, 8500h
    jne .bad
.empty:
    clc
    ret

; VirtualBox models a pull-down on DD7. An empty IDE channel (or an absent
; master with a slave attached) returns 7Fh on reads of the command block.
; Status alone is ambiguous. Check Error through Drive/Head and reread
; Status, without touching Data or issuing a command. A mixed response
; blocks. A uniform response clears only the currently selected position.
; VirtualBox implements this in DevATA.cpp (ataIOPortReadEmptyBus).
; docs/InstallationMedia.md links to both VirtualBox read paths.
.check_empty_bus:
    mov dx, si
    inc dx                     ; task-file offsets 1..7, including Status again
    mov cx, 7
.floating_register:
    in al, dx
    cmp al, 7fh
    jne .inconsistent
    inc dx
    loop .floating_register
    jmp short .empty
.inconsistent:
    mov al, 7fh                ; report the initial Status, not an unrelated register
    jmp short .bad
