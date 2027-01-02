; Owned 1,440 KiB FAT12 rescue medium. RBRESCUE.BIN is contiguous at cluster 2.
; Fixed layout/length/whole-file CRC are bound by the builder, not a FAT reader.
bits 16
cpu 386
org 0x7C00
%include "include/memory.inc"
%if RB_RESCUE_BYTES < 33 || RB_RESCUE_BYTES > RB_HDD_FILE_MAX
    %error Invalid rescue payload size
%endif
%define FIRST_END (33 + (RB_RESCUE_BYTES + 511) / 512)
%ifdef RB_SECOND_BYTES
    %if RB_SECOND_BYTES < 33 || RB_SECOND_BYTES > RB_HDD_FILE_MAX
        %error Invalid second payload size
    %endif
    %define SECOND_END (FIRST_END + (RB_SECOND_BYTES + 511) / 512)
%endif
%ifdef RB_INSTALLER_CD
    %define RESTART_END (SECOND_END + (RB_RESTART_BYTES + 511) / 512)
    %define HDD_END (RESTART_END + (RB_HDD_BYTES + 511) / 512)
    %define SWITCH_END (HDD_END + (RB_SWITCH_BYTES + 511) / 512)
    %define TARGET_END (SWITCH_END + (RB_TARGET_BYTES + 511) / 512)
    %define FOLLOW_END (TARGET_END + (RB_FOLLOW_BYTES + 511) / 512)
    %if RB_FAT3_BYTES < 33 || RB_FAT3_BYTES > RB_HDD_FILE_MAX
        %error Invalid third FAT payload size
    %endif
    %if RB_RUN3_BYTES < 33 || RB_RUN3_BYTES > RB_HDD_FILE_MAX
        %error Invalid third restart payload size
    %endif
    %if RB_THIRD_BYTES < 33 || RB_THIRD_BYTES > RB_HDD_FILE_MAX
        %error Invalid third target switch payload size
    %endif
    %if RB_RESCAN_BYTES < 33 || RB_RESCAN_BYTES > RB_HDD_FILE_MAX
        %error Invalid read-only rescan payload size
    %endif
    %if RB_TRIO_BYTES < 33 || RB_TRIO_BYTES > RB_HDD_FILE_MAX
        %error Invalid three-system deployment payload size
    %endif
    %if RB_PAIR_BYTES < 33 || RB_PAIR_BYTES > RB_HDD_FILE_MAX
        %error Invalid two-system deployment payload size
    %endif
    %if RB_FOLLOW_BYTES < 33 || RB_FOLLOW_BYTES > RB_HDD_FILE_MAX
        %error Invalid second restart payload size
    %endif
    %if RB_TARGET_BYTES < 33 || RB_TARGET_BYTES > RB_HDD_FILE_MAX
        %error Invalid second target payload size
    %endif
    %if RB_SWITCH_BYTES < 33 || RB_SWITCH_BYTES > RB_HDD_FILE_MAX
        %error Invalid partition switch payload size
    %endif
    %if RB_HDD_BYTES < 33 || RB_HDD_BYTES > RB_HDD_FILE_MAX
        %error Invalid HDD installer payload size
    %endif
    %if RB_RESTART_BYTES < 33 || RB_RESTART_BYTES > RB_HDD_FILE_MAX
        %error Invalid Setup restart payload size
    %endif
%endif
    jmp short normalize
    nop
%ifdef RB_INSTALLER_CD
    db 'RBTARG03'
%elifdef RB_SECOND_BYTES
    db 'RBBKUP01'                ; one witness shared by both boot choices
%elifdef RB_SHARED_MENU_INSTALL
    db 'RBSMENU1'
%elifdef RB_SHARED_DATA
    db 'RBSDATA1'
%elifdef RB_WIN98_SETUP
    db 'RB98SET1'
%elifdef RB_WIN98_P3
    db 'RB98P301'
%elifdef RB_THREE_INSTALL
    db 'RB3MENU1'
%elifdef RB_MENU_INSTALL
    db 'RB2MENU1'
%elifdef RB_DOS_P1_SETUP
    db 'RBDOSP01'
%elifdef RB_HDD_INSTALL_SECTORS
    db 'RBHDDI01'
%elifdef RB_MBR_RESCUE_CONTROL
    db 'RBMBRS01'
%elifdef RB_INSTALLED_CONTROL
    db 'RBSTART1'
%elifdef RB_MEDIA_CONTROL
    db 'RBMEDI01'
%elifdef RB_ATA_RECOVERY_PROFILE
    db 'RBTARG03'                ; template capability in the FAT OEM field
%else
    db 'RETROBT '
%endif
    dw 512
    db 1
    dw 1
    db 2
    dw 224
