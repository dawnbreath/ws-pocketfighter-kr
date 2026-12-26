; T112: how the loop of the talk (5000:A6B7) reaches talk.asm. Bank 3F.
bits 16
cpu 186
%include "stage_layout.inc"
%include "colour_layout.inc"
%define STATE 0xD082            ; ready_tiles.asm
org AT
; from 5000:A716, was: call 4000:8EE0, the builder of the sprite table
begin:
cmp byte [ss:TALK],0
je .build
push ax
in al,6
mov [ss:OLD_COUNT],al
pop ax
mov word [ss:STATE],0
mov byte [ss:FIGHT_ACTIVITY],0
mov byte [ss:STEP],1            ; ready_tiles.asm leaves the sprites to us
.build:
jmp 0x4000:0x8EE0
; from 5000:A721, was: call 5000:AE35, moves the sprites to other tiles
shift:
cmp byte [ss:STEP],1
je .prepare
jmp 0x5000:0xAE35
.prepare:
pushf
pusha
push ds
push es
in al,0xC3
push ax
mov al,0xC9
out 0xC3,al
call 0x3000:TALK_CODE+11
pop ax
out 0xC3,al
pop es
pop ds
popa
popf
retf
%if ($-$$)>0x60
%error no room
%endif
