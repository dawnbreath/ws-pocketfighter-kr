; T107: a second colour table for tiles that the shard tables do not hold.
; Entered from "plain" in the fight copier (col.asm). DS=SS=ES=0, SI = new 2bpp
; tile, DI = its 4bpp slot, BX = slot number, DX = hash. The table is read
; through the C3 window, so the running C2 bank stays mapped.
; Bank = hash bits 15..14. 65 words: byte offset of the first hash of each group
; (bits 13..8), then the hashes, then 50-byte rows from ROWS (see below).
; Most tiles that get here are in neither table. A bitmap of the 4096 hashes of
; the mapped shard (MORE_BITS, one bit each) turns those away at once.
; Row: source 16, fighter selector 1 (255 = any), 0, output 32.
; T109 (SHORT_ROWS): instead of the source a row has the sum of its eight words
; and its last word. Row: sum 2, last word 2, selector 1, 0, output 32.
bits 16
cpu 186
org 0x0900
%define CTXMAP 0x8300
%define HASHES 130
%ifdef SHORT_ROWS
%define ROWS 0x0D48
%else
%define ROWS 0x0C00
%endif
mov bp,dx
and bp,0x0FFF
shr bp,3
mov al,[cs:bp+MORE_BITS]
mov cl,dl
and cl,7
shr al,cl
test al,1
jnz .look
; The plain copy, unrolled: faster than the loop at PLAIN, which pays for the test.
.plain:
xor ax,ax
%rep 8
movsw
stosw
%endrep
xor cx,cx
jmp near DONE
.look:
in al,0xc3
push ax
push bx
push es
push di
mov al,dh
shr al,6
add al,MORE_BANK
out 0xc3,al
mov ax,0x3000
mov es,ax
mov bp,bx
mov bl,dh
and bx,63
shl bx,1
mov di,[es:bx]
mov cx,[es:bx+2]
sub cx,di
shr cx,1
.next:
jcxz .miss
mov ax,dx
repne scasw
jne .miss
push cx
push di
push si
sub di,HASHES+2
%ifdef SHORT_ROWS
imul di,di,19                   ; two bytes per hash, 38 per row
add di,ROWS
mov ax,[si+14]
cmp ax,[es:di+2]
jne .part
mov ax,[si]
%assign n 2
%rep 7
add ax,[si+n]
%assign n n+2
%endrep
cmp ax,[es:di]
.part:
lea di,[di+4]
pop si
%else
imul di,di,25                   ; two bytes per hash, 50 per row
add di,ROWS
mov cx,8
repe cmpsw
pop si
%endif
jne .other
mov al,[es:di]
cmp al,255
je .hit
cmp al,[bp+CTXMAP]
je .hit
.other:
pop di
pop cx
jmp short .next
.hit:
lea si,[di+2]
add sp,4
pop di
pop es
push ds
mov ax,0x3000
mov ds,ax
mov cx,16
rep movsw
pop ds
pop bx
pop ax
out 0xc3,al
jmp near DONE
.miss:
pop di
pop es
pop bx
pop ax
out 0xc3,al
jmp near .plain
%if ($-$$)>MORE_BITS-0x0900
%error no room
%endif
