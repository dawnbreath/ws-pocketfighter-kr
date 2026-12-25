; T108: runs around keep (round_end.asm) in a palette rebuild. Outside a battle
; the small fighters beside a portrait also have colour rows, so the hook builds
; and fades them itself. portraits.asm clears V_B1 and V_B2 at the end of the
; same call, because the sprite hook expects them only in a battle.
bits 16
cpu 186
org ROWS_AT
%include "stage_layout.inc"
%define IMG 0xFD00
%define V_B1 0xFD72
%define V_B2 0xFD74
call near KEEP
cmp byte [PORTRAIT_USED],0
je .end
mov ax,[PORTRAIT_ROWS]
mov [V_B1],ax
or ax,[PORTRAIT_ROWS+2]
jz .end
mov ax,[PORTRAIT_ROWS+2]
mov [V_B2],ax
mov word [IMG+36],1             ; lets fighter_palettes run
.end:
ret
