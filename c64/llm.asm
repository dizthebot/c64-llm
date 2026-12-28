; ============================================================================
; C64 6502 1.58-Bit Ternary BitNet Causal Transformer Inference Engine
;
; Architecture:
;   V=256, max_seq_len=40, d_model=32, n_layers=2, n_heads=2 (hd=16), d_ff=64
;   Exact bit-for-bit integer mirror of python/ref_c64_sim.py!
;
; Hot optimizations:
;   - 4-trit base-3 column-group-major weights (0..80) with 81-entry LUT
;     (~9.75 cycles/weight, zero bit shifts or branches in inner loop!)
;   - Quarter-square 8x8 -> 16-bit multiply (~36 cycles)
;   - 2-instruction arithmetic right shift >> 7 (asl lo; rol hi)
;   - Full 5 KB KV-cache (skips recomputing prior tokens)
;   - Skips W_LM projection on header prefill positions 0..4
; ============================================================================

; Runtime BSS buffers ($BA00-$CBFF, RAM under banked-out BASIC ROM!)
;   Shared identically by Stock 64 KB & 16 MB REU Editions!
K_CACHE_L0  = $ba00         ; 40 * 32 = 1280 bytes ($BA00-$BEFF)
V_CACHE_L0  = $bf00         ; 40 * 32 = 1280 bytes ($BF00-$C3FF)

LUT_LO      = $c400         ; 81 bytes (signed int16 sum LUT for 4 inputs)
LUT_HI      = $c500         ; 81 bytes
ACC_LO      = $c600         ; 256 bytes (matmul 16-bit accumulators)
ACC_HI      = $c700         ; 256 bytes

X_VEC       = $c800         ; 32 bytes (int8 hidden state)
XN_VEC      = $c820         ; 32 bytes (int8 RMSNorm output)
Q_VEC       = $c840         ; 32 bytes (int8 Q)
K_VEC       = $c860         ; 32 bytes (int8 K)
V_VEC       = $c880         ; 32 bytes (int8 V)
CTX_VEC     = $c8a0         ; 32 bytes (int8 attention context)
PROMPT_LO   = $c8c0         ; 16 bytes (tokenized prompt IDs lo)
PROMPT_HI   = $c8d0         ; 16 bytes (tokenized prompt IDs hi)
GATE_SCORE_LO = $c8e0       ; 16 bytes (REU Neural MoE / Sub-Encoder scores lo)
GATE_SCORE_HI = $c8f0       ; 16 bytes (REU Neural MoE / Sub-Encoder scores hi)

    .if IS_D64_BUILD == 1
H_VEC       = $c900         ; 224 bytes ($C900-$C9DF, d_ff=224!)
SCORE_LO    = $ca00         ; 40 bytes
SCORE_HI    = $ca28         ; 40 bytes
ATTN_W      = $ca50         ; 40 bytes
ATTN_P      = $ca78         ; 40 bytes
INPUT_BUF   = $caa0         ; 96 bytes ($CAA0-$CAFF, supports 68-char 2-line prompt!)
GEN_BUF     = $cb00         ; 48 bytes (generated answer tokens for VICE tests)
GATE_ROW    = $cb30         ; 16 bytes
D_FF        = 224
D_FF_GROUPS = 56
    .else
H_VEC       = $c900         ; 192 bytes (int8 ReLU FFN hidden: up to d_ff=192!)
GATE_ROW    = $c9c0         ; 16 bytes (DMA scratch row)
GEN_BUF     = $c9d0         ; 48 bytes (generated answer token IDs for VICE tests)

SCORE_LO    = $ca00         ; 40 bytes (signed int16 attention / encoder scores)
SCORE_HI    = $ca28         ; 40 bytes
ATTN_W      = $ca50         ; 40 bytes (uint8 unnormalized exp weights)
ATTN_P      = $ca78         ; 40 bytes (uint8 normalized probs ~sum 128)
INPUT_BUF   = $caa0         ; 96 bytes ($CAA0-$CAFF, supports 68-char 2-line prompt!) (user free-form typed question)
ART_COL_BUF = $cb00         ; 126 bytes (decompressed 21x6 artwork Color RAM)
    .endif

; ----------------------------------------------------------------------------
; mul_u8_u8: Exact unsigned 8x8 -> 16-bit multiply via quarter-square table
;   In : zp_ma (u8), zp_mb (u8)
;   Out: zp_mlo, zp_mhi (u16)
;   Clobbers: A, X, Y
; ----------------------------------------------------------------------------
mul_u8_u8:
    lda zp_ma
    sec
    sbc zp_mb
    bcs +
    eor #$ff
    adc #1                  ; C=0 -> adds 1 -> |a - b|
+   tax                     ; X = |a - b|
    lda zp_ma
    clc
    adc zp_mb
    tay                     ; Y = (a + b) & $FF
    bcs _mul_hi
    sec
    lda QSQ_LO,y
    sbc QSQ_LO,x
    sta zp_mlo
    lda QSQ_HI,y
    sbc QSQ_HI,x
    sta zp_mhi
    rts
_mul_hi:
    sec
    lda QSQ_LO+$100,y
    sbc QSQ_LO,x
    sta zp_mlo
    lda QSQ_HI+$100,y
    sbc QSQ_HI,x
    sta zp_mhi
    rts

; ----------------------------------------------------------------------------
; mul_s8_u8: Signed int8 (zp_ma) * Unsigned uint8 (zp_mb) -> Signed int16
;   Out: zp_mlo, zp_mhi
; ----------------------------------------------------------------------------
mul_s8_u8:
    lda zp_ma
    bpl mul_u8_u8           ; non-negative -> direct unsigned multiply!
    eor #$ff
    clc
    adc #1
    sta zp_ma
    jsr mul_u8_u8
    ; Negate 16-bit result
    sec
    lda #0
    sbc zp_mlo
    sta zp_mlo
    lda #0
    sbc zp_mhi
    sta zp_mhi
    rts

