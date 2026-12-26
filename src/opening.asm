; T113: colours for the opening film, the title and the small Felicia before it.
; pictures.asm (bank 0B) calls this once per VBlank instead of its `find` while
; neither a battle nor a picture is shown, and it goes on to `find` when no scene
; of the film is loaded. DS=ES=0, port C2 is saved by the caller.
; A scene is known by two of its 2bpp tiles. Its own 4bpp tiles come from ROM:
; those of the maps go to tile bank 1, those of the sprites to the usual place.
; Then each map cell that holds the word of the original gets its new word. The
; film changes scenes on a white screen, so this is done before one appears.
; Every palette entry follows one shade register of the game through a ramp of
; 16 colours, so fades and flashes stay as they were.
bits 16
cpu 186
org AT
%include "stage_layout.inc"
%include "colour_layout.inc"
%define IMG 0xFD00
%define CACHE 0xFD80
%define PALETTE 0xFE00
%define LEVEL_OF 0xB600         ; twice the level of (palette, pixel value)
%define LEVELS 0xB640           ; twice the level of the eight shades
%define VALID 0xD0B0
%define HASH1 0xD0B2
%define HASH2 0xD0B4
%define HEAD 0xD0B6             ; the record of the scene
%define COPY 0xD0B8             ; next block of tiles
%define DONE 0xD0BA             ; bytes of it that are copied
%define SUM 0xD0BC              ; over the tiles of Felicia
%define HEAD_BANK 0xD0BE
%define SCENE 0xD0BF            ; 1 while a scene is loaded
%define COPIES 0xD0C1           ; blocks left
%define FRESH 0xD0C2            ; 1 = write the palettes
%define ROUND 0xD0C3             ; VBlanks until all is copied again
%define UNKNOWN 0xD0C4           ; 1 = a pose that is not in the list
%define LOGO 0xD0C6              ; last word of the logo in the 2bpp tiles
%define PLACES 0xB660           ; tiles of the pose
%define LOGO_BLOCK 2            ; its place in the list of blocks
%define OLD 0xD0D0              ; the shade registers of the last VBlank
%define WORDS 1024              ; copied in one VBlank
; Record: flags, protected tile blocks, blocks, maps, rows, ramps, then the lists
%define H_FLAGS 0               ; 1 = no rows of the hook, 2 = Felicia
%define H_BLOCKS 1
%define H_COPIES 3
%define H_MAPS 4
%define H_ROWS 5
%define H_RAMPS 6
%define H_LISTS 8

cmp word [VALID],0x5A13
je .valid
mov di,VALID
mov ax,0x5A13
stosw
xor ax,ax
mov cx,11
rep stosw
.valid:
mov si,0x2000+PROBE1*16
call hash
mov bx,dx
mov si,0x2000+PROBE2*16
call hash
cmp bx,[HASH1]
jne .changed
cmp dx,[HASH2]
jne .changed
cmp byte [SCENE],0
jne run
.find:
jmp near FIND
.changed:
mov [HASH1],bx
mov [HASH2],dx
mov si,TABLE
mov cx,SCENES
.scene:
cmp bx,[cs:si]
jne .next
cmp dx,[cs:si+2]
je start
.next:
add si,8
loop .scene
; no scene
cmp byte [SCENE],0
je .find
call leave
jmp short .find

leave:
xor ax,ax
mov [SCENE],al
mov [SKIP],al
mov [QUIET],al
not word [CACHE]                ; the hook builds its rows again
mov al,0x80                     ; Felicia's tiles belong to nobody
mov di,CONTEXT_MAP_BASE
mov cx,FELICIA_TILES
rep stosb
ret

blocks:                         ; start with the first block of tiles
mov bx,[HEAD]
mov ax,0x2000
mov ds,ax
mov al,[bx+H_COPIES]
mov [es:COPIES],al
xor ax,ax
mov ds,ax
add bx,H_LISTS
mov [COPY],bx
mov [DONE],ax
ret

hash:                           ; DX = hash of the 16 bytes at SI
lodsw
mov dx,ax
%rep 7
lodsw
rol dx,3
xor dx,ax
%endrep
ret

