; T108: coloured portraits and small fighters outside battles.
; Runs from bank 09 through the C3 window (segment 3000), called by the colour
; hook (portrait_stub.asm, stage_tiles.asm). Fighters are in game order.
; Portrait tiles are recognised by a hash of the game's 2bpp copy, so a slot
; that the game reuses goes back to the plain conversion by itself.
bits 16
cpu 186
org 0
%include "stage_layout.inc"
%include "colour_layout.inc"
%define IMG 0xFD00
%define CACHE 0xFD80
%define V_B1 0xFD72
%define V_B2 0xFD74
%define CTXMAP 0x8300
%define FLAGS 0x8000
%define PALETTE 0xFE00
%define SHARDS 0xD0             ; class tables, one bank per hash nibble
%define MORE 0xC5               ; second colour table (more_colours.asm)
%ifdef SHORT_ROWS               ; T109: a row has a sum and the last word of its source
%define STRIDE 40
%define SOURCE 4
%define MORE_HALF 19            ; half a row of the second table
%define MORE_ROWS 0x0D48
%else
%define STRIDE 52
%define SOURCE 16
%define MORE_HALF 25
%define MORE_ROWS 0x0C00
%endif
; State, in the free space between the resync flags and the context map.
%define SCREEN 0x8214
%define LOSER 0x8215
%define QUOTA 0x8217
%define CURSOR 0x8218
%define CONTEXT1 0x8219         ; colour table contexts of the small fighters
%define CONTEXT2 0x821A
%define SHOWN_AT 0x8238         ; where the mark was on the map
%define LINE 0x823A             ; next map line of other_side
%define WAITING 0x823C          ; frames left to hide the right portrait, 0 = no
%define REFRESH 0x823B          ; next fighter slot to convert again anyway
%define COLOURS 0x8220          ; 12 words
%define DONE8 0x8280            ; short hash of each converted fighter tile
jmp near tail
; Entry 3: convert the 32 tiles from BX (instead of CONVERT in col.asm).
batch:
cmp byte [PORTRAIT_USED],0
je .run
cmp byte [SCREEN],2
jne .stable
cmp byte [PORTRAIT_OWN+2],0
je .run
.stable:
; A portrait on screen: every second frame will do. T113: its own counter, as
; each step of a fade sets RESYNC_LEFT again and the turn never came.
%ifndef TURN
%define TURN RESYNC_LEFT
%endif
test byte [TURN],1
jnz .run
sub bx,32                       ; the caller adds 32
retf
.run:
push bx
mov cx,32
.tile:
push cx
push bx
cmp bx,0x180
jae .sprite
cmp bx,RIGHT_BASE-1
jb .portrait
cmp byte [WAITING],1
jbe .portrait
jmp near .next
.sprite:
cmp byte [PORTRAIT_USED],0
je .portrait
test byte [bx+CTXMAP-0x180],15
jnz .next                       ; fighters below
.portrait:
mov si,bx
shl si,4
add si,0x2000
call hash
mov si,3
.group:
mov al,[si+PORTRAIT_OWN]
or al,al
jz .no
call find_tile
jne .no
mov si,di
mov di,bx
shl di,5
add di,0x4000
call copy32
jmp short .next
.no:
dec si
jns .group
mov si,bx
shl si,4
add si,0x2000
mov di,bx
shl di,5
add di,0x4000
mov dx,8
cmp byte [bx+FLAGS],1
je .opaque
.plain:
lodsw
stosw
xor ax,ax
stosw
dec dx
jnz .plain
jmp short .next
.opaque:
lodsw
stosw
or al,ah
not al
xor ah,ah
stosw
dec dx
jnz .opaque
.next:
pop bx
pop cx
inc bx
dec cx
jz .done
jmp near .tile
.done:
pop bx
retf

