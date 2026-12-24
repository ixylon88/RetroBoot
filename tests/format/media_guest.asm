; Read-only FreeDOS shell for the external-media and setup-drive checks.
bits 16
cpu 386
org 100h
    cld
    mov si, title
    call line
    mov ah, 19h                 ; executing inside DOS on A:
    int 21h
    test al, al
    jnz failed
    xor di, di
    mov dl, 80h
    mov ah, 08h
    stc
    int 13h
    jc failed
    cmp dl, 1
    jne failed
    push ds
    pop es
    mov bx, sector
    mov ax, 0201h               ; the first physical sector of the only HDD
    mov cx, 1
    mov dx, 80h
    stc
    int 13h
    jc failed
    cmp word [sector+510], 0aa55h
    jne failed
%ifndef RB_INSTALLER_PROBE
%ifdef RB_TARGET_P3
    cmp dword [sector+440], 0    ; an enrolled post-OSR2 disk may have a cleared signature
    je .identity
%endif
%endif
    cmp dword [sector+440], 52424931h
    jne failed
.identity:
    mov si, sector+446
    mov di, flags_and_types
    mov cx, 4
.slot:
    mov al, [si]
    cmp al, [di]
    jne failed
    mov al, [si+4]
    cmp al, [di+1]
    jne failed
    add si, 16
    add di, 2
    loop .slot
%ifdef RB_TARGET_P1
    cmp dword [sector+458], 3148677
    jne failed
    cmp dword [sector+454], 63
%elifdef RB_TARGET_P3
    cmp dword [sector+490], 4176900
    jne failed
    cmp dword [sector+486], 6297480
%else
    cmp dword [sector+470], 3148740
%endif
    jne failed
%ifdef RB_TARGET_SERIAL
    ; Query the filesystem that DOS actually mounted as C:. The physical MBR
    ; alone cannot establish a drive letter. Category 48h addresses FAT32.
    mov ax, 440dh
    mov bx, 3
%ifdef RB_TARGET_P1
    mov cx, 0866h               ; FAT16 on the first primary
%else
    mov cx, 4866h
%endif
    mov dx, volume_id
    int 21h
    jc failed
    cmp dword [volume_id+2], RB_TARGET_SERIAL
    jne failed
    ; FindFirst includes hidden, system and directory entries. Only a completed
    ; search with no matching entry identifies the expected empty root.
    mov ah, 4eh
    mov cx, 37h
    mov dx, root_files
    int 21h
    jnc failed
    cmp ax, 2
    je .ready
    cmp ax, 18
    jne failed
.ready:
%endif
    mov si, observed
    call line
    mov si, passed
    jmp finish
failed:
    mov si, unexpected
    call line
    mov si, blocked
finish:
    call line
.stop:
    sti
    hlt
    jmp .stop

line:
    lodsb
    test al, al
    jz .done
    out 0e9h, al
    mov dl, al
    mov ah, 02h
    int 21h
    jmp line
.done:
    ret
%ifdef RB_TARGET_P1
flags_and_types db 80h,06h,0,1bh,0,1bh,0,05h
%elifdef RB_TARGET_P3
flags_and_types db 0,16h,0,1bh,80h,0bh,0,05h
%else
flags_and_types db 0,16h,80h,0bh,0,1bh,0,05h
%endif
%ifdef RB_TARGET_SERIAL
root_files db 'C:',92,'*.*',0
volume_id times 32 db 0
%ifdef RB_INSTALLER_PROBE
passed db 'RB INSTALLER DRIVE PASS',13,10,0
blocked db 'RB INSTALLER DRIVE BLOCKED',13,10,0
%elifdef RB_TARGET_P3
passed db 'RB WIN98 P3 DRIVE PASS',13,10,0
blocked db 'RB WIN98 P3 DRIVE BLOCKED',13,10,0
%else
passed db 'RB SETUP TARGET PASS',13,10,0
blocked db 'RB SETUP TARGET BLOCKED',13,10,0
%endif
%else
passed db 'RB EXTERNAL DOS PASS',13,10,0
blocked db 'RB EXTERNAL DOS BLOCKED',13,10,0
%endif
%include "media_guest_text.inc"
sector times 512 db 0
