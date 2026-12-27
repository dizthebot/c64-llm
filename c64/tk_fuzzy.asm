; ============================================================================
; C64 PROGRAMMER'S LLM — Selective 1-Edit Programming Typo Recovery (6502)
;
; Matches ONLY 5+ letter purely-alphabetic words (a-z = $01..$1A) against 46
; core C64 programming words (FUZZY_WORDS at $3400, 375 bytes).
;   - Never touches hex ($D018), numbers (52343), or short opcodes (LDA/SID).
;   - Handles 1-char omission (memoy->memory), 1-char insertion (memmory->memory),
;     1-char substitution (memary->memory), and adjacent swap (memroy->memory).
;   - Out: C=0 on match (tk_h1/tk_h2 loaded with exact dict word hash), C=1 miss.
; ============================================================================

fm_len:   .byte 0           ; dict word length M
fm_diff:  .byte 0           ; mismatch/skip counter
fm_rem:   .byte 0           ; remaining chars to compare
fm_first: .byte 0           ; first mismatch index (for adjacent swap check)

tk_fuzzy_match:
    jsr _tk_fuzzy_scan
    bcc _fm_ret_ok
    ; Also retry after stripping trailing 's' ($13) when len >= 6 (e.g. regiters -> register!)
    lda zp_word_len
    cmp #6
    bcc _fm_ret_miss
    clc
    adc zp_word_start
    tax
    dex
    lda INPUT_BUF,x
    cmp #$13                ; 's' in C64 mixed-case screen codes
    bne _fm_ret_miss
    dec zp_word_len
    jsr _tk_fuzzy_scan
    bcc _fm_ret_ok
    inc zp_word_len         ; restore original word length if still unknown
_fm_ret_miss:
    sec
_fm_ret_ok:
    rts

_tk_fuzzy_scan:
    ; 1. Require len >= 5 and ALL chars in 'a'..'z' ($01..$1A)
    lda zp_word_len
    cmp #5
    bcc _fm_fail_early
    sta fm_rem
    ldx zp_word_start
_fm_chk_alpha:
    lda INPUT_BUF,x
    beq _fm_fail_early
    cmp #$1b
    bcs _fm_fail_early
    inx
    dec fm_rem
    bne _fm_chk_alpha

    ; 2. Scan FUZZY_WORDS (.byte M, c0..cM-1 ... .byte 0)
    lda #<FUZZY_WORDS
    sta zp_ptr0_lo
    lda #>FUZZY_WORDS
    sta zp_ptr0_hi

_fm_entry:
    ldy #0
    lda (zp_ptr0_lo),y
    bne +
_fm_fail_early:
    sec
    rts
+   sta fm_len              ; M

    cmp zp_word_len         ; M vs L
    beq _fm_same_len
    lda zp_word_len
    clc
    adc #1
    cmp fm_len              ; L + 1 == M (omitted 1 char, e.g. memoy -> memory)?
    beq _fm_omitted
    lda fm_len
    clc
    adc #1
    cmp zp_word_len         ; M + 1 == L (extra 1 char, e.g. memmory -> memory)?
    beq _fm_extra
    jmp _fm_next

    ; --- Case A: L == M (1 substitution OR 1 adjacent transposition!) ---
_fm_same_len:
    lda #0
    sta fm_diff
    ldx zp_word_start
    ldy #1
_fm_sl_lp:
    lda INPUT_BUF,x
    cmp (zp_ptr0_lo),y
    beq _fm_sl_ok
    inc fm_diff
    lda fm_diff
    cmp #1
    bne _fm_sl_d2
    sty fm_first            ; save Y (1-based index of 1st mismatch)
    jmp _fm_sl_ok
_fm_sl_d2:
    cmp #2
    beq +
    jmp _fm_next            ; >= 3 mismatches -> skip word
+   ; Must be immediately adjacent (Y == fm_first + 1) AND swapped!
    tya
    sec
    sbc #1
    cmp fm_first
    bne _fm_next
    ; Check INPUT_BUF[x-1] == dict[y] AND INPUT_BUF[x] == dict[y-1]
    lda INPUT_BUF-1,x
    cmp (zp_ptr0_lo),y
    bne _fm_next
    dey
    lda INPUT_BUF,x
    cmp (zp_ptr0_lo),y
    bne _fm_next
    iny
_fm_sl_ok:
    inx
    iny
    cpy fm_len
    bcc _fm_sl_lp
    beq _fm_sl_lp
    jmp _fm_hit

    ; --- Case B: L + 1 == M (user omitted 1 char: skip <=1 char in dict) ---
_fm_omitted:
    lda #0
    sta fm_diff
    lda zp_word_len
    sta fm_rem
    ldx zp_word_start
    ldy #1
_fm_om_lp:
    lda INPUT_BUF,x
    cmp (zp_ptr0_lo),y
    beq _fm_om_eq
    inc fm_diff
    lda fm_diff
    cmp #2
    bcs _fm_next
    iny                     ; skip 1 missing char in dict!
    jmp _fm_om_lp
_fm_om_eq:
    inx
    iny
    dec fm_rem
    bne _fm_om_lp
    jmp _fm_hit

    ; --- Case C: M + 1 == L (user typed 1 extra char: skip <=1 char in input) ---
_fm_extra:
    lda #0
    sta fm_diff
    lda fm_len
    sta fm_rem
    ldx zp_word_start
    ldy #1
_fm_ex_lp:
    lda INPUT_BUF,x
    cmp (zp_ptr0_lo),y
    beq _fm_ex_eq
    inc fm_diff
    lda fm_diff
    cmp #2
    bcs _fm_next
    inx                     ; skip 1 extra char in input!
    jmp _fm_ex_lp
_fm_ex_eq:
    inx
    iny
    dec fm_rem
    bne _fm_ex_lp
    jmp _fm_hit

_fm_next:
    lda fm_len
    clc
    adc #1
    adc zp_ptr0_lo
    sta zp_ptr0_lo
    bcc +
    inc zp_ptr0_hi
+   jmp _fm_entry

_fm_fail:
    sec                     ; C=1 -> no fuzzy match
    rts

    ; --- Matched dict word at (zp_ptr0_lo)[1..fm_len]: hash into (tk_h1, tk_h2)! ---
_fm_hit:
    jsr tk_hash_init
    ldx #1                  ; X = 1..fm_len (preserved across tk_hash_byte!)
_fm_hlp:
    txa
    tay
    lda (zp_ptr0_lo),y
    jsr tk_hash_byte
    inx
    cpx fm_len
    bcc _fm_hlp
    beq _fm_hlp
    clc                     ; C=0 -> HIT!
    rts
