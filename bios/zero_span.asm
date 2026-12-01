; Read at most 32 sectors into physical 8000h..BFFFh while the installer is
; resident at 10000h. Result: zero, first nonzero sector (1-based), or FFFFh.
bits 16
cpu 386
%include "include/boot.inc"
segment _TEXT public align=16 class=CODE use16
global _rb_zero_span
_rb_zero_span:
    push bp
    mov bp, sp
    pushf
    push ds
    push es
    pushad
    xor ax, ax
    mov ds, ax
    mov es, ax
    cmp word [RB_CONTEXT], 0x5242
    jne .bad
    cmp byte [RB_DRIVE], 0x80
    jne .bad
    movzx esi, word [ss:bp+8]
    test si, si
    jz .bad
    cmp si, 32
    ja .bad
    mov edi, [ss:bp+4]
    mov eax, edi
    add eax, esi
    jc .bad
    cmp eax, [RB_CAPACITY]
    ja .bad
    ; A BIOS reporting success after a short transfer must not make a stale
    ; zero-filled buffer look like a successfully read blank sector.
    push di
    mov di, 0x8000
    mov cx, si
    shl cx, 7
    mov eax, -1
    cld
    rep stosd
    pop di
    mov bx, 0x8000
    cmp byte [RB_IO_MODE], 1
    jne .chs
    mov dword [RB_DAP], 0x10
    mov [RB_DAP+2], si
    mov [RB_DAP+4], bx
    mov word [RB_DAP+6], 0
    mov [RB_DAP+8], edi
    mov dword [RB_DAP+12], 0
    mov si, RB_DAP
    mov ah, 0x42
    jmp .read
.chs:
    cmp byte [RB_IO_MODE], 0
    jne .bad
    mov eax, edi
    xor edx, edx
    div dword [RB_SPT]
    mov ecx, edx
    add edx, esi
    cmp edx, [RB_SPT]
    ja .bad
    inc cl
    xor edx, edx
    div dword [RB_HEADS]
    cmp eax, 1023
    ja .bad
    mov dh, dl
    mov ch, al
    shl ah, 6
    or cl, ah
    mov ax, si
    mov ah, 2
.read:
    mov dl, 0x80
    stc
    int 0x13
    jc .bad
    xor ax, ax
    mov es, ax
    mov di, 0x8000
    mov cx, [ss:bp+8]
    shl cx, 7
    xor eax, eax
    cld
    repe scasd
    je .done
    sub di, 0x8004
    shr di, 9
    lea ax, [di+1]
    jmp .done
.bad:
    mov ax, 0xffff
.done:
    mov [ss:bp-10], ax
    popad
    pop es
    pop ds
    popf
    pop bp
    ret
