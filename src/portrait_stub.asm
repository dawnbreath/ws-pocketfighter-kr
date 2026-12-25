; T108: end of the colour hook. Calls portraits.asm in bank 09.
bits 16
cpu 186
in al,0xc3
push ax
mov al,0xC9
out 0xc3,al
call 0x3000:0
pop ax
out 0xc3,al
mov ax,0x1000
mov ds,ax
retf
