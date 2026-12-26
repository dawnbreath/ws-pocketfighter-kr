; T113: palette 9 of the colour hook is the window of the story and the cells
; beside its pictures. The hook gave them its brown ramp: a black window was dark
; red, a white one yellow. With the text frame on the screen it gets NEUTRAL.
; Near-called in place of `add cx,[0xFD68]`: CX = ramp, BX = palette. Three gaps.
bits 16
cpu 186
%ifdef FIRST
org FIRST
add cx,[0xFD68]
cmp bl,9
db 0x74, SECOND-FIRST-9         ; je
ret
%elifdef SECOND
org SECOND
mov al,[0x1B11]                 ; a map cell of the frame, palette 8
and al,0x1E
cmp al,0x10
jmp near LAST
%elifdef LAST
org LAST
jne .end
mov cx,NEUTRAL
.end:
ret
%else
dw 0xFFF,0xDDE,0xBBD,0x99B,0x668,0x446,0x113,0x000
%endif
