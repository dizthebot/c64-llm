; ============================================================================
; C64 PROGRAMMER'S LLM — Shared Main Core (2-Stage Pure-Neural VQ-Encoder +
;                        1.58-Bit Ternary BitNet Causal Transformer!)
;
; ZERO hardcoded keyword-to-topic router!
;   1. Pure 512-word Neural Tokenizer (c64/tokenizer.asm)
;   2. Learned Neural Question Encoder:
;        Stock 64K: 2-layer Factorized IntentNet (512->16->34 int8, 8.7 KB)
;        16MB REU : Hierarchical 2-Level Neural MoE (W_gate 512x8 + W_sub 512x12)
;   3. Live Raster-Timed "Time to Answer" Countdown & Progress Bar!
;   4. 1.58-Bit Ternary BitNet Causal Transformer streaming 1982 PRG answers!
; ============================================================================

; Zero Page Allocations ($02..$5E — leaves KERNAL $90..$FF untouched!)
cur_ch          = $02       ; 0..7 PRG Chapter (predicted by Neural Encoder!)
cur_sub         = $03       ; 0..11 Sub-concept (predicted by Neural Encoder!)
prompt_len      = $04       ; 2..11 tokenized prompt length (including <SEP>)
show_llm_stats  = $06       ; 0=HIDDEN (default!), 1=X-Ray telemetry via F3!

text_row        = $0a
text_col        = $0b
text_cap_next   = $0c
text_need_space = $0d
gen_tok_count   = $0e
input_len       = $0f

zp_scr_lo       = $10
zp_scr_hi       = $11
zp_col_lo       = $12
zp_col_hi       = $13
zp_ptr0_lo      = $14
zp_ptr0_hi      = $15
zp_cur_tok      = $16
zp_word_len     = $17
zp_word_start   = $18
zp_parse_i      = $19
zp_tmp0         = $1a
zp_tmp1         = $1b
zp_tmp2         = $1c
zp_tmp3         = $1d

; LLM Engine Zero Page ($20..$57)
zp_ma           = $20
zp_mb           = $21
zp_mlo          = $22
zp_mhi          = $23
zp_mhi2         = $24
zp_msign        = $25
zp_w_lo         = $26
zp_w_hi         = $27
zp_x_lo         = $28
zp_x_hi         = $29
zp_M            = $2a
zp_M_m1         = $2b
zp_ngrp         = $2c
zp_grp          = $2d
zp_lut_val_lo   = $2e
zp_lut_val_hi   = $2f
zp_lut_step     = $30
zp_lut_cnt      = $31
zp_layer        = $32
zp_pos          = $33
zp_tok          = $34
zp_head         = $35
zp_hoff         = $36
zp_t            = $37
zp_j            = $38
zp_kv_lo        = $39
zp_kv_hi        = $3a
zp_kv_base_lo   = $3b
zp_kv_base_hi   = $3c
zp_sum_lo       = $3d
zp_sum_hi       = $3e
zp_max_lo       = $3f
zp_max_hi       = $40
zp_kshift       = $41
zp_inv          = $42
zp_sh           = $43
zp_best_tok     = $44
zp_best_lo      = $45
zp_best_hi      = $46
zp_do_logits    = $47
zp_gen_idx      = $48
llm_sample_mode = $49       ; 0 = LIVE (tight), 1 = LOCK (greedy bit-exact)
rng_lo          = $4a
rng_hi          = $4b
zp_top1_tok     = $4c
zp_top1_lo      = $4d
zp_top1_hi      = $4e
zp_top2_tok     = $4f
zp_top2_lo      = $50
zp_top2_hi      = $51
zp_top3_tok     = $52
zp_top3_lo      = $53
zp_top3_hi      = $54
zp_w2           = $55
zp_w3           = $56
zp_alt_tok      = $57

KERNAL_GETIN    = $ffe4

