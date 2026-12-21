; Replaces MOV word [1126h],0 after the eight stage descriptors are dispatched.
; DS is game SRAM. Preserve flags, all registers and C2 across the one-time copy.
bits 16
cpu 186
%include "stage_layout.inc"
%ifdef EXTRA_COLOURS
%ifndef MARGIN_TILES
%error "EXTRA_COLOURS requires MARGIN_TILES"
%endif
%endif
mov word [0x1126],0
pushf
pusha
push ds
push es
cld
mov bx,[0x3000]
%ifdef MARGIN_TILES
; Keep the full stage index for the extra bank. PUSHA already saved BP.
mov bp,bx
%endif
mov ax,bx
shr ax,2
add al,STAGE_ROM_BANK
and bx,3
shl bx,14
xor dx,dx
mov es,dx
mov [es:STAGE_BANK_CACHE],al
mov [es:STAGE_BLOCK_CACHE],bx
mov ah,al
in al,0xc2
push ax
mov al,ah
out 0xc2,al
mov dx,0x2000
mov ds,dx
%ifdef EXTRA_COLOURS
; T90 shares its palette copy with the lighting hook. Save the lookup
; offset and remap the original tile bank after the call. BP is the stage.
mov si,bp
shl si,12
mov [es:STAGE_EXTRA_LUT],si
mov ax,[bx+STAGE_LUT_BYTES+2]
shl ax,1
add si,ax
call 0x7000:STAGE_PALETTE_COPY
mov al,[es:STAGE_BANK_CACHE]
out 0xc2,al
%else
mov si,bx
add si,[bx+STAGE_LUT_BYTES+2]
mov di,0xfe00
mov cx,64
rep movsw
%endif
mov cx,[bx+STAGE_LUT_BYTES]
%ifdef MARGIN_TILES
; Transfer the first ten words with the prefix to offset the new setup cost.
sub cx,10
lea si,[bx+STAGE_LUT_BYTES+4+20]
mov di,STAGE_TILE_RAM+20
%else
lea si,[bx+STAGE_LUT_BYTES+4]
mov di,STAGE_TILE_RAM
%endif
rep movsw
%ifdef MARGIN_TILES
; Once per stage, read the margin patterns from CB:stage*0800 through C2.
; ES:8400..87FF (T90: 83A0..87FF) is above the cache and below tile 64.
; Restore C2 and all caller registers in the common tail below.
mov al,0xCB
out 0xc2,al
; WSC general DMA is idle in the original monochrome game.
; Set all DMA fields here. Source physical address 20000h + stage*2048.
mov ax,bp
shl ax,11
out 0x40,ax
mov al,2
out 0x42,al
%ifdef EXTRA_COLOURS
; Three more private patterns before tile 32, through the same DMA.
mov ax,0x83a0
out 0x44,ax
mov ax,1120+20
%else
mov ax,0x8400
out 0x44,ax
mov ax,1024+20
%endif
out 0x46,ax
mov al,0x80
out 0x48,al
; Match the T88 loader phase on the Mednafen V30MZ core.
nop
%endif
mov word [es:STAGE_MAGIC_CACHE],STAGE_MAGIC
pop ax
out 0xc2,al
pop es
pop ds
popa
popf
retf
