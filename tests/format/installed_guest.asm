; Test-only shell for a real FreeDOS kernel on the selected primary.
bits 16
cpu 386
org 100h
    cld
    mov ah, 19h
    int 21h
%ifdef RB_FLOPPY_SHELL
    cmp al, 0                       ; booted from A:, query C: independently
%else
    cmp al, 2                       ; default drive C:
%endif
    jne fail
    mov ax, 440dh
    mov bx, 3
%ifdef RB_DOS_P1
    mov cx, 0866h                   ; FAT16 volume serial for C:
%else
    mov cx, 4866h                   ; DOS FAT32 volume serial for C:
%endif
    mov dx, volume_id
    int 21h
    jc fail
    cmp dword [volume_id + 2], RB_TARGET_SERIAL
    jne fail
    mov si, passed
    jmp show
fail:
    mov si, failed
show:
    lodsb
    test al, al
    jz halt
    mov dl, al
    mov ah, 02h
    int 21h
    mov al, dl
    out 0e9h, al
    jmp show
halt:
    sti
    hlt
    jmp halt
%ifdef RB_DOS_P1
passed db 'RB P1 DOS PASS',13,10,0
failed db 'RB P1 DOS FAIL',13,10,0
%elifdef RB_DOS_P3
passed db 'RB P3 DOS PASS',13,10,0
failed db 'RB P3 DOS FAIL',13,10,0
%else
passed db 'RB P2 DOS PASS',13,10,0
failed db 'RB P2 DOS FAIL',13,10,0
%endif
volume_id times 32 db 0
