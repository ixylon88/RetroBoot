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
global _rb_menu_cache_ready, _rb_menu_cache_store, _rb_menu_cache_load
_rb_menu_cache_ready:
    pushf
    pushad
    push ds
    push es
    int 0x12
    cmp ax, 192                 ; complete physical range 20000h..2FFFFh
    jb .no
    xor ax, ax
    mov ds, ax
    mov ax, [040eh]
    test ax, ax
    jz .yes
    cmp ax, 03000h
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

%macro cache_copy 2
%1:
    push bp
    mov bp, sp
    pushf
    push ds
    push es
    pushad
    mov ax, [bp+4]
    cmp ax, 128
    jae %%done
    shl ax, 9
    cld
%if %2
    mov di, ax
    mov si, [bp+6]
    mov ax, 02000h
    mov es, ax
%else
    mov si, ax
    mov di, [bp+6]
    push ds
    pop es
    mov ax, 02000h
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
cache_copy _rb_menu_cache_store, 1
cache_copy _rb_menu_cache_load, 0
%endif