; ----------------------------------------------------------------------------
; mul_s8_s8: Signed int8 (zp_ma) * Signed int8 (zp_mb) -> Signed int16
;   Out: zp_mlo, zp_mhi
; ----------------------------------------------------------------------------
mul_s8_s8:
    lda zp_ma
    eor zp_mb
    sta zp_msign            ; bit 7 = sign of result
    lda zp_ma
    bpl +
    eor #$ff
    clc
    adc #1
    sta zp_ma
+   lda zp_mb
    bpl +
    eor #$ff
    clc
    adc #1
    sta zp_mb
+   jsr mul_u8_u8
    lda zp_msign
    bpl +
    sec
    lda #0
    sbc zp_mlo
    sta zp_mlo
    lda #0
    sbc zp_mhi
    sta zp_mhi
+   rts

; ----------------------------------------------------------------------------
; clamp_s8: Clamp signed 16-bit (X=hi, A=lo) to int8 [-127, +127] ($81..$7F)
; ----------------------------------------------------------------------------
clamp_s8:
    cpx #0
    beq _cs8_pos0
    cpx #$ff
    beq _cs8_neg1
    txa
    bmi _cs8_min
    lda #$7f
    rts
_cs8_pos0:
    cmp #$80
    bcc _cs8_ok
    lda #$7f
    rts
_cs8_neg1:
    cmp #$81
    bcs _cs8_ok
_cs8_min:
    lda #$81
_cs8_ok:
    rts

; ----------------------------------------------------------------------------
; clamp_add_s8: A = clamp_s8(s8(A) + s8(Y))
; ----------------------------------------------------------------------------
clamp_add_s8:
    sta zp_tmp0
    ; Sign-extend A -> (zp_tmp1:zp_tmp0)
    lda #0
    ldx zp_tmp0
    bpl +
    lda #$ff
+   sta zp_tmp1
    ; Sign-extend Y -> (X:Y)
    ldx #0
    tya
    bpl +
    ldx #$ff
+   clc
    adc zp_tmp0
    tay
    txa
    adc zp_tmp1
    tax
    tya
    jmp clamp_s8

; ----------------------------------------------------------------------------
; rmsnorm_x_to_xn: Exact 6502 LUT RMSNorm of X_VEC[0..31] -> XN_VEC[0..31]
; ----------------------------------------------------------------------------
rmsnorm_x_to_xn:
    lda #0
    sta zp_sum_lo
    sta zp_sum_hi

    ldx #31
-   lda X_VEC,x
    bpl +
    eor #$ff
    clc
    adc #1
+   tay
    lda SQ_DIV64,y
    clc
    adc zp_sum_lo
    sta zp_sum_lo
    bcc +
    inc zp_sum_hi
+   dex
    bpl -

    ; idx = (zp_sum_hi:zp_sum_lo) >> 5  (max sum = 32*252 = 8064 -> idx <= 252!)
    ; >> 5 is << 3 into high byte!
    lda zp_sum_lo
    ldx zp_sum_hi
    asl
    rol zp_sum_hi
    asl
    rol zp_sum_hi
    asl
    rol zp_sum_hi
    ldy zp_sum_hi           ; Y = idx (0..252)
    lda INV_RMS,y
    sta zp_inv              ; inv in 1..255

    ; For i = 0..31: XN_VEC[i] = clamp_s8((X_VEC[i] * inv) >> 6)
    lda #31
    sta zp_j
_rms_loop:
    ldx zp_j
    lda X_VEC,x
    sta zp_ma
    lda zp_inv
    sta zp_mb
    jsr mul_s8_u8           ; signed 16-bit in zp_mlo, zp_mhi

    ; Arithmetic shift right by 6: sign-extend to zp_mhi2, then 2x (asl lo; rol hi; rol hi2)
    lda #0
    ldx zp_mhi
    bpl +
    lda #$ff
+   sta zp_mhi2
    asl zp_mlo
    rol zp_mhi
    rol zp_mhi2
    asl zp_mlo
    rol zp_mhi
    rol zp_mhi2

    lda zp_mhi              ; lo of (prod >> 6)
    ldx zp_mhi2             ; hi of (prod >> 6)
    jsr clamp_s8
    ldx zp_j
    sta XN_VEC,x
    dec zp_j
    bpl _rms_loop
    rts

; ----------------------------------------------------------------------------
; build_lut4: Fast 81-entry signed int16 LUT at LUT_LO/LUT_HI for 4 int8 inputs
;   Uses direct absolute-indexed stage loops (+3/+6, +9/+18, +27/+54) — no
;   pointer/offset arithmetic inside the expansion loops!
; ----------------------------------------------------------------------------
build_lut4:
    lda zp_grp
    asl
    asl
    tay

    ; Stage 0: x0 -> LUT[0]=-x0, LUT[1]=0, LUT[2]=+x0
    lda (zp_x_lo),y
    sta LUT_LO+2
    ldx #0
    cmp #$80
    bcc +
    ldx #$ff
+   stx LUT_HI+2
    sec
    lda #0
    sbc LUT_LO+2
    sta LUT_LO+0
    lda #0
    sbc LUT_HI+2
    sta LUT_HI+0
    lda #0
    sta LUT_LO+1
    sta LUT_HI+1

    ; Stage 1: expand 3 -> 9 with x1
    iny
    sty zp_tmp3
    lda (zp_x_lo),y
    sta zp_lut_val_lo
    ldx #0
    cmp #$80
    bcc +
    ldx #$ff
+   stx zp_lut_val_hi
    ldx #2
