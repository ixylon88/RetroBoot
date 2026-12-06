; Cache the verified distribution sectors above the 64 KiB RetroBoot segment.
; The installer then needs just one floppy change, to the external rescue.
bits 16
cpu 386
segment _TEXT public align=16 class=CODE use16
global _rb_menu_screen
_rb_menu_screen:
    pushf
    pushad
    push ds
    push es
    mov ax, 3
    int 0x10
    pop es
    pop ds
    popad
    popf
    ret
%ifdef RB_MENU_SOURCE
; The Stage 2 repair also snapshots the file sectors starting at 30000h.
; Both conventional memory and the EBDA must leave the entire range free.
%ifndef RB_REVIEW_SECTORS
%define RB_REVIEW_SECTORS 0
%endif
%if RB_REVIEW_SECTORS > 128 || RB_REVIEW_SECTORS < 0
%error Invalid Stage 2 review segment
%endif
global _rb_menu_cache_ready, _rb_menu_cache_store, _rb_menu_cache_load
_rb_menu_cache_ready:
    pushf
    pushad
    push ds
    push es
    int 0x12
    cmp ax, 192 + (RB_REVIEW_SECTORS + 1) / 2
    jb .no
    xor ax, ax
    mov ds, ax
    mov ax, [040eh]
    test ax, ax
    jz .yes
    cmp ax, 03000h + RB_REVIEW_SECTORS * 32
    jb .no
.yes:
    pop es
    pop ds
    popad
    popf
    mov ax, 1
    ret
.no:
    pop es
    pop ds
    popad
    popf
    xor ax, ax
    ret

%macro cache_copy 4              ; name, store/load, segment, sector count
%1:
    push bp
    mov bp, sp
    pushf
    push ds
    push es
    pushad
    mov ax, [bp+4]
    cmp ax, %4
    jae %%done
    shl ax, 9
    cld
%if %2
    mov di, ax
    mov si, [bp+6]
    mov ax, %3
    mov es, ax
%else
    mov si, ax
    mov di, [bp+6]
    push ds
    pop es
    mov ax, %3
    mov ds, ax
%endif
    mov cx, 256
    rep movsw
%%done:
    popad
    pop es
    pop ds
    popf
    pop bp
    ret
%endmacro
cache_copy _rb_menu_cache_store, 1, 02000h, 128
cache_copy _rb_menu_cache_load, 0, 02000h, 128
%if RB_REVIEW_SECTORS
global _rb_stage_review_store, _rb_stage_review_load
cache_copy _rb_stage_review_store, 1, 03000h, RB_REVIEW_SECTORS
cache_copy _rb_stage_review_load, 0, 03000h, RB_REVIEW_SECTORS
%endif
%endif