; AL = fighter+1, SI = group, BX = slot, DX = hash of its 2bpp tile.
; ZF set: DI = the coloured tile. Keeps BX, DX, SI.
find_tile:
push bx
push si
shl si,1
mov di,bx
sub di,[cs:si+BASES]
jb .miss
dec al
mov bl,al
xor bh,bh
shl bx,1
test byte [cs:si+KINDS],1
jnz .cropped
cmp di,[cs:bx+COUNTS]
jae .miss
jmp short .check
.cropped:
cmp di,[cs:bx+CROP_COUNTS]
jae .miss
add di,[cs:bx+CROPS]
mov al,[cs:di]
xor ah,ah
mov di,ax
.check:
mov si,[cs:bx+HASHES]
add si,di
add si,di
cmp dx,[cs:si]
jne .miss
shl di,5
add di,[cs:bx+TILES]
cmp ax,ax
pop si
pop bx
ret
.miss:
or sp,sp                        ; clears ZF
pop si
pop bx
ret

; CS:SI to 0:DI
copy32:
push ds
push cs
pop ds
mov cx,16
rep movsw
pop ds
ret

; CX words from CS:SI to 0:DI
rom_words:
push ds
push cs
pop ds
rep movsw
pop ds
ret

; DX = hash16 of the 16 bytes at DS:SI
hash:
lodsw
mov dx,ax
%rep 7
lodsw
rol dx,3
xor dx,ax
%endrep
ret

; Entry 0: once per VBlank, after the colour hook has done its own work.
tail:
cld
xor ax,ax
mov ds,ax
mov es,ax
cmp word [STAGE_MAGIC_CACHE],STAGE_MAGIC
jne .outside
test byte [0x1011],0x20         ; same battle map test as stage_light.asm
jz .outside
mov [PORTRAIT_OWN],ax
mov [PORTRAIT_OWN+2],ax
cmp [PORTRAIT_USED],al
je .end
mov [PORTRAIT_USED],al
call no_fighters
retf
.outside:
mov si,3
.group:
call owner
dec si
jns .group
; Which portrait is on the map? Select, versus or winner screen.
mov si,3
call shown
je .on
mov si,1
call shown
je .on
xor si,si
call shown
je .on
cmp byte [PORTRAIT_USED],0
je .end
dec byte [PORTRAIT_USED]                 ; the map is empty for a moment between two portraits
jnz .end
call no_fighters
not word [CACHE]                ; the hook rebuilds its rows
.end:
retf
.on:
mov ax,si
inc ax
cmp al,[SCREEN]
jne .fresh
cmp byte [PORTRAIT_USED],0
jne .same
.fresh:
mov [SCREEN],al
push ds
mov ax,0x1000
mov ds,ax
mov al,[0x1002]                 ; the loser, while the winner function starts
pop ds
inc ax
mov [LOSER],al
mov byte [WAITING],0
call no_fighters
.same:
mov byte [PORTRAIT_USED],12
xor ax,ax
mov [V_B1],ax                   ; see portrait_rows.asm
mov [V_B2],ax
mov dl,[si+PORTRAIT_OWN]
mov al,dl
xor dh,dh
cmp si,1
jne .single
mov dh,[PORTRAIT_OWN+2]
.single:
or si,si
jnz .rows
mov al,[LOSER]
.rows:
push dx
push si
mov ah,dh                       ; AL, AH = small fighters
push ax
mov di,PALETTE+12*32
call fighter_row
pop ax
mov al,ah
mov di,PALETTE+13*32
call fighter_row
call owners
pop si
pop dx
; portrait colours: rows 4 to 6 share one set
push dx
push si
mov al,dl
call shades
mov di,PALETTE+4*32+10
call put11
mov di,PALETTE+5*32+10
call put11
mov di,PALETTE+6*32+10
call put11
mov ax,[COLOURS+22]
mov [PALETTE+10*32+30],ax
pop si
pop dx
push dx
mov al,dl
mov ah,10*2                     ; row 10, high byte of a map word
call second_colour
pop dx
or dh,dh
jnz .right
cmp byte [SCREEN],2
jne .fighters
call wait_right
jmp short .fighters
.right:
mov byte [WAITING],0
mov al,dh
push dx
call shades
mov di,PALETTE+9*32+10
call put11
mov ax,[COLOURS+22]
mov [PALETTE+11*32+30],ax
call other_side
pop dx
mov al,dh
mov ah,11*2
mov si,2
call second_colour
.fighters:
call fighters
retf

