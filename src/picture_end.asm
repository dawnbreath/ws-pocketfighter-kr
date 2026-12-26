; T113: a picture of T112 leaves. The game makes all its shades black and then
; fades the whole screen to white. The colour hook writes its rows again in each
; step of the fade, four or five of 16 colours, so pieces of the picture showed on
; black. As soon as that fade starts, the cells are emptied.
; While a picture is on the screen, the hook must not write its rows either: they
; take so long that put comes after the first lines, which flashed in the colours
; of the hook in each step of a fade. Only when the frame around the picture or the
; whole screen changes, the hook has to write them.
; Bank 0B, near-called in place of `fade` in shown (pictures.asm). DS=ES=0.
bits 16
cpu 186
%define IMG 0xFD00
%define LEVEL 0xD0A3            ; FADE of pictures.asm: 0 = black
%define ENTRY 0xD0A4
%define R_COLS 4
%define R_MAP 6
%define EMPTY 0x117E
%define PHASE 0xD0A2
%define CACHE 0xFD80
org AT
jmp short start
forget:                         ; the first line of forget in pictures.asm
xor al,al
mov [PHASE],al
mov [SKIP],al
; The hook writes its rows in the next VBlank. In a flash or in the dark the next
; picture must not appear in the old colours until then.
xor ax,ax
test byte [IMG+7],0x70          ; lightest shade of palette 1
jz .white
mov al,[IMG+7]
xor al,0x70
test al,0x70
jnz .kept
mov ax,0x0FFF
.white:
xor ax,0x0FFF
mov di,0xFE00
mov cx,8*16
rep stosw
mov di,0xFE00+10*32
mov cl,5*16
rep stosw
.kept:
ret
start:
mov ax,[IMG]                    ; brightness of the screen
rol ax,3
xor ax,[IMG+2]
rol ax,3
xor ax,[IMG+20]                 ; palettes 8 and 15; 9 is beside the picture
rol ax,3
xor ax,[IMG+34]
xchg ax,[FRAME]
cmp ax,[FRAME]
mov al,1
je .skip
dec ax
cmp al,[SKIP]
je .skip                        ; the hook has written them in this VBlank
not word [CACHE]                ; in the next one
.skip:
mov [SKIP],al
call FADE
cmp byte [LEVEL],0
jne .end
cmp byte [IMG+3],0xF0
jae .end
mov bx,[ENTRY]
mov di,[cs:bx+R_MAP]
mov ax,EMPTY
cmp word [cs:bx+R_COLS],28
je .full
mov ax,[di-2]                   ; like the cells beside it
.full:
mov dx,10
.row:
mov cx,[cs:bx+R_COLS]
push di
rep stosw
pop di
add di,64
dec dx
jnz .row
pop ax                          ; do not go on to put
jmp near FORGET
.end:
ret
%if ($-$$)>ROOM
%error no room
%endif
