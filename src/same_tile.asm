; T109: replaces the 16-byte compare of the fight copier (col.asm).
; DS:SI = new 2bpp tile, CS:BP = row of the first table: hash 2, sum of the
; eight words 2, last word 2, selector 1, 0, output 32. ZF set: the same tile.
bits 16
cpu 186
mov ax,[si+14]
cmp ax,[cs:bp+4]
jne .end
mov ax,[si]
%assign n 2
%rep 7
add ax,[si+n]
%assign n n+2
%endrep
cmp ax,[cs:bp+2]
.end:
ret
