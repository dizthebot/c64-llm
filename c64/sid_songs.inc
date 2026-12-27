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
; Songs 0..4 Voice 1 (64 steps each = 320 B) — ALL DARK TECHNO / HACKER VIBES!
; ----------------------------------------------------------------------------
S0_V1_P:
    ; Song 0: "Mainframe 1982" — Dark Cm 3-Note PWM Electro Arps (Chords 0..11)
    .byte  0, $ff,  5,  0,    1, $ff,  7, $ff,    2, $ff,  4,  2,    6, $ff,  3, $ff
    .byte  8, $ff,  5,  8,    7, $ff,  1,  7,   10, $ff,  2, 10,   11, $ff,  3, 11
    .byte  9, $ff,  4,  9,    7, $ff,  1, $ff,   10, $ff,  8, $ff,    4,  9,  6, 11
    .byte  8,  5,   0,  8,   10, $ff,  9,  4,    6, $ff, 11,  3,   11,  6,  3, $ff

S1_V1_P:
    ; Song 1: "Acid 6581" — 128 BPM E Phrygian TB-303 Acid Techno Sequence!
    ;   (E3=16 F3=17 G3=19 A3=21 B3=23 C4=24 D4=26 E4=28 F4=29 G4=31)
    .byte 16, 16, 28, 16,   17, 16, 23, 16,    16, 28, 29, 28,   23, 19, 17, 16
    .byte 16, 16, 28, 16,   24, 23, 19, 16,    17, 29, 28, 24,   23, 19, 17, $ff
    .byte 28, 28, 29, 28,   23, 28, 31, 28,    24, 24, 28, 24,   23, 21, 19, 17
    .byte 29, 28, 24, 23,   28, 23, 19, 17,    16, 17, 19, 23,   24, 23, 17, 16

S2_V1_P:
    ; Song 2: "Dark Kernel" — Brooding D Phrygian Darkwave / Cyberpunk Synth!
    ;   (D3=14 Eb3=15 F3=17 G3=19 A3=21 Bb3=22 C4=24 D4=26 Eb4=27 F4=29 A4=33)
    .byte 26, $fe, $fe, 27,  26, $fe, 21, $fe,  22, $fe, $fe, 21,  19, $fe, 17, $ff
    .byte 26, $fe, 29, $fe,  27, $fe, 26, 22,   21, $fe, $fe, $fe,  15, $fe, 14, $ff
    .byte 29, $fe, 27, 26,   22, $fe, 26, 29,   33, $fe, 29, 27,   26, $fe, 21, $ff
    .byte 27, $fe, 26, 22,   21, $fe, 19, 17,   15, $fe, 21, 22,   26, $fe, $fe, $ff

