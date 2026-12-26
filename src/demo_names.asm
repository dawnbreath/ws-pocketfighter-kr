; T113: colours for the fighters of the demo fights.
; The colour hook knows a fighter by the tiles of the name under the life bar.
; The demo fights after the title have no such bar, and the fighters stayed in
; two colours. Without names the numbers of the game itself are used here.
; Called at the start of portrait_stub.asm through two gaps of the colour bank.
bits 16
cpu 186
%include "stage_layout.inc"
%define SCENE_TABLE 0xFD68
%define ROW1 0xFD72             ; V_B1 and V_B2 of col.asm
%define ROW2 0xFD74
%define FIGHT 0xFD24            ; IMG+36
%define NAME1 0xFD26            ; hashes of the names, 0 = empty tiles
%define NAME2 0xFD28
%define ROWS 0x0E00             ; one row of 24 bytes for each fighter
%ifdef FIRST
org FIRST
mov word [SCENE_TABLE],0x0C00   ; replaced by the call
in al,0xC3
push ax
mov al,0xCB
jmp near SECOND
%if ($-$$)>14
%error no room
%endif
%elifdef LAST
org LAST
out 0xC3,al
call 0x3000:AT
pop ax
out 0xC3,al
ret
%if ($-$$)>12
%error no room
%endif
%else
org AT
cmp word [FIGHT],0
je .end
mov ax,[ROW1]
or ax,[ROW2]
or ax,[NAME1]
or ax,[NAME2]
jnz .end
test byte [BATTLE_MAP],0x20
jz .end
push ds
mov ax,0x1000
mov ds,ax
mov dl,[0x3002]                 ; the fighters, 0 to 11, behind the stage number
mov dh,[0x3004]
pop ds
cmp dl,11
ja .end
cmp dh,11
ja .end
mov al,24
mul dl
add ax,ROWS
mov [ROW1],ax
mov al,24
mul dh
add ax,ROWS
mov [ROW2],ax
mov byte [DEMO_ON],1            ; for blank_screen.asm
.end:
retf
%if ($-$$)>ROOM
%error no room
%endif
%endif