_exp1:
    lda LUT_LO,x
    sta LUT_LO+3,x
    clc
    adc zp_lut_val_lo
    sta LUT_LO+6,x
    lda LUT_HI,x
    sta LUT_HI+3,x
    adc zp_lut_val_hi
    sta LUT_HI+6,x
    sec
    lda LUT_LO,x
    sbc zp_lut_val_lo
    sta LUT_LO,x
    lda LUT_HI,x
    sbc zp_lut_val_hi
    sta LUT_HI,x
    dex
    bpl _exp1

    ; Stage 2: expand 9 -> 27 with x2
    ldy zp_tmp3
    iny
    sty zp_tmp3
    lda (zp_x_lo),y
    sta zp_lut_val_lo
    ldx #0
    cmp #$80
    bcc +
    ldx #$ff
+   stx zp_lut_val_hi
    ldx #8
_exp2:
    lda LUT_LO,x
    sta LUT_LO+9,x
    clc
    adc zp_lut_val_lo
    sta LUT_LO+18,x
    lda LUT_HI,x
    sta LUT_HI+9,x
    adc zp_lut_val_hi
    sta LUT_HI+18,x
    sec
    lda LUT_LO,x
    sbc zp_lut_val_lo
    sta LUT_LO,x
    lda LUT_HI,x
    sbc zp_lut_val_hi
    sta LUT_HI,x
    dex
    bpl _exp2

    ; Stage 3: expand 27 -> 81 with x3 (fast copy path when x3 == 0 — common after ReLU!)
    ldy zp_tmp3
    iny
    lda (zp_x_lo),y
    beq _exp3_zero
    sta zp_lut_val_lo
    ldx #0
    cmp #$80
    bcc +
    ldx #$ff
+   stx zp_lut_val_hi
    ldx #26
_exp3:
    lda LUT_LO,x
    sta LUT_LO+27,x
    clc
    adc zp_lut_val_lo
    sta LUT_LO+54,x
    lda LUT_HI,x
    sta LUT_HI+27,x
    adc zp_lut_val_hi
    sta LUT_HI+54,x
    sec
    lda LUT_LO,x
    sbc zp_lut_val_lo
    sta LUT_LO,x
    lda LUT_HI,x
    sbc zp_lut_val_hi
    sta LUT_HI,x
    dex
    bpl _exp3
    rts
_exp3_zero:
    ldx #26
-   lda LUT_LO,x
    sta LUT_LO+27,x
    sta LUT_LO+54,x
    lda LUT_HI,x
    sta LUT_HI+27,x
    sta LUT_HI+54,x
    dex
    bpl -
    rts

; ----------------------------------------------------------------------------
; matmul_ternary: Column-group-major 4-trit LUT matmul -> ACC_LO/ACC_HI[0..M-1]
;   In:
;     zp_w_lo/hi : pointer to packed weights [ngrp][M]
;     zp_x_lo/hi : pointer to int8 input vector [ngrp*4]
;     zp_M       : output rows M (0 means 256!)
;     zp_ngrp    : N / 4 (8 or 16)
; ----------------------------------------------------------------------------
matmul_ternary:
    ldx zp_M
    dex
    stx zp_M_m1             ; M - 1 (255 if M==0!)

    ; Group 0: initialize ACC_LO/ACC_HI directly from LUT (no add!)
    lda #0
    sta zp_grp
    jsr build_lut4

    ; Patch self-modifying weight base address into _mm_g0_ld
    lda zp_w_lo
    sta _mm_g0_ld+1
    lda zp_w_hi
    sta _mm_g0_ld+2

    ldx zp_M_m1
_mm_g0_loop:
_mm_g0_ld:
    ldy $ffff,x             ; patched!
    lda LUT_LO,y
    sta ACC_LO,x
    lda LUT_HI,y
    sta ACC_HI,x
    dex
    cpx #$ff
    bne _mm_g0_loop

    ; Advance zp_w_lo/hi by M (if zp_M==0, add 256 -> inc zp_w_hi!)
    jsr _advance_w_ptr

    ; Groups 1 .. ngrp-1: accumulate into ACC_LO/ACC_HI!
    lda #1
    sta zp_grp
_mm_grp_loop:
    ; Fast skip when all 4 inputs in this group are 0 (common after ReLU in W_down!)
    lda zp_grp
    asl
    asl
    tay
    lda (zp_x_lo),y
    iny
    ora (zp_x_lo),y
    iny
    ora (zp_x_lo),y
    iny
    ora (zp_x_lo),y
    beq _mm_skip_grp

    jsr build_lut4

    lda zp_w_lo
    sta _mm_gn_ld1+1
    sta _mm_gn_ld2+1
    lda zp_w_hi
    sta _mm_gn_ld1+2
    sta _mm_gn_ld2+2

    ; 2x unrolled inner loop (all M in {32,64,96,128,192,256} are even!)
    ldx zp_M_m1
_mm_gn_loop:
_mm_gn_ld1:
    ldy $ffff,x             ; 4 cycles (self-modifying!)
    clc                     ; 2
    lda ACC_LO,x            ; 4
    adc LUT_LO,y            ; 4
    sta ACC_LO,x            ; 5
    lda ACC_HI,x            ; 4
    adc LUT_HI,y            ; 4
    sta ACC_HI,x            ; 5
    dex                     ; 2
_mm_gn_ld2:
    ldy $ffff,x             ; 4
    clc                     ; 2
    lda ACC_LO,x            ; 4
    adc LUT_LO,y            ; 4
    sta ACC_LO,x            ; 5
    lda ACC_HI,x            ; 4
    adc LUT_HI,y            ; 4
    sta ACC_HI,x            ; 5
    dex                     ; 2
    cpx #$ff                ; 2
    bne _mm_gn_loop         ; 3  => 73 cycles / 8 weights = 9.125 cycles/weight!

