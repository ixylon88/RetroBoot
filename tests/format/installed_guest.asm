; Test-only shell loaded by the real FreeDOS kernel from P2 after the handoff.
bits 16
cpu 386
org 100h
    cld
    mov ah, 19h
    int 21h
    cmp al, 2                       ; default drive C:
    jne fail
    mov ax, 440dh
    mov bx, 3
    mov cx, 4866h                   ; DOS FAT32 volume serial for C:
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
passed db 'RB P2 DOS PASS',13,10,0
failed db 'RB P2 DOS FAIL',13,10,0
volume_id times 32 db 0