; Forget the owners of the fighter slots.
no_fighters:
xor ax,ax
mov [PORTRAIT_ROWS],ax
mov [PORTRAIT_ROWS+2],ax
mov di,CTXMAP
mov cx,64
mov ax,0x8080
rep stosw
ret

; AL = fighter+1 or 0, DI = palette row 12 or 13 for its sprite.
fighter_row:
xor ah,ah
xor bp,bp
or al,al
jz .set
cmp al,12
ja .none
mov bl,al
dec bl
xor bh,bh
mov ah,[cs:bx+CONTEXTS]
push ax
mov al,24
mul bl
add ax,FIGHTER_ROWS
mov bp,ax
pop ax
shl bx,5
lea si,[bx+FIGHTERS]
push di
push ax
mov cx,16
call rom_words
pop ax
pop di
push ax
push di
mov bl,[IMG+3]
shr bl,4
cmp bl,15
je .full
mov cx,16
call blend
.full:
pop di
pop ax
.set:
mov bx,CONTEXT1
mov si,PORTRAIT_ROWS
cmp di,PALETTE+12*32
je .write
inc bx
inc si
inc si
.write:
mov [bx],ah
mov [si],bp
.none:
ret

; Owner of each fighter slot, from the sprites on screen. The game places these
; sprites in other slots than in a battle, so the sprite hook cannot do it.
owners:
in al,4
xor ah,ah
shl ax,9
mov bp,ax
in al,5
mov si,ax
and si,127
shl si,2
in al,6
xor ah,ah
mov cx,ax
jcxz .end
.sprite:
mov bx,[bp+si]
mov ah,bh
and bx,0x1FF
sub bx,0x180
jb .next
mov dl,[CONTEXT1]
and ah,0x0E
cmp ah,8
je .assign
mov dl,[CONTEXT2]
cmp ah,10
je .assign
xor dl,dl
.assign:
mov al,[bx+CTXMAP]
and al,15
cmp al,dl
je .next
or dl,0x80
mov [bx+CTXMAP],dl
.next:
add si,4
and si,0x1FF
loop .sprite
.end:
ret

; AL = fighter+1: its 11 colours and the second colour, faded, to COLOURS.
shades:
mov bl,al
dec bl
xor bh,bh
imul si,bx,24
add si,PORTRAIT_COLOURS
mov di,COLOURS
mov cx,12
call rom_words
mov bl,[IMG+3]
shr bl,4
cmp word [IMG+12],0             ; the game blanks row 4 while it changes portraits
jne .fade
xor bl,bl
.fade:
cmp bl,15
je .end
mov di,COLOURS
mov cx,12
call blend
.end:
ret
put11:
mov si,COLOURS
mov cx,11
rep movsw
ret

; Each component c becomes 15-(15-c)*BL/15 (as in round_end.asm).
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
ror si,4
mov [di],si
add di,2
pop cx
loop blend
ret

; SI = group. Read two of its tiles; a new portrait is copied at once.
owner:
push si
mov di,si
shl di,1
mov bx,[cs:di+BASES]
shl bx,4
lea si,[bx+0x2000+MARK1*16]
call hash
push dx
lea si,[bx+0x2000+MARK2*16]
call hash
pop ax                          ; AX first, DX second mark
mov bx,MARKS
test byte [cs:di+KINDS],1
jz .search
mov bx,CROP_MARKS
.search:
mov cx,12
.next:
cmp ax,[cs:bx]
jne .other
cmp dx,[cs:bx+2]
je .found
.other:
add bx,4
loop .next
mov cl,13
.found:
mov al,13
sub al,cl                       ; fighter+1, 0 = none
pop si
cmp al,[si+PORTRAIT_OWN]
je .end
mov [si+PORTRAIT_OWN],al
or al,al
jz .end
mov byte [RESYNC_LEFT],255
push si
mov bl,al
dec bl
xor bh,bh
shl bx,1
shl si,1
mov di,[cs:si+BASES]
shl di,5
add di,0x4000
test byte [cs:si+KINDS],1
jnz .cropped
mov si,[cs:bx+TILES]
mov cx,[cs:bx+COUNTS]
shl cx,4
call rom_words
pop si
.end:
ret
.cropped:
mov cx,[cs:bx+CROP_COUNTS]
mov bp,[cs:bx+CROPS]
.tile:
mov al,[cs:bp]
inc bp
xor ah,ah
shl ax,5
add ax,[cs:bx+TILES]
mov si,ax
push cx
call copy32
pop cx
loop .tile
pop si
ret

