; After the final F5 checks, release only the 1.44 MB El Torito floppy
; on A: (specification 1.0, section 6.2 and figure 9). An unsupported
; service or a different mapping leaves the existing handoff intact.
bits 16
cpu 386
segment _TEXT public align=16 class=CODE use16
global _rb_release_cd_floppy

_rb_release_cd_floppy:
    pushf
    pushad
    push ds
    push es
    sub sp, 20                  ; 19-byte status packet, keep word alignment
    mov si, sp
    call .packet
    mov ax, 0x4B01              ; status only, emulated drive A:
    stc
    int 0x13
    jc .done
    push ss
    pop ds
    mov si, sp
    cmp byte [si], 0x13
    jne .skip
    mov al, [si+1]
    and al, 0x3F                ; ignore optional driver bits 6 and 7
    cmp al, 2                   ; 1.44 MB, reserved bits clear
    jne .skip
    cmp byte [si+2], 0          ; drive A:
    jne .skip
    call .packet
    mov ax, 0x4B00              ; terminate this emulation only
    stc
    int 0x13
    jmp short .done
.skip:
    stc
.done:
    mov bx, sp
    lea sp, [bx+20]             ; preserve CF
    pop es
    pop ds
    popad
    sbb ax, ax
    inc ax                      ; 1 on success, otherwise 0
    popf
    ret

.packet:
    push ss
    pop es
    push ss
    pop ds
    mov di, si
    xor ax, ax
    cld
    mov cx, 10
    rep stosw
    mov byte [si], 0x13
    xor dx, dx
    ret
