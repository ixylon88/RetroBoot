; Test-only DOS program on A:. Create a fresh witness through DOS file calls.
bits 16
org 100h
    mov al, [82h]                  ; D, W or 8 from the fixture shell
    or al, 20h                     ; accept either case, digit 8 is unchanged
    cld
    mov di, keys
    mov cx, 3
    repne scasb
    jne failed
    mov ax, di
    sub ax, keys
    add al, '0'
    mov [slot], al
    mov dx, name
    xor cx, cx
    mov ah, 5bh                    ; create new, fail if present
    int 21h
    jc failed
    mov bx, ax
    mov dx, marker
    mov cx, end_marker - marker
    mov ah, 40h
    int 21h
    jc failed
    cmp ax, end_marker - marker
    jne failed
    mov ah, 3eh
    int 21h
    jc failed
    mov ax, 4c00h
    int 21h
failed:
    mov ax, 4c01h
    int 21h
keys db 'dw8'
name db 'C:\RB01ABCD.T14', 0
marker db 'RBT14-P'
slot db '?', '-OK', 13, 10
end_marker:
