; ============================================================================
; Song 5 Voice 1 & Voice 2 (128 B total, stays in main code space!)
; (Song 6 V1 & V2 live in the free $5224/$57AE pockets in main_prg_d64.asm!)
; ============================================================================

S5_V1:
    ; Song 5: "Starlight Arp" — Soaring Gm Space Arpeggios (Chords 12..15 + 1,4,7,8!)
    ;   12:Gm (G4,Bb4,D5), 13:Gm7 (Bb4,D5,G5), 14:D7 (F#4,A4,D5), 15:Cm6 (G4,C5,Eb5)
    .byte 12, $ff, 13, 12,    1, $ff,  7, $ff,   15, $ff,  8, 15,   14, $ff, 14, $ff
    .byte 13, $ff, 12, 13,    7, $ff,  1,  7,     4, $ff, 15,  4,   14, $ff, 12, 14
    .byte  1, $ff,  7,  1,   15, $ff, 13, $ff,    4, $ff,  7, $ff,   14, 12, 13, 14
    .byte 13, 12,  15, 13,    1, $ff,  7, 15,    14, $ff, 14, 13,   12, $ff, $ff, $ff

S5_V2:
    ; Song 5: "Starlight Arp" — Deep pulsing Gm / Eb / Cm / D7 octave bass!
    .byte  7, 19,  7, 19,     3, 15, 10, 22,     0, 12,  0, 12,     2, 14,  2, 14
    .byte  7, 19, 10, 22,    10, 22,  3, 15,     5, 17,  0, 12,     2, 14,  6, 18
    .byte  3, 15, 10, 22,     0, 12,  7, 19,     5, 17, 10, 22,     2, 14,  2, 14
    .byte  7, 19,  0, 12,     3, 15, 10, 22,     2, 14,  6, 18,     7, 19,  7, $ff