_mm_skip_grp:
    jsr _advance_w_ptr
    inc zp_grp
    lda zp_grp
    cmp zp_ngrp
    bne _mm_grp_loop
    rts

_advance_w_ptr:
    lda zp_M
    beq _adv_256
    clc
    adc zp_w_lo
    sta zp_w_lo
    bcc +
    inc zp_w_hi
+   rts
_adv_256:
    inc zp_w_hi
    rts

; ----------------------------------------------------------------------------
; shift3_clamp_acc_to_dst: For i=0..M-1: dst[i] = clamp_s8(ACC[i] >> 3)
;   In: zp_ptr0_lo/hi = dst, zp_M = count (<= 128), zp_tmp2 = ReLU flag (0/1)
; ----------------------------------------------------------------------------
shift3_clamp_acc_to_dst:
    ldy #0
_s3_loop:
    lda ACC_LO,y
    sta zp_mlo
    lda ACC_HI,y
    sta zp_mhi
    ; 3x signed arithmetic right shift
    cmp #$80
    ror zp_mhi
    ror zp_mlo
    lda zp_mhi
    cmp #$80
    ror zp_mhi
    ror zp_mlo
    lda zp_mhi
    cmp #$80
    ror zp_mhi
    ror zp_mlo

    lda zp_mlo
    ldx zp_mhi
    jsr clamp_s8
    ldx zp_tmp2             ; ReLU flag?
    beq +
    cmp #$80
    bcc +
    lda #0                  ; ReLU: negative -> 0
+   sta (zp_ptr0_lo),y
    iny
    cpy zp_M
    bne _s3_loop
    rts

; ----------------------------------------------------------------------------
; shift3_residual_to_x: For i=0..31: X_VEC[i] = clamp_s8(X_VEC[i] + clamp_s8(ACC[i] >> 3))
; ----------------------------------------------------------------------------
shift3_residual_to_x:
    lda #0
    sta zp_j
_s3r_loop:
    ldx zp_j
    lda ACC_LO,x
    sta zp_mlo
    lda ACC_HI,x
    sta zp_mhi
    cmp #$80
    ror zp_mhi
    ror zp_mlo
    lda zp_mhi
    cmp #$80
    ror zp_mhi
    ror zp_mlo
    lda zp_mhi
    cmp #$80
    ror zp_mhi
    ror zp_mlo

    lda zp_mlo
    ldx zp_mhi
    jsr clamp_s8            ; A = delta
    ldx zp_j
    ldy X_VEC,x             ; Y = x[j]
    jsr clamp_add_s8
    ldx zp_j
    sta X_VEC,x
    inc zp_j
    lda zp_j
    cmp #32
    bne _s3r_loop
    rts

; ----------------------------------------------------------------------------
; kv_ptr_for_pos: Fast O(1) lookup zp_kv_lo/hi = base + pos * 32
;   In: A = pos (0..39), zp_kv_base_lo/hi = K or V cache base for current layer
; ----------------------------------------------------------------------------
kv_ptr_for_pos:
    tax
    clc
    lda POS_OFF_LO,x
    adc zp_kv_base_lo
    sta zp_kv_lo
    lda POS_OFF_HI,x
    adc zp_kv_base_hi
    sta zp_kv_hi
    rts

; ----------------------------------------------------------------------------
; llm_step: Run ONE token forward pass at (zp_tok, zp_pos)
;   In:  zp_tok (0..255), zp_pos (0..39), zp_do_logits (0=prefill, 1=predict)
;   Out: A = predicted next token (if zp_do_logits != 0)
; ----------------------------------------------------------------------------
llm_step:
    ; --- 1. Embedding lookup: X_VEC[i] = clamp_s8(TOK_EMB[tok,i] + POS_EMB[pos,i]) ---
    ; Compute POS_EMB + pos * 32
    lda zp_pos
    sta zp_kv_lo
    lda #0
    sta zp_kv_hi
    ldx #5
-   asl zp_kv_lo
    rol zp_kv_hi
    dex
    bne -
    clc
    lda zp_kv_lo
    adc #<POS_EMB
    sta zp_kv_lo
    lda zp_kv_hi
    adc #>POS_EMB
    sta zp_kv_hi

    .if IS_D64_BUILD == 1
    ; 4-bit packed TOK_EMB (16 bytes/token, 2 signed nibbles * 8 via NIB_X8 LUT!)
    lda zp_tok
    sta zp_ptr0_lo
    lda #0
    sta zp_ptr0_hi
    ldx #4
-   asl zp_ptr0_lo
    rol zp_ptr0_hi
    dex
    bne -
    clc
    lda zp_ptr0_lo
    adc #<TOK_EMB
    sta zp_ptr0_lo
    lda zp_ptr0_hi
    adc #>TOK_EMB
    sta zp_ptr0_hi

    lda #0
    sta zp_j                ; unpacked dim 0..31
    sta zp_tmp2             ; packed byte 0..15
_emb4_loop:
    ldy zp_tmp2
    lda (zp_ptr0_lo),y
    pha                     ; save for high nibble
    and #$0f
    tax
    lda NIB_X8,x            ; tok_emb[2*y] in [-64..+56]
    ldy zp_j
    pha
    lda (zp_kv_lo),y
    tay
    pla
    jsr clamp_add_s8
    ldx zp_j
    sta X_VEC,x
    inc zp_j

    pla
    lsr
    lsr
    lsr
    lsr
    tax
    lda NIB_X8,x            ; tok_emb[2*y+1] in [-64..+56]
    ldy zp_j
    pha
    lda (zp_kv_lo),y
    tay
    pla
    jsr clamp_add_s8
    ldx zp_j
    sta X_VEC,x
    inc zp_j

    inc zp_tmp2
    lda zp_tmp2
    cmp #16
    bne _emb4_loop
    .else
    ; Compute TOK_EMB + tok * 32
    lda zp_tok
    sta zp_ptr0_lo
    lda #0
    sta zp_ptr0_hi
    ldx #5
