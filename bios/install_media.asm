; The supported BIOS VM has one legacy IDE controller and one fixed disk.
; In addition to BIOS enumeration, check both slaves and the secondary master.
bits 16
cpu 386
segment _TEXT public align=16 class=CODE use16
global _rb_media_only_target
_rb_media_only_target:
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
    push bp
    stc
    int 13h
    pop bp
    jc .blocked
    cmp dl, 1
    jne .blocked
    xor ax, ax
    mov es, ax
    cmp byte [es:475h], 1
    jne .blocked
    cli
    in al, 0a1h
    mov bh, al
    or al, 0c0h                ; mask the two IDE IRQs during polled IDENTIFY
    out 0a1h, al
    sti
    mov si, 1f0h
    mov al, 0b0h
    call .empty_or_cd
    jc .restore
    mov si, 170h
    mov al, 0a0h
    call .empty_or_cd
    jc .restore
    mov al, 0b0h
    call .empty_or_cd
.restore:
    setnc cl
    mov al, 0a0h               ; return both channels to their master
    mov dx, 1f6h
    out dx, al
    mov dx, 176h
    out dx, al
    cli
    mov al, bh
    out 0a1h, al
    movzx ax, cl
    jmp short .done
.blocked:
    xor ax, ax
.done:
    mov [ss:bp-10], ax
    popad
    pop es
    pop ds
    popf
    pop bp
    ret

; SI = task-file base, AL = device select. An occupied position must return
; the CD/DVD peripheral type to IDENTIFY PACKET DEVICE. Unknowns fail closed.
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
    test al, 88h
    jnz .bad
    mov al, 0a1h
    out dx, al
    mov ecx, 100000h
.wait:
    in al, dx
    test al, 80h
    jnz .again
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
