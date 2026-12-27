; T119: the versus screen fills the hidden columns of its background with tile
; 17E, which is also the empty cell of the "VS" letters. Its shade 0 must stay
; transparent there, or the letters show a dark square. Bank 09, jumped to from
; the conversion loop in portraits.asm. BX = tile, SI and DI = its two copies.
bits 16
cpu 186
org AT
%define FLAGS 0x8000
%define SCREEN 0x8214           ; 2 = versus
cmp bx,0x17E
jne .flag
cmp byte [SCREEN],2
je .plain
.flag:
cmp byte [bx+FLAGS],1
je .opaque
.plain:
jmp near PLAIN
.opaque:
jmp near OPAQUE
