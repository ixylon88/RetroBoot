; Independent test MBR, installed only in disposable QEMU disks. It emits
; evidence that the MBR ran, then loads the active test primary using CHS.
bits 16
cpu 386
org 0x0600
    cli
    xor ax, ax
    mov ss, ax
    mov sp, 0x7c00
    mov ds, ax
    mov es, ax
    cld
    mov si, 0x7c00
    mov di, 0x0600
    mov cx, 256
    rep movsw
    jmp 0:relocated
relocated:
    sti
    cmp dl, 0x80
    jne failed
    mov si, 0x0600 + 446
    mov cx, 4
.find:
    cmp byte [si], 0x80
    je .found
    add si, 16
    loop .find
    jmp failed
.found:
%ifdef RB_DUAL_PRIMARY
    cmp byte [si+4], 6
    jne .p2
    cmp dword [si+8], 63
    jne failed
    jmp .load
.p2:
%endif
    cmp byte [si+4], 0x0b
    jne failed
%ifdef RB_DUAL_PRIMARY
    cmp dword [si+8], 6297480
    je .load
%endif
    cmp dword [si+8], 3148740
    jne failed
.load:
    mov bx, 0x7c00
    mov dh, [si+1]
    mov cx, [si+2]
    mov ax, 0x0201
    push si
    push dx
    stc
    int 0x13
    pop dx
    pop si
    jc failed
    cmp word [0x7dfe], 0xaa55
    jne failed
    push si
    mov si, passed
    call print
    pop si
    xor dh, dh
    jmp 0:0x7c00
failed:
    mov si, error
    call print
.stop:
    hlt
    jmp .stop
print:
    lodsb
    test al, al
    jz .end
    out 0xe9, al
    jmp print
.end:
    ret
passed db 'RB NATIVE MBR PASS',13,10,0
error db 'RB NATIVE MBR FAIL',13,10,0
times 440-($-$$) db 0
