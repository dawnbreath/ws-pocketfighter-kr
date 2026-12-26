; T114: may the rolling resync convert tile BX (384 and up)? Near-called in
; portraits.asm (bank 09) in place of `test byte [bx+CTXMAP-0x180],15`.
; ZF clear: leave it. On the select screen that is true for the tiles of select.asm.
bits 16
cpu 186
org AT
test byte [bx+0x8300-0x180],15
jnz .end
cmp byte [0xD0BF],2             ; SCENE
jne .free
cmp bx,LOW_FIRST+3
jae .free
cmp bx,LOW_FIRST
jae .keep
cmp bx,0x1BC
jb .free
cmp bx,0x1BC+12
jae .free
cmp byte [0xD0CB],0             ; HIDDEN_ON
ret
.keep:
or sp,sp
ret
.free:
xor al,al
.end:
ret
