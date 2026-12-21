; Replaces MOV word [1126h],0 after the eight stage descriptors are dispatched.
; DS is game SRAM. Preserve flags, all registers and C2 across the one-time copy.
bits 16
cpu 186
%include "stage_layout.inc"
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
mov si,bx
add si,[bx+STAGE_LUT_BYTES+2]
mov di,0xfe00
mov cx,64
rep movsw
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
; Once per stage, read 32 patterns from CB:stage*0800 through C2.
; ES:8400..87FF lies between the cache ending at 8385 and tile 64.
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
mov ax,0x8400
out 0x44,ax
mov ax,1024+20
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
