; ============================================================================
; C64 PROGRAMMER'S LLM — 7 x 64-Step Full A-B-C-D SID Compositions!
;   Block 1 ($7100-$73EF -> relocated at boot to $B700-$B9EF, 752 B exact!):
;     - Songs 0..4 Voice 1 & Voice 2 (5 x 128 = 640 B)
;     - ALL 7 Songs Voice 3 Drums, 2-bit packed 4 steps/byte (7 x 16 = 112 B)
;   (Songs 5..6 Voice 1 & Voice 2 live in sid_songs_extra.inc = 256 B)
; ============================================================================

pack4 .function a, b, c, d
.endfunction (a & 3) | ((b & 3) << 2) | ((c & 3) << 4) | ((d & 3) << 6)

SID_RELOC_OFF = $b700 - $7100   ; +$4600 relocation from PRG $7100 -> RAM $B700!

; ----------------------------------------------------------------------------
; Songs 0..4 Voice 1 (64 steps each = 320 B) — ALL 50 Hz PWM CHORD ARPEGGIOS!
; ----------------------------------------------------------------------------
S0_V1_P:
    ; Song 0: "1982 Groove" — Cm 3-Note PWM Arpeggio Anthem (beloved original!)
    .byte  0, $ff,  5,  0,    1, $ff,  7, $ff,    2, $ff,  4,  2,    6, $ff,  3, $ff
    .byte  8, $ff,  5,  8,    7, $ff,  1,  7,   10, $ff,  2, 10,   11, $ff,  3, 11
    .byte  9, $ff,  4,  9,    7, $ff,  1, $ff,   10, $ff,  8, $ff,    4,  9,  6, 11
    .byte  8,  5,   0,  8,   10, $ff,  9,  4,    6, $ff, 11,  3,   11,  6,  3, $ff

S1_V1_P:
    ; Song 1: "Silicon Pulse" — Dark Am / F / Dm / E7 Syncopated PWM Arps!
    ;   16:Am  17:Am7  18:Am9  19:F  20:Dm  21:Dm7  24:Em  22:E7
    .byte 16, $ff, 18, 16,   19, $ff, 17, $ff,   20, $ff, 21, 20,   22, $ff, 24, $ff
    .byte 18, $ff, 17, 18,   19, $ff, 21, 19,    20, $ff, 16, 20,   22, $ff, 22, 18
    .byte 21, $ff, 20, 21,   17, $ff, 16, $ff,   19, $ff, 18, $ff,  20, 21, 22, 24
    .byte 18, 17,  16, 18,   19, $ff, 21, 20,    24, $ff, 22, 18,   22, 18, 16, $ff

S2_V1_P:
    ; Song 2 (ID 3): "Night Grid" — Last-Ninja Brooding D Minor Filtered Saw Lead + Vibrato!
    ;   29:F4 31:G4 33:A4 34:Bb4 37:C#5 38:D5 40:E5 41:F5 43:G5 45:A5
    .byte 38, $fe, $fe, 41,  40, $fe, 38, 34,   33, $fe, $fe, 34,  37, $fe, $ff, $ff
    .byte 38, $fe, 41, 45,   43, $fe, 41, 38,   34, $fe, 38, 34,   33, $fe, $ff, $ff
    .byte 34, $fe, 38, 34,   33, $fe, 31, 29,   31, $fe, 34, 31,   33, $fe, 37, $fe
    .byte 38, $fe, 41, 40,   38, 34, 33, $ff,   34, 33, 31, 33,    38, $fe, $fe, $ff

S3_V1_P:
    ; Song 3: "Dark Sector" — Driving Em / Cmaj7 / D / B7 Hacker Techno Arps!
    ;   24:Em  25:Em7  26:Cmaj7  14:D  16:Am  27:B7
    .byte 24, $ff, 25, 24,   26, $ff, 24, $ff,   14, $ff, 25, 14,   27, $ff, 24, $ff
    .byte 25, $ff, 24, 25,   26, $ff, 16, 26,    14, $ff, 24, 14,   27, $ff, 27, 25
    .byte 16, $ff, 26, 16,   14, $ff, 25, $ff,   26, $ff, 24, $ff,  16, 14, 27, 25
    .byte 25, 24,  26, 25,   14, $ff, 16, 14,    27, $ff, 27, 24,   25, 27, 24, $ff

S4_V1_P:
    ; Song 4 (ID 5): "Cyber Run" — Fast Cybernoid/Turrican F Minor PWM Synth Lead + Vibrato!
    ;   29:F4 32:Ab4 34:Bb4 36:C5 37:Db5 39:Eb5 41:F5
    .byte 29, 36, 32, 29,    37, $fe, 36, 32,   34, 39, 34, 32,    36, $fe, $ff, $ff
    .byte 29, 32, 36, 41,    39, $fe, 37, 36,   34, 36, 37, 39,    36, $fe, 39, $ff
    .byte 41, $fe, 39, 37,   39, $fe, 36, 34,   37, $fe, 36, 32,   36, $fe, 34, 32
    .byte 29, 32, 36, 37,    39, 37, 36, 34,    36, $fe, 32, 34,   29, $fe, $fe, $ff

; ----------------------------------------------------------------------------
; Songs 0..4 Voice 2 Resonant LP-Filtered Saw Bass (64 steps each = 320 B)
; ----------------------------------------------------------------------------
S0_V2_P:
    ; Song 0: "1982 Groove" — Cm / Eb / Ab / G resonant saw bass (original!)
    .byte  0, 12,  0, 12,     3, 15, 10, 22,     8, 20,  5, 17,     7, 19,  7, 19
    .byte  0, 12, 15, 12,    10, 22,  3, 15,     8, 20, 12, 20,     7, 19, 11, 19
    .byte  5, 17,  5, 17,    10, 22,  3, 15,     8, 20,  0, 12,     5, 17,  7, 19
    .byte  0, 12,  7, 19,     8, 20,  5, 17,     7, 19,  7, 11,     7, 19,  7, $ff

S1_V2_P:
    ; Song 1: "Silicon Pulse" — Am / F / Dm / E7 pulsing octave saw bass!
    .byte  9, 21,  9, 21,     5, 17,  9, 21,     2, 14,  2, 14,     4, 16,  7, 19
    .byte  9, 21, 12, 21,     5, 17,  2, 14,     2, 14,  9, 21,     4, 16,  8, 20
    .byte  2, 14,  2, 14,     0, 12,  9, 21,     5, 17,  9, 21,     2, 14,  4, 16
    .byte  9, 21,  4, 16,     5, 17,  2, 14,     4, 16,  8, 20,     9, 21,  9, $ff

S2_V2_P:
    ; Song 2: "Night Grid" — Deep brooding Dm / Bb / Gm / A7 sub-bass!
    .byte  2,  2, 14,  2,    10, 10, 22, 10,     7,  7, 19,  7,     9,  9, 21,  9
    .byte  2, 14,  2, $ff,    5, 17, 10, 22,     7, 19,  7, $ff,    9, 21,  9, 13
    .byte  7,  7, 19,  7,    10, 10,  5, 17,     2,  2, 14,  2,     9,  9, 21, 13
    .byte  2, 14,  7, 19,    10, 22,  7, 19,     9, 21,  9, 13,     2, 14,  2, $ff

S3_V2_P:
    ; Song 3: "Dark Sector" — Driving Em / C / D / B7 techno saw bass!
    .byte  4, 16,  4, 16,     0, 12,  4, 16,     2, 14,  2, 14,    11, 23,  4, 16
    .byte  4, 16,  7, 19,     0, 12,  9, 21,     2, 14,  4, 16,    11, 23,  6, 18
    .byte  9, 21,  0, 12,     2, 14,  4, 16,     0, 12,  4, 16,     9, 21, 11, 23
    .byte  4, 16,  0, 12,     2, 14,  9, 21,    11, 23,  6, 18,     4, 16,  4, $ff

S4_V2_P:
    ; Song 4 (ID 5): "Cyber Run" — Galloping syncopated Fm / Db / Eb / C square bass!
    .byte  5,  5, 17, $ff,    1,  1, 13,  3,     5, $ff, 17,  8,     0,  0, 12, $ff
    .byte  5,  5, 17,  8,     1, $ff, 13, 20,    3,  3, 15, $ff,     0,  7, 12, 19
    .byte  1,  1, 13, $ff,    3,  3, 15,  5,    10, $ff, 22, 17,     1,  1,  0, 12
    .byte  5,  5, 17,  1,     3, $ff, 15, 20,    0,  0, 12,  7,      5, 17,  5, $ff

; ----------------------------------------------------------------------------
; ALL 7 Songs Voice 3 Drums, 2-bit packed (4 steps/byte -> 16 B/song = 112 B!)
; ----------------------------------------------------------------------------
S0_DR_P:
    ; Song 0: "1982 Groove" — Original beloved electro beat!
    .byte pack4(1,3,2,3), pack4(1,3,2,3), pack4(1,3,2,3), pack4(1,1,2,3)
    .byte pack4(1,3,2,3), pack4(1,3,2,3), pack4(1,3,2,3), pack4(1,2,2,3)
    .byte pack4(1,3,2,3), pack4(1,1,2,3), pack4(1,3,2,3), pack4(1,2,1,2)
    .byte pack4(1,3,2,3), pack4(1,3,2,3), pack4(1,1,2,1), pack4(2,2,2,3)

