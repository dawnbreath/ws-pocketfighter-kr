; T112: coloured ending, prologue and credits pictures.
; The end of the colour hook calls this through the C3 window. The first lines
; are talk.asm in bank 09: it calls the tail of portraits.asm, then moves the
; window to bank 0B under the running code.
; A picture is recognised by two of its 2bpp tiles. Every cell gets a 4bpp tile
; of its own in tile bank 1, where the battle keeps its stage: planes 0 and 1
; are the game's shades, planes 2 and 3 choose one of four materials. When all
; are ready and the sum over the source is right, the map is switched at once.
; When the game writes the map again, the picture is forgotten.
bits 16
cpu 186
org AT
%include "stage_layout.inc"
%define IMG 0xFD00              ; copy of the monochrome palette ports
%define CACHE 0xFD80
%define PALETTE 0xFE00
%define FRONT 0x1800+2*64       ; the picture is in rows 2 to 11
%define FIRST 64                ; first tile, at 0x8800
%define MAP_BUFFER 0xB300       ; words of all cells
%define COLOURS 0xB600          ; 13 rows, faded
%define VALID 0xD0A0            ; word, tells that the state below is set up
%define PHASE 0xD0A2            ; 0 none, 1 converting, 2 shown, 3 and 4 ready
%define FADE 0xD0A3             ; brightness of COLOURS, 0 to 6
%define ENTRY 0xD0A4            ; its record in TABLE
%define CELL 0xD0A6
%define SOURCE 0xD0A8           ; next byte of its data
%define SUM 0xD0AA
%define CELL_AT 0xD0AC          ; map address of the next cell
%define LEFT 0xD0AE             ; cells left in this map row
%define SIDES 0x0113            ; colour left and right of a picture
%define BACK 0x1000             ; background map
%define BLANK 0x117E            ; empty cell in the colours of the text frame
%define FLAGS 0x8000            ; col.asm: 1 = shade 0 is opaque
%define A_FRAME 22              ; cells in one VBlank
; Records: sum, data, columns, map address, data bank
%define R_SUM 0
%define R_DATA 2
%define R_COLS 4
%define R_MAP 6
%define R_BANK 8
%define RECORD 10

times 4 nop                     ; talk.asm
mov al,0xCB
out 0xC3,al
xor ax,ax
mov ds,ax
mov es,ax
cld
cmp word [VALID],0x5AC3
je .valid
mov word [VALID],0x5AC3
mov [PHASE],al
.valid:
mov al,[TEXT_FRAME]
and al,0x1E
cmp al,0x10
jne .no_text
call text
.no_text:
xor ax,ax
test byte [BATTLE_MAP],0x20
jz .outside
cmp [PHASE],al
je .end
call forget
.end:
retf
.outside:
in al,0xC2
push ax
cmp byte [PHASE],2
je .shown
ja .ready
cmp byte [PHASE],1
je .converting
call find
jmp short .done
.shown:
call shown
jmp short .done
.ready:
call appear
jmp short .done
.converting:
call convert
.done:
pop ax
out 0xC2,al
retf

; Letters of the story are sprites of palette 15. The rolling resync needs up
; to 16 VBlanks for a new one, and it showed the old tile until then.
text:
in al,4
xor ah,ah
shl ax,9
mov bp,ax                       ; sprite table
in al,6
xor ah,ah
mov cx,ax
jcxz .end
.sprite:
mov bx,[ds:bp]
add bp,4
mov al,bh
and al,0x0E
cmp al,0x0E
jne .next
and bx,0x1FF
mov si,bx
mov di,bx
shl si,4
add si,0x2000
shl di,5
add di,0x4000
%assign n 0
%rep 8
mov ax,[si+n]
cmp ax,[di+n*2]
jne .convert
%assign n n+2
%endrep
xor ax,ax
cmp ax,[di+2]
jne .convert
cmp ax,[di+18]
je .next
.convert:
mov dl,8
.line:
movsw
xor ax,ax
stosw
dec dl
jnz .line
.next:
loop .sprite
.end:
ret

