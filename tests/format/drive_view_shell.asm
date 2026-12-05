; FreeDOS test-only shell. Exec the unmodified COM on A: with a real PSP and
; report its DOS exit code. The optional simulated drivers cover failure paths.
bits 16
cpu 386
org 100h
    cli
    mov ax, cs
    mov ss, ax
    mov sp, stack_top
    sti
    push cs
    pop es
    mov bx, (stack_top - $$ + 100h + 15) / 16
    mov ah, 4ah
    int 21h
    jc error
    mov [cmdseg], cs
    mov [fcb1seg], cs
    mov [fcb2seg], cs
    mov si, prompt
    call print
    mov ah, 08h
    int 21h
    mov [arg], al
    cmp al, '1'
    jb .legacy
    cmp al, '6'
    ja .legacy
    sub al, '1'
    mov bl, 'T'
    cmp al, 3
    jb .shared
    sub al, 3
    mov bl, 'S'
.shared:
    mov [switch], bl
    movzx bx, al
    mov al, [selections+bx]
    mov [arg], al
    mov byte [tail], 5
    mov byte [sep], ' '
    jmp .run
.legacy:
    cmp al, 'r'                     ; MSCDEX-backed D:
    je .optical
    cmp al, 'l'                     ; DOS 6 block driver without FAT32 IOCTL
    je .install21
    cmp al, 'u'                     ; D: exists but its BPB is unreadable
    jne .run
.install21:
    mov [mode], al
    mov byte [arg], 'd'
    mov ax, 3521h
    int 21h
    mov [old21], bx
    mov [old21+2], es
    mov dx, driver
    mov ax, 2521h
    int 21h
    jmp short .run
.optical:
    mov byte [arg], 'w'
    mov ax, 352fh
    int 21h
    mov [old2f], bx
    mov [old2f+2], es
    mov dx, mscdex
    mov ax, 252fh
    int 21h
.run:
    push cs
    pop es
    mov dx, command
    mov bx, exec_params
    mov ax, 4b00h
    int 21h
    jc error
    push cs
    pop ds
    mov ah, 4dh
    int 21h
    add al, '0'
    mov [result], al
    mov si, status
    call print
    jmp short finish
error:
    push cs
    pop ds
    mov si, err
    call print
finish:
    mov si, done
    call print
.stop:
    hlt
    jmp short .stop

; Retain the real DOS/MSCDEX vectors for all requests outside the model.
driver:
    cmp byte [cs:mode], 'l'
    jne .unknown
    cmp ax, 440dh
    jne .chain
    cmp cx, 4860h
    jne .chain
    jmp short .unsupported
.unknown:
    cmp bl, 4
    jne .chain
    cmp ax, 4409h
    je .local
    cmp ax, 440dh
    jne .chain
.unsupported:
    mov ax, 1
    push bp
    mov bp, sp
    or word [ss:bp+6], 1
    pop bp
    iret
.local:
    xor dx, dx
    push bp
    mov bp, sp
    and word [ss:bp+6], -2
    pop bp
    iret
.chain:
    jmp far [cs:old21]
mscdex:
    cmp ax, 150bh
    jne .chain
    cmp cx, 3
    jne .chain
    mov ax, 1
    mov bx, 0adadh
    iret
.chain:
    jmp far [cs:old2f]
print:
    cld
.next:
    lodsb
    test al, al
    jz .done
    out 0e9h, al
    mov dl, al
    mov ah, 02h
    int 21h
    jmp short .next
.done:
    ret

old21 dd 0
old2f dd 0
mode db 0
exec_params dw 0, tail
cmdseg dw 0
    dw 5ch
fcb1seg dw 0
    dw 6ch
fcb2seg dw 0
selections db 'DW8'
tail db 2, ' '
arg db '?'
sep db 13,'/'
switch db 'S',13
command db 'A:\RBVIEW.COM',0
prompt db 'RB VIEW TEST SHELL',13,10,0
status db 'RB VIEW EXIT '
result db '?',13,10,0
err db 'RB VIEW EXEC ERROR',13,10,0
done db 'RB VIEW TEST END',13,10,0
times 512 db 0
stack_top:
