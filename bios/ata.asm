; Exclusive, polled PIO on the two legacy IDE masters. The primary master
; exposes only IDENTIFY and a read of LBA 0. Only the secondary entry point
; can write its six pre-enrolled recovery records. The separate backup build
; enables primary LBA28 reads and a disjoint secondary store at LBA 8 and 16..2063.
; Repairs use a dedicated fixed-LBA-0 entry. Journal recovery can also write
; an audited journal sector. The format review only identifies and reads the two masters.
bits 16
cpu 386
segment _TEXT public align=16 class=CODE use16
global _rb_ata_identify_words
%ifdef RB_FORMAT_WRITE
%define RB_HAS_WRITER 1
global _rb_ata_format_write
_rb_ata_format_write:           ; first, last, LBA (all uint32), buffer
    mov al, 0x30
    jmp short transfer
%elifdef RB_INSTALL_VIEW
%define RB_HAS_WRITER 1
global _rb_ata_install_write
_rb_ata_install_write:          ; fixed table index in write order, sector buffer
    mov al, 0x30
    jmp short transfer
%elifndef RB_FORMAT_COPY
%define RB_HAS_WRITER 1
%endif
%ifdef RB_FORMAT_COPY
%define RB_LBA28 1
global _rb_ata_copy_read
_rb_ata_copy_read:              ; channel, uint32 LBA, buffer
    mov al, 0x20
    jmp short transfer
%else
global _rb_ata_read_sector, _rb_ata_write_recovery
%endif

%ifdef RB_BACKUP_DISK
%define RB_LBA28 1
%ifdef RB_RESTORE_JOURNAL
%define RB_RESTORE_MBR 1         ; roll forward a verified prepared MBR at LBA 0
%endif
global _rb_ata_source_read, _rb_ata_store_read
_rb_ata_source_read:            ; uint32 LBA, buffer; primary master, read-only
    mov al, 0x21
    jmp short transfer
_rb_ata_store_read:             ; uint16 LBA, buffer; secondary master, 7..2063
    mov al, 0x22
    jmp short transfer
%ifdef RB_RESTORE_MBR
global _rb_ata_restore_mbr
_rb_ata_restore_mbr:            ; buffer only; fixed primary master and LBA 0
    mov al, 0x32
    jmp short transfer
%endif
%ifdef RB_RESTORE_JOURNAL
global _rb_ata_write_journal_sector
_rb_ata_write_journal_sector:   ; uint32 audited journal LBA, buffer; primary master
    mov al, 0x33
    jmp short transfer
%elifndef RB_RESTORE_MBR
global _rb_ata_store_write
_rb_ata_store_write:            ; uint16 LBA, buffer; secondary master, 8 and 16..2063
    mov al, 0x31
    jmp short transfer
%endif
%endif
_rb_ata_identify_words:         ; channel, buffer
    mov al, 0xec
%ifndef RB_FORMAT_COPY
    jmp short transfer
_rb_ata_read_sector:            ; channel, LBA, buffer
    mov al, 0x20
    jmp short transfer
_rb_ata_write_recovery:         ; LBA, buffer (no caller-supplied channel)
%ifdef RB_BACKUP_DISK
    mov ax, 1                   ; this build cannot write the six history records
    ret
%else
    mov al, 0x30
%endif
%endif
transfer:
    push bp
    mov bp, sp
    pushf
    push es
    push fs
    pushad
%ifdef RB_LBA28
    sub sp, 8
%define LONG_LBA dword [ss:bp-46]
%define IO_LBA byte [ss:bp-46]
%else
    sub sp, 6
%define IO_LBA byte [ss:bp-44]
%endif
%define TASK_PORT word [ss:bp-40]
%define ALT_PORT  word [ss:bp-42]
    mov bl, al
    xor cx, cx
    mov ax, [bp+4]
    mov di, [bp+6]
%ifdef RB_FORMAT_COPY
    mov LONG_LBA, 0
%ifdef RB_FORMAT_WRITE
    cmp bl, 0x30
    jne .copy_input
    mov ecx, [bp+12]
    cmp dword [bp+4], 0         ; primary master only, strictly inside selected metadata
    je .invalid
    cmp ecx, [bp+4]
    jb .invalid
    cmp ecx, [bp+8]
    ja .invalid
    cmp dword [bp+8], 0x0fffffff
    ja .invalid
    mov LONG_LBA, ecx
    mov di, [bp+16]
    xor ax, ax
    jmp short .buffer
.copy_input:
%elifdef RB_INSTALL_VIEW
    cmp bl, 0x30
    jne .copy_input
%ifdef RB_SETUP_RESTART
    cmp ax, 4                     ; F5 owns only RBCFG.A/B and RBSTATE.B/A on L2
    jae .invalid
%endif
    cmp ax, (install_lbas_end - install_lbas) / 4
    jae .invalid
    mov si, ax
    shl si, 2
    mov ecx, [cs:install_lbas + si]
    mov LONG_LBA, ecx
    xor ax, ax                  ; primary master; buffer already in DI
    jmp short .buffer
.copy_input:
%endif
    cmp ax, 1                   ; independently enrolled primary or secondary master
    ja .invalid
    cmp bl, 0xec
    je .buffer
    mov ecx, [bp+6]
    cmp ecx, 0x0fffffff
    ja .invalid
    mov LONG_LBA, ecx
    mov di, [bp+10]
%else
%ifdef RB_BACKUP_DISK
    mov LONG_LBA, 0
    cmp bl, 0x21
%ifdef RB_RESTORE_JOURNAL
    je .primary_read
    cmp bl, 0x33
    jne .not_source
    cmp dword [bp+4], 2         ; never write the MBR or the GPT header
    jb .invalid
    mov bl, 0x30
    jmp short .primary_lba
.primary_read:
    mov bl, 0x20
.primary_lba:
%else
    jne .not_source
    mov bl, 0x20
%endif
    mov ecx, [bp+4]
    cmp ecx, 0x0fffffff
    ja .invalid
    mov LONG_LBA, ecx
    mov di, [bp+8]
    xor ax, ax
    jmp short .buffer
.not_source:
    cmp bl, 0x22
    je .store_read
%ifdef RB_RESTORE_MBR
    cmp bl, 0x32
    jne .legacy
    mov di, ax                  ; sole argument is the sector buffer
    xor ax, ax                  ; primary master, LONG_LBA already zero
    mov bl, 0x30
    jmp short .buffer
%else
    cmp bl, 0x31
    jne .legacy
    cmp ax, 8
    je .store_write
    cmp ax, 16
    jb .invalid
.store_write:
    mov bl, 0x30
    jmp short .store
%endif
.store_read:
    cmp ax, 7
    jb .invalid
    mov bl, 0x20
.store:
    cmp ax, 2063
    ja .invalid
    mov word [ss:bp-46], ax
    mov ax, 1
    jmp short .buffer
.legacy:
%endif
    cmp bl, 0x30
    jne .input
    mov cx, ax
    test cx, cx                 ; preserve the recovery disk's label at LBA 0
    jz .invalid
    mov ax, 1                   ; fixed secondary master
    jmp short .bounds
.input:
    cmp ax, 1
    ja .invalid
    cmp bl, 0xec
    je .bounds
    mov cx, [bp+6]
    mov di, [bp+8]
    test ax, ax
    jnz .bounds
    test cx, cx                 ; source disk reads stop at its MBR
    jnz .invalid
.bounds:
    cmp cx, 6
    ja .invalid
    mov IO_LBA, cl
%endif
.buffer:
    cmp di, 0xfe00
    ja .invalid
    mov dx, 0x1f0
    mov cl, 0x40                ; slave PIC IRQ14
    test ax, ax
    jz .ports
    mov dx, 0x170
    mov cl, 0x80                ; slave PIC IRQ15
.ports:
    mov TASK_PORT, dx
    add dx, 0x206
    mov ALT_PORT, dx
    push ds
    pop es
    cli
    in al, 0xa1
    mov bh, al
    or al, cl
    out 0xa1, al
    mov ax, 0x40
    mov fs, ax
    call .deadline
    sti
.channel:
    in al, dx
    cmp al, 0xff
    je .fail
    test al, 0x88
    jz .select
    call .within_deadline
    jb .channel
    jmp .fail
.select:
    mov dx, TASK_PORT
    add dx, 6
%ifdef RB_LBA28
    mov al, [ss:bp-43]          ; high four LBA28 bits
    or al, 0xe0
%else
    mov al, 0xe0                ; LBA, master, high nibble zero
%endif
    out dx, al
    call .settle
.ready:
    in al, dx
    test al, al
    jz .fail
    cmp al, 0xff
    je .fail
    and al, 0xc8
    cmp al, 0x40
    je .issue
    call .within_deadline
    jb .ready
    jmp .fail
.issue:
    mov dx, TASK_PORT
    add dx, 2
    mov al, 1
    out dx, al
    inc dx
    mov al, IO_LBA
    out dx, al
    inc dx
%ifdef RB_LBA28
    mov al, [ss:bp-45]
%else
    xor al, al
%endif
    out dx, al
    inc dx
%ifdef RB_LBA28
    mov al, [ss:bp-44]
%endif
    out dx, al
    add dx, 2
    mov al, bl
    out dx, al
    call .settle
.data_wait:
    in al, dx
    test al, 0x80
    jnz .again
    test al, 0x21
    jnz .fail
    test al, 8
    jnz .data
.again:
    call .within_deadline
    jb .data_wait
    jmp .fail
.data:
    mov dx, TASK_PORT
    push ecx
    mov cx, 256
    cld
%ifdef RB_HAS_WRITER
    cmp bl, 0x30
    jne .read
    push si
    mov si, di
    rep outsw
    pop si
    jmp short .transferred
.read:
%endif
    rep insw
.transferred:
    pop ecx
    call .settle
.complete:
    in al, dx
    test al, 0x80
    jnz .more
    test al, 0x21
    jnz .fail
    test al, 8
    jnz .more
    test al, 0x40
    jnz .ack
.more:
    call .within_deadline
    jb .complete
.fail:
    mov ax, 1
    jmp short .return
.ack:
    mov dx, TASK_PORT
    add dx, 7
    in al, dx                   ; acknowledge before BIOS floppy I/O
    and al, 0xe9
    cmp al, 0x40
    jne .fail
%ifdef RB_HAS_WRITER
    cmp bl, 0x30
    jne .ok
    mov bl, 0xe7                ; FLUSH CACHE on the same master
    mov al, bl
    out dx, al
    call .deadline
    call .settle
    jmp short .complete
%endif
.ok:
    xor ax, ax
.return:
    mov [bp-10], ax
    cli
    mov al, bh
    out 0xa1, al
    jmp short .done
.invalid:
    mov word [bp-10], 1
.done:
%ifdef RB_LBA28
    add sp, 8
%else
    add sp, 6
%endif
    popad
    pop fs
    pop es
    popf
    pop bp
    ret
.deadline:
    mov si, [fs:0x6c]
    mov ecx, 0x01000000
    ret
.within_deadline:
    dec ecx
    jz .expired
    mov ax, [fs:0x6c]
    sub ax, si
    cmp ax, 91
    ret
.expired:
    clc
    ret
.settle:
    mov dx, ALT_PORT
    in al, dx
    in al, dx
    in al, dx
    in al, dx
    ret

%ifdef RB_INSTALL_VIEW
; Both the C table indices and these absolute addresses come from the same layout.
install_lbas:
%ifdef RB_TRIO_MENU
%include "trio_menu_lbas.inc"
%elifdef RB_SETUP_TRIO
%include "setup_trio_lbas.inc"
%elifdef RB_SETUP_PAIR
%include "setup_pair_lbas.inc"
%elifdef RB_SETUP_FAT3
%include "setup_fat3_lbas.inc"
%elifdef RB_SETUP_RUN3
%include "setup_run3_lbas.inc"
%elifdef RB_SETUP_THIRD
%include "setup_third_lbas.inc"
%elifdef RB_SETUP_FOLLOW
%include "setup_follow_lbas.inc"
%elifdef RB_SETUP_SECOND
%include "setup_target_lbas.inc"
%elifdef RB_SETUP_SWITCH
%include "setup_switch_lbas.inc"
%elifdef RB_SETUP_HDD
%include "setup_hdd_lbas.inc"
%elifdef RB_INSTALLER_DRAFT
%include "installer_draft_lbas.inc"
%elifdef RB_SHARED_STAGE_REPAIR
%include "shared_stage_lbas.inc"
%elifdef RB_SHARED_FAT_REPAIR
%include "shared_fat_lbas.inc"
%elifdef RB_SHARED_MENU_INSTALL
%include "shared_menu_lbas.inc"
%elifdef RB_SHARED_DATA
%include "shared_data_lbas.inc"
%elifdef RB_WIN98_P3
%include "win98_p3_lbas.inc"
%elifdef RB_T15
%include "t15_lbas.inc"
%elifdef RB_MENU_MBR_ONLY
dd 0
%elifdef RB_THREE_INSTALL
%include "three_lbas.inc"
%elifdef RB_MENU_INSTALL
%include "menu_lbas.inc"
%elifdef RB_DOS_P1_SETUP
%include "dual_lbas.inc"
%elifdef RB_OSR2_INSTALL
%include "osr2_lbas.inc"
%else
%include "install_view_lbas.inc"
%endif
install_lbas_end:
%endif
