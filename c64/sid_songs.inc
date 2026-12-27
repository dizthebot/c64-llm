; ============================================================================
; C64 PROGRAMMER'S LLM — 4 x 64-Step Full A-B-C-D SID Compositions (768 B!)
;   Packed at $7100-$73FF in PRG -> relocated at boot to $B700-$B9FF!
;     $B700-$B7FF (256 B): SONG_V1_DATA   (4 songs x 64 steps)
;     $B800-$B8FF (256 B): SONG_V2_DATA   (4 songs x 64 steps)
;     $B900-$B9FF (256 B): SONG_DRUM_DATA (4 songs x 64 steps)
; ============================================================================

SONG_V1_DATA   = $b700
SONG_V2_DATA   = $b800
SONG_DRUM_DATA = $b900

; --- $B700: 4 x 64-Step Voice 1 Tracks ($FE = hold/tie, $FF = rest) ---
SONG_V1_PACKED:
    ; Song 0: "1982 Groove" — Cm 3-Note PWM Arpeggio Anthem (A -> B -> C -> D!)
    ;   A (0..15):  Original beloved Cm -> Eb/Bb -> Ab/Fm -> Gsus/G5 hook!
    .byte  0, $ff,  5,  0,    1, $ff,  7, $ff,    2, $ff,  4,  2,    6, $ff,  3, $ff
    ;   B (16..31): Lifting Chorus (Cm7 -> Bb -> Ab5 -> G7!)
    .byte  8, $ff,  5,  8,    7, $ff,  1,  7,   10, $ff,  2, 10,   11, $ff,  3, 11
    ;   C (32..47): Dramatic Bridge (Fm7 -> Bb -> Eb -> Ab5 -> Fm -> G7!)
    .byte  9, $ff,  4,  9,    7, $ff,  1, $ff,   10, $ff,  8, $ff,    4,  9,  6, 11
    ;   D (48..63): Climactic Finale & Turnaround back to Cm!
    .byte  8,  5,   0,  8,   10, $ff,  9,  4,    6, $ff, 11,  3,   11,  6,  3, $ff

    ; Song 1: "Neon Hero" — 1986 Am Heroic Lead w/ Delayed Vibrato (A -> B -> C -> D!)
    ;   A (0..15):  Iconic Am -> F -> C -> G theme!
    .byte 33, $fe, 36, $fe,  40, $fe, 38, 36,   33, $fe, 36, $fe,  41, $fe, 40, 38
    ;   B (16..31): Answering phrase climbing to G5/A5!
    .byte 40, $fe, 36, $fe,  31, $fe, 35, 38,   36, 35,  33, $fe,  32, $fe, 35, 40
    ;   C (32..47): Dramatic Dm -> Am -> F -> E7 singing bridge!
    .byte 38, $fe, 41, $fe,  45, $fe, 43, 41,   40, $fe, 36, $fe,  33, $fe, 36, 40
    ;   D (48..63): Soaring Chorus Climax (F -> G -> Am -> E7 turnaround!)
    .byte 41, $fe, 40, 38,   43, $fe, 41, 40,   38, 36,  35, 33,   32, $fe, 35, 38

    ; Song 2: "Midnight Bell" — Slow Dm Shimmering Space Chimes (A -> B -> C -> D!)
    ;   A (0..15):  Original dreamy Dm -> Bb -> C -> A7 opening!
    .byte 38, $fe, 33, $fe,  41, $fe, 40, $fe,  38, $fe, $fe, $ff,  36, $fe, 34, $fe
    ;   B (16..31): Echoing harmonic climb!
    .byte 36, $fe, 31, $fe,  40, $fe, 38, $fe,  37, $fe, $fe, $fe,  33, $fe, $ff, $ff
    ;   C (32..47): High celestial Gm -> Dm -> Bb -> A7 shimmer!
    .byte 43, $fe, 41, $fe,  38, $fe, 34, $fe,  41, $fe, 38, $fe,  33, $fe, $fe, $ff
    ;   D (48..63): Gentle descending resolution back to Dm!
    .byte 46, $fe, 45, $fe,  43, $fe, 41, $fe,  40, $fe, 37, $fe,  38, $fe, $fe, $ff

    ; Song 3: "Bit Funk 64" — Upbeat Em Cracktro Synth-Funk (A -> B -> C -> D!)
    ;   A (0..15):  Original bouncy Em -> G riff!
    .byte 28, 31, $ff, 35,  $ff, 33, 31, 28,    31, 35, $ff, 38,  $ff, 35, 33, 31
    ;   B (16..31): Rising A -> B7 call-and-response!
    .byte 33, 36, $ff, 40,  $ff, 38, 36, 33,    35, $ff, 39, $ff,  42, $ff, 39, 35
    ;   C (32..47): High funky C -> D -> Em -> Bm slap breakdown!
    .byte 36, 40, $ff, 43,  $ff, 40, 38, 36,    38, 42, $ff, 45,  $ff, 42, 40, 38
    ;   D (48..63): Climactic E5 funk lick & B7 turnaround!
    .byte 40, $ff, 38, 35,   31, 35, 38, $ff,   33, 35,  38, 35,   39, $ff, 42, 35

