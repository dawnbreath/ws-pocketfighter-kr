; T111: copier.asm that returns at once when ready_tiles.asm has moved the tiles.
; Same contract and size; the loop is unrolled 8 times instead of 16 to make room.
bits 16
cpu 186
org 0x0120
%define STATE 0xD082            ; ready_tiles.asm
%define MOVED 0x5AB3
entry:
    pushf
    cmp word [ss:STATE],MOVED
    je .moved
    cli
    push ds
    push di
    mov dx,sp
    mov sp,0x0500
    mov ax,ss
    mov ds,ax
    mov di,0x3800
    mov cx,128
    mov ax,16
.copy:
%assign offset 0
%rep 8
    pop word [di+offset]
%assign offset offset+2
%endrep
    add di,ax
    loop .copy
    mov sp,dx
    pop di
    pop ds
.out:
    mov ax,32
    popf
    retf
.moved:
    mov word [ss:STATE],0
    mov dx,sp
    sub dx,4                    ; entry SP-6, as after a copy
    xor cx,cx
    jmp short .out
    times 84-($-$$) nop