appear.wait:
mov byte [PHASE],4
ret

forget:
mov byte [PHASE],0
not word [CACHE]                ; the hook builds its own rows again
ret

; Look at two cells for the tiles of a picture.
find:
mov si,[FRONT+MARK_A]
call hash
mov bx,dx
mov si,[FRONT+MARK_B]
call hash
rol bx,1
xor bx,dx
mov ax,bx
push cs
pop es
mov di,MARKS
mov cx,PICTURES
repne scasw
push ds
pop es
jne .end
sub di,MARKS+2
mov ax,di
mov bx,di
shl ax,2
add bx,ax                       ; word index*5 = RECORD
add bx,TABLE
mov [ENTRY],bx
xor ax,ax
mov [CELL],ax
mov [SUM],ax
mov [STAGE_MAGIC_CACHE],ax      ; the stage tiles go; stage_load.asm loads all
mov ax,[cs:bx+R_DATA]
mov [SOURCE],ax
mov ax,[cs:bx+R_MAP]
mov [CELL_AT],ax
mov ax,[cs:bx+R_COLS]
mov [LEFT],ax
mov byte [PHASE],1
.end:
ret

; DX = hash of the tile of map word SI
hash:
and si,511
shl si,4
add si,0x2000
lodsw
mov dx,ax
%rep 7
lodsw
rol dx,3
xor dx,ax
%endrep
ret

convert:
mov bx,[ENTRY]
mov al,[cs:bx+R_BANK]
out 0xC2,al
mov ax,[CELL]
shl ax,5
add ax,0x8000+FIRST*32
mov di,ax
mov bx,[SOURCE]
mov dx,[SUM]
mov cx,A_FRAME
.cell:
push cx
mov bp,[CELL_AT]
mov si,[ds:bp]
add dx,si
mov ax,0x2000
mov ds,ax                       ; DS = picture data, ES = 0
mov cl,[bx]
inc bx
; the new map word
mov ax,si
and ax,0xC000
or ax,0x2000+FIRST
mov ch,cl
and ch,15
shl ch,1
or ah,ch
mov bp,[es:CELL]
add ax,bp
shl bp,1
mov [es:bp+MAP_BUFFER],ax
and si,511
shl si,4
add si,0x2000
or cl,cl
js .mask
mov bp,0
test cl,0x10
jz .plane3
or bp,0x00FF
.plane3:
test cl,0x20
jz .plain
or bp,0xFF00
.plain:
%rep 8
mov ax,[es:si]
add dx,ax
rol dx,1
stosw
mov ax,bp
stosw
inc si
inc si
%endrep
jmp short .next
.mask:
%rep 8
mov ax,[es:si]
add dx,ax
rol dx,1
stosw
mov ax,[bx]
stosw
inc si
inc si
inc bx
inc bx
%endrep
.next:
xor ax,ax
mov ds,ax
; The plain tile, too: the rolling resync is slower than the picture appears.
push di
push bx
sub si,16
mov bx,si
sub bx,0x2000
shr bx,4
mov ah,[bx+FLAGS]
shl bx,5
lea di,[bx+0x4000]
mov bl,ah
dec bl
mov cx,8
.line:
lodsw
stosw
or al,ah
not al
xor ah,ah
or bl,bl
jz .opaque
xor al,al
.opaque:
stosw
loop .line
pop bx
pop di
pop cx
inc word [CELL]
inc word [CELL_AT]
inc word [CELL_AT]
dec word [LEFT]
jnz .loop
; next map row
push bx
mov bx,[ENTRY]
mov ax,[cs:bx+R_COLS]
mov [LEFT],ax
shl ax,1
neg ax
add ax,64
add [CELL_AT],ax
mov ax,[CELL_AT]
pop bx
cmp ax,FRONT+10*64
jae .ready
.loop:
dec cx
jz .later
jmp near .cell
.later:
mov [SOURCE],bx
mov [SUM],dx
ret
.ready:
mov [SOURCE],bx                 ; the colours follow
mov bx,[ENTRY]
mov byte [PHASE],0
cmp dx,[cs:bx+R_SUM]
jne .end                        ; not complete yet, or another picture
mov byte [PHASE],3
mov byte [FADE],255
jmp near fade                   ; the colours now, the map in the next VBlank
.end:
ret

