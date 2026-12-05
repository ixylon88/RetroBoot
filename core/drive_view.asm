; Read-only DOS command for the installed three-primary reference VDI.
; Query mounted DOS devices. No BIOS I/O or raw-volume access is required.
bits 16
cpu 386
org 100h
start:
    push cs
    pop ds
    push cs
    pop es
    cld
    mov dx, msg_title
    call line
    ; The argument repeats the selection made in the HDD menu. The current
    ; directory may be on a different drive, including the diagnostic floppy.
    mov si, 81h
    xor cx, cx
    mov cl, [80h]
    call skip_spaces
    jcxz .usage
    lodsb
    dec cx
    or al, 20h
    mov bl, 1
    cmp al, 'd'
    je .parsed
    inc bl
    cmp al, 'w'
    je .parsed
    inc bl
    cmp al, '8'
    jne .usage
.parsed:
    call skip_spaces
    jcxz .one_arg
.usage:
    mov dx, msg_usage
    call line
    mov ax, 4c02h
    int 21h
.one_arg:
    mov [expected], bl
    mov dx, msg_expected
    call print
    mov al, [expected]
    call show_volume

    ; Return Fail on a DOS critical I/O error (e.g. an unreadable medium).
    ; DOS restores the PSP's original INT 24h vector on process termination.
    mov ax, 2524h
    mov dx, critical_fail
    int 21h
    xor dx, dx
    mov ax, 3305h
    int 21h
    cmp dl, 1
    jb .no_boot
    cmp dl, 26
    ja .no_boot
    mov [boot_drive], dl
    mov dx, msg_boot
    call print
    mov al, [boot_drive]
    call show_letter
    call newline
    cmp byte [boot_drive], 3
    je .scan
    mov byte [verdict], 1
    jmp short .scan
.no_boot:
    mov dx, msg_boot_unknown
    call line
    call unverified
.scan:
    call inspect_drive
    inc byte [drive]
    cmp byte [drive], 26
    jbe .scan
    mov dx, failed
    cmp byte [verdict], 1
    je .finish
    mov dx, uncertain
    cmp byte [verdict], 2
    je .finish
    mov al, [expected]
    add al, '0'
    mov [pass_digit], al
    mov dx, passed
.finish:
    call line
    mov al, [verdict]
    mov ah, 4ch
    int 21h

skip_spaces:
.next:
    jcxz .done
    cmp byte [si], ' '
    je .skip
    cmp byte [si], 9
    jne .done
.skip:
    inc si
    loop .next
.done:
    ret

critical_fail:
    mov al, 3
    iret

; 0 = confirmed, 1 = observed mismatch, 2 = insufficient evidence.
; An unclassified letter cannot hide an already observed mismatch.
unverified:
    cmp byte [verdict], 0
    jne .done
    mov byte [verdict], 2
.done:
    ret

inspect_drive:
    movzx cx, byte [drive]
    dec cx                         ; MSCDEX uses zero-based letters
    xor bx, bx
    mov ax, 150bh
    int 2fh
    cmp bx, 0adadh
    jne .query
    test ax, ax
    jz .query
    mov dx, msg_optical
    jmp short .external
.query:
    call device_flags
    jnc .mapped
    cmp ax, 15h                    ; retry a transient not-ready result once
    jne .query_error
    call device_flags
    jnc .mapped
.query_error:
    cmp ax, 0fh                    ; invalid drive is the only absent result
    jne .error
    cmp byte [drive], 3
    jne .done
    mov dx, msg_missing
    jmp short .mismatch
.mapped:
    test dx, 8000h
    jnz .alias
    test dx, 1000h
    jz .local
    mov dx, msg_remote
.external:
    cmp byte [drive], 3
    je .mismatch
    jmp short .named
.alias:
    call unverified
    mov dx, msg_alias
    jmp short .named
.mismatch:
    mov byte [verdict], 1
.named:
    push dx
    call prefix
    pop dx
    jmp line
.error:
    push ax
    call unverified
    call prefix
    mov dx, msg_error
    call print
    pop ax
    call hexword
    jmp newline
.local:
    call prefix
    mov cx, 4860h                  ; extended current BPB on FAT32-aware DOS
    call parameters
    jnc .identify
    mov cx, 0860h                  ; standard block IOCTL on MS-DOS 6.22
    call parameters
    jc .local_error
.identify:
    call volume_number
    test al, al
    jz .unknown
    push ax
    call show_volume
    pop ax
    cmp byte [drive], 3
    jne .wrong
    cmp al, [expected]
    je .done
.wrong:
    mov byte [verdict], 1
.done:
    ret
.local_error:
    push ax
    call unverified
    mov dx, msg_error
    call print
    pop ax
    call hexword
    jmp newline