start:
cmp byte [SCENE],0
je .first
push si
call leave
pop si
.first:
mov ax,[cs:si+4]
mov bx,[cs:si+6]
mov [HEAD],bx
mov [HEAD_BANK],al
out 0xC2,al
mov ax,0x2000
mov ds,ax
mov dl,[bx+H_FLAGS]
xor ax,ax
mov ds,ax
call blocks
mov [SUM],ax
mov [STAGE_MAGIC_CACHE],ax      ; the stage tiles go; stage_load.asm loads all
inc ax
mov [SCENE],al
mov [FRESH],al
mov byte [ROUND],8
and al,dl
mov [SKIP],al
mov [QUIET],al                  ; no resync: 25 lines, too long before a palette
jz .rows_of_hook
mov di,PALETTE                  ; the screen is white: no colours of older scenes
mov cx,256
mov ax,0x0FFF
rep stosw
.rows_of_hook:
test dl,2
jz run
mov al,0x80|FELICIA
mov di,CONTEXT_MAP_BASE
mov cx,FELICIA_TILES
rep stosb

run:
mov al,[HEAD_BANK]
out 0xC2,al
xor ax,ax
mov ds,ax
mov si,IMG
mov di,OLD
mov cx,18
repe cmpsw
jne .shades
cmp byte [FRESH],0
jne .shades
cmp byte [SKIP],0
jne .written
jmp short .rows                 ; the hook may have written them again
.shades:
mov byte [FRESH],0
mov si,IMG
mov di,OLD
mov cx,18
rep movsw
mov si,IMG
mov di,LEVELS
mov cx,4
.level:
lodsb
not al
mov ah,al
and al,15
shl al,1
shr ah,3
and ah,0x1E
stosw
loop .level
mov di,LEVEL_OF
mov cx,16
xor bh,bh
.palette:
lodsw
mov dx,ax
%rep 4
mov bl,dl
and bl,7
mov al,[bx+LEVELS]
stosb
shr dx,4
%endrep
loop .palette
.rows:
; the rows: number, colours, then ramp*256+index for each
mov bx,[HEAD]
mov ax,0x2000
mov ds,ax
mov al,[bx+H_COPIES]
mov ah,7
mul ah
mov si,ax
mov al,[bx+H_MAPS]
mov ah,9
mul ah
add si,ax
lea si,[bx+si+H_LISTS]
mov dx,[bx+H_RAMPS]
mov cl,[bx+H_ROWS]
xor ch,ch
jcxz .written
.colours:
push cx
lodsb
xor ah,ah
shl ax,5
add ax,PALETTE
mov di,ax
lodsb
mov cl,al
xor ch,ch
.colour:
lodsw
mov bx,LEVEL_OF
mov bl,al
mov bl,[es:bx]
xor al,al
shr ax,3
xor bh,bh
add bx,ax
add bx,dx
mov ax,[bx]
stosw
loop .colour
pop cx
loop .colours
.written:
xor ax,ax
mov ds,ax
mov al,[CONTEXT_MAP_BASE]
and al,0x7F
cmp al,FELICIA
jne .no_logo
mov ax,[0x2C06]                 ; the logo takes the place of the rock tiles
add ax,[0x351A]
cmp ax,[LOGO]
je .no_logo
mov [LOGO],ax
call blocks
add word [COPY],LOGO_BLOCK*7    ; start with it
sub byte [COPIES],LOGO_BLOCK
mov byte [ROUND],8
.no_logo:
mov dx,WORDS
.copy:
cmp byte [COPIES],0
je .copied
mov bx,[COPY]
mov bp,[DONE]
mov ax,0x2000
mov ds,ax
mov al,[bx]
mov si,[bx+1]
mov di,[bx+3]
mov cx,[bx+5]
add si,bp
add di,bp
shr bp,1
sub cx,bp
cmp cx,dx
ja .part
mov word [es:DONE],0
add word [es:COPY],7
dec byte [es:COPIES]
jmp short .move
.part:
mov cx,dx
add [es:DONE],cx
add [es:DONE],cx
.move:
sub dx,cx
cmp al,2
jae .stored
jmp near plain
.stored:
out 0xC2,al
rep movsw
.moved:
xor ax,ax
mov ds,ax
mov al,[HEAD_BANK]
out 0xC2,al
or dx,dx
jnz .copy
jmp near .maps_done
.copied:

; The maps. A cell that has neither word is left as it is.
mov bx,[COPY]                   ; behind the list of blocks
mov si,[HEAD]
mov ax,0x2000
mov ds,ax
mov cl,[si+H_MAPS]
xor ch,ch
jcxz .no_maps
.map:
push cx
push bx
mov al,[bx]                     ; bank, map address, columns, rows, words
mov di,[bx+1]
mov dl,[bx+3]
mov dh,[bx+4]
mov si,[bx+5]                   ; new words
mov bp,[bx+7]                   ; bytes from them back to the original ones
out 0xC2,al
.row:
mov cl,dl
xor ch,ch
push di
.cell:
repe cmpsw
je .same
mov bx,si
sub bx,bp
mov ax,[bx-2]
cmp ax,[es:di-2]
jne .other
mov ax,[si-2]
mov [es:di-2],ax
.other:
or cx,cx
jnz .cell
.same:
pop di
add di,64
dec dh
jnz .row
pop bx
pop cx
add bx,9
mov al,[es:HEAD_BANK]
out 0xC2,al
loop .map
.no_maps:
.maps_done:
xor ax,ax
mov ds,ax

; The game may still be loading when a scene is recognised: copy all once more.
cmp byte [ROUND],0
je .protect
dec byte [ROUND]
jnz .protect
call blocks
.protect:
mov si,[HEAD]
mov ax,0x2000
mov ds,ax
mov bp,[si+H_BLOCKS]
mov dl,[si+H_FLAGS]
xor ax,ax
mov ds,ax
mov bx,[RESYNC_CURSOR]
.block:
mov cx,bx
shr cx,5
and cl,15
mov ax,bp
shr ax,cl
test al,1
jz .free
add bx,32
and bx,511
jmp short .block
.free:
mov [RESYNC_CURSOR],bx

; Felicia: her poses with the tiles that she has in the fights, stored ready, so
; a new pose arrives in one VBlank. The resync mixed two poses for 6 to 14 frames.
; A pose that is not in the list goes to the copier of the fights.
test dl,2
jz .end
mov si,0x3802
mov cx,FELICIA_TILES
xor dx,dx
.tile:
add dx,[si]
rol dx,1
add dx,[si+8]
rol dx,3
add si,16
loop .tile
cmp dx,[SUM]
jne .pose
cmp byte [UNKNOWN],0
je .end
mov byte [UNKNOWN],0
mov byte [FIGHT_ACTIVITY],0x81
ret
.pose:
mov [SUM],dx
mov al,POSE_BANK
out 0xC2,al
mov ax,0x2000
mov ds,ax
mov si,POSES
mov cx,POSE_COUNT
.find:
cmp dx,[si]
je .found
add si,2+2*FELICIA_TILES
loop .find
mov byte [es:UNKNOWN],1
ret
.found:
lodsw
mov di,PLACES
mov cx,FELICIA_TILES
rep movsw
mov byte [es:UNKNOWN],0
mov al,TILE_BANK
out 0xC2,al
mov bx,PLACES
mov di,0x7000
mov dx,FELICIA_TILES
.put:
mov si,[es:bx]
inc bx
inc bx
mov cx,16
rep movsw
dec dx
jnz .put
.end:
ret
; CX words from the 2bpp tiles at SI to 4bpp tiles; the counts are those of the
; 4bpp side. AL = 1: shade 0 is opaque, in colour 4, as col.asm does it.
plain:
push bx
xor bx,bx
mov ds,bx
mov bl,al
neg bl                          ; mask
sub si,bp                       ; half as far as in the 4bpp tiles
shr cx,1
.line:
lodsw
stosw
or al,ah
not al
and ax,bx
stosw
loop .line
pop bx
jmp near run.moved
TABLES:
%if ($-$$)>ROOM
%error no room
%endif