; --- $B800: 4 x 64-Step Voice 2 Bass / Pad Tracks ($FE = hold, $FF = rest) ---
SONG_V2_PACKED:
    ; Song 0: "1982 Groove" — Driving Octave Saw Bass (A -> B -> C -> D!)
    .byte  0, 12,  0, 12,     3, 15, 10, 22,     8, 20,  5, 17,     7, 19,  7, 19
    .byte  0, 12, 15, 12,    10, 22,  3, 15,     8, 20, 12, 20,     7, 19, 11, 19
    .byte  5, 17,  5, 17,    10, 22,  3, 15,     8, 20,  0, 12,     5, 17,  7, 19
    .byte  0, 12,  7, 19,     8, 20,  5, 17,     7, 19,  7, 11,     7, 19,  7, $ff

    ; Song 1: "Neon Hero" — Driving Am / F / C / G / Dm / E7 Pulse Bass!
    .byte  9,  9, 21,  9,     9,  9, 21, 19,     5,  5, 17,  5,     5,  5, 17, 14
    .byte  0,  0, 12,  0,     7,  7, 19,  7,     2, 14,  2, $ff,    4, 16,  4, 16
    .byte  2,  2, 14,  2,     2,  2, 14, 12,     9,  9, 21,  9,     9,  9, 21, 16
    .byte  5,  5, 17,  5,     7,  7, 19,  7,     2, 14,  9, 21,     4, 16,  4, 16

    ; Song 2: "Midnight Bell" — Breathing Warm Filtered Pulse Pad Bass!
    .byte  2, $fe, $fe, $fe,  9, $fe, $fe, $fe, 10, $fe, $fe, $fe,  5, $fe, $fe, $fe
    .byte  0, $fe, $fe, $fe,  7, $fe, $fe, $fe,  9, $fe, $fe, $fe,  4, $fe, $fe, $fe
    .byte  7, $fe, $fe, $fe,  2, $fe, $fe, $fe, 10, $fe, $fe, $fe,  9, $fe, $fe, $fe
    .byte 10, $fe, $fe, $fe,  0, $fe, $fe, $fe,  9, $fe, $fe, $fe,  2, $fe, $fe, $fe

    ; Song 3: "Bit Funk 64" — Syncopated Bouncy Em / G / A / C / D / B7 Funk Bass!
    .byte  4, $ff, 16, $ff, $ff,  4,  7, $ff,    7, $ff, 19, $ff, $ff,  7,  2, $ff
    .byte  9, $ff, 21, $ff, $ff,  9,  4, $ff,   11, $ff,  6, $ff,  11, $ff, 15, $ff
    .byte  0, $ff, 12, $ff, $ff,  0,  4, $ff,    2, $ff, 14, $ff, $ff,  2,  6, $ff
    .byte  4, $ff, 16,  7,  $ff,  4,  9, $ff,    9, $ff, 11, $ff,  11, 15, 11, $ff

; --- $B900: 4 x 64-Step Voice 3 Drum Grooves (0=none, 1=Kick, 2=Snare, 3=Hi-Hat) ---
SONG_DRUM_PACKED:
    ; Song 0: "1982 Groove" — Electro-Pop Beat + Evolving Bar-4/8/12/16 Fills!
    .byte 1, 3, 2, 3,   1, 3, 2, 3,    1, 3, 2, 3,   1, 1, 2, 3
    .byte 1, 3, 2, 3,   1, 3, 2, 3,    1, 3, 2, 3,   1, 2, 2, 3
    .byte 1, 3, 2, 3,   1, 1, 2, 3,    1, 3, 2, 3,   1, 2, 1, 2
    .byte 1, 3, 2, 3,   1, 3, 2, 3,    1, 1, 2, 1,   2, 2, 2, 3

    ; Song 1: "Neon Hero" — Driving 1986 C64 Action/Rock Drums + Bridge Tom/Kick Rolls!
    .byte 1, 3, 1, 3,   2, 3, 1, 3,    1, 3, 1, 3,   2, 3, 3, 2
    .byte 1, 3, 1, 3,   2, 3, 1, 3,    1, 1, 2, 3,   1, 2, 1, 2
    .byte 1, 0, 1, 3,   2, 3, 0, 3,    1, 0, 1, 3,   2, 1, 2, 3
    .byte 1, 3, 1, 3,   2, 3, 1, 3,    1, 1, 2, 2,   1, 2, 2, 2

    ; Song 2: "Midnight Bell" — Spacious Ambient Shimmer + Soft Deep Pulse!
    .byte 1, 0, 3, 0,   0, 0, 3, 0,    1, 0, 3, 0,   0, 0, 3, 0
    .byte 1, 0, 3, 0,   0, 0, 3, 0,    1, 0, 3, 0,   0, 0, 0, 0
    .byte 1, 0, 3, 0,   2, 0, 3, 0,    1, 0, 3, 0,   0, 0, 3, 0
    .byte 1, 0, 3, 0,   0, 0, 3, 0,    1, 0, 0, 0,   0, 0, 0, 0

    ; Song 3: "Bit Funk 64" — Upbeat Syncopated Cracktro Funk Beat + Breakdown Fills!
    .byte 1, 3, 0, 1,   2, 0, 3, 1,    1, 3, 0, 1,   2, 3, 1, 3
    .byte 1, 3, 0, 1,   2, 0, 3, 1,    1, 3, 2, 1,   2, 2, 1, 3
    .byte 1, 3, 1, 0,   2, 3, 0, 1,    1, 3, 1, 0,   2, 1, 2, 3
    .byte 1, 3, 0, 1,   2, 3, 1, 3,    1, 1, 2, 1,   2, 2, 2, 1
