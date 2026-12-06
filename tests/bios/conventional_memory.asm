; Test-only ROM. Limit the INT 12h memory report used by the external cache.
bits 16
cpu 386
org 0
    dw 0xaa55
    db 1
    jmp init
init:
    pushf
    push ax
    push ds
    xor ax, ax
    mov ds, ax
    cli
    mov word [0x12 * 4], memory_size
    mov [0x12 * 4 + 2], cs
    pop ds
    pop ax
    popf
    retf
memory_size:
    mov ax, RB_MEMORY_KIB
    iret
    times 512 - ($ - $$) db 0