S1_DR_P:
    ; Song 1: "Silicon Pulse" — Crisp syncopated electro-techno groove!
    .byte pack4(1,3,2,3), pack4(1,0,2,3), pack4(1,3,2,3), pack4(1,1,2,3)
    .byte pack4(1,3,2,3), pack4(1,0,2,3), pack4(1,3,2,1), pack4(2,2,2,3)
    .byte pack4(1,0,2,3), pack4(1,3,2,0), pack4(1,0,2,3), pack4(1,2,1,2)
    .byte pack4(1,3,2,3), pack4(1,1,2,3), pack4(1,2,2,1), pack4(2,2,2,3)

S2_DR_P:
    ; Song 2: "Night Grid" — Deep minimal cyberpunk pulse!
    .byte pack4(1,0,3,0), pack4(2,0,3,0), pack4(1,0,3,0), pack4(2,0,3,3)
    .byte pack4(1,0,3,0), pack4(2,0,3,0), pack4(1,1,3,0), pack4(2,0,2,3)
    .byte pack4(1,3,0,3), pack4(2,0,3,0), pack4(1,3,0,3), pack4(2,3,2,3)
    .byte pack4(1,0,3,0), pack4(2,0,3,0), pack4(1,1,2,0), pack4(2,0,3,0)

S3_DR_P:
    ; Song 3: "Dark Sector" — Driving 4-on-the-floor techno kick/hat/snare!
    .byte pack4(1,3,1,3), pack4(2,3,1,3), pack4(1,3,1,3), pack4(2,3,3,2)
    .byte pack4(1,3,1,3), pack4(2,3,1,3), pack4(1,1,2,3), pack4(1,2,3,2)
    .byte pack4(1,0,1,3), pack4(2,3,1,0), pack4(1,0,1,3), pack4(2,1,2,3)
    .byte pack4(1,3,1,3), pack4(2,3,1,3), pack4(1,1,2,2), pack4(2,2,2,3)

S4_DR_P:
    ; Song 4: "Cyber Run" — Fast relentless Hubbard action beat!
    .byte pack4(1,3,2,3), pack4(1,1,2,3), pack4(1,3,2,3), pack4(1,2,1,2)
    .byte pack4(1,3,2,3), pack4(1,1,2,3), pack4(1,3,2,1), pack4(2,2,1,2)
    .byte pack4(1,0,2,3), pack4(1,1,2,3), pack4(1,0,2,3), pack4(1,2,2,3)
    .byte pack4(1,3,2,3), pack4(1,1,2,1), pack4(2,1,2,1), pack4(2,2,2,2)

S5_DR_P:
    ; Song 5 (ID 6): "Starlight Grid" — Half-time spacious dub/space breakbeat!
    .byte pack4(1,0,0,3), pack4(0,0,2,0), pack4(1,0,3,0), pack4(0,3,2,0)
    .byte pack4(1,0,0,3), pack4(0,1,2,0), pack4(1,0,3,0), pack4(0,0,2,3)
    .byte pack4(1,0,3,0), pack4(0,0,2,3), pack4(1,1,0,3), pack4(0,0,2,0)
    .byte pack4(1,0,0,3), pack4(0,1,2,0), pack4(1,0,3,2), pack4(0,3,2,0)

S6_DR_P:
    ; Song 6: "Root Access" — Hypnotic 4-on-the-floor underground techno beat!
    .byte pack4(1,0,3,0), pack4(1,0,3,2), pack4(1,0,3,0), pack4(1,3,3,2)
    .byte pack4(1,0,3,0), pack4(1,0,3,2), pack4(1,0,3,3), pack4(1,2,3,2)
    .byte pack4(1,3,3,0), pack4(1,0,3,2), pack4(1,3,3,0), pack4(1,1,3,2)
    .byte pack4(1,0,3,3), pack4(1,0,3,2), pack4(1,1,2,1), pack4(2,3,2,3)

; Relocated runtime addresses in $B700-$B9EF!
S0_V1 = S0_V1_P + SID_RELOC_OFF
S1_V1 = S1_V1_P + SID_RELOC_OFF
S2_V1 = S2_V1_P + SID_RELOC_OFF
S3_V1 = S3_V1_P + SID_RELOC_OFF
S4_V1 = S4_V1_P + SID_RELOC_OFF
S0_V2 = S0_V2_P + SID_RELOC_OFF
S1_V2 = S1_V2_P + SID_RELOC_OFF
S2_V2 = S2_V2_P + SID_RELOC_OFF
S3_V2 = S3_V2_P + SID_RELOC_OFF
S4_V2 = S4_V2_P + SID_RELOC_OFF
S0_DR = S0_DR_P + SID_RELOC_OFF
S1_DR = S1_DR_P + SID_RELOC_OFF
S2_DR = S2_DR_P + SID_RELOC_OFF
S3_DR = S3_DR_P + SID_RELOC_OFF
S4_DR = S4_DR_P + SID_RELOC_OFF
S5_DR = S5_DR_P + SID_RELOC_OFF
S6_DR = S6_DR_P + SID_RELOC_OFF
