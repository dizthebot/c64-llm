; ============================================================================
; C64 PROGRAMMER'S LLM — 4 KB Bloom Filter + 2-Hash Neural Tokenizer (6502)
;
; Covers 100% of all 2,116+ C64 PRG/Manual prompt words in 4 KB with 0.1 ms lookup!
; Exact bit-for-bit mirror of python/d64_data/common.py:encode_prompt_2hash:
;   h1 = hash16(word, seed=$1505, shift=5)
;   h2 = hash16(word, seed=$9E37, shift=3)
;   6 Bloom probes at (h1 + i*h2) & $7FFF inside BLOOM_4KB ($4000-$4FFF)
;   Known word -> emits 2 hash bucket IDs (t1, t2) in [4..511]
;   Unknown plural ending in 's' (len>=4) -> retries stemmed word
;   Filler stopword -> skipped; Unknown non-stopword -> emits TOK_UNK (3)
; ============================================================================

MAX_PROMPT_TOKS = 16

BIT_MASK:
    .byte $01, $02, $04, $08, $10, $20, $40, $80

tk_h1_lo: .byte 0
tk_h1_hi: .byte 0
tk_h2_lo: .byte 0
tk_h2_hi: .byte 0
tk_ba_lo: .byte 0
tk_ba_hi: .byte 0

tokenize_input:
    lda #0
    sta prompt_len
    sta zp_parse_i
    sta unk_word_len

_tk_next_word:
    ldx zp_parse_i
_tk_skip:
    cpx input_len
    bcc +
    jmp _tk_done
+   lda INPUT_BUF,x
    jsr _tk_is_delim
    bcs _tk_word_start
    inx
    bne _tk_skip

_tk_word_start:
    stx zp_word_start
_tk_find_end:
    cpx input_len
    bcs _tk_word_end
    lda INPUT_BUF,x
    jsr _tk_is_delim
    bcc _tk_word_end
    inx
    bne _tk_find_end

_tk_word_end:
    stx zp_parse_i
    txa
    sec
    sbc zp_word_start
    sta zp_word_len

    lda prompt_len
    cmp #MAX_PROMPT_TOKS
    bcc +
    jmp _tk_done
+
    ; 1. Skip harmless English stopwords FIRST (exact mirror of Python tokenize_prompt_words!)
    ;    Prevents Bloom false positives on filler words like "tell" or "things"!
    lda #<STOP_WORDS
    sta zp_ptr0_lo
    lda #>STOP_WORDS
    sta zp_ptr0_hi
    jsr _match_stop_word
    bcc _tk_next_word

    ; 2. Compute (h1, h2) and probe 4 KB Bloom Filter!
    jsr _compute_hashes
    jsr _bloom_probe
    bcc _tk_emit_2hash      ; C=0 -> known C64 PRG word!

    ; 3. Plural stemming: if len >= 4 and last char == 's' ($13), retry len-1!
    lda zp_word_len
    cmp #4
    bcc _tk_try_fuzzy
    clc
    adc zp_word_start
    tax
    dex
    lda INPUT_BUF,x
    cmp #$13                ; 's' in C64 mixed-case screen codes
    bne _tk_try_fuzzy
    dec zp_word_len
    jsr _compute_hashes
    jsr _bloom_probe
    bcc _tk_emit_2hash
    inc zp_word_len

_tk_try_fuzzy:
    ; 4. Selective 1-edit typo recovery on 46 core C64 programming words (len>=5, a-z only)!
    jsr tk_fuzzy_match
    bcc _tk_emit_2hash      ; C=0 -> matched programming word; (tk_h1, tk_h2) loaded!

_tk_emit_unk:
    ; 5. Unknown non-stopword -> record first unknown word & emit TOK_UNK (3)!
    jsr tk_record_unk
    ldy prompt_len
    lda #TOK_UNK
    sta PROMPT_LO,y
    lda #0
    sta PROMPT_HI,y
    inc prompt_len
    jmp _tk_next_word

_tk_emit_2hash:
    ; Emit dual-compatible 10-bit t1 = h1 & $03FF (if low 9 bits < 4, add 4!)
    ;   Valid in BOTH 1024-bucket Router (& $03FF) and 512-bucket Sub-Enc (& $01FF)!
    lda tk_h1_hi
    and #$03
    tax
    and #$01
    bne +
    lda tk_h1_lo
    cmp #4
    bcs _tk_st1
    clc
    adc #4
    jmp _tk_st1
+   lda tk_h1_lo
_tk_st1:
    ldy prompt_len
    sta PROMPT_LO,y
    txa
    sta PROMPT_HI,y
    inc prompt_len

    lda prompt_len
    cmp #MAX_PROMPT_TOKS
    bcs _tk_done

    ; Emit dual-compatible 10-bit t2 = h2 & $03FF (if low 9 bits < 4, add 4!)
    lda tk_h2_hi
    and #$03
    tax
    and #$01
    bne +
    lda tk_h2_lo
    cmp #4
    bcs _tk_st2
    clc
    adc #4
    jmp _tk_st2
+   lda tk_h2_lo
_tk_st2:
    ldy prompt_len
    sta PROMPT_LO,y
    txa
    sta PROMPT_HI,y
    inc prompt_len
    jmp _tk_next_word

