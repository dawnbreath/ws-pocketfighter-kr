; T114: the small portraits of the select screen. opening.asm (bank 0B) treats the
; screen as one more scene of the film; these two routines are what differs.
; The two tiles that name a scene stay loaded after the screen has gone, so
; `guard` also asks for a cell of its map. `each` writes tiles that the resync or
; the game overwrites: three cells that must keep tile bank 0 (battle_map.asm
; looks at them) and the sprites of Gouki or Dan.
bits 16
cpu 186
org AT
%define HEAD 0xD0B6             ; the record of the scene
%define HEAD_BANK 0xD0BE
%define SCENE 0xD0BF            ; 1 with these tiles means the ranking to blank_screen.asm
%define ROUND 0xD0C3
%define HIDDEN_ON 0xD0CB        ; see select_keep.asm
%define IMG 0xFD00
%define CELL 0x1000+4*64+16*2   ; top left cell of Ryu
%define HIDDEN 0x1BC            ; first of twelve tiles of the hidden fighters

guard:                          ; instead of the second call of hash: DX
call HASH
mov ax,[CELL]
cmp ax,NEW
je .select
and ax,0x1FFF
cmp ax,OLD
jne .end
.select:
not dx
.end:
ret

each:                           ; instead of cmp byte [ROUND],0; DS=ES=0
cmp word [HEAD],RECORD
jne .done
cmp byte [HEAD_BANK],RECORD_BANK
jne .done
mov byte [SCENE],2
cmp word [CELL],NEW
jne .done
mov al,LOW_BANK
mov si,LOW_TILES
mov di,0x4000+LOW_FIRST*32
mov cx,LOW_COUNT*16
call copy
mov si,0x2000+(HIDDEN+MARK)*16
call HASH
xor bx,bx                       ; 0, or 1 with Gouki, 2 with Dan
mov si,GOUKI
cmp dx,GOUKI_HASH
je .gouki
mov si,DAN
cmp dx,DAN_HASH
jne .plain
inc bx
.gouki:
inc bx
mov al,HIDDEN_BANK
mov di,0x4000+HIDDEN*32
mov cx,12*16
call copy
.plain:
mov [HIDDEN_ON],bl
; Entries 5 to 15 of the palettes, for the brightness of one black shade.
mov al,[SHADE+(SHIFT>>3)]
%if SHIFT & 4
shr al,4
%endif
and ax,7
shr al,1
mov si,ax
mov al,[si+IMG]
jnc .low
shr al,4
.low:
and al,15
xor al,15
mov ah,(ROWS+2)*COUNT
mul ah
shl ax,1
add ax,TABLES
mov si,ax
mov bp,LIST
mov dx,ROWS
.row:
mov al,[cs:bp]
inc bp
call row
dec dx
jnz .row
dec bx
js .bank
imul ax,bx,COUNT*2
add si,ax
mov al,HIDDEN_ROW
call row
.bank:
mov al,[HEAD_BANK]
out 0xC2,al
.done:
cmp byte [ROUND],0
ret

row:                            ; AL = palette, SI = its colours
xor ah,ah
shl ax,5
add ax,0xFE00+FIRST*2
mov di,ax
mov al,TABLE_BANK
mov cx,COUNT
copy:
out 0xC2,al
mov ax,0x2000
mov ds,ax
rep movsw
xor ax,ax
mov ds,ax
ret
LIST:                           ; the numbers of the palettes