.unknown:
    call unverified
    mov dx, msg_unknown
    jmp line

device_flags:
    movzx bx, byte [drive]
    mov ax, 4409h
    int 21h
    ret

parameters:
    push cx
    push ds
    pop es
    mov di, params
    xor ax, ax
    mov cx, params_end - params
    cld
    rep stosb
    pop cx
    mov byte [params], 5           ; current BPB, uniform sector size
    mov dx, params
    movzx bx, byte [drive]
    mov ax, 440dh
    int 21h
    ret

; Match the mounted BPB to the reference extents. Only installed P3 may
; have a smaller, native-formatted filesystem inside the partition.
volume_number:
    cmp word [bpb], 512
    jne .unknown
    mov al, [bpb+2]                ; sectors per cluster
    test al, al
    jz .unknown
    cmp al, 64
    ja .unknown
    mov ah, al
    dec ah
    test al, ah
    jnz .unknown
    cmp word [bpb+3], 0            ; reserved sectors
    je .unknown
    cmp byte [bpb+5], 2            ; mirrored FATs in the reference volumes
    jne .unknown
    movzx ecx, word [bpb+8]
    test ecx, ecx
    jz .long_count
    cmp dword [bpb+21], 0
    jne .unknown
    jmp short .length
.long_count:
    mov ecx, [bpb+21]
.length:
    test ecx, ecx
    jz .unknown
    mov eax, [bpb+17]              ; physical sectors before this filesystem
    mov si, extents
    mov bl, 1
.next:
    cmp eax, [si]
    je .extent
    add si, 9
    inc bl
    cmp si, extents_end
    jb .next
    jmp .unknown
.extent:
    cmp ecx, [si+4]
    ja .unknown
    je .geometry
    cmp bl, 3
    jne .unknown
.geometry:
    ; Determine the FAT family from the data-cluster count. With the size
    ; already bounded by this profile, the metadata sums fit in 32 bits.
    movzx edi, word [bpb+6]        ; fixed root entries, 16 per 512-byte sector
    movzx eax, word [bpb+11]       ; FAT16 sectors per FAT
    cmp byte [si+8], 16
    jne .fat32
    test edi, edi
    jz .unknown
    add edi, 15
    shr edi, 4
    jmp short .data
.fat32:
    test edi, edi
    jnz .unknown
    test eax, eax
    jnz .unknown
    mov eax, [bpb+25]              ; FAT32 sectors per FAT
.data:
    test eax, eax
    jz .unknown
    cmp eax, ecx
    jae .unknown
    mov ebp, eax                   ; retained for the FAT capacity check
    lea edi, [edi+eax*2]           ; root and both FATs
    movzx eax, word [bpb+3]        ; reserved area
    add edi, eax
    mov eax, ecx
    sub eax, edi
    jbe .unknown
    movzx edi, byte [bpb+2]
    xor edx, edx
    div edi                        ; data clusters
    cmp byte [si+8], 16
    jne .clusters32
    cmp eax, 4085
    jb .unknown
    cmp eax, 65525
    jae .unknown
    add eax, 2+255
    shr eax, 8                     ; sectors for all 16-bit entries, including the first two
    jmp short .capacity
.clusters32:
    cmp eax, 65525
    jb .unknown
    add eax, 2+127
    shr eax, 7                     ; sectors for all 32-bit entries, including the first two
.capacity:
    cmp eax, ebp
    ja .unknown
    mov al, bl
    ret
.unknown:
    xor al, al
    ret

show_volume:
    movzx bx, al
    dec bx
    shl bx, 1
    mov dx, [volume_names+bx]
    jmp line

prefix:
    mov al, [drive]
    call show_letter
    mov dl, ' '
    jmp putc
show_letter:
    add al, 'A'-1
    mov dl, al
    call putc
    mov dl, ':'
putc:
    mov ah, 02h
    int 21h
    ret
hexword:
    push ax
    mov dx, hex_prefix
    call print
    pop bx
    mov cx, 4
.digit:
    rol bx, 4
    mov dl, bl
    and dl, 0fh
    add dl, '0'
    cmp dl, '9'
    jbe .emit
    add dl, 'A'-'9'-1
.emit:
    call putc
    loop .digit
    ret
print:
    mov ah, 09h
    int 21h
    ret
line:
    call print
newline:
    mov dx, crlf
    jmp print

expected db 0
boot_drive db 0
drive db 3
verdict db 0
crlf db 13,10,'$'
hex_prefix db '0x$'
passed db 'RB DRIVE P'
pass_digit db '0',' PASS$'
failed db 'RB DRIVE FAIL$'
uncertain db 'RB DRIVE UNVERIFIED$'
%include "drive_view.inc"
params times 7 db 0
bpb times 96 db 0
params_end:
