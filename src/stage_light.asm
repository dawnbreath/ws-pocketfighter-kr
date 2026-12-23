; Called only on changed palette inputs; DS=ES=0. Preserve C2; the caller
; restores registers at VBlank exit. Column 8 of the display map identifies
; converted stage cells: the camera clears columns 0-3 or 28-31 at the map's
; ends (T90-T105 tested column 0 and lost the stage colours there). T90 also uses slots 5..15 in rows 4..7.
bits 16
cpu 186
%include "stage_layout.inc"
cmp word [STAGE_MAGIC_CACHE],STAGE_MAGIC
jne .done
in al,7
and al,15
cmp al,2
jne .done
test byte [0x1011],0x20
jz .done
mov dx,[0xfd04]
xor bp,bp
mov cx,4
.shade:
mov bx,dx
and bx,7
shr bx,1
mov al,[bx+0xfd00]
jnc .even
shr al,4
.even:
and ax,15
add bp,ax
shr dx,4
loop .shade
mov ax,60
sub ax,bp
shr ax,2
%ifdef EXTRA_COLOURS
; Each lighting record starts at stage*4096 + brightness*256.
shl ax,8
add ax,[STAGE_EXTRA_LUT]
mov si,ax
in al,0xc2
push ax
push ds
mov ax,0x2000
mov ds,ax
call 0x7000:STAGE_PALETTE_COPY
%else
shl ax,7
add ax,[STAGE_BLOCK_CACHE]
mov si,ax
in al,0xc2
push ax
mov al,[STAGE_BANK_CACHE]
out 0xc2,al
push ds
mov ax,0x2000
mov ds,ax
mov di,0xfe00
mov cx,64
rep movsw
%endif
pop ds
pop ax
out 0xc2,al
.done:
retf

%ifdef EXTRA_COLOURS
times STAGE_PALETTE_COPY - 0xFF63 - ($-$$) db 0xff
; Shared by the loader and the existing VBlank light hook. DS=2000,
; ES=0, SI=record. Clobbers AX,CX,DX,SI,DI and C2 (saved by caller).
; The first 64 colours go to rows 0..3. Preserve HUD indices 0..4.
mov al,0xca
out 0xc2,al
mov ax,si
out 0x40,ax
mov al,2
out 0x42,al
mov ax,0xfe00
out 0x44,ax
mov ax,128
out 0x46,ax
mov al,0x80
out 0x48,al
add si,128
mov di,0xfe80
mov dx,4
.more:
add di,10
mov cx,11
rep movsw
dec dx
jnz .more
retf
%endif