appear:
cmp byte [IMG+3],0xF0           ; not while the screen comes back from white:
jb fade.end                     ; the hook then writes its rows all the time
cmp byte [PHASE],3
je appear.wait                        ; and once more in this VBlank
call fade
call put
mov byte [PHASE],2
mov bx,[ENTRY]
mov si,MAP_BUFFER
mov di,[cs:bx+R_MAP]
mov dx,10
.row:
mov cx,[cs:bx+R_COLS]
push di
rep movsw
pop di
add di,64
dec dx
jnz .row
; The stage of the last talk or fight is still on the map behind the text frame, which
; has a few open dots.
mov di,BACK
mov cx,18*32
.back:
mov al,[di+1]
and al,0x3C
cmp al,0x10                     ; palettes 8 and 9 belong to the frame
je .kept
mov word [di],BLANK
.kept:
inc di
inc di
loop .back
ret

; Keep the colours of the picture, as bright as the game shows it now.
shown:
mov bx,[ENTRY]
mov di,[cs:bx+R_MAP]
mov cx,[cs:bx+R_COLS]
mov ax,[MAP_BUFFER]
cmp ax,[di]
jne .gone
mov si,cx
mov ax,si
shl ax,2
add si,ax
shl si,1                        ; 5 rows
mov ax,[si+MAP_BUFFER]
cmp ax,[di+5*64]
jne .gone
shl si,1
mov ax,[si+MAP_BUFFER-2]        ; the last cell
add di,cx
add di,cx
cmp ax,[di+9*64-2]
je .here
.gone:
jmp near forget
.here:
call fade
jmp near put

; COLOURS as bright as the picture is now
fade:
mov bx,[ENTRY]
mov al,[IMG+7]                  ; lightest shade of palette 1: 1, 7 when black
shr al,4
and ax,7
sub al,7
neg al
cmp al,6
jbe .fade
mov al,6
.fade:
cmp al,[FADE]
je .end
mov [FADE],al
push ax
mov al,[cs:bx+R_BANK]
out 0xC2,al
pop bx
shl bx,4
add bx,DIM
mov si,[SOURCE]
mov di,COLOURS
mov bp,13*16
mov ax,0x2000
mov ds,ax
.colour:
lodsw
mov cx,ax
and al,15
cs xlatb
mov dl,al
mov al,cl
shr al,4
cs xlatb
shl al,4
or dl,al
mov al,ch
cs xlatb
mov ah,al
mov al,dl
stosw
dec bp
jnz .colour
xor ax,ax
mov ds,ax
.end:
ret

put:
mov si,COLOURS+2
mov di,PALETTE+2                ; colour 0 may be the backdrop
mov cx,8*16-1
rep movsw
mov di,PALETTE+10*32
mov cx,5*16
rep movsw
mov ax,SIDES
cmp byte [FADE],3
jae .sides
xor ax,ax
.sides:
mov [PALETTE],ax               ; the backdrop: prologues switch the back map off
mov [PALETTE+9*32],ax
mov [PALETTE+9*32+8],ax
ret

; Colour part*brightness/6
DIM:
%assign b 0
%rep 7
%assign n 0
%rep 16
db (n*b+3)/6
%assign n n+1
%endrep
%assign b b+1
%endrep
TABLES:
%if ($-$$)>ROOM
%error no room
%endif
