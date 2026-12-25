; T106 revision 5: more battle background tiles in tile bank 0.
; The rolling resync in col.asm (0327) copies the game's 2bpp tiles to bank 0.
; In battle, slots 1..LIMIT-1 only mirror the monochrome stage tiles, which no
; map refers to since T77. Keep coloured tiles there instead.
; Entered by a jump at 0341 in every copy of the colour hook. DS=ES=0, BX is
; the cursor (a multiple of 32). CS is the C2 window, so read through C3.
bits 16
cpu 186
org 0x3F0
%include "stage_layout.inc"
%ifdef PORTRAITS
%include "colour_layout.inc"
%endif
%define CURSOR_FIGHT 0x347
%define CONVERT 0x34E
%define SKIP 0x393
cmp word [STAGE_MAGIC_CACHE],STAGE_MAGIC
jne .off
test byte [0x1011],0x20         ; same battle map test as stage_light.asm
jz .off
mov al,[STAGE_EXTRA_LUT+1]
inc al                          ; stage*16+1: never zero
cmp al,[STAGE_LOW_OWNER]
jne .copy
cmp bx,[STAGE_LOW_LIMIT]
%ifdef KEEP_COLOURS
jae .battle
%else
jae .native
%endif
jmp near SKIP
%ifdef KEEP_COLOURS
; T107: the last fighter tiles stay coloured after the fight copier stops.
.battle:
cmp bx,0x180
jb .native
cmp word [KEEP_P1],0
je .native
jmp near SKIP
%endif
.off:
mov byte [STAGE_LOW_OWNER],0
.native:
%ifdef PORTRAITS
; T108: a portrait is in memory, so convert through portraits.asm in bank 09.
mov ax,[PORTRAIT_OWN]
or ax,[PORTRAIT_OWN+2]
jz .normal
cmp bx,0x180
jb .portraits
cmp byte [FIGHT_ACTIVITY],0
jne .fight
.portraits:
in al,0xc3
push ax
mov al,0xC9
out 0xc3,al
call 0x3000:3
pop ax
out 0xc3,al
jmp near SKIP
.normal:
%endif
cmp bx,0x180
jae .fight
jmp near CONVERT
.fight:
jmp near CURSOR_FIGHT
; First hook call with this battle map on screen: copy the whole set at once.
; It replaces the conversion of 32 tiles in that call. Later calls skip these
; slots, so a battle opens a few frames earlier; the fight itself is unchanged.
.copy:
mov [STAGE_LOW_OWNER],al
in al,0xc3
push ax
mov al,[STAGE_BANK_CACHE]
sub al,STAGE_ROM_BANK-STAGE_LOW_BANK
out 0xc3,al
mov si,[STAGE_BLOCK_CACHE]
push ds
mov ax,0x3000
mov ds,ax
mov cx,[si]                     ; the unused place of tile 0 holds LIMIT
pop ds
mov [STAGE_LOW_LIMIT],cx
lea ax,[si+32]
out 0x40,ax
mov al,3
out 0x42,al
mov ax,0x4020
out 0x44,ax
mov ax,cx
dec ax
shl ax,5
out 0x46,ax
mov al,0x80
out 0x48,al
pop ax
out 0xc3,al
ret