%ifdef RB_HDD_INSTALL_SECTORS
    dw RB_HDD_INSTALL_SECTORS
%elifdef RB_MBR_RESCUE_CONTROL
    dw 2877                     ; label, native MBR payload, committed reference
%elifdef RB_MEDIA_CONTROL
    dw 2878                     ; two private phase records after the FAT12 volume
%else
    dw 2880
%endif
    db 0xF0
    dw 9, 18, 2
    dd 0, 0
    db 0, 0, 0x29
    dd 0x52425231
    db 'RB RESCUE  ', 'FAT12   '
normalize:
    jmp 0:entry
entry:
    cli
    xor ax, ax
    mov ds, ax
%ifndef RB_INSTALLER_CD           ; .selected sets ES before its first use
    mov es, ax
%endif
    mov ss, ax
    mov sp, 0x7C00
    cld
    sti
%ifndef RB_INSTALLER_CD
    mov [drive], dl
%endif
%ifdef RB_INSTALLER_CD
    ; All early failures can use the same short jump to the read-error exit.
    %define RB_EARLY_FAIL .load_error
    test dl, dl
%else
    %define RB_EARLY_FAIL failed
    cmp dl, 0                  ; defined boot medium A:, target remains 80h
%endif
    jne RB_EARLY_FAIL
    push ds
    int 0x12
    pop ds
    cmp ax, (RB_LOAD_SEG * 16 + RB_SEGMENT_BYTES) / 1024
    jb RB_EARLY_FAIL
    mov ax, [0x040E]
    test ax, ax
    jz .memory
    cmp ax, RB_LOAD_SEG + RB_SEGMENT_BYTES / 16
    jb RB_EARLY_FAIL
.memory:
%ifdef RB_SECOND_BYTES
%ifdef RB_INSTALLER_CD
    ; Check the rescue program and adjacent menu text before offering setup.
    mov bp, first_program
%else
    mov si, menu
    call print_line
.choose:
    xor ah, ah
    push ds
    int 0x16
    pop ds
    mov bp, first_program
    cmp al, '1'
    je .selected
    mov bp, second_program
    cmp al, '2'
    jne .choose
%endif
.selected:
%ifdef RB_INSTALLER_CD
    mov si, [bp]                ; LBA and retry counter survive both BIOS calls
%else
    mov ax, [bp]
    mov [lba], ax
%endif
%endif
%ifdef RB_INSTALLER_CD
    push word RB_LOAD_SEG
    pop es
%else
    mov ax, RB_LOAD_SEG
    mov es, ax
%endif
    xor di, di
    mov cx, RB_SEGMENT_BYTES / 2
    mov ax, 0xA5A5
    rep stosw
    xor bx, bx
.sector:
%ifdef RB_INSTALLER_CD
    mov di, 3
.retry:
    mov ax, si
    cwd                         ; emulated floppy LBAs are below 2880
%else
    mov byte [retries], 3
.retry:
    mov ax, [lba]
    xor dx, dx
%endif
    mov cx, 18
    div cx
%ifdef RB_INSTALLER_CD
    inc dx                      ; one-based sector, remainder was below 18
    mov cx, dx
    cwd                         ; quotient < 160, clear DX for drive A:
    shr ax, 1
    rcl dh, 1                   ; head 0 or 1
    mov ch, al
%else
    mov cl, dl
    inc cl
    xor dx, dx
    mov si, 2
    div si
    mov ch, al
    mov dh, dl
    mov dl, [drive]
%endif
    mov ax, 0x0201
    pushad
    push ds
    push es
    stc
    int 0x13
    pop es
    pop ds
    popad
    jnc .read
    pushad
    push ds
    push es
    xor ah, ah
%ifndef RB_INSTALLER_CD
    mov dl, [drive]
%endif
    int 0x13
    pop es
    pop ds
    popad
%ifdef RB_INSTALLER_CD
    dec di
%else
    dec byte [retries]
%endif
    jnz .retry
.load_error:
    jmp failed
.read:
%ifdef RB_INSTALLER_CD
    add bh, 2                   ; advance by 512 bytes
    inc si
    cmp bx, [bp+2]              ; loaded bytes vs exact program length
%else
    add bx, 512
    inc word [lba]
%ifdef RB_SECOND_BYTES
    mov ax, [lba]
    cmp ax, [bp+2]
%else
    cmp word [lba], FIRST_END
%endif
%endif
    jb .sector
    cld
    xor si, si
%ifdef RB_INSTALLER_CD
    mov cx, [bp+2]
%elifdef RB_SECOND_BYTES
    mov cx, [bp+4]
%else
    mov cx, RB_RESCUE_BYTES
