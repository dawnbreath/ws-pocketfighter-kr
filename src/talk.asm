; T112: the talk after the last fight. Bank 09, behind portraits.asm; the end
; of the colour hook calls this instead of the tail of portraits.asm.
; The bonus screen before the talk makes the hook forget whose colours the
; fighters have. The versus screen left their contexts, so set the rows again:
; round_end.asm then keeps the palettes and stage_tiles.asm leaves the sprite
; tiles alone. They are converted here with the routines of the portraits.
bits 16
cpu 186
org AT
%include "stage_layout.inc"
%include "colour_layout.inc"
%define CONTEXT1 0x8219         ; portraits.asm
%define CONTEXT2 0x821A
%define DONE8 0x8280
%define SHADOW 0xC000           ; ready_tiles.asm
%define QUEUE 0xD000
%define COUNT 0xD080
%define LIST 0xD200
push cs
call near main
mov al,0xCB                     ; pictures.asm goes on from here
out 0xC3,al
jmp near unknown                ; at AT+8
jmp near prepare                ; at AT+11, from talk_stubs.asm
main:
push word [SOURCE2]             ; prepare may have been interrupted
push word [TARGET4]
call .body
pop word [TARGET4]
pop word [SOURCE2]
retf
.body:
mov word [SOURCE2],0x3800
mov word [TARGET4],0x7000
push cs
call near 0                     ; portraits.asm
xor ax,ax
mov ds,ax
mov es,ax
cld
test byte [BATTLE_MAP],0x20
jz .end
cmp word [STAGE_MAGIC_CACHE],STAGE_MAGIC
jne .end
mov al,[TEXT_FRAME]
and al,0x1E
cmp al,0x10
jne .end
mov al,[CONTEXT2]
call row
jne .end
mov dx,bx
mov al,[CONTEXT1]
call row
jne .end
mov [KEEP_P1],bx
mov [KEEP_P2],dx
mov byte [TALK],1
cmp byte [STEP],0
jne .wait
call near OWNERS                ; the first picture, until the poses change
jmp near FIGHTERS
.wait:
ret
.end:
cmp byte [TALK],0
je .wait
mov word [TALK],0               ; STEP, too
ret
; AL = context. ZF set: BX = the colour record of that fighter.
row:
mov di,CONTEXTS
mov cx,12
push cs
pop es
repne scasb
push ds
pop es
jne .none
sub di,CONTEXTS+1
imul bx,di,24
add bx,FIGHTER_ROWS
cmp ax,ax
.none:
ret

; The talk shows a new pose as the original fights did: publish the sprites,
; wait for VBlank, copy the 2bpp tiles. Converting them took six more frames, in
; which the new sprites had tiles of the old pose. As in ready_tiles.asm the
; tiles are now converted first; the old sprites stay on screen meanwhile and
; the next VBlank moves all tiles at once.
; Far-called instead of 5000:AE35, which adds DX to CX sprites. CX = tiles,
; DX = the first slot; the new tiles are at 0500, the sprites at LIST.
prepare:
xor ax,ax
mov ds,ax
mov es,ax
cld
mov al,[OLD_COUNT]              ; the builder has set the new one
out 6,al
in al,0xC2
push ax
push cx
push dx
mov ax,0x1000
mov ds,ax
mov bl,[0x103D]
xor ax,ax
mov ds,ax
xor bh,bh
cmp bx,cx
jbe .fits
mov bx,cx
.fits:
push bx
mov cx,bx
mov si,LIST
jcxz .owned
.sprite:
mov bx,[si]
add bx,dx
mov [si],bx
add si,4
mov ah,bh
and bx,0x1FF
sub bx,0x180
jb .other
mov al,[CONTEXT1]
and ah,0x0E
cmp ah,8
je .assign
mov al,[CONTEXT2]
cmp ah,10
jne .other
.assign:
mov ah,[bx+CONTEXT_MAP_BASE]
and ah,15
cmp al,ah
je .other
or al,0x80
mov [bx+CONTEXT_MAP_BASE],al
.other:
loop .sprite
.owned:
pop bp
pop dx                          ; first slot
pop cx                          ; tiles
push bp
mov ax,dx
shl ax,4
neg ax
add ax,0x0500
mov [SOURCE2],ax
mov word [TARGET4],SHADOW
mov word [COUNT],0
mov bx,dx
.tile:
cmp bx,127
ja .next
mov si,bx
shl si,4
mov di,si
add si,[SOURCE2]
add di,0x3800
test byte [bx+CONTEXT_MAP_BASE],0x80
jnz .change
push cx
push si
mov cx,8
repe cmpsw
pop si
pop cx
je .next
.change:
and byte [bx+CONTEXT_MAP_BASE],0x7F
push cx
push bx
mov ax,[si]
%assign n 2
%rep 7
add ax,[si+n]
%assign n n+2
%endrep
add al,ah
mov [bx+DONE8],al
mov di,[COUNT]
mov [di+QUEUE],bl
inc word [COUNT]
call near HASH
call near COLOUR
pop bx
pop cx
.next:
inc bx
loop .tile
pop cx                          ; sprites
; The display reads the table on line 142, the tiles move on line 144.
.line:
in al,2
cmp al,144
jae .copy
cmp al,120
jae .line
.copy:
mov ax,0x1000
mov ds,ax
mov di,[0x3403]                 ; the shown table
xor ax,ax
mov ds,ax
mov si,LIST
shl cx,1
rep movsw
cmp byte [COUNT],1              ; STEP: 3 with tiles to move, else 2
cmc
adc byte [STEP],1
pop ax
out 0xC2,al
retf

; Both colour tables are full. The poses of the talk that are missing there
; have a small table in bank 02. portraits.asm jumps here for a tile that it
; did not find: DX = hash, CL = context, ES:SI = the 2bpp tile, DS = the C2
; window, the place in tile bank 0 on the stack.
unknown:
mov bl,cl
mov al,0xC2
out 0xC2,al
push es
push ds
pop es
mov ax,dx
mov di,TALK_HASHES
mov cx,TALK_COUNT
.search:
repne scasw
jne .plain
mov bp,di
sub bp,TALK_HASHES+2
shr bp,1
cmp bl,[ds:bp+TALK_CONTEXTS]
je .found
or cx,cx                        ; repne with CX=0 would keep the old flags
jnz .search
jmp short .plain
.found:
shl bp,5
lea si,[bp+TALK_TILES]
pop es
pop di
mov cx,16
rep movsw
xor ax,ax
mov ds,ax
ret
.plain:
pop es
pop di
xor ax,ax
mov ds,ax
jmp near PLAIN+5
