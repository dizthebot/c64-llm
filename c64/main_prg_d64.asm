; ============================================================================
; C64 PROGRAMMER'S LLM — DOUBLE-SIDED 1541 EDITION (640 C64 PRG/Manual Topics!)
;
; Runs on a 100% STOCK, UNEXPANDED 64 KB Commodore 64 + Standard 1541 Drive!
;   - Side A (c64prg_llm_a.d64): C64PRGLLM + Experts E00..E06 (280 topics)
;   - Side B (c64prg_llm_b.d64): Experts E07..E15             (360 topics)
;   - Resident 4 KB Bloom Filter + 2-Hash 512->24->17 MoE Router ($9E00)
;   - On-Demand 17 KB Specialist Experts loaded into $5800-$9DFF!
;
; Assemble:
;   64tass -C -a -l build/c64prg_d64.lbl -o build/c64prg_d64.prg c64/main_prg_d64.asm
; ============================================================================

IS_REU_BUILD = 0
IS_D64_BUILD = 1
.weak
APP_VERSION = "1.0.0"
.endweak

    .include "main_prg_core.asm"
    .include "sid_music.asm"
    .include "ui_prg.asm"
    .include "llm.asm"
    .include "gen_d64/generated_d64.inc"
    .include "d64_loader.asm"
    .include "tk_fuzzy.asm"
    .cerror * > $3400, "Code overflow into $3400 fuzzy table!"

; ----------------------------------------------------------------------------
; Selective 46-Word C64 Programming Typo Dictionary ($3400-$357F, 375 B!)
; ----------------------------------------------------------------------------
* = $3400
FUZZY_WORDS: .binary "gen_d64/fuzzy_words.bin"
    .cerror * > $3580, "FUZZY_WORDS overflow into $3580 LUTs!"

; ----------------------------------------------------------------------------
; Math LUTs ($3580-$37FF)
; ----------------------------------------------------------------------------
* = $3580
SQ_DIV64:    .binary "gen_d64/sq_div64.bin"

* = $3600
INV_RMS:     .binary "gen_d64/inv_rms.bin"

* = $3700
EXP_LUT:     .binary "gen_d64/exp_lut.bin"

* = $3780
RECIP_LUT:   .binary "gen_d64/recip_lut.bin"

; ----------------------------------------------------------------------------
; 4 KB Bloom Filter ($4000-$4FFF) + Stopwords ($5000-$527F)
; ----------------------------------------------------------------------------
* = $4000
BLOOM_4KB:   .binary "gen_d64/bloom_4kb.bin"    ; 4,096 B (32,768 bits, 2,118 words!)
STOP_WORDS:  .binary "gen_d64/stop_words.bin"   ;   548 B ($5000-$5223)
; Song 6 ("Root Shell") Voice 1 — 132 BPM C Phrygian Underground Hacker Techno!
;   (C3=12 Db3=13 Eb3=15 F3=17 G3=19 Ab3=20 Bb3=22 C4=24 Db4=25 Eb4=27 G4=31)
S6_V1:
    .byte 12, 24, 13, 24,    12, 24, 19, 24,    12, 24, 25, 24,    19, 15, 13, 12
    .byte 12, 24, 15, 27,    13, 25, 19, 24,    20, 24, 25, 24,    22, 19, 15, 13
    .byte 24, 24, 25, 24,    19, 24, 27, 24,    20, 20, 24, 20,    19, 17, 15, 13
    .byte 25, 24, 19, 15,    24, 19, 15, 13,    12, 13, 15, 19,    20, 19, 13, 12
    .cerror * > $5280, "STOP_WORDS+S6_V1 overflow into $5280!"

; ----------------------------------------------------------------------------
; Tokenizer + 1024-Bucket 16-Chapter Router + Boot Init ($5280-$57FF)
; ----------------------------------------------------------------------------
* = $5280
    .include "tokenizer_d64.asm"
    .include "d64_router.asm"

