; ============================================================================
; Song 5 Voice 1 & Voice 2 (128 B total, stays in main code space!)
; (Song 6 V1 & V2 live in the free $5224/$57AE pockets in main_prg_d64.asm!)
; ============================================================================

S5_V1:
    ; Song 5 (ID 6): "Starlight Grid" — Slow Half-Time Sustained Gm Space-Dub Arps!
    ;   12:Gm  13:Gm7  1:Eb  7:Bb  15:Cm6  8:Cm7  4:Fm  14:D
    .byte 12, $fe, $fe, 13,    1, $fe, $fe, $ff,  15, $fe, $fe,  8,  14, $fe, $ff, $ff
    .byte 13, $fe, 12, $fe,    7, $fe, $fe,  1,    4, $fe, $fe, 15,  14, $fe, $fe, $ff
    .byte  1, $fe, $fe,  7,   15, $fe, 13, $ff,    4, $fe, $fe,  7,  14, $fe, 12, 13
    .byte 13, $fe, 15, $fe,    1, $fe,  7, $ff,   14, $fe, $fe, 13,  12, $fe, $fe, $ff

S5_V2:
    ; Song 5 (ID 6): "Starlight Grid" — Deep Slow Melodic Gm / Eb / Cm / D Triangle Dub Bass!
    .byte  7, $fe, 19, $fe,    3, $fe, 15, 10,     0, $fe, 12, $fe,   2, $fe, 14, $ff
    .byte  7, $fe, 10, 14,    10, $fe,  3, $fe,    5, $fe,  0, 12,    2, $fe,  6, 18
    .byte  3, $fe, 10, $fe,    0, $fe,  7, 19,     5, $fe, 10, $fe,   2, $fe, 14, $ff
    .byte  7, $fe,  0, $fe,    3, $fe, 10, $fe,    2, $fe,  6, $fe,   7, $fe, $fe, $ff