%endif
%ifdef RB_INSTALLER_CD
    or edx, byte -1
%else
    mov edx, 0xFFFFFFFF
%endif
.byte:
    xor dl, [es:si]
    inc si
    mov al, 8
.bit:
    shr edx, 1
    jnc .next
    xor edx, 0xEDB88320
.next:
    dec al
    jnz .bit
    loop .byte
    not edx
%ifdef RB_INSTALLER_CD
    cmp edx, [bp+4]
%elifdef RB_SECOND_BYTES
    cmp edx, [bp+6]
%else
    cmp edx, RB_RESCUE_CRC
%endif
    jne failed
%ifdef RB_INSTALLER_CD
    cmp bp, first_program
    jne .launch
    mov ax, 3
    push ds
    int 0x10
    cld
    push word RB_LOAD_SEG
    pop ds
    mov si, RB_CD_MENU
    call print_line
    pop ds
    mov si, ready
.signal:
    lodsb
    out 0xE9, al
    cmp al, 10
    jne .signal
.choose:
    xor ah, ah
    push ds
    int 0x16
    pop ds
    cld
    cmp ax, 0x4200               ; F8 starts the already verified rescue image
    je .launch
    mov bp, trio_program
    cmp al, '3'
    je .load
    mov bp, second_program
    cmp al, 13
    je .load
    test al, al
    jz .function
    or al, 0x20                  ; R or r
    cmp al, 'r'
    jne .choose
    mov bp, rescan_program
    jmp .load
.function:
    ; F1..F10 use adjacent 8-byte descriptors. F8 already branched
    ; to rescue, so Enter can occupy that slot in the table.
    sub ah, 0x3b
    cmp ah, 9
    ja .choose
    shr ax, 5
    add ax, third_program
    xchg ax, bp
.load:
    jmp .selected
.launch:
    xor dl, dl
%else
    mov dl, [drive]
%endif
    jmp RB_LOAD_SEG:32
failed:
    cld
    mov si, message
%ifdef RB_SECOND_BYTES
    call print_line
.halt:
    cli
    hlt
    jmp .halt
print_line:
%endif
.print:
    lodsb
    test al, al
    jz .halt
    out 0xE9, al
    mov ah, 0x0E
    mov bx, 7
    pushad
    push ds
    push es
    pushf
    int 0x10
    popf
    pop es
    pop ds
    popad
    jmp .print
.halt:
%ifdef RB_SECOND_BYTES
    ret
%ifdef RB_INSTALLER_CD
    ; Fixed LBA, exact length and CRC32 for each independent CD program.
first_program dw 33, RB_RESCUE_BYTES
    dd RB_RESCUE_CRC
third_program dw RB_THIRD_LBA, RB_THIRD_BYTES
    dd RB_THIRD_CRC
pair_program dw FOLLOW_END, RB_PAIR_BYTES
    dd RB_PAIR_CRC
follow_program dw TARGET_END, RB_FOLLOW_BYTES
    dd RB_FOLLOW_CRC
target_program dw SWITCH_END, RB_TARGET_BYTES
    dd RB_TARGET_CRC
restart_program dw SECOND_END, RB_RESTART_BYTES
    dd RB_RESTART_CRC
hdd_program dw RESTART_END, RB_HDD_BYTES
    dd RB_HDD_CRC
switch_program dw HDD_END, RB_SWITCH_BYTES
    dd RB_SWITCH_CRC
second_program dw FIRST_END, RB_SECOND_BYTES
    dd RB_SECOND_CRC
fat3_program dw RB_FAT3_LBA, RB_FAT3_BYTES
    dd RB_FAT3_CRC
run3_program dw RB_RUN3_LBA, RB_RUN3_BYTES
    dd RB_RUN3_CRC
trio_program dw RB_TRIO_LBA, RB_TRIO_BYTES
    dd RB_TRIO_CRC
rescan_program dw RB_RESCAN_LBA, RB_RESCAN_BYTES
    dd RB_RESCAN_CRC
ready db 'RB CD READY', 10
%else
    ; First LBA, exclusive end, exact length, whole-file CRC32.
first_program dw 33, FIRST_END, RB_RESCUE_BYTES
    dd RB_RESCUE_CRC
second_program dw FIRST_END, SECOND_END, RB_SECOND_BYTES
    dd RB_SECOND_CRC
menu db RB_BOOT_MENU, 13, 10, 0
%endif
%else
    cli
    hlt
    jmp .halt
%endif
%ifndef RB_INSTALLER_CD
drive db 0
retries db 0
lba dw 33
%endif
message db 'RB RESCUE LOAD ERROR', 13, 10, 0
times 510 - ($ - $$) db 0
dw 0xAA55
