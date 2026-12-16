; Read at most 32 sectors into physical 8000h..BFFFh while the installer is
; resident at 10000h. Result: zero, first nonzero sector (1-based), or FFFFh.
bits 16
cpu 386
%include "include/boot.inc"
segment _TEXT public align=16 class=CODE use16
%ifdef RB_ZERO_PAIR
; The CD checks both disks symmetrically. Drive 80h has already passed the
; normal EDD probe. Require exactly two hard disks and the same capacity and
; 512-byte sector size on 81h before using the shared transfer buffer.
global _rb_setup_pair_ready
_rb_setup_pair_ready:
    push bp
    mov bp, sp
    pushf
    push ds
    push es
    pushad
    xor ax, ax
    mov ds, ax
    mov es, ax
    cmp byte [RB_IO_MODE], 1
    jne .bad
    cmp byte [0x475], 2
    jne .bad
    xor di, di
    mov dl, 0x80
    mov ah, 8
    push ds
    stc
    int 0x13
    pop ds
    jc .bad
    cmp dl, 2
    jne .bad
    mov si, 0x8000
    mov word [si], 0x1e
    mov dword [si+16], 0
    mov dword [si+20], -1
    mov word [si+24], 0
    mov dl, 0x81
    mov ah, 0x48
    push ds
    stc
    int 0x13
    pop ds
    jc .bad
    mov si, 0x8000
    cmp word [si], 26
    jb .bad
    cmp word [si+24], 512
    jne .bad
    cmp dword [si+20], 0
    jne .bad
    mov eax, [RB_CAPACITY]
    cmp [si+16], eax
    jne .bad
    mov ax, 1
    jmp .done
.bad:
    xor ax, ax
.done:
    mov [ss:bp-10], ax
    popad
    pop es
    pop ds
    popf
    pop bp
    ret

global _rb_pair_zero_span
_rb_pair_zero_span:
%else
global _rb_zero_span
_rb_zero_span:
%endif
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
%ifdef RB_ZERO_PAIR
    cmp byte [RB_IO_MODE], 1
    jne .bad
    mov ax, [ss:bp+10]
    and ax, 0xfffe
    cmp ax, 0x80
    jne .bad
%endif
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
%ifdef RB_ZERO_PAIR
    mov dl, [ss:bp+10]
%else
    mov dl, 0x80
%endif
    stc
    int 0x13
    jc .bad
%ifdef RB_ZERO_PAIR
    xor ax, ax
    mov ds, ax
    mov ax, [ss:bp+8]
    cmp [RB_DAP+2], ax
    jne .bad
%endif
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
