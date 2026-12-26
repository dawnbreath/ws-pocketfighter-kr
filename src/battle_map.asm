; T112: is a stage on the background map? Near-called once per VBlank before the
; hooks that need it (menu_tiles.asm). They used to test bit 5 of 1011, one cell
; of the top row. The talk after the last fight and the demo fights scroll the
; map in 8 or 12 rows further down, so that cell said nothing there: the stage
; lost its colours, or a stage was "seen" behind an ending picture and its tiles
; overwrote the picture. These four cells lie where an ending picture clears the
; map, and at least two of them have bank bit 13 in every stage and position.
; Clobbers AX. DS=0.
bits 16
cpu 186
%include "stage_layout.inc"
org 0x04E6
    mov al,[0x1163]
    or al,[0x1167]
    or al,[0x11AF]
    or al,[0x1263]
    and al,0x20
    mov [BATTLE_MAP],al
    ret
%if ($-$$)>0x1A
%error no room
%endif
