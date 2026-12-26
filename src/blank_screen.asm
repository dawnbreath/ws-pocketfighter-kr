; T113: is the whole screen one colour? Between two screens all shades are equal
; for some frames. Then blank_resync.asm and `fast` prepare more of the next one.
; Bank 0B, near-called by pictures.asm in every VBlank. DS=ES=0.
bits 16
cpu 186
org AT
%include "stage_layout.inc"
%include "colour_layout.inc"
%define IMG 0xFD00
%define SAMPLE 0xD0CC
%define ROUNDS 0xD0CE           ; VBlanks left with four batches
%define HURRY 0xD106            ; VBlanks with four batches on the ranking
%define PHASE 0xD0A2            ; pictures.asm: 1 = converting, 3 = waits
jmp near fast
blank:
xor bx,bx
cmp byte [FIGHT_ACTIVITY],0
jne .set
mov ax,[IMG]
cmp ax,[IMG+2]
jne .set
cmp al,ah
jne .set
ror ah,4
cmp al,ah
jne .set
; The game loads on this screen, too, and must not wait for us: one round of all
; tiles, once a sample of the maps and tiles was the same for a VBlank.
mov si,0x1000
mov cx,192
xor dx,dx
.sample:
add dx,[si]
rol dx,1
add si,64
loop .sample
cmp dx,[SAMPLE]
je .same
mov [SAMPLE],dx
mov byte [ROUNDS],5
jmp short .set
.same:
cmp byte [ROUNDS],0
je .set
dec byte [ROUNDS]
mov bl,0x60
mov byte [TURN],0               ; portraits.asm works in every batch
.set:
mov [BATCHES],bx
inc byte [TURN]
mov word [BASES],BASE0          ; see ranking.asm
mov word [BASES+2],BASE1
mov word [BASES+4],BASE2
mov word [BASES+8],KIND0
mov word [BASES+10],KIND1
mov word [BASES+12],KIND2
mov ax,BASE3
mov dx,KIND3
cmp byte [SCENE],1              ; the ranking has the backdrop of the title
jne .place
cmp byte [QUIET],0
jne .place
mov ax,RANKING
mov dl,2                        ; mirrored there
or byte [TURN],1                ; its texts come late: no pauses
cmp byte [HURRY],0              ; after a demo fight all its tiles are old
je .place
dec byte [HURRY]
mov byte [BATCHES],0x60
.place:
mov [BASES+6],ax
mov [BASES+14],dx
cmp byte [DEMO_ON],1
jne .no_demo
test byte [BATTLE_MAP],0x20
jnz .no_demo
mov byte [HURRY],60
mov byte [DEMO_ON],0            ; no fighters in the slots after a demo fight
mov ax,0x8080
mov di,CONTEXT_MAP_BASE
mov cx,64
rep stosw
.no_demo:
mov al,[TEXT_FRAME]
and al,0x1E
cmp al,0x10
je .empty
cmp word [IMG],0                ; the frame comes late on the white screen
jne .done
cmp byte [PORTRAIT_USED],12     ; a portrait is on the map now
je .done
.empty:
; The empty tile around a picture. A portrait of the player select may have one
; colour in this tile, and its owner is still known here: black sides for Ibuki.
; Tile 511 fills the screen before the credits: it had a pattern of dots.
mov bx,383*16
.tile:
xor ax,ax
lea di,[bx+0x2000]
mov cx,8
repe scasw
jne .next
mov di,bx
add di,bx
add di,0x4000
mov cl,16
rep stosw
.next:
add bx,128*16
cmp bx,511*16
je .tile
.done:
mov al,[TEXT_FRAME]             ; replaced by the call
ret

; Instead of convert: 22 cells of the picture, or 66.
fast:
mov cx,3
.part:
push cx
call CONVERT
pop cx
cmp byte [BATCHES],0
je .end
cmp byte [PHASE],1
loope .part
.end:
ret
%if ($-$$)>ROOM
%error no room
%endif
