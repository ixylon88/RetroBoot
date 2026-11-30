; Read-only external FreeDOS shell for the OSR2/P2 cold-boot rehearsal.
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
    cmp dword [sector+440], 52424931h
    jne failed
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
    cmp dword [sector+470], 3148740
    jne failed
%ifdef RB_TARGET_SERIAL
    ; Query the filesystem that DOS actually mounted as C:. The physical MBR
    ; alone cannot establish a drive letter. Category 48h addresses FAT32.
    mov ax, 440dh
    mov bx, 3
    mov cx, 4866h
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
flags_and_types db 0,16h,80h,0bh,0,1bh,0,05h
%ifdef RB_TARGET_SERIAL
root_files db 'C:',92,'*.*',0
volume_id times 32 db 0
passed db 'RB SETUP TARGET PASS',13,10,0
blocked db 'RB SETUP TARGET BLOCKED',13,10,0
%else
passed db 'RB EXTERNAL DOS PASS',13,10,0
blocked db 'RB EXTERNAL DOS BLOCKED',13,10,0
%endif
%include "media_guest_text.inc"
sector times 512 db 0
