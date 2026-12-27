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
; Songs 0..4 Voice 1 (64 steps each = 320 B)
; ----------------------------------------------------------------------------
S0_V1_P:
    ; Song 0: "1982 Groove" — Cm 3-Note PWM Arpeggio Anthem (Chords 0..11)
    .byte  0, $ff,  5,  0,    1, $ff,  7, $ff,    2, $ff,  4,  2,    6, $ff,  3, $ff
    .byte  8, $ff,  5,  8,    7, $ff,  1,  7,   10, $ff,  2, 10,   11, $ff,  3, 11
    .byte  9, $ff,  4,  9,    7, $ff,  1, $ff,   10, $ff,  8, $ff,    4,  9,  6, 11
    .byte  8,  5,   0,  8,   10, $ff,  9,  4,    6, $ff, 11,  3,   11,  6,  3, $ff

S1_V1_P:
    ; Song 1: "Neon Hero" — 1986 Am Heroic Lead w/ Vibrato
    .byte 33, $fe, 36, $fe,  40, $fe, 38, 36,   33, $fe, 36, $fe,  41, $fe, 40, 38
    .byte 40, $fe, 36, $fe,  31, $fe, 35, 38,   36, 35,  33, $fe,  32, $fe, 35, 40
    .byte 38, $fe, 41, $fe,  45, $fe, 43, 41,   40, $fe, 36, $fe,  33, $fe, 36, 40
    .byte 41, $fe, 40, 38,   43, $fe, 41, 40,   38, 36,  35, 33,   32, $fe, 35, 38

S2_V1_P:
    ; Song 2: "Midnight Bell" — Slow Dm Shimmering Space Chimes
    .byte 38, $fe, 33, $fe,  41, $fe, 40, $fe,  38, $fe, $fe, $ff,  36, $fe, 34, $fe
    .byte 36, $fe, 31, $fe,  40, $fe, 38, $fe,  37, $fe, $fe, $fe,  33, $fe, $ff, $ff
    .byte 43, $fe, 41, $fe,  38, $fe, 34, $fe,  41, $fe, 38, $fe,  33, $fe, $fe, $ff
    .byte 46, $fe, 45, $fe,  43, $fe, 41, $fe,  40, $fe, 37, $fe,  38, $fe, $fe, $ff

S3_V1_P:
    ; Song 3: "Bit Funk 64" — Upbeat Em Cracktro Synth-Funk
    .byte 28, 31, $ff, 35,  $ff, 33, 31, 28,    31, 35, $ff, 38,  $ff, 35, 33, 31
    .byte 33, 36, $ff, 40,  $ff, 38, 36, 33,    35, $ff, 39, $ff,  42, $ff, 39, 35
    .byte 36, 40, $ff, 43,  $ff, 40, 38, 36,    38, 42, $ff, 45,  $ff, 42, 40, 38
    .byte 40, $ff, 38, 35,   31, 35, 38, $ff,   33, 35,  38, 35,   39, $ff, 42, 35

S4_V1_P:
    ; Song 4: "Cyber Chase" — Fast Fm Rob Hubbard Action Synth-Rock!
    .byte 29, 32, 36, 32,    29, 36, 39, 36,    28, 31, 36, 31,    34, 32, 31, 28
    .byte 29, 32, 36, 39,    41, $fe, 39, 36,   34, 36, 39, 36,    36, $fe, 32, 31
    .byte 37, $fe, 36, 34,   32, $fe, 34, 36,   39, $fe, 37, 36,   34, $fe, 36, 37
    .byte 41, 39, 36, 32,    39, 36, 34, 32,    36, 34, 32, 31,    28, 31, 34, 36

; ----------------------------------------------------------------------------
; Songs 0..4 Voice 2 Bass / Pad (64 steps each = 320 B)
; ----------------------------------------------------------------------------
S0_V2_P:
    .byte  0, 12,  0, 12,     3, 15, 10, 22,     8, 20,  5, 17,     7, 19,  7, 19
    .byte  0, 12, 15, 12,    10, 22,  3, 15,     8, 20, 12, 20,     7, 19, 11, 19
    .byte  5, 17,  5, 17,    10, 22,  3, 15,     8, 20,  0, 12,     5, 17,  7, 19
    .byte  0, 12,  7, 19,     8, 20,  5, 17,     7, 19,  7, 11,     7, 19,  7, $ff

S1_V2_P:
    .byte  9,  9, 21,  9,     9,  9, 21, 19,     5,  5, 17,  5,     5,  5, 17, 14
    .byte  0,  0, 12,  0,     7,  7, 19,  7,     2, 14,  2, $ff,    4, 16,  4, 16
    .byte  2,  2, 14,  2,     2,  2, 14, 12,     9,  9, 21,  9,     9,  9, 21, 16
    .byte  5,  5, 17,  5,     7,  7, 19,  7,     2, 14,  9, 21,     4, 16,  4, 16

