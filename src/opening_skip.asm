; T113: in a gap of the colour hook. Near-called when a shade register changed,
; before the hook writes its 16 rows. In a scene of the opening film those rows
; belong to opening.asm, which writes them later in the same VBlank.
bits 16
cpu 186
org AT
    cmp byte [SKIP],0
    je .rows
    pop ax
    jmp near 0x01F1             ; past the rows
.rows:
    ret