; DI = the map of the front layer
front_map:
in al,7
and al,0xF0
mov ah,al
xor al,al
shr ax,1
mov di,ax
ret

; SI = group. ZF set: the cell with its first mark is on the map.
shown:
mov bl,[si+PORTRAIT_OWN]
or bl,bl
jz .no
dec bl
xor bh,bh
shl bx,1
mov ax,[cs:bx+MARK_CELLS]
shl si,1
test byte [cs:si+KINDS],1
jz .cell
mov ax,[cs:bx+CROP_CELLS]
.cell:
call place
shr si,1
mov dx,ax
call front_map
mov ax,dx
mov bx,[SHOWN_AT]
mov cx,bx
sub cx,di
cmp cx,18*64
jae .scan
cmp ax,[bx]
je .yes
.scan:
mov cx,18*32
repne scasw
jne .yes                        ; ZF clear: not shown
lea bx,[di-2]
mov [SHOWN_AT],bx
cmp ax,ax
.yes:
ret
.no:
or si,1                         ; clears ZF
mov ax,1
or ax,ax
ret
; Map word AX of a tile number inside the set; SI = group*2.
place:
add ax,[cs:si+BASES]
test byte [cs:si+KINDS],2
jz .end
or ah,0x40
.end:
ret

; One full tile of a portrait is used in two materials. Give its upper cell
; another palette row. AL = fighter+1, AH = that row*2, SI = group.
second_colour:
mov dh,ah
mov bl,al
dec bl
xor bh,bh
shl bx,1
shl si,1
mov ax,[cs:bx+SECOND_CELLS]
test byte [cs:si+KINDS],1
jz .cell
mov ax,[cs:bx+CROP_SECOND_CELLS]
.cell:
or ax,ax
jz .end
call place
cmp si,4
jne .row
and ah,0xE1                     ; other_side has already moved this portrait
or ah,9*2
.row:
mov bx,ax
and ah,0xE1
or ah,dh
mov dx,ax
call front_map
mov ax,dx
mov cx,18*32
push di
repne scasw
pop di
je .end                         ; done in an earlier frame
mov ax,bx
mov cx,18*32
repne scasw
jne .end
mov [di-2],dx
.end:
ret

; The game shows the map of the right portrait before its tiles have arrived.
; Leave its slots empty until owner knows the fighter and copies them all.
wait_right:
mov al,[WAITING]
cmp al,1
je .end                         ; waited long enough
or al,al
jnz .count
call front_map
mov ax,[di+(8*32+23)*2]
mov bx,ax
and bx,0x1FF
cmp bx,RIGHT_BASE
jb .end
and ah,0x5E
cmp ah,0x40+4*2
jb .end
cmp ah,0x40+6*2
ja .end
mov di,0x4000+(RIGHT_BASE-1)*32 ; the blank tile before them, too
mov cx,120*16
xor ax,ax
rep stosw
mov al,151
.count:
dec al
mov [WAITING],al
.end:
ret

; Versus screen, right side: columns 19 to 27 of lines 1 to 14 go to row 9.
other_side:
call front_map
mov bp,di
mov bl,[LINE]                   ; five lines a frame
xor bh,bh
mov dx,5
.line:
inc bx
cmp bl,14
jbe .on
mov bl,1
.on:
mov si,bx
shl si,6
lea si,[bp+si+19*2]
mov cx,9
.cell:
lodsw
and ah,0x1E
cmp ah,6*2
ja .next
cmp ah,4*2
jb .next
mov ax,[si-2]
and ah,1
cmp ax,RIGHT_BASE
jb .next
and byte [si-1],0xE1
or byte [si-1],9*2
.next:
loop .cell
dec dx
jnz .line
mov [LINE],bl
ret

