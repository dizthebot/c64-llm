; ============================================================================
; C64 PROGRAMMER'S LLM — Double-Sided 1541 Hierarchical Neural MoE Router
;
; Pure learned 4-bit/8-bit integer neural classifiers (ZERO keyword routing!):
;   1. d64_run_router  : 1024 -> 12 -> 17 (in RAM at $9E00, ~10 ms on 1 MHz 6510)
;                        + Confidence & Margin Gate -> Refusal (16) on low-conf!
;   2. d64_run_sub_enc :  512 -> 12 -> 40 (in loaded Expert at $8700, ~11 ms!)
;                        Output: cur_grp (0..7), cur_item (0..4) -> 40 topics!
;
; Exact bit-for-bit match to python/train_d64.py eval_int4_net:
;   u[j]     = b1[j] + sum_{t in prompt} sext4(emb[t & mask, j])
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
rc_hi_mask: .byte $03      ; $03 = 1024 buckets (Router), $01 = 512 buckets (Sub-Enc)
rc_ncls:    .byte 17       ; 17 (router) or 40 (sub-encoder)
rc_best:    .byte 0

; ----------------------------------------------------------------------------
; d64_run_router: Classify prompt into Chapter 0..15 or Refusal (16)
;   Applies Confidence (top1 >= ROUTER_MIN_CONF) & Margin (top1-top2 >= ROUTER_MIN_MARG)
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
    lda #$03                ; 10-bit (0..1023) buckets!
    sta rc_hi_mask
    lda #(NUM_EXPERTS + 1)
    sta rc_ncls
    jsr run_int4_classifier

    lda rc_best
    cmp #REFUSAL_CLASS
    beq _rr_store

    ; Confidence gate: if top1 < ROUTER_MIN_CONF -> REFUSAL_CLASS!
    .if ROUTER_MIN_CONF > 0
    sec
    lda zp_top1_lo
    sbc #<ROUTER_MIN_CONF
    lda zp_top1_hi
    sbc #>ROUTER_MIN_CONF
    bvc +
    eor #$80
+   bmi _rr_refuse
    .endif

    ; Margin gate: if (top1 - top2) < ROUTER_MIN_MARG -> REFUSAL_CLASS!
    .if ROUTER_MIN_MARG > 0
    sec
    lda zp_top1_lo
    sbc zp_top2_lo
    sta zp_tmp0
    lda zp_top1_hi
    sbc zp_top2_hi
    sta zp_tmp1
    sec
    lda zp_tmp0
    sbc #<ROUTER_MIN_MARG
    lda zp_tmp1
    sbc #>ROUTER_MIN_MARG
    bvc +
    eor #$80
+   bmi _rr_refuse
    .endif

    lda rc_best
    jmp _rr_store
_rr_refuse:
    lda #REFUSAL_CLASS
_rr_store:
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
    lda #$01                ; 9-bit (0..511) buckets!
    sta rc_hi_mask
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
; run_int4_classifier: Shared exact int4/int8 2-layer neural classifier (d_h=12)
;   Out: rc_best, zp_top1_lo/hi (best score), zp_top2_lo/hi (2nd best score)
; ----------------------------------------------------------------------------
run_int4_classifier:
    ; 1. Initialize 16-bit ACC_LO/HI[0..11] with sign-extended b1
    lda rc_b1_lo
    sta zp_ptr0_lo
    lda rc_b1_hi
    sta zp_ptr0_hi
    ldy #11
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
    and rc_hi_mask          ; $03 -> 1024 (Router), $01 -> 512 (Sub-Enc)!
    sta zp_tmp1
    ; Multiply tok_id (0..1023) by 6 bytes/row: (id*2) + (id*4)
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
    clc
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
    cpy #6                  ; 6 packed bytes = 12 int4 hidden units!
    bne _rc_byte_lp

    inc zp_t
    lda zp_t
    cmp prompt_len
    beq +
    jmp _rc_tok_lp
+
    ; 3. h[j] = clamp(ACC[j], 0, 127) -> X_VEC[0..11]
    ldx #11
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
    sta zp_top2_lo
    lda #$80
    sta zp_top1_hi
    sta zp_top2_hi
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
    cpy #12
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

    ; Track BOTH top1 and top2 scores (for Router Confidence & Margin Gate!)
    sec
    lda zp_top1_lo
    sbc zp_tmp0
    lda zp_top1_hi
    sbc zp_tmp1
    bvc +
    eor #$80
+   bpl _rc_chk_top2
    ; New top1 -> demote old top1 to top2!
    lda zp_top1_lo
    sta zp_top2_lo
    lda zp_top1_hi
    sta zp_top2_hi
    sty rc_best
    lda zp_tmp0
    sta zp_top1_lo
    lda zp_tmp1
    sta zp_top1_hi
    jmp _rc_cls_nxt

_rc_chk_top2:
    sec
    lda zp_top2_lo
    sbc zp_tmp0
    lda zp_top2_hi
    sbc zp_tmp1
    bvc +
    eor #$80
+   bpl _rc_cls_nxt
    lda zp_tmp0
    sta zp_top2_lo
    lda zp_tmp1
    sta zp_top2_hi

_rc_cls_nxt:
    clc
    lda zp_ptr0_lo
    adc #12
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