-   asl zp_ptr0_lo
    rol zp_ptr0_hi
    dex
    bne -
    clc
    lda zp_ptr0_lo
    adc #<TOK_EMB
    sta zp_ptr0_lo
    lda zp_ptr0_hi
    adc #>TOK_EMB
    sta zp_ptr0_hi

    lda #0
    sta zp_j
_emb_loop:
    ldy zp_j
    lda (zp_ptr0_lo),y
    pha
    lda (zp_kv_lo),y
    tay
    pla
    jsr clamp_add_s8
    ldx zp_j
    sta X_VEC,x
    inc zp_j
    lda zp_j
    cmp #32
    bne _emb_loop
    .endif

    ; Single Transformer Layer (L=1 -> 2.0-2.6 words/sec on stock 1 MHz 6510!)
    lda #0
    sta zp_layer
_layer_loop:
    ; Layer RMSNorm 1: X_VEC -> XN_VEC
    jsr rmsnorm_x_to_xn

    ; QKV Projection (96 x 32): XN_VEC -> Q_VEC, K_VEC, V_VEC (contiguous at $7440!)
    ldx zp_layer
    lda LAYER_WQKV_LO,x
    sta zp_w_lo
    lda LAYER_WQKV_HI,x
    sta zp_w_hi
    lda #<XN_VEC
    sta zp_x_lo
    lda #>XN_VEC
    sta zp_x_hi
    lda #96
    sta zp_M
    lda #8
    sta zp_ngrp
    jsr matmul_ternary

    lda #<Q_VEC
    sta zp_ptr0_lo
    lda #>Q_VEC
    sta zp_ptr0_hi
    lda #96
    sta zp_M
    lda #0
    sta zp_tmp2
    jsr shift3_clamp_acc_to_dst

    ; Store K_VEC into K_CACHE[layer][pos], V_VEC into V_CACHE[layer][pos]
    ldx zp_layer
    lda K_BASE_LO,x
    sta zp_kv_base_lo
    lda K_BASE_HI,x
    sta zp_kv_base_hi
    lda zp_pos
    jsr kv_ptr_for_pos
    ldy #31
-   lda K_VEC,y
    sta (zp_kv_lo),y
    dey
    bpl -

    ldx zp_layer
    lda V_BASE_LO,x
    sta zp_kv_base_lo
    lda V_BASE_HI,x
    sta zp_kv_base_hi
    lda zp_pos
    jsr kv_ptr_for_pos
    ldy #31
-   lda V_VEC,y
    sta (zp_kv_lo),y
    dey
    bpl -

    ; --- Multi-Head Causal Self-Attention (2 heads x 16 dims) ---
    lda #0
    sta zp_head
_head_loop:
    lda zp_head
    beq +
    lda #16
+   sta zp_hoff             ; 0 for head 0, 16 for head 1

    ; Initialize max_sc = -32768 ($8000)
    lda #$00
    sta zp_max_lo
    lda #$80
    sta zp_max_hi

    ; Set K cache base for current layer
    ldx zp_layer
    lda K_BASE_LO,x
    sta zp_kv_base_lo
    lda K_BASE_HI,x
    sta zp_kv_base_hi

    ; For t = 0 .. zp_pos: compute score[t] = (sum_j (q[j]*k[t,j] >> 7)) >> 2
    lda #0
    sta zp_t
_score_t_loop:
    lda zp_t
    jsr kv_ptr_for_pos      ; zp_kv_lo/hi -> K_CACHE[layer][t]
    lda #0
    sta zp_sum_lo
    sta zp_sum_hi
    sta zp_j
_dot_j_loop:
    lda zp_hoff
    clc
    adc zp_j
    tay
    lda Q_VEC,y
    beq _dot_j_skip
    sta zp_ma
    lda (zp_kv_lo),y
    beq _dot_j_skip
    sta zp_mb
    jsr mul_s8_s8           ; signed int16 in zp_mlo, zp_mhi
    ; Fast >> 7: asl zp_mlo; rol zp_mhi -> zp_mhi is signed int8!
    asl zp_mlo
    rol zp_mhi
    ; Sign-extend zp_mhi to 16-bit and add to zp_sum
    ldx #0
    lda zp_mhi
    bpl +
    ldx #$ff
+   clc
    adc zp_sum_lo
    sta zp_sum_lo
    txa
    adc zp_sum_hi
    sta zp_sum_hi
_dot_j_skip:
    inc zp_j
    lda zp_j
    cmp #16
    bne _dot_j_loop

    ; score = zp_sum >> 2 (2x signed ASR)
    lda zp_sum_hi
    cmp #$80
    ror zp_sum_hi
    ror zp_sum_lo
    lda zp_sum_hi
    cmp #$80
    ror zp_sum_hi
    ror zp_sum_lo

    ldx zp_t
    lda zp_sum_lo
    sta SCORE_LO,x
    lda zp_sum_hi
    sta SCORE_HI,x

    ; If score > max_sc: update max_sc (signed 16-bit max_sc - score < 0)
    sec
    lda zp_max_lo
    sbc zp_sum_lo
    lda zp_max_hi
    sbc zp_sum_hi
    bvc +
    eor #$80
+   bpl _not_new_max
    lda zp_sum_lo
    sta zp_max_lo
    lda zp_sum_hi
    sta zp_max_hi