; Small fighters: look the changed tiles up as the fight copier does.
fighters:
in al,0xC2
push ax
mov bl,[REFRESH]                ; a short sum can miss a change
xor bh,bh
or byte [bx+CTXMAP],0x80
inc bx
and bl,127
mov [REFRESH],bl
mov byte [QUOTA],10
mov bl,[CURSOR]
mov cx,128
.slot:
and bl,127
mov dl,[bx+CTXMAP]
test dl,15
jz .next
mov si,bx
shl si,4
mov ax,[si+0x3800]
%assign n 2
%rep 7
add ax,[si+0x3800+n]
%assign n n+2
%endrep
add al,ah
or dl,dl
js .change
cmp al,[bx+DONE8]
je .next
.change:
mov [bx+DONE8],al
and dl,0x7F
mov [bx+CTXMAP],dl
push cx
push bx
add si,0x3800
call hash
call colour
pop bx
pop cx
dec byte [QUOTA]
jz .stop
.next:
inc bx
loop .slot
.stop:
inc bx
and bl,127
mov [CURSOR],bl
pop ax
out 0xC2,al
ret

; BX = slot-0x180, DX = hash of its 2bpp tile.
colour:
mov si,bx
shl si,4
add si,0x3800                   ; the 2bpp tile
mov di,bx
shl di,5
add di,0x7000
mov bl,[bx+CTXMAP]              ; its fighter
mov al,dh
shr al,4
add al,SHARDS
out 0xC2,al
mov ax,0x2000
mov ds,ax                       ; DS = table, ES = 0
push di
mov bp,bx
xor bx,bx
mov bl,dh
and bl,15
shl bx,1
mov cx,[bx+PREFIX+2]
mov di,[bx+PREFIX]
sub cx,di
; The records are sorted by hash: DI = the first one that is not below DX.
.search:
jcxz .found
mov ax,cx
shr ax,1
add ax,di
imul bx,ax,STRIDE
cmp [bx+TABLE+6],dx
jae .lower
sub cx,ax                       ; CX -= AX-DI+1, DI = AX+1
add cx,di
dec cx
mov di,ax
inc di
jmp short .search
.lower:
sub ax,di
mov cx,ax
jmp short .search
.found:
imul bx,di,STRIDE
add bx,TABLE+6
mov ax,bp                       ; AL = fighter
.record:
cmp [bx],dx
jne .second
cmp byte [bx+2+SOURCE],255
je .bytes
cmp [bx+2+SOURCE],al
jne .skip
.bytes:
lea di,[bx+2]
call same
jne .skip
lea si,[bx+4+SOURCE]
jmp short .copy
.skip:
add bx,STRIDE
jmp short .record
.second:
mov ah,al
mov al,dh
shr al,6
add al,MORE
out 0xC2,al
mov cl,ah                       ; CL = fighter
mov bl,dh
and bx,63
shl bx,1
mov di,[bx]
mov bp,[bx+2]
.hash:
cmp di,bp
jae .plain
cmp [di],dx
jne .on
lea bx,[di-130]
imul bx,bx,MORE_HALF
add bx,MORE_ROWS
mov al,[bx+SOURCE]
cmp al,255
je .check
cmp al,cl
jne .on
.check:
push di
mov di,bx
call same
pop di
jne .on
lea si,[bx+2+SOURCE]
.copy:
pop di
mov cx,16
rep movsw
xor ax,ax
mov ds,ax
ret
.on:
inc di
inc di
jmp short .hash
.plain:
pop di
xor ax,ax
mov ds,ax
mov cx,8
.word:
movsw
stosw
loop .word
ret
; ZF set: the source kept at DS:DI is that of the tile at ES:SI.
same:
%ifdef SHORT_ROWS
push ax
mov ax,[es:si+14]
cmp ax,[di+2]
jne .end
mov ax,[es:si]
%assign n 2
%rep 7
add ax,[es:si+n]
%assign n n+2
%endrep
cmp ax,[di]
.end:
pop ax
ret
%else
push cx
push si
xchg si,di
mov cx,8
repe cmpsw
pop si
pop cx
ret
%endif
%if ($-$$)>DATA
%error no room
%endif
