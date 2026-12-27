; T116: another fighter on the select screen. The tiles, the map and the sprites
; of the new fighter arrive in different frames. portraits.asm (bank 09) calls
; these five routines, so that tiles and colours always change together.
bits 16
cpu 186
org AT
[map symbols select_move.map]
%define OWN 0x8213              ; PORTRAIT_OWN of the select screen (group 3)
%define SCREEN 0x8214
%define USED 0x8216
%define QUOTA 0x8217
%define ROWS 0x821C             ; PORTRAIT_ROWS
%define SHOWN_AT 0x8238
%define CTXMAP 0x8300
%define FIRST 87                ; first slot of the small fighter on this screen
%define STAGING (0x0500-FIRST*16) & 0xFFFF
%define PALETTE 0xFE00
%define SOURCE2 0xD08C          ; see stage_layout.inc
%define DONE8 0x8280
%define WAIT 0x8240             ; frames that new tiles have waited for the map
%define FORCE 0x8241            ; 1: take the colours now, the map is empty
%define NOW 0x8242              ; fighter+1 whose small sprites are on screen
%define LATE 0x8243             ; frames that its successor has waited
%define EARLY 0x8248            ; 1: the colours were taken before the map was filled
%define SEEN_LIST 0x8246        ; sum of the sprite table in the last VBlank
%define CELL 0x8244             ; map cell of the portrait on screen

; ZF set: a portrait of the select screen is, or was a moment ago, on the map.
active:
cmp byte [SCREEN],4
jne .end
cmp byte [USED],0
je .no
cmp byte [OWN],0
je .no
cmp al,al
.end:
ret
.no:
or sp,sp
ret

; Resync, a tile that is not of the portrait: new tiles stay hidden until settle.
hold:
cmp bx,BASE
jb .go
cmp bx,BASE+118
jae .go
call active
jne .go
pop ax
jmp near NEXT
.go:
mov si,bx
shl si,4
ret

; Instead of cmp al,[si+PORTRAIT_OWN]. ZF set: nothing to do.
settle:
cmp al,[si+OWN-3]
je .end
cmp si,3
jne .new
call active
jne .new
mov di,[SHOWN_AT]
mov cx,[di]
cmp cx,[CELL]
jne .gone
inc byte [WAIT]
cmp byte [WAIT],20
ja .gone
cmp byte [WAIT],1
jne .wait
mov di,0x4000+BASE*32           ; rather nothing than a mixture
mov cx,118*16
push ax
xor ax,ax
rep stosw
pop ax
.wait:
cmp al,al                       ; the old portrait is still on the map
ret
.gone:
or al,al
jz .new
mov byte [FORCE],1
push ax                         ; its colours first, the tiles follow
push si
call SHADES
mov di,PALETTE+4*32+10
call PUT11
mov di,PALETTE+5*32+10
call PUT11
mov di,PALETTE+6*32+10
call PUT11
pop si
pop ax
.new:
mov byte [WAIT],0
or sp,sp
.end:
ret

; Instead of the first call of shown.
seen:
cmp byte [FORCE],0
je .look
mov byte [FORCE],0
mov byte [EARLY],1
cmp al,al
ret
.look:
call SHOWN
jne .end
mov byte [EARLY],0
mov bx,[SHOWN_AT]
mov bx,[bx]
mov [CELL],bx
cmp al,al
.end:
ret

; Instead of mov ah,dh; push ax. AL = fighter+1 of the portrait.
pick:
pop bp
mov ah,dh
cmp byte [SCREEN],4
jne .done
push ax
call source
pop ax
cmp word [ROWS],0
je .take
cmp al,[NOW]
je .take
inc byte [LATE]
cmp byte [LATE],40
ja .take
cmp byte [EARLY],0              ; the old fighter may still breathe
jne .old
mov cl,al
mov bx,FIRST
.slot:
mov dl,[bx+CTXMAP]
or dl,dl
jle .next
call sum
cmp al,[bx+DONE8]
je .next
mov al,cl                       ; its first tiles are here
mov ah,dh
jmp short .take
.next:
inc bx
cmp bl,128
jb .slot
.old:
mov al,[NOW]
mov ah,dh
jmp short .done
.take:
mov [NOW],al
mov byte [LATE],0
.done:
push ax
push bp
ret

; Where are the tiles of the sprites on screen? The game publishes the sprites of
; a pose and moves its tiles from a buffer to 3800 in the next VBlank, before or
; after this code. So a new sprite table means: look into the buffer.
source:
in al,4
xor ah,ah
shl ax,9
mov si,ax
in al,6
xor ah,ah
mov cx,ax
shl cx,1
xor bx,bx
jcxz .sum
.word:
lodsw
rol bx,1
add bx,ax
loop .word
.sum:
mov ax,0x3800
cmp bx,[SEEN_LIST]
je .set
mov [SEEN_LIST],bx
mov ax,STAGING
.set:
mov [SOURCE2],ax
ret

; Instead of mov byte [QUOTA],10. On this screen all changed tiles of the small
; fighter are converted at once, before the display reaches it.
quota:
mov byte [QUOTA],10
cmp byte [SCREEN],4
je .select
ret
.select:
pop ax                          ; do not return to the loop of portraits.asm
mov bx,FIRST
.slot:
mov dl,[bx+CTXMAP]
test dl,15
jz .next
call sum
or dl,dl
js .change
cmp al,[bx+DONE8]
je .next
.change:
mov [bx+DONE8],al
and dl,0x7F
mov [bx+CTXMAP],dl
push bx
call HASH
call COLOUR
pop bx
.next:
inc bx
cmp bl,128
jb .slot
mov word [SOURCE2],0x3800
jmp near DONE

; AL = short hash of the new tile in slot BX, SI = its address. Clobbers AH.
sum:
mov si,bx
shl si,4
add si,[SOURCE2]
mov ax,[si]
%assign n 2
%rep 7
add ax,[si+n]
%assign n n+2
%endrep
add al,ah
ret