_not_new_max:
    inc zp_t
    lda zp_t
    cmp zp_pos
    beq _score_t_loop
    bcc _score_t_loop

    ; --- Softmax: w[t] = EXP_LUT[max_sc - score[t]], w_sum = sum(w[t]) ---
    lda #0
    sta zp_sum_lo
    sta zp_sum_hi
    sta zp_t
_exp_t_loop:
    ldx zp_t
    sec
    lda zp_max_lo
    sbc SCORE_LO,x
    sta zp_tmp0
    lda zp_max_hi
    sbc SCORE_HI,x
    bne _exp_zero           ; high byte != 0 -> diff >= 256 -> w = 0
    lda zp_tmp0
    cmp #64
    bcs _exp_zero           ; diff >= 64 -> w = 0
    tay
    lda EXP_LUT,y
    jmp _exp_store
_exp_zero:
    lda #0
_exp_store:
    sta ATTN_W,x
    clc
    adc zp_sum_lo
    sta zp_sum_lo
    bcc +
    inc zp_sum_hi
+   inc zp_t
    lda zp_t
    cmp zp_pos
    beq _exp_t_loop
    bcc _exp_t_loop

    ; --- Normalize w -> p: shift w_sum right until < 128, lookup RECIP_LUT ---
    lda #0
    sta zp_kshift
_norm_sh_loop:
    lda zp_sum_hi
    bne _do_norm_sh
    lda zp_sum_lo
    cmp #128
    bcc _norm_sh_done
_do_norm_sh:
    lsr zp_sum_hi
    ror zp_sum_lo
    inc zp_kshift
    bne _norm_sh_loop
_norm_sh_done:
    ldy zp_sum_lo
    bne +
    ldy #1
+   lda RECIP_LUT,y
    sta zp_inv

    lda zp_kshift
    clc
    adc #7
    sta zp_sh               ; shift amount = 7 + k_shift (7..14)

    ; For t = 0..pos: ATTN_P[t] = (ATTN_W[t] * inv) >> sh
    lda #0
    sta zp_t
_prob_t_loop:
    ldx zp_t
    lda ATTN_W,x
    sta zp_ma
    lda zp_inv
    sta zp_mb
    jsr mul_u8_u8           ; unsigned 16-bit in zp_mlo, zp_mhi
    ; Since sh >= 7: first do unsigned >> 7 (asl lo; rol hi -> hi has bit7..0, wait!)
    ; Note: max ATTN_W*inv = 128*255 = 32640 (< 32768!), so bit 15 is ALWAYS 0!
    ; Therefore asl zp_mlo; rol zp_mhi puts exact (prod >> 7) into zp_mhi (0..255)!
    asl zp_mlo
    rol zp_mhi
    lda zp_mhi
    ldx zp_kshift
    beq _prob_sh_done
-   lsr
    dex
    bne -
_prob_sh_done:
    ldx zp_t
    sta ATTN_P,x
    inc zp_t
    lda zp_t
    cmp zp_pos
    beq _prob_t_loop
    bcc _prob_t_loop

    ; --- Weighted sum of V: t-outer / j-inner with zero-skip on ATTN_P[t]! ---
    ; Uses ACC_LO[0..15] / ACC_HI[0..15] as 16-bit accumulators for this head!
    ldx zp_layer
    lda V_BASE_LO,x
    sta zp_kv_base_lo
    lda V_BASE_HI,x
    sta zp_kv_base_hi

    lda #0
    ldx #15
-   sta ACC_LO,x
    sta ACC_HI,x
    dex
    bpl -

    lda #0
    sta zp_t
_ctx_t_outer:
    ldx zp_t
    lda ATTN_P,x
    beq _ctx_t_next         ; skip zero attention weights in 1 branch!
    sta zp_tmp2             ; save p[t] for all 16 dims
    lda zp_t
    jsr kv_ptr_for_pos      ; computed ONCE per non-zero t!

    lda #0
    sta zp_j
_ctx_j_inner:
    lda zp_hoff
    clc
    adc zp_j
    tay
    lda (zp_kv_lo),y
    beq _ctx_j_skip         ; V==0 -> contributes 0!
    sta zp_ma
    lda zp_tmp2
    sta zp_mb
    jsr mul_s8_u8           ; signed int16 in zp_mlo, zp_mhi
    asl zp_mlo
    rol zp_mhi              ; zp_mhi = (V*p) >> 7 (signed int8)
    ldx #0
    lda zp_mhi
    bpl +
    ldx #$ff
+   ldy zp_j
    clc
    adc ACC_LO,y
    sta ACC_LO,y
    txa
    adc ACC_HI,y
    sta ACC_HI,y
_ctx_j_skip:
    inc zp_j
    lda zp_j
    cmp #16
    bne _ctx_j_inner

_ctx_t_next:
    inc zp_t
    lda zp_t
    cmp zp_pos
    beq _ctx_t_outer
    bcc _ctx_t_outer

    ; Clamp ACC[0..15] -> CTX_VEC[hoff..hoff+15]
    lda #0
    sta zp_j
_ctx_store_loop:
    ldx zp_j
    lda ACC_LO,x
    ldy ACC_HI,x
    sty zp_tmp0
    ldx zp_tmp0
    jsr clamp_s8
    pha
    lda zp_hoff
    clc
    adc zp_j
    tax
    pla
    sta CTX_VEC,x
    inc zp_j
    lda zp_j
    cmp #16
    bne _ctx_store_loop

    ; Next attention head
    inc zp_head
    lda zp_head
    cmp #2
    beq +
    jmp _head_loop