; d64_boot_init: Runs ONCE at boot before $5800 is overwritten by Experts!
;   1. Captures boot drive # from $BA (default 8)
;   2. Relocates 6,593 B ROUTER_PACKED ($5800-$71C0) -> ROUTER_BASE ($9E00-$B7C0)
;   3. Generates 1,024 B Quarter-Square table QSQ_LO/HI ($CC00-$CFFF) in 2 ms!
d64_boot_init:
    jsr d64_init_device
    lda #$ff
    sta loaded_expert

    ; Copy 28 pages ($1C00 = 7,168 B: Router $5800-$70E8 + 64-Step SID Songs $7100-$73FF) -> $9E00-$B9FF!
    lda #<ROUTER_PACKED
    sta zp_ptr0_lo
    lda #>ROUTER_PACKED
    sta zp_ptr0_hi
    lda #<ROUTER_BASE
    sta zp_kv_lo
    lda #>ROUTER_BASE
    sta zp_kv_hi
    ldx #28
    ldy #0
_bi_cp:
    lda (zp_ptr0_lo),y
    sta (zp_kv_lo),y
    iny
    bne _bi_cp
    inc zp_ptr0_hi
    inc zp_kv_hi
    dex
    bne _bi_cp

    ; Generate QSQ_LO/HI[0..511] = floor(i*i / 4) via exact recurrence:
    ;   qsq[0] = 0; qsq[i] = qsq[i-1] + (i >> 1)
    lda #0
    sta zp_sum_lo
    sta zp_sum_hi
    sta zp_tmp0             ; i_lo = 0..255
    sta zp_tmp1             ; i_hi = 0..1
_bi_qsq:
    ; Store current (zp_sum_lo, zp_sum_hi) at QSQ_LO/HI + i
    ldx zp_tmp0
    lda zp_tmp1
    bne _bi_qhi
    lda zp_sum_lo
    sta QSQ_LO,x
    lda zp_sum_hi
    sta QSQ_HI,x
    jmp _bi_qnext
_bi_qhi:
    lda zp_sum_lo
    sta QSQ_LO+$100,x
    lda zp_sum_hi
    sta QSQ_HI+$100,x
_bi_qnext:
    ; Increment i (16-bit)
    inc zp_tmp0
    bne +
    inc zp_tmp1
    lda zp_tmp1
    cmp #2
    beq _bi_done            ; finished all 512 entries (0..511)!
+   ; delta = i >> 1 (fits in 8 bits: 0..255!)
    lda zp_tmp1
    lsr                     ; C = bit 0 of i_hi
    lda zp_tmp0
    ror                     ; A = (i >> 1) in 0..255!
    clc
    adc zp_sum_lo
    sta zp_sum_lo
    bcc _bi_qsq
    inc zp_sum_hi
    jmp _bi_qsq
_bi_done:
    rts

; Song 6 ("Root Shell") Voice 2 — Pounding C2/Db2/Ab2/G2 Dark Acid Techno Bass!
S6_V2:
    .byte  0, 12,  0, 12,     1, 13,  0, 12,     0, 12,  7, 19,     1, 13,  0, 12
    .byte  0, 12,  3, 15,     1, 13,  0, 12,     8, 20,  8, 20,    10, 22,  7, 19
    .byte  0, 12,  1, 13,     0, 12,  3, 15,     8, 20,  8, 20,     7, 19,  1, 13
    .byte  1, 13,  0, 12,     8, 20,  7, 19,     0, 12,  1, 13,     0, 12,  0, 12

    .cerror * > $5800, "D64 engine code overflow into $5800!"

; ----------------------------------------------------------------------------
; Contiguous Packed Router ($5800-$70E8) + 64-Step SID Songs ($7100-$73FF)
; Relocated together to $9E00-$B9FF at boot before Experts load into $5800!
; ----------------------------------------------------------------------------
* = $5800
ROUTER_PACKED: .binary "gen_d64/router.bin"     ; 6,377 B ($9E00-$B6E8 after boot copy!)
    .cerror * > $7100, "Router overflow into $7100 SID songs!"

* = $7100
    .include "sid_songs.inc"                    ;   768 B ($B700-$B9FF after boot copy!)
    .cerror * > $7400, "SID songs overflow into $7400 ($BA00 K_CACHE)!"
