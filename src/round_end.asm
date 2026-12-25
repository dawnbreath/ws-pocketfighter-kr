; T107: keep fighter colours after the HUD disappears, and colour the gems.
; Sits in the free space at 071E of every copy of the colour hook (col.asm).
; DS=ES=0, DF clear, CS is the C2 window.
bits 16
cpu 186
org 0x0720
%include "stage_layout.inc"
%define IMG 0xFD00
%define V_T 0xFD68
%define V_B1 0xFD72
%define V_B2 0xFD74
%define DEFT 0x0C00
; Replaces "mov word [V_T],DEFT" after the HUD name lookup. A round end removes
; the names, so the lookup returns 0 (or a chance match on one side only).
keep:
mov word [V_T],DEFT
mov ax,[V_B1]                   ; the usual frame: nothing new
cmp ax,[KEEP_P1]
jne .check
mov ax,[V_B2]
cmp ax,[KEEP_P2]
jne .check
ret
.check:
xor ax,ax
cmp word [STAGE_MAGIC_CACHE],STAGE_MAGIC
jne .forget
test byte [0x1011],0x20         ; same battle map test as stage_light.asm
jz .forget
mov ax,[V_B1]
mov dx,[V_B2]
or ax,ax
jz .old
or dx,dx
jz .old
mov [KEEP_P1],ax
mov [KEEP_P2],dx
ret
.old:
mov ax,[KEEP_P1]
or ax,ax
jz .done
mov [V_B1],ax
mov ax,[KEEP_P2]
mov [V_B2],ax
mov word [IMG+36],1             ; rebuilt every frame; lets fighter_palettes run
.done:
ret
.forget:
mov [KEEP_P1],ax
ret

; Replaces the call of fighter_palettes: that routine, then the gem colours,
; then the white fade that the scene ramps already follow.
colours:
call near FIGHTER_PALETTES
cmp byte [IMG+3],0xF0
jb .write
cmp word [0xFFEA],0xF98         ; already there
je .end
.write:
push cs
pop ds
mov si,GEM_COLOURS
mov di,0xFFEA                   ; row 15, colours 5..15
mov cx,11
rep movsw
push es
pop ds
mov bl,[IMG+3]
shr bl,4                        ; 15 normal .. 0 white
cmp bl,15
je .end
mov di,0xFFEA
mov cx,11
call blend
mov ax,[V_B1]
or ax,[V_B2]
jz .end
mov di,0xFF80                   ; rows 12 and 13
mov cx,32
call blend
.end:
ret
; Each component c becomes 15-(15-c)*BL/15.
blend:
push cx
mov dx,[di]
xor si,si
mov cx,3
.part:
mov al,dl
and al,15
xor al,15
mul bl
mov bh,15
div bh
xor al,15
and ax,15
or si,ax
ror si,4
shr dx,4
loop .part
ror si,4                        ; three nibbles went in from the low end
mov [di],si
add di,2
pop cx
loop blend
ret
%if ($-$$)>0xE0
%error no room
%endif