+
    ; --- Output Projection W_o (32 x 32) + Residual -> X_VEC ---
    ldx zp_layer
    lda LAYER_WO_LO,x
    sta zp_w_lo
    lda LAYER_WO_HI,x
    sta zp_w_hi
    lda #<CTX_VEC
    sta zp_x_lo
    lda #>CTX_VEC
    sta zp_x_hi
    lda #32
    sta zp_M
    lda #8
    sta zp_ngrp
    jsr matmul_ternary
    jsr shift3_residual_to_x

    ; --- FFN Block: RMSNorm -> W_up (128x32) + ReLU -> W_down (32x128) + Residual ---
    jsr rmsnorm_x_to_xn

    ldx zp_layer
    lda LAYER_WUP_LO,x
    sta zp_w_lo
    lda LAYER_WUP_HI,x
    sta zp_w_hi
    lda #<XN_VEC
    sta zp_x_lo
    lda #>XN_VEC
    sta zp_x_hi
    lda #D_FF               ; 128 output rows!
    sta zp_M
    lda #8
    sta zp_ngrp
    jsr matmul_ternary

    lda #<H_VEC
    sta zp_ptr0_lo
    lda #>H_VEC
    sta zp_ptr0_hi
    lda #D_FF               ; 128
    sta zp_M
    lda #1                  ; ReLU enabled!
    sta zp_tmp2
    jsr shift3_clamp_acc_to_dst

    ldx zp_layer
    lda LAYER_WDOWN_LO,x
    sta zp_w_lo
    lda LAYER_WDOWN_HI,x
    sta zp_w_hi
    lda #<H_VEC
    sta zp_x_lo
    lda #>H_VEC
    sta zp_x_hi
    lda #32
    sta zp_M
    lda #D_FF_GROUPS        ; 128 / 4 = 32 groups (with ReLU zero-skip!)
    sta zp_ngrp
    jsr matmul_ternary
    jsr shift3_residual_to_x

    ; Single layer complete -> jump straight to final norm & ternary W_LM!
_layers_done:
    ; Skip final RMSNorm + W_LM during header prefill!
    lda zp_do_logits
    bne _do_lm_head
    lda #0
    rts

_do_lm_head:
    jsr rmsnorm_x_to_xn

    lda #<(WEIGHTS_BASE + OFF_W_LM)
    sta zp_w_lo
    lda #>(WEIGHTS_BASE + OFF_W_LM)
    sta zp_w_hi
    lda #<XN_VEC
    sta zp_x_lo
    lda #>XN_VEC
    sta zp_x_hi
    lda #0                  ; 0 means M = 256!
    sta zp_M
    lda #8
    sta zp_ngrp
    jsr matmul_ternary

    .if IS_D64_BUILD == 1
    ; --- Exact Argmax Logit Extraction (TOK_EOS + TOK_WORD_START..255) ---
    lda #TOK_EOS
    sta zp_top1_tok
    lda ACC_LO+TOK_EOS
    sta zp_top1_lo
    lda ACC_HI+TOK_EOS
    sta zp_top1_hi

    ldx #TOK_WORD_START
_argmax_loop:
    sec
    lda zp_top1_lo
    sbc ACC_LO,x
    lda zp_top1_hi
    sbc ACC_HI,x
    bvc +
    eor #$80
+   bpl _argmax_next
    stx zp_top1_tok
    lda ACC_LO,x
    sta zp_top1_lo
    lda ACC_HI,x
    sta zp_top1_hi
_argmax_next:
    inx
    bne _argmax_loop
    lda zp_top1_tok
    rts
    .else
    ; --- Top-3 Logit Extraction + Exact Temperature=1.0 Softmax Sampling ---
    ; Initialize top1, top2, top3 to -32768 ($8000)
    lda #$00
    sta zp_top1_lo
    sta zp_top2_lo
    sta zp_top3_lo
    lda #$80
    sta zp_top1_hi
    sta zp_top2_hi
    sta zp_top3_hi
    lda #TOK_EOS
    sta zp_top1_tok
    sta zp_top2_tok
    sta zp_top3_tok

    ; Seed top1 with TOK_EOS (token 2)
    lda ACC_LO+TOK_EOS
    sta zp_top1_lo
    lda ACC_HI+TOK_EOS
    sta zp_top1_hi

    ; Scan all valid output tokens: WORDS (TOK_WORD_START..255); TOK_EOS seeded above!
    ldx #TOK_WORD_START
_top3_loop:
    ; Check ACC[x] > top1
    sec
    lda zp_top1_lo
    sbc ACC_LO,x
    lda zp_top1_hi
    sbc ACC_HI,x
    bvc +
    eor #$80
+   bpl _chk_top2
    ; Shift top2 -> top3, top1 -> top2, x -> top1
    lda zp_top2_tok
    sta zp_top3_tok
    lda zp_top2_lo
    sta zp_top3_lo
    lda zp_top2_hi
    sta zp_top3_hi
    lda zp_top1_tok
    sta zp_top2_tok
    lda zp_top1_lo
    sta zp_top2_lo
    lda zp_top1_hi
    sta zp_top2_hi
    stx zp_top1_tok
    lda ACC_LO,x
    sta zp_top1_lo
    lda ACC_HI,x
    sta zp_top1_hi
    jmp _top3_next

_chk_top2:
    sec
    lda zp_top2_lo
    sbc ACC_LO,x
    lda zp_top2_hi
    sbc ACC_HI,x
    bvc +
    eor #$80
+   bpl _chk_top3
    lda zp_top2_tok
    sta zp_top3_tok
    lda zp_top2_lo
    sta zp_top3_lo
    lda zp_top2_hi
    sta zp_top3_hi
    stx zp_top2_tok
    lda ACC_LO,x
    sta zp_top2_lo
    lda ACC_HI,x
    sta zp_top2_hi
    jmp _top3_next

_chk_top3:
    sec
    lda zp_top3_lo
    sbc ACC_LO,x
    lda zp_top3_hi
    sbc ACC_HI,x
    bvc +
    eor #$80