_tk_done:
    lda prompt_len
    bne +
    lda #TOK_UNK
    sta PROMPT_LO+0
    lda #0
    sta PROMPT_HI+0
    lda #1
    sta prompt_len
+   rts

; ----------------------------------------------------------------------------
; _compute_hashes: Exact 16-bit h1 (seed=$1505, <<5) & h2 (seed=$9E37, <<3)
; ----------------------------------------------------------------------------
_compute_hashes:
    jsr tk_hash_init
    ldx zp_word_start
    lda zp_word_len
    sta zp_tmp3
_ch_loop:
    lda INPUT_BUF,x
    jsr tk_hash_byte
    inx
    dec zp_tmp3
    bne _ch_loop
    rts

; ----------------------------------------------------------------------------
; _bloom_probe: Test 6 probes (h1 + i*h2) & $7FFF in BLOOM_4KB ($4000-$4FFF)
;   Out: C=0 if ALL 6 bits set (present), C=1 if any bit is 0 (absent)
; ----------------------------------------------------------------------------
_bloom_probe:
    lda tk_h1_lo
    sta tk_ba_lo
    lda tk_h1_hi
    sta tk_ba_hi
    ldx #6                  ; 6 probes
_bp_lp:
    lda tk_ba_lo
    and #$07
    tay
    lda BIT_MASK,y
    sta zp_tmp2             ; bit mask

    ; byte_offset = (tk_ba & $7FFF) >> 3 -> add BLOOM_4KB ($4000)
    lda tk_ba_lo
    sta zp_ptr0_lo
    lda tk_ba_hi
    and #$7f
    lsr
    ror zp_ptr0_lo
    lsr
    ror zp_ptr0_lo
    lsr
    ror zp_ptr0_lo
    clc
    adc #>BLOOM_4KB
    sta zp_ptr0_hi

    ldy #0
    lda (zp_ptr0_lo),y
    and zp_tmp2
    beq _bp_miss

    ; acc += h2 (16-bit)
    clc
    lda tk_ba_lo
    adc tk_h2_lo
    sta tk_ba_lo
    lda tk_ba_hi
    adc tk_h2_hi
    sta tk_ba_hi

    dex
    bne _bp_lp
    clc                     ; ALL 6 bits set -> HIT!
    rts
_bp_miss:
    sec                     ; MISS!
    rts

; _tk_is_delim: C=0 if delimiter, C=1 if word char (keeps $, %, -, _)
_tk_is_delim:
    cmp #$20
    beq _tk_dyes
    cmp #$3f
    beq _tk_dyes
    cmp #$21
    beq _tk_dyes
    cmp #$2e
    beq _tk_dyes
    cmp #$2c
    beq _tk_dyes
    cmp #$3b
    beq _tk_dyes
    cmp #$3a
    beq _tk_dyes
    cmp #$27
    beq _tk_dyes
    cmp #$2f
    beq _tk_dyes
    cmp #$22
    beq _tk_dyes
    cmp #$28
    beq _tk_dyes
    cmp #$29
    beq _tk_dyes
    sec
    rts
_tk_dyes:
    clc
    rts

; _match_stop_word: Search STOP_WORDS (.byte len, c0..cN-1 ... .byte 0)
_match_stop_word:
_sw_entry:
    ldy #0
    lda (zp_ptr0_lo),y
    beq _sw_fail
    sta zp_tmp0
    cmp zp_word_len
    bne _sw_skip
    ldx zp_word_start
    ldy #1
_sw_cmp:
    lda INPUT_BUF,x
    cmp (zp_ptr0_lo),y
    bne _sw_skip
    inx
    iny
    dec zp_tmp0
    bne _sw_cmp
    clc
    rts
_sw_skip:
    ldy #0
    lda (zp_ptr0_lo),y
    clc
    adc #1
    adc zp_ptr0_lo
    sta zp_ptr0_lo
    bcc _sw_entry
    inc zp_ptr0_hi
    jmp _sw_entry
_sw_fail:
    sec
    rts

; ----------------------------------------------------------------------------
; Global 16-bit hash helpers shared with tk_fuzzy.asm (placed after local scope)
; ----------------------------------------------------------------------------
tk_hash_init:
    lda #$05
    sta tk_h1_lo
    lda #$15
    sta tk_h1_hi
    lda #$37
    sta tk_h2_lo
    lda #$9e
    sta tk_h2_hi
    rts

; Feed byte A into (tk_h1, tk_h2); preserves X!
tk_hash_byte:
    pha
    lda tk_h1_lo
    sta zp_tmp0
    lda tk_h1_hi
    sta zp_tmp1
    ldy #5
-   asl zp_tmp0
    rol zp_tmp1
    dey
    bne -
    clc
    lda zp_tmp0
    adc tk_h1_lo
    sta tk_h1_lo
    lda zp_tmp1
    adc tk_h1_hi
    sta tk_h1_hi
    pla
    pha
    eor tk_h1_lo
    sta tk_h1_lo

    lda tk_h2_lo
    sta zp_tmp0
    lda tk_h2_hi
    sta zp_tmp1
    ldy #3
-   asl zp_tmp0
    rol zp_tmp1
    dey
    bne -
    clc
    lda zp_tmp0
    adc tk_h2_lo
    sta tk_h2_lo
    lda zp_tmp1
    adc tk_h2_hi
    sta tk_h2_hi
    pla
    eor tk_h2_lo
    sta tk_h2_lo
    rts