S3_V1_P:
    ; Song 3: "Zero-Day EBM" — Gritty F# Phrygian Industrial Hacker Electro!
    ;   (F#3=18 G3=19 A3=21 B3=23 C#4=25 D4=26 E4=28 F#4=30 G4=31 A4=33)
    .byte 18, $ff, 30, 18,   19, $ff, 18, 25,   18, $ff, 30, 31,   30, 25, 21, 19
    .byte 18, $ff, 30, 18,   26, $ff, 25, 21,   19, $ff, 31, 30,   25, 21, 19, 18
    .byte 21, $ff, 33, 21,   25, $ff, 30, 25,   26, $ff, 31, 26,   25, 23, 21, 19
    .byte 30, 25, 18, 30,    31, 26, 19, 31,    28, 25, 21, 19,    18, $ff, 25, 18

S4_V1_P:
    ; Song 4: "Cyber Chase" — Fast Fm Relentless Hubbard Action Techno!
    .byte 29, 32, 36, 32,    29, 36, 39, 36,    28, 31, 36, 31,    34, 32, 31, 28
    .byte 29, 32, 36, 39,    41, $fe, 39, 36,   34, 36, 39, 36,    36, $fe, 32, 31
    .byte 37, $fe, 36, 34,   32, $fe, 34, 36,   39, $fe, 37, 36,   34, $fe, 36, 37
    .byte 41, 39, 36, 32,    39, 36, 34, 32,    36, 34, 32, 31,    28, 31, 34, 36

; ----------------------------------------------------------------------------
; Songs 0..4 Voice 2 Bass / Sub (64 steps each = 320 B)
; ----------------------------------------------------------------------------
S0_V2_P:
    .byte  0, 12,  0, 12,     3, 15, 10, 22,     8, 20,  5, 17,     7, 19,  7, 19
    .byte  0, 12, 15, 12,    10, 22,  3, 15,     8, 20, 12, 20,     7, 19, 11, 19
    .byte  5, 17,  5, 17,    10, 22,  3, 15,     8, 20,  0, 12,     5, 17,  7, 19
    .byte  0, 12,  7, 19,     8, 20,  5, 17,     7, 19,  7, 11,     7, 19,  7, $ff

S1_V2_P:
    ; Song 1: "Acid 6581" — Rolling 16th-note E2/F2/G2/C2 techno acid sub-bass!
    .byte  4, 16,  4, 16,     5, 17,  4, 16,     4, 16,  7, 19,     5, 17,  4, 16
    .byte  4, 16,  4, 16,     0, 12,  4, 16,     5, 17,  5, 17,     7, 19,  5, 17
    .byte  4, 16,  5, 17,     4, 16,  7, 19,     0, 12,  0, 12,     2, 14,  5, 17
    .byte  5, 17,  4, 16,     0, 12, 11, 23,     4, 16,  5, 17,     4, 16,  4, 16

S2_V2_P:
    ; Song 2: "Dark Kernel" — Deep pulsing D2/Eb2/Bb2/A2 cyberpunk synthwave bass!
    .byte  2,  2, 14,  2,     2,  2, 14,  3,    10, 10, 22, 10,     7,  7, 19,  7
    .byte  2,  2, 14,  2,     3,  3, 15,  3,     9,  9, 21,  9,     3,  3,  2, 14
    .byte 10, 10, 22, 10,     2,  2, 14,  2,     5,  5, 17,  5,     9,  9, 21,  9
    .byte  3,  3, 15,  3,     7,  7, 19,  7,     9,  9, 10,  9,     2, 14,  2, $ff

S3_V2_P:
    ; Song 3: "Zero-Day EBM" — Aggressive syncopated F#2/G2/A2/E2 industrial bass!
    .byte  6, 18,  6, $ff,    7, 19,  6, 18,     6, 18,  6, $ff,    9, 21,  7, 19
    .byte  6, 18,  6, $ff,    2, 14,  6, 18,     7, 19,  7, $ff,    4, 16,  7, 19
    .byte  9, 21,  9, $ff,    6, 18,  6, 18,     2, 14,  2, $ff,    4, 16,  7, 19
    .byte  6, 18,  6, 18,     7, 19,  7, 19,     4, 16,  4, 16,     6, 18,  6, $ff

S4_V2_P:
    ; Song 4: "Cyber Chase" — Relentless 8th-note pumping Fm / C / Db / Eb bass!
    .byte  5, 17,  5, 17,     5, 17,  8, 17,     0, 12,  0, 12,    10, 22,  0, 12
    .byte  5, 17,  5, 17,     8, 20,  5, 17,     3, 15,  3, 15,     0, 12,  7, 19
    .byte  1, 13,  1, 13,     8, 20,  8, 20,     3, 15,  3, 15,    10, 22,  1, 13
    .byte  5, 17,  3, 15,     1, 13,  8, 20,    10, 22,  0, 12,     0, 12,  0, 12

; ----------------------------------------------------------------------------
; ALL 7 Songs Voice 3 Drums, 2-bit packed (4 steps/byte -> 16 B/song = 112 B!)
; ----------------------------------------------------------------------------
S0_DR_P:
    ; Song 0: "Mainframe 1982" — Crisp electro-techno kick/hat/snare!
    .byte pack4(1,3,2,3), pack4(1,3,2,3), pack4(1,3,2,3), pack4(1,1,2,3)
    .byte pack4(1,3,2,3), pack4(1,3,2,3), pack4(1,3,2,3), pack4(1,2,2,3)
    .byte pack4(1,3,2,3), pack4(1,1,2,3), pack4(1,3,2,3), pack4(1,2,1,2)
    .byte pack4(1,3,2,3), pack4(1,3,2,3), pack4(1,1,2,1), pack4(2,2,2,3)

S1_DR_P:
    ; Song 1: "Acid 6581" — Pounding 4-on-the-floor Berlin Techno kick & offbeat hat!
    .byte pack4(1,0,3,0), pack4(1,0,3,2), pack4(1,0,3,0), pack4(1,3,3,2)
    .byte pack4(1,0,3,0), pack4(1,0,3,2), pack4(1,0,3,3), pack4(1,2,3,2)
    .byte pack4(1,3,3,0), pack4(1,0,3,2), pack4(1,3,3,0), pack4(1,1,3,2)
    .byte pack4(1,0,3,3), pack4(1,0,3,2), pack4(1,1,2,1), pack4(2,3,2,3)

S2_DR_P:
    ; Song 2: "Dark Kernel" — Deep minimal darkwave pulse (sub-kick + snare + hats)!
    .byte pack4(1,0,3,0), pack4(2,0,3,0), pack4(1,0,3,0), pack4(2,0,3,3)
    .byte pack4(1,0,3,0), pack4(2,0,3,0), pack4(1,1,3,0), pack4(2,0,2,3)
    .byte pack4(1,3,0,3), pack4(2,0,3,0), pack4(1,3,0,3), pack4(2,3,2,3)
    .byte pack4(1,0,3,0), pack4(2,0,3,0), pack4(1,1,2,0), pack4(2,0,3,0)

S3_DR_P:
    ; Song 3: "Zero-Day EBM" — Heavy industrial EBM stomping beat!
    .byte pack4(1,3,2,3), pack4(1,3,2,1), pack4(1,3,2,3), pack4(1,1,2,3)
    .byte pack4(1,3,2,3), pack4(1,3,2,1), pack4(1,2,2,3), pack4(2,1,2,3)
    .byte pack4(1,0,2,3), pack4(1,3,2,0), pack4(1,0,2,3), pack4(1,2,1,2)
    .byte pack4(1,3,2,3), pack4(1,1,2,3), pack4(1,2,1,2), pack4(2,2,2,3)

S4_DR_P:
    ; Song 4: "Cyber Chase" — Relentless fast driving cyber-techno beat!
    .byte pack4(1,3,2,3), pack4(1,1,2,3), pack4(1,3,2,3), pack4(1,2,1,2)
    .byte pack4(1,3,2,3), pack4(1,1,2,3), pack4(1,3,2,1), pack4(2,2,1,2)
    .byte pack4(1,0,2,3), pack4(1,1,2,3), pack4(1,0,2,3), pack4(1,2,2,3)
    .byte pack4(1,3,2,3), pack4(1,1,2,1), pack4(2,1,2,1), pack4(2,2,2,2)

S5_DR_P:
    ; Song 5: "Neural Grid" — Driving 4-on-the-floor dark trance/techno kick + hats!
    .byte pack4(1,0,3,0), pack4(1,3,2,3), pack4(1,0,3,0), pack4(1,3,2,3)
    .byte pack4(1,0,3,0), pack4(1,3,2,3), pack4(1,1,3,0), pack4(1,2,2,3)
    .byte pack4(1,3,3,0), pack4(1,0,2,3), pack4(1,3,3,0), pack4(1,2,2,3)
    .byte pack4(1,0,3,3), pack4(1,3,2,3), pack4(1,1,2,1), pack4(2,2,2,3)

S6_DR_P:
    ; Song 6: "Root Shell" — Relentless 132 BPM underground dark techno kick/hat/clap!
    .byte pack4(1,3,1,3), pack4(2,3,1,3), pack4(1,3,1,3), pack4(2,3,3,2)
    .byte pack4(1,3,1,3), pack4(2,3,1,3), pack4(1,1,2,3), pack4(1,2,3,2)
    .byte pack4(1,0,1,3), pack4(2,3,1,0), pack4(1,0,1,3), pack4(2,1,2,3)
    .byte pack4(1,3,1,3), pack4(2,3,1,3), pack4(1,1,2,2), pack4(2,2,2,3)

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