+   bpl _top3_next
    stx zp_top3_tok
    lda ACC_LO,x
    sta zp_top3_lo
    lda ACC_HI,x
    sta zp_top3_hi

_top3_next:
    inx
    beq +
    jmp _top3_loop
+
    ; Default alternate display = top2
    lda zp_top2_tok
    sta zp_alt_tok

    ; If greedy mode (llm_sample_mode != 0), return top1 immediately!
    lda llm_sample_mode
    beq +
    jmp _ret_top1
+
    ; Higher-Temperature Top-3 Sampling (🔥 Varied mode):
    sec
    lda zp_top1_lo
    sbc zp_top2_lo
    sta zp_tmp0
    lda zp_top1_hi
    sbc zp_top2_hi
    beq +
    jmp _ret_top1           ; diff >= 256 -> overwhelming winner!
+   lda zp_tmp0
    cmp #10
    bcc +
    jmp _ret_top1           ; diff >= 10 -> factual lock (zero off-topic drift!)
+
    ; If top1 is EOS and diff >= 4, pick EOS cleanly!
    ldy zp_top1_tok
    cpy #TOK_WORD_START
    bcs _calc_w2
    cmp #4
    bcc _calc_w2
    jmp _ret_top1

_calc_w2:
    tay                     ; diff (0..13) -> EXP_LUT[diff]
    lda EXP_LUT,y
    sta zp_w2

    ; Compute w3 = EXP_LUT[val1 - val3] (0 if diff >= 12)
    lda #0
    sta zp_w3
    sec
    lda zp_top1_lo
    sbc zp_top3_lo
    sta zp_tmp0
    lda zp_top1_hi
    sbc zp_top3_hi
    bne _do_sample
    lda zp_tmp0
    cmp #12
    bcs _do_sample
    tay
    lda EXP_LUT,y
    sta zp_w3

_do_sample:
    ; Total weight sum = 128 + w2 + w3 (129..384 -> 16-bit zp_sum_hi:zp_sum_lo)
    lda #0
    sta zp_sum_hi
    lda #128
    clc
    adc zp_w2
    bcc +
    inc zp_sum_hi
+   clc
    adc zp_w3
    bcc +
    inc zp_sum_hi
+   sta zp_sum_lo

    ; Rejection-sample uniform 9-bit r in [0, sum-1] using 16-bit Galois LFSR
_rng_draw:
    jsr rng_next
    lda rng_hi
    and #$01                ; r_hi in {0, 1}
    sta zp_tmp1
    lda rng_lo              ; r_lo in 0..255
    sta zp_tmp0
    ; Reject if r >= sum (i.e., r - sum >= 0 -> C=1)
    sec
    lda zp_tmp0
    sbc zp_sum_lo
    lda zp_tmp1
    sbc zp_sum_hi
    bcs _rng_draw

    ; If r < 128 (r_hi == 0 and r_lo < 128) -> pick top1!
    lda zp_tmp1
    bne _sub_w1
    lda zp_tmp0
    cmp #128
    bcc _ret_top1

_sub_w1:
    ; Subtract 128 from 9-bit r -> result in 0..255 (fits in 1 byte!)
    sec
    lda zp_tmp0
    sbc #128
    ; Now A is (r - 128) in 0..255; compare with w2
    cmp zp_w2
    bcc _ret_top2

    ; Pick top3! (Show top1 as ALT)
    lda zp_top1_tok
    sta zp_alt_tok
    lda zp_top3_tok
    rts

_ret_top2:
    lda zp_top1_tok
    sta zp_alt_tok
    lda zp_top2_tok
    rts

_ret_top1:
    lda zp_top1_tok
    rts
    .endif

; ----------------------------------------------------------------------------
; rng_next: Fast 16-bit Galois LFSR (poly $B400), never stuck at 0
; ----------------------------------------------------------------------------
rng_next:
    lda rng_lo
    ora rng_hi
    bne +
    lda #$a5
    sta rng_lo
    lda #$5a
    sta rng_hi
+   lsr rng_hi
    ror rng_lo
    bcc +
    lda rng_hi
    eor #$b4
    sta rng_hi
+   rts

; ----------------------------------------------------------------------------
; Layer 0 Weight & KV-Cache Address Tables
; ----------------------------------------------------------------------------
LAYER_WQKV_LO:  .byte <(WEIGHTS_BASE + OFF_L0_WQKV)
LAYER_WQKV_HI:  .byte >(WEIGHTS_BASE + OFF_L0_WQKV)
LAYER_WO_LO:    .byte <(WEIGHTS_BASE + OFF_L0_WO)
LAYER_WO_HI:    .byte >(WEIGHTS_BASE + OFF_L0_WO)
LAYER_WUP_LO:   .byte <(WEIGHTS_BASE + OFF_L0_WUP)
LAYER_WUP_HI:   .byte >(WEIGHTS_BASE + OFF_L0_WUP)
LAYER_WDOWN_LO: .byte <(WEIGHTS_BASE + OFF_L0_WDOWN)
LAYER_WDOWN_HI: .byte >(WEIGHTS_BASE + OFF_L0_WDOWN)

K_BASE_LO: .byte <K_CACHE_L0
K_BASE_HI: .byte >K_CACHE_L0
V_BASE_LO: .byte <V_CACHE_L0
V_BASE_HI: .byte >V_CACHE_L0

; Precomputed pos * 32 offsets (40 entries) for O(1) KV-cache addressing
POS_OFF_LO:
    .for p = 0, p < 40, p += 1
        .byte <(p * 32)
    .next
POS_OFF_HI:
    .for p = 0, p < 40, p += 1
        .byte >(p * 32)
    .next