S2_V2_P:
    .byte  2, $fe, $fe, $fe,  9, $fe, $fe, $fe, 10, $fe, $fe, $fe,  5, $fe, $fe, $fe
    .byte  0, $fe, $fe, $fe,  7, $fe, $fe, $fe,  9, $fe, $fe, $fe,  4, $fe, $fe, $fe
    .byte  7, $fe, $fe, $fe,  2, $fe, $fe, $fe, 10, $fe, $fe, $fe,  9, $fe, $fe, $fe
    .byte 10, $fe, $fe, $fe,  0, $fe, $fe, $fe,  9, $fe, $fe, $fe,  2, $fe, $fe, $fe

S3_V2_P:
    .byte  4, $ff, 16, $ff, $ff,  4,  7, $ff,    7, $ff, 19, $ff, $ff,  7,  2, $ff
    .byte  9, $ff, 21, $ff, $ff,  9,  4, $ff,   11, $ff,  6, $ff,  11, $ff, 15, $ff
    .byte  0, $ff, 12, $ff, $ff,  0,  4, $ff,    2, $ff, 14, $ff, $ff,  2,  6, $ff
    .byte  4, $ff, 16,  7,  $ff,  4,  9, $ff,    9, $ff, 11, $ff,  11, 15, 11, $ff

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
    .byte pack4(1,3,2,3), pack4(1,3,2,3), pack4(1,3,2,3), pack4(1,1,2,3)
    .byte pack4(1,3,2,3), pack4(1,3,2,3), pack4(1,3,2,3), pack4(1,2,2,3)
    .byte pack4(1,3,2,3), pack4(1,1,2,3), pack4(1,3,2,3), pack4(1,2,1,2)
    .byte pack4(1,3,2,3), pack4(1,3,2,3), pack4(1,1,2,1), pack4(2,2,2,3)

S1_DR_P:
    .byte pack4(1,3,1,3), pack4(2,3,1,3), pack4(1,3,1,3), pack4(2,3,3,2)
    .byte pack4(1,3,1,3), pack4(2,3,1,3), pack4(1,1,2,3), pack4(1,2,1,2)
    .byte pack4(1,0,1,3), pack4(2,3,0,3), pack4(1,0,1,3), pack4(2,1,2,3)
    .byte pack4(1,3,1,3), pack4(2,3,1,3), pack4(1,1,2,2), pack4(1,2,2,2)

S2_DR_P:
    .byte pack4(1,0,3,0), pack4(0,0,3,0), pack4(1,0,3,0), pack4(0,0,3,0)
    .byte pack4(1,0,3,0), pack4(0,0,3,0), pack4(1,0,3,0), pack4(0,0,0,0)
    .byte pack4(1,0,3,0), pack4(2,0,3,0), pack4(1,0,3,0), pack4(0,0,3,0)
    .byte pack4(1,0,3,0), pack4(0,0,3,0), pack4(1,0,0,0), pack4(0,0,0,0)

S3_DR_P:
    .byte pack4(1,3,0,1), pack4(2,0,3,1), pack4(1,3,0,1), pack4(2,3,1,3)
    .byte pack4(1,3,0,1), pack4(2,0,3,1), pack4(1,3,2,1), pack4(2,2,1,3)
    .byte pack4(1,3,1,0), pack4(2,3,0,1), pack4(1,3,1,0), pack4(2,1,2,3)
    .byte pack4(1,3,0,1), pack4(2,3,1,3), pack4(1,1,2,1), pack4(2,2,2,1)

S4_DR_P:
    ; Song 4: "Cyber Chase" — Relentless fast driving rock kick/snare!
    .byte pack4(1,3,2,3), pack4(1,1,2,3), pack4(1,3,2,3), pack4(1,2,1,2)
    .byte pack4(1,3,2,3), pack4(1,1,2,3), pack4(1,3,2,1), pack4(2,2,1,2)
    .byte pack4(1,0,2,3), pack4(1,1,2,3), pack4(1,0,2,3), pack4(1,2,2,3)
    .byte pack4(1,3,2,3), pack4(1,1,2,1), pack4(2,1,2,1), pack4(2,2,2,2)

S5_DR_P:
    ; Song 5: "Starlight Arp" — Dreamy pulsing synthwave beat!
    .byte pack4(1,0,3,0), pack4(2,0,3,0), pack4(1,0,3,0), pack4(2,0,3,3)
    .byte pack4(1,0,3,0), pack4(2,0,3,0), pack4(1,1,3,0), pack4(2,0,2,3)
    .byte pack4(1,0,0,3), pack4(2,0,3,0), pack4(1,0,0,3), pack4(2,3,2,3)
    .byte pack4(1,0,3,0), pack4(2,0,3,0), pack4(1,1,2,0), pack4(2,3,2,0)

S6_DR_P:
    ; Song 6: "8-Bit Boogie" — Cheerful bouncy C64 arcade platformer beat!
    .byte pack4(1,3,2,3), pack4(1,3,2,1), pack4(1,3,2,3), pack4(1,1,2,3)
    .byte pack4(1,3,2,3), pack4(1,3,2,1), pack4(1,3,2,2), pack4(1,2,2,3)
    .byte pack4(1,3,2,3), pack4(0,3,2,1), pack4(1,3,2,3), pack4(1,2,1,2)
    .byte pack4(1,3,2,3), pack4(1,1,2,3), pack4(1,2,1,2), pack4(2,2,1,3)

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
