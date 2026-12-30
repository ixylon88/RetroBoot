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
    cmp al, 'g'
    jb .argument
    cmp al, 'k'
    ja .argument
    mov [mode], al                 ; g/h/i: relative D:/E: on P1/P2/P3
    call hook21                    ; j/k: wrong or unavailable volume serial on P1
    mov al, [mode]
    sub al, 'g' - '1'
    cmp al, '3'
    jbe .argument
    mov al, '1'
.argument:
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
    call hook21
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
hook21:
    mov ax, 3521h
    int 21h
    mov [old21], bx
    mov [old21+2], es
    mov dx, driver
    mov ax, 2521h
    int 21h
    ret

driver:
    cmp byte [cs:mode], 'l'
    jne .unknown
    cmp ax, 440dh
    jne .chain
    cmp cx, 4860h
    jne .chain
    jmp short .unsupported
.unknown:
    cmp byte [cs:mode], 'u'
    jne .relative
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
.success:
    push bp
    mov bp, sp
    and word [ss:bp+6], -2
    pop bp
    iret
.chain:
    jmp far [cs:old21]
.relative:
    cmp bl, 4
    jb .chain
    cmp bl, 5
    ja .chain
    cmp ax, 6900h
    je .serial
    cmp ax, 440dh
    jne .chain
    cmp cx, 4860h
    je .parameters
    cmp cx, 0860h
    jne .chain
.parameters:
    push bx
    push dx
    pushf
    call far [cs:old21]
    pop bx                         ; caller's device parameter block
    jc .return_error
    mov dword [bx+7+17], 63        ; start relative to this logical volume's EBR
    pop bx
    jmp .success
.return_error:
    pop bx
    push bp
    mov bp, sp
    or word [ss:bp+6], 1
    pop bp
    iret
.serial:
    cmp byte [cs:mode], 'k'
    je .unsupported
    cmp byte [cs:mode], 'j'
    jne .chain
    push bx
    mov bx, dx
    mov dword [bx+2], 0x12345678
    pop bx
    jmp .success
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
    ; The host can stop QEMU as soon as the debug line arrives. Finish the
    ; DOS newline and any VGA scroll before publishing the line to port E9.
    push si
    cld
.display:
    lodsb
    test al, al
    jz .report
    mov dl, al
    mov ah, 02h
    int 21h
    jmp short .display
.report:
    pop si
    cld
.next:
    lodsb
    test al, al
    jz .done
    out 0e9h, al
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
