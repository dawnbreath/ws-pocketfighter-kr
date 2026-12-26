; T111: convert the fighter tiles before their sprites are published.
; The game publishes the sprites of a new pose, waits for VBlank and only then
; copies the tiles. The colour lookup made that copy last into the visible part
; of the frame, so new sprites were drawn with tiles of the old pose. The lookup
; now runs before the sprites are published and writes to SHADOW; the copier
; hook in VBlank only moves the finished tiles, and copier.asm is skipped.
;
; The game also set the sprite count to 0 while it built the sprite table, so a
; frame that began at that moment had no sprites at all. The table is now built
; in LIST and copied once it is complete, never on the lines where the display
; reads it.
; Lives in every image of the colour bank. DS=SS=ES=0 in the hook.
bits 16
cpu 186
%include "colour_layout.inc"
%define V_M 0xFD6A              ; 0xA55A = the colour hook is set up
%define VRAM 0x7000             ; 4bpp tiles 0x180..0x1FF
%define SHADOW 0xC000           ; 128 finished tiles
%define QUEUE 0xD000            ; slots to move, in upload order
%define COUNT 0xD080
%define STATE 0xD082
%define LIST 0xD200             ; the sprite table while it is built
%define BASE 0xD084             ; where the converter writes
%define BUSY 0x5AB1
%define READY 0x5AB2
%define MOVED 0x5AB3
%define MOVE 0x0498
%define SPRITES 0x0247          ; rest of the sprite hook after its first 7 bytes
%define CONVERT 0x0500          ; the copier hook
%ifdef TARGET
org 0x08A8
; from 056B, near-called for each changed tile: BX = slot. Returns DI. Clobbers AX.
target:
    mov di,bx
    shl di,5
    add di,[BASE]
    cmp word [STATE],BUSY
    jne .end
    push bx
    mov al,bl
    mov bx,[COUNT]
    mov [bx+QUEUE],al
    inc word [COUNT]
    pop bx
.end:
    ret

%if ($-$$)>0x38
%error no room
%endif
%elifdef COMPARE
; from 0541, jumped to for every slot: DS:SI = new tile, ES:DI = shown tile
; (2bpp). Unrolled, as most of the 128 slots do not change. Clobbers AX.
org 0x0DB4
%assign n 0
%rep 8
    mov ax,[si+n]
    cmp ax,[di+n]
    jne .changed
%assign n n+2
%endrep
    jmp near 0x0602             ; next slot
.changed:
    jmp near 0x054D             ; look the tile up
%if ($-$$)>0x4C
%error no room
%endif
%elifdef MOVER
; Move BP queued tiles, 4bpp and 2bpp, from SHADOW and from the staging buffer.
org MOVE
    mov bx,QUEUE
.tile:
    xor ah,ah
    mov al,[bx]
    inc bx
    shl ax,4
    mov dx,ax
    shl ax,1
    mov si,ax
    add si,SHADOW
    mov di,ax
    add di,VRAM
    mov cx,16
    rep movsw
    mov si,dx
    lea di,[si+0x3800]
    add si,0x0500
%rep 8
    movsw
%endrep
    dec bp
    jnz .tile
    ret
%if ($-$$)>0x38
%error no room
%endif
%elifdef PUBLISH
; near-called when the tiles are ready: CL = number of sprites. DS=ES=0.
org 0x09CC
    cmp word [V_M],0xA55A
    jne .end
    mov ch,cl                   ; lines that the copy takes
    shr ch,4
.wait:                          ; the display reads the table on line 142, and
    in al,2                     ; the tiles move on line 144
    cmp al,144
    jae .copy
    add al,ch
    cmp al,141
    jae .wait
.copy:
    mov ax,0x1000
    mov ds,ax
    mov di,[0x1032]             ; the shown table
    push es
    pop ds
    mov si,LIST
    xor ch,ch
    shl cx,1
    rep movsw
.end:
    ret
%if ($-$$)>0x33
%error no room
%endif
%elifdef BUILDER
; Bank 0x34, near-called from the sprite table builder at 4000:022C. ES=0.
org 0xFD70
hide:                           ; from 0249, was: out 5,al / out 6,al
    cmp word [es:V_M],0xA55A
    je .end
    out 5,al
    out 6,al
.end:
    ret
table:                          ; from 0258, was: mov di,[1032]
    mov di,[0x1032]
    cmp word [es:V_M],0xA55A
    jne .end
    mov di,LIST
.end:
    ret
%if ($-$$)>0x20
%error no room
%endif
%else
org 0x0F20
    jmp near sprites            ; from 0240, far-called before ports 5 and 6 are set
    jmp near start              ; from 0503, near-called by CONVERT
sprites:
%ifdef STEP                     ; T112: talk.asm prepares and shows these sprites
    cmp byte [ss:STEP],1
    je .talk
%endif
    push cx
    push cs
    call .original
    xor ax,ax
    mov ds,ax
    cld
    cmp word [V_M],0xA55A
    jne .end
    cmp byte [FIGHT_ACTIVITY],0
    je .end
    cmp word [STATE],READY      ; prepared, but never moved: convert those again
    jne .fresh
    mov [STATE],ax
    mov cx,[COUNT]
    jcxz .fresh
    mov si,QUEUE
    xor bx,bx
.again:
    lodsb
    mov bl,al
    or byte [bx+CONTEXT_MAP_BASE],0x80
    loop .again
.fresh:
    mov word [COUNT],0
    mov word [STATE],BUSY
    mov al,[FIGHT_ACTIVITY]
    push ax
    push cs
    call CONVERT
    pop ax
    mov [FIGHT_ACTIVITY],al     ; only the copier itself renews the lease
    mov word [STATE],READY
.end:
    pop cx
    call 0x09CC
.talk:
    retf
.original:
    cld
    xor ax,ax
    mov ds,ax
    mov es,ax
    jmp near SPRITES

start:
    mov ax,ss
    mov ds,ax
    xor ax,ax
    mov es,ax
    mov word [BASE],SHADOW
    mov ax,[STATE]
    cmp ax,BUSY
    je .convert
    mov word [BASE],VRAM
    mov word [STATE],0
    cmp ax,READY
    jne .convert
    cmp word [V_M],0xA55A
    jne .convert
    cmp byte [FIGHT_ACTIVITY],0
    je .convert
    mov byte [FIGHT_ACTIVITY],90
    mov word [STATE],MOVED      ; copier.asm has nothing left to do
    mov bp,[COUNT]
    or bp,bp
    jz .moved
    call MOVE
.moved:
    pop ax                      ; leave CONVERT: return address, ES, DS
    pop es
    pop ds
    retf
.convert:
    ret
%ifdef STEP
; T112, from menu_tiles.asm in each VBlank: a pose of the talk is ready.
times 0xCC-($-$$) nop
    cmp byte [STEP],3
    jne .none
    dec byte [STEP]
    mov bp,[COUNT]
    jmp MOVE
.none:
    ret
%endif
%if ($-$$)>0xE0
%error no room
%endif
%endif