; ----------------------------------------------------------------------------
; BASIC Stub: 10 SYS 2061 ($0801)
; ----------------------------------------------------------------------------
* = $0801
    .word next_line
    .word 10
    .byte $9e
    .text "2061"
    .byte 0
next_line:
    .word 0

; ----------------------------------------------------------------------------
; Entry Point ($080D = 2061)
; ----------------------------------------------------------------------------
start:
    lda #$36                ; Bank out BASIC ROM ($A000-$BFFF -> RAM!)
    sta $01

    lda #0
    sta llm_sample_mode
    sta cur_ch
    sta cur_sub
    lda #$64
    sta rng_lo
    lda #$82
    sta rng_hi

    .if IS_D64_BUILD == 1
        jsr d64_boot_init   ; relocate 6.4KB Router -> $9E00, build QSQ -> $CC00, capture dev 8!
    .endif

    jsr ui_init

    .if IS_REU_BUILD == 1
        jsr reu_detect
        bcc _reu_ok
        jsr ui_show_reu_error
_reu_halt:
        jmp _reu_halt
_reu_ok:
    .endif

    ; Jump straight into the Hacker Terminal with live $D016 scroller + info modal!
    jsr ui_enter_main
    lda #0                  ; Start on Song 0 (1982 Groove -> auto-rotates 0..3!)
    jsr sid_set_song
    jsr ui_draw_header
    jsr ui_show_modal

modal_wait:
    jsr rng_next
    jsr KERNAL_GETIN
    beq modal_wait
    cmp #$85                ; F1 mute toggle even while modal is open!
    beq _m_mute
    cmp #$89
    beq _m_mute
    cmp #$87                ; F5 HOT/COLD toggle live even while modal is open!
    beq _m_temp
    cmp #$8b
    beq _m_temp
    jsr mix_hardware_entropy
    jsr sfx_enter
    jsr ui_show_how_can_i_help
    jmp turn_ready
_m_mute:
    jsr sid_toggle_mute
    jsr sfx_fkey
    jmp modal_wait
_m_temp:
    lda llm_sample_mode
    eor #1
    sta llm_sample_mode
    jsr sfx_fkey
    jsr ui_draw_temp_icon
    jmp modal_wait

mix_hardware_entropy:
    lda $dc04
    eor $d012
    eor rng_lo
    sta rng_lo
    lda $dc05
    eor frame_tick
    eor rng_hi
    sta rng_hi
    jsr rng_next
    rts

load_rand_prompt:
    tax
    lda RAND_PROMPTS_LO,x
    sta zp_ptr0_lo
    lda RAND_PROMPTS_HI,x
    sta zp_ptr0_hi
    ldy #0
-   lda (zp_ptr0_lo),y
    beq _lrp_done
    sta INPUT_BUF,y
    iny
    cpy #34
    bne -
_lrp_done:
    sty input_len
    rts

; ----------------------------------------------------------------------------
; run_question: Pure Neural Pipeline (Tokenizer -> Neural Encoder -> BitNet!)
; ----------------------------------------------------------------------------
turn_loop:
run_question:
    jsr mix_hardware_entropy ; mix fresh CIA timer + raster beam entropy every question!
    jsr tokenize_input       ; Pure neural tokenizer (ZERO keyword routing!)

    .if IS_D64_BUILD == 1
        jsr d64_run_router      ; Always-resident 512->24->17 int4/int8 MoE Router (~14 ms)!
        lda cur_ch
        cmp #REFUSAL_CLASS
        bne _d64_valid_ch
        ; Instant In-RAM OOD Refusal (0 ms, ZERO 1541 disk access!)
        jsr ui_draw_header
        jsr ui_begin_answer
        jsr ui_begin_streaming
        jsr ui_print_refusal
        jmp _gen_done
