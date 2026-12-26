; T113: the shades of the story are all black, but the hook showed them dark brown,
; so the next picture was visible while the game still kept the window black.
; Bank 0B, near-called in place of `cmp byte [PHASE],2` in pictures.asm, whose
; flags it returns. DS=ES=0.
bits 16
cpu 186
%define IMG 0xFD00
%define PALETTE 0xFE00
%define PHASE 0xD0A2
%define TEXT_FRAME 0x1B11
org AT
cmp byte [PHASE],2
je .end                         ; put does it
mov al,[TEXT_FRAME]
and al,0x1E
cmp al,0x10
jne .flags
cmp word [IMG+4],0x7777         ; all black: the window, too
jne .flags
cmp word [IMG+6],0x7777
jne .flags
mov bl,[IMG+3]                  ; not while the screen is white or coming back
cmp bl,0xF0
jb .flags
xor ax,ax
mov di,PALETTE
mov cx,4*16
rep stosw
.flags:
cmp byte [PHASE],2
.end:
ret
%if ($-$$)>ROOM
%error no room
%endif
