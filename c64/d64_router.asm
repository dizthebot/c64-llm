; ============================================================================
; C64 PROGRAMMER'S LLM — Double-Sided 1541 Hierarchical Neural MoE Router
;
; Pure learned 4-bit/8-bit integer neural classifiers (ZERO keyword routing!):
;   1. d64_run_router  : 512 -> 24 -> 17 (in RAM at $9E00, ~14 ms on 1 MHz 6510)
;                        Output: cur_ch (0..15 = Expert E00..E15, 16 = Refusal!)
;   2. d64_run_sub_enc : 512 -> 12 -> 40 (in loaded Expert at $8700, ~11 ms!)
;                        Output: cur_grp (0..7), cur_item (0..4) -> 40 topics!
;
; Exact bit-for-bit match to python/train_d64.py eval_int4_net:
;   u[j]     = b1[j] + sum_{t in prompt} sext4(emb[t, j])
;   h[j]     = clamp(u[j], 0, 127)
;   score[c] = ((sum_j W2[c, j] * h[j]) >> 5) + b2[c]
; ============================================================================

NIB_SEXT:
    .byte $00, $01, $02, $03, $04, $05, $06, $07
    .byte $f8, $f9, $fa, $fb, $fc, $fd, $fe, $ff

NIB_X8:
    .byte $00, $08, $10, $18, $20, $28, $30, $38
    .byte $c0, $c8, $d0, $d8, $e0, $e8, $f0, $f8

rc_emb_lo:  .byte 0
rc_emb_hi:  .byte 0
rc_b1_lo:   .byte 0
rc_b1_hi:   .byte 0
rc_w2_lo:   .byte 0
rc_w2_hi:   .byte 0
rc_b2_lo:   .byte 0
rc_b2_hi:   .byte 0
rc_dh:      .byte 24       ; 24 (router) or 12 (sub-encoder)
rc_dh_half: .byte 12       ; 12 or 6 bytes per packed embedding row
rc_ncls:    .byte 17       ; 17 (router) or 40 (sub-encoder)
rc_best:    .byte 0

; ----------------------------------------------------------------------------
; d64_run_router: Classify prompt into Chapter 0..15 or Refusal (16)
; ----------------------------------------------------------------------------
d64_run_router:
    lda #<ROUTER_EMB
    sta rc_emb_lo
    lda #>ROUTER_EMB
    sta rc_emb_hi
    lda #<ROUTER_B1
    sta rc_b1_lo
    lda #>ROUTER_B1
    sta rc_b1_hi
    lda #<ROUTER_W2
    sta rc_w2_lo
    lda #>ROUTER_W2
    sta rc_w2_hi
    lda #<ROUTER_B2
    sta rc_b2_lo
    lda #>ROUTER_B2
    sta rc_b2_hi
    lda #24
    sta rc_dh
    lda #12
    sta rc_dh_half
    lda #(NUM_EXPERTS + 1)
    sta rc_ncls
    jsr run_int4_classifier
    lda rc_best
    sta cur_ch
    rts

; ----------------------------------------------------------------------------
; d64_run_sub_enc: Classify prompt into Sub-Topic 0..39 -> (cur_grp, cur_item)
; ----------------------------------------------------------------------------
d64_run_sub_enc:
    lda #<EXP_SUB_EMB
    sta rc_emb_lo
    lda #>EXP_SUB_EMB
    sta rc_emb_hi
    lda #<EXP_SUB_B1
    sta rc_b1_lo
    lda #>EXP_SUB_B1
    sta rc_b1_hi
    lda #<EXP_SUB_W2
    sta rc_w2_lo
    lda #>EXP_SUB_W2
    sta rc_w2_hi
    lda #<EXP_SUB_B2
    sta rc_b2_lo
    lda #>EXP_SUB_B2
    sta rc_b2_hi
    lda #12
    sta rc_dh
    lda #6
    sta rc_dh_half
    lda #TOPICS_PER_EXP
    sta rc_ncls
    jsr run_int4_classifier

    ; Divide rc_best (0..39) by 5 -> cur_grp (0..7), cur_item (0..4)
    lda rc_best
    ldx #0
-   cmp #5
    bcc +
    sec
    sbc #5
    inx
    bne -
+   stx cur_grp
    sta cur_item
    rts

; ----------------------------------------------------------------------------
; run_int4_classifier: Shared exact int4/int8 2-layer neural classifier
; ----------------------------------------------------------------------------
run_int4_classifier:
    ; 1. Initialize 16-bit ACC_LO/HI[0..dh-1] with sign-extended b1
    lda rc_b1_lo
    sta zp_ptr0_lo
    lda rc_b1_hi
    sta zp_ptr0_hi
    ldy rc_dh
    dey
-   ldx #0
    lda (zp_ptr0_lo),y
    sta ACC_LO,y
    bpl +
    ldx #$ff
+   txa
    sta ACC_HI,y
    dey
    bpl -

    ; 2. Sum unpacked 4-bit signed embeddings across prompt tokens 0..prompt_len-1
    lda #0
    sta zp_t