_d64_valid_ch:
        jsr ui_draw_header
        lda cur_ch
        jsr d64_ensure_expert   ; 0 ms if cached in RAM; else loads E00..E15 from 1541!
        jsr d64_run_sub_enc     ; On-disk 512->12->40 int4/int8 Sub-Encoder (~11 ms)!
    .elsif IS_REU_BUILD == 1
        jsr reu_run_moe_gate    ; Level-1 Neural MoE Chapter Gate + Level-2 Sub-Encoder!
        lda cur_ch
        jsr reu_load_expert     ; ~18.5 ms hardware DMA swap from 16 MB REU!
    .else
        jsr stock_run_neural_enc ; Learned 2-layer 512->16->34 int8 Neural Encoder!
        ; In 🔥 Varied mode (llm_sample_mode == 0), vary latent style token (sub vs sub+6)!
        ; Asking the same topic twice in a row alternates style cleanly so you immediately
        ; see a fresh BitNet-generated phrasing instead of a repeated string!
        lda llm_sample_mode
        bne _st_style_done
        lda cur_ch
        cmp last_ask_ch
        bne _st_rand_style
        lda cur_sub
        cmp last_ask_sub
        bne _st_rand_style
        lda last_ask_sty
        eor #1
        jmp _st_apply_style
_st_rand_style:
        jsr rng_next
        lda rng_lo
        and #$01
_st_apply_style:
        sta last_ask_sty
        beq _st_rec_last
        lda cur_sub
        clc
        adc #6
        sta cur_sub
_st_rec_last:
        lda cur_ch
        sta last_ask_ch
        lda cur_sub
        cmp #6
        bcc +
        sec
        sbc #6
+       sta last_ask_sub
_st_style_done:
    .endif

    .if IS_D64_BUILD == 0
        jsr ui_draw_header
    .endif
    jsr ui_begin_answer     ; echoes user question, boosts equalizer & starts live countdown!

    ; --- 2-Step Latent Concept Prefill ---
    lda #0
    sta zp_pos
    sta zp_do_logits
    .if IS_D64_BUILD == 1
        lda cur_grp
        clc
        adc #TOK_GRP_BASE
    .else
        lda cur_ch
        clc
        adc #TOK_CH_BASE
    .endif
    sta zp_tok
    jsr llm_step
    lda #1
    jsr ui_update_countdown ; progress bar 50% [####....]

    inc zp_pos
    .if IS_D64_BUILD == 1
        lda cur_item
        clc
        adc #TOK_ITEM_BASE
    .else
        lda cur_sub
        clc
        adc #TOK_SUB_BASE
    .endif
    sta zp_tok
    lda #1
    sta zp_do_logits
    jsr llm_step
    pha
    lda #2
    jsr ui_update_countdown ; progress bar 100% [########]
    jsr ui_begin_streaming  ; flip Row 20 -> "STREAMING ANSWER..."
    pla

    ; --- Autoregressive Token Streaming (pos 2..39) ---
    ldx #0
    stx zp_gen_idx
    inc zp_pos              ; pos = 2
_gen_loop:
    cmp #TOK_EOS
    beq _gen_done

    ldx zp_gen_idx
    sta GEN_BUF,x
    inc zp_gen_idx

    cmp #TOK_WORD_START
    bcc _gen_feed
    pha
    jsr ui_print_token
    pla

_gen_feed:
    ldx zp_pos
    cpx #40
    bcs _gen_done
    sta zp_tok
    lda #1
    sta zp_do_logits
    jsr llm_step
    inc zp_pos
    jmp _gen_loop

_gen_done:
    ldx zp_gen_idx
    lda #TOK_EOS
    sta GEN_BUF,x

turn_ready:
    nop                     ; clean VICE test hook right before user prompt!
    jsr ui_read_question
    cmp #CMD_RANDOM
    beq _do_random_q

    jsr mix_hardware_entropy
    jmp run_question

_do_random_q:
    jsr mix_hardware_entropy
    lda rng_lo
    and #(NUM_RAND_PROMPTS - 1)
    jsr load_rand_prompt
    jsr ui_echo_input_buf
    jmp run_question

last_ask_ch:  .byte $ff
last_ask_sub: .byte $ff
last_ask_sty: .byte 0