_rc_tok_lp:
    ldx zp_t
    lda PROMPT_LO,x
    sta zp_tmp0
    lda PROMPT_HI,x
    sta zp_tmp1
    ; Multiply tok_id (0..511) by 6 (sub-enc) or 12 (router):
    asl zp_tmp0
    rol zp_tmp1
    lda zp_tmp0
    sta zp_ptr0_lo
    lda zp_tmp1
    sta zp_ptr0_hi
    asl zp_tmp0
    rol zp_tmp1
    clc
    lda zp_ptr0_lo
    adc zp_tmp0
    sta zp_ptr0_lo
    lda zp_ptr0_hi
    adc zp_tmp1
    sta zp_ptr0_hi
    lda rc_dh
    cmp #24
    bne +
    asl zp_ptr0_lo
    rol zp_ptr0_hi
+   clc
    lda zp_ptr0_lo
    adc rc_emb_lo
    sta zp_ptr0_lo
    lda zp_ptr0_hi
    adc rc_emb_hi
    sta zp_ptr0_hi

    lda #0
    sta zp_j
    ldy #0
_rc_byte_lp:
    lda (zp_ptr0_lo),y
    pha
    and #$0f
    tax
    lda NIB_SEXT,x
    ldx #0
    cmp #$80
    bcc +
    ldx #$ff
+   ldy zp_j
    clc
    adc ACC_LO,y
    sta ACC_LO,y
    txa
    adc ACC_HI,y
    sta ACC_HI,y
    inc zp_j

    pla
    lsr
    lsr
    lsr
    lsr
    tax
    lda NIB_SEXT,x
    ldx #0
    cmp #$80
    bcc +
    ldx #$ff
+   ldy zp_j
    clc
    adc ACC_LO,y
    sta ACC_LO,y
    txa
    adc ACC_HI,y
    sta ACC_HI,y
    inc zp_j

    lda zp_j
    lsr
    tay
    cpy rc_dh_half
    bne _rc_byte_lp

    inc zp_t
    lda zp_t
    cmp prompt_len
    beq +
    jmp _rc_tok_lp
+
    ; 3. h[j] = clamp(ACC[j], 0, 127) -> X_VEC[0..dh-1]
    ldx rc_dh
    dex
_rc_relu_lp:
    lda ACC_HI,x
    bmi _rc_zero
    bne _rc_sat
    lda ACC_LO,x
    cmp #128
    bcs _rc_sat
    jmp _rc_st_h
_rc_zero:
    lda #0
    jmp _rc_st_h
_rc_sat:
    lda #127
_rc_st_h:
    sta X_VEC,x
    dex
    bpl _rc_relu_lp

    ; 4. Layer 2: score[c] = ((sum_j W2[c, j] * X_VEC[j]) >> 5) + B2[c]
    lda rc_w2_lo
    sta zp_ptr0_lo
    lda rc_w2_hi
    sta zp_ptr0_hi
    lda rc_b2_lo
    sta zp_kv_lo
    lda rc_b2_hi
    sta zp_kv_hi

    lda #$00
    sta zp_top1_lo
    lda #$80
    sta zp_top1_hi
    lda #0
    sta rc_best
    sta zp_t

_rc_cls_lp:
    lda #0
    sta zp_sum_lo
    sta zp_sum_hi
    sta zp_mhi2

    ldy #0
_rc_dot_lp:
    lda X_VEC,y
    beq _rc_dot_sk
    sta zp_mb
    lda (zp_ptr0_lo),y
    beq _rc_dot_sk
    sta zp_ma
    sty zp_tmp2
    jsr mul_s8_u8
    ldx #0
    lda zp_mhi
    bpl +
    ldx #$ff
+   clc
    lda zp_sum_lo
    adc zp_mlo
    sta zp_sum_lo
    lda zp_sum_hi
    adc zp_mhi
    sta zp_sum_hi
    txa
    adc zp_mhi2
    sta zp_mhi2
    ldy zp_tmp2
_rc_dot_sk:
    iny
    cpy rc_dh
    bne _rc_dot_lp

    ; Exact 24-bit signed >> 5: 3x ASL into (zp_mhi2:zp_sum_hi)
    asl zp_sum_lo
    rol zp_sum_hi
    rol zp_mhi2
    asl zp_sum_lo
    rol zp_sum_hi
    rol zp_mhi2
    asl zp_sum_lo
    rol zp_sum_hi
    rol zp_mhi2

    ; Add sign-extended B2[c]
    ldy zp_t
    ldx #0
    lda (zp_kv_lo),y
    bpl +
    ldx #$ff
+   clc
    adc zp_sum_hi
    sta zp_tmp0
    txa
    adc zp_mhi2
    sta zp_tmp1

    ; Argmax check: if score > top1, update best!
    sec
    lda zp_top1_lo
    sbc zp_tmp0
    lda zp_top1_hi
    sbc zp_tmp1
    bvc +
    eor #$80
+   bpl _rc_cls_nxt
    sty rc_best
    lda zp_tmp0
    sta zp_top1_lo
    lda zp_tmp1
    sta zp_top1_hi

_rc_cls_nxt:
    clc
    lda zp_ptr0_lo
    adc rc_dh
    sta zp_ptr0_lo
    bcc +
    inc zp_ptr0_hi
+   inc zp_t
    lda zp_t
    cmp rc_ncls
    beq +
    jmp _rc_cls_lp
+   rts

cur_grp:  .byte 0
cur_item: .byte 0
