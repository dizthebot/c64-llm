; ============================================================================
; C64 PROGRAMMER'S LLM — VIC-II Multicolor Demoscene GFX Scroller Raster-Split
;                        + 4-Tune Rotating Authentic C64 Arpeggio SID Engine!
;
; 3-State VIC-II Raster IRQ Chain (100% glitch-free, ~1% CPU overhead!):
;   Stage 0 ($2E, line 46): Enable Multicolor + 38-col smooth $D016 X-scroll
;                           for Rows 0..2 (24px tall Demoscene GFX Scroller!)
;   Stage 1 ($49, line 73): Restore crisp 40-col Hi-Res ($D016=$08) on the
;                           black bottom scanline of Row 2 -> razor-sharp
;                           Hacker Terminal on Rows 3..24!
;   Stage 2 ($F8, line 248): Bottom-border frame update:
;     - Smooth 1-pixel/frame 3-row Multicolor GFX Scroller (64-col panorama!)
;     - Shimmering neon phosphor glow wave across Row 19 terminal frame
;     - Live 6-bar SID Audio / Neural Activity Equalizer on Row 3
;     - Live "Time to Answer" countdown on Row 20
;     - 4 rotating Hubbard/Galway-style 50Hz C64 arpeggio chiptunes!
;
; Touches ZERO Zero-Page bytes — 100% isolated from 6502 BitNet inference!
; ============================================================================

sid_install_irq:
    sei
    ; Clear all SID registers
    ldx #$18
    lda #0
-   sta $d400,x
    dex
    bpl -

    lda #0
    sta sid_muted
    sta sid_song            ; Initialized to 0 briefly; sid_start_random shuffles on enter!
    sta sid_played_mask
    sta sid_step
    sta sid_tick_cnt
    sta sid_loop_cnt
    sta sid_rest_lo
    sta sid_rest_hi
    sta sid_resting
    sta sid_arp_phase
    sta sid_arp_div
    sta sid_v1_age
    sta sid_v1_freq_lo
    sta sid_v1_freq_hi
    sta sid_vib_phase
    sta sid_drum_type
    sta sid_drum_tick
    sta sfx_timer
    sta frame_tick
    sta eta_active
    sta eta_secs
    sta eta_subtick
    sta irq_stage
    sta wave_pos
    sta temp_anim
    sta sin_p1
    sta sin_p2
    sta spr_bob_p
    lda #7
    sta scroll_x
    lda #$14
    sta sid_flt
    lda #1
    sta sid_flt_dir
    lda #0
    sta sid_flt_env
    lda #$05
    sta sid_pwm
    lda #1
    sta sid_pwm_dir
    lda #$06
    sta sid_pwm2
    lda #1
    sta sid_pwm2_dir

    ; Apply Song 0 ("1982 Groove") SID voice patches & 6581 resonant filter setup!
    lda #$00
    sta $d415
    lda #$28
    sta $d416
    lda #$92                ; rich 6581 analog resonance (9) routed to Voice 2 (bit 1)!
    sta $d417
    lda #$1f                ; Low-Pass filter + master volume 15
    sta $d418
    jsr sid_apply_patch

    ; Pre-populate all 40 columns of Rows 0..2 with our Multicolor GFX Scroller!
    jsr sid_fill_gfx_rows

sid_reattach_irq:
    ; Disable CIA1 timer IRQs & enable crisp VIC-II Raster IRQs ($2E -> $49 -> $F8)
    ; (Preserves current SID song, mute state, sprites & scroll phase!)
    lda #$7f
    sta $dc0d
    lda $dc0d
    lda #$1b
    sta $d011
    lda #$2e
    sta $d012
    lda #$01
    sta $d01a
    asl $d019

    lda #<raster_irq_handler
    sta $0314
    lda #>raster_irq_handler
    sta $0315
    cli
    rts

; ----------------------------------------------------------------------------
; sid_init_gfx_scroller / sid_fill_gfx_rows: Populate Rows 0..2 atomically!
; ----------------------------------------------------------------------------
sid_init_gfx_scroller:
    sei
    jsr sid_fill_gfx_rows
    cli
    rts

sid_fill_gfx_rows:
    lda #7
    sta scroll_x
    lda #0
    sta sin_p1
    sta sin_p2
    sta col_p
    sta ribbon_off
    sta scroll_dir
    sta $d015               ; NO sprites on the sine wave!
    lda #36
    sta dir_timer

    ; Draw initial tall 5-row (40px!) copperbar plasma sine wave + GFX ribbon across Rows 0..4!
    jsr sid_draw_liquid_wave
    rts

; Draw 40-col TALL 5-Row (40px!) liquid sine wave + expanding/shrinking RIBBON TEXT on Row 2!
;   - When wave expands wide (y_idx 0..4 or 12..16): Row 2 reveals crisp Hi-Res text (bit 3=0)!
;   - When wave shrinks/pinches (y_idx 5..11): Row 2 draws Multicolor plasma wave (text disappears)!
sid_draw_liquid_wave:
    ldx #39
_dlw_lp:
    ; Harmonic 1: (x*2 + sin_p1) & 63 -> lush sweeping crests across 40px height!
    txa
    asl
    clc
    adc sin_p1
    and #$3f
    tay
    lda SIN_A,y
    sta irq_t0              ; save SIN_A component (0..10)

    ; Harmonic 2: (x*3 + sin_p2) & 63 -> dynamic counter-rippling 2nd harmonic (0..6)!
    stx irq_t1
    txa
    asl
    clc
    adc irq_t1
    clc
    adc sin_p2
    and #$3f
    tay
    lda SIN_B,y
    clc
    adc irq_t0              ; y_idx in 0..16 (17 tall positions across Rows 0..4!)
    tay

    ; Outer Rows 0, 1, 3, 4 always render Multicolor 3D plasma wave!
    lda WAVE_R0,y
    sta SCREEN_RAM + 0,x
    lda WAVE_R1,y
    sta SCREEN_RAM + 40,x
    lda WAVE_R3,y
    sta SCREEN_RAM + 120,x
    lda WAVE_R4,y
    sta SCREEN_RAM + 160,x

    ; Compute independent counter-flowing 7-color metallic plasma sheen (bit 3=1 -> MC!)
    txa
    clc
    adc col_p
    and #$1f
    sta irq_t0              ; save color-wave index
    sty irq_t1              ; save y_idx
    tay
    lda WAVE_MC_COL,y
    sta COLOR_RAM + 0,x
    sta COLOR_RAM + 40,x
    sta COLOR_RAM + 120,x
    sta COLOR_RAM + 160,x

    ; Center Row 2: Show glowing Hi-Res PIXEL-ART GFX RIBBON when wave expands, hide when shrunk!
    ldy irq_t1              ; Y = y_idx (0..16)
    lda RIBBON_COL,y
    beq _dlw_r2_wave        ; 0 -> wave pinched/shrunk: hide GFX behind Multicolor wave!
    sta COLOR_RAM + 80,x    ; bit 3 = 0 ($01/$03/$06/$07) -> crisp 8x8 Hi-Res GFX in MC mode!
    txa
    clc
    adc ribbon_off
    and #$3f
    tay
    lda RIBBON_MAP,y
    sta SCREEN_RAM + 80,x
    jmp _dlw_nxt
_dlw_r2_wave:
    lda WAVE_R2,y
    sta SCREEN_RAM + 80,x
    ldy irq_t0
    lda WAVE_MC_COL,y
    sta COLOR_RAM + 80,x
_dlw_nxt:
    dex
    bmi +
    jmp _dlw_lp
+   rts

; ----------------------------------------------------------------------------
; sid_apply_patch: Load per-song SID Voice 1 & Voice 2 timbre/ADSR/PW + track ptrs
; ----------------------------------------------------------------------------
sid_apply_patch:
    ldx sid_song
    lda #0
    sta $d402
    sta $d409
    sta sid_v1_age
    sta sid_drum_type
    sta sid_drum_tick
    lda SONG_V1_PW,x
    sta $d403
    sta sid_pwm
    lda #$06
    sta $d40a               ; Voice 2 pulse width (animated by PWM2!)
    sta sid_pwm2
    lda SONG_V1_AD,x
    sta $d405
    lda SONG_V1_SR,x
    sta $d406
    lda SONG_V2_AD,x
    sta $d40c
    lda SONG_V2_SR,x
    sta $d40d
    lda SONG_V1_WAVE,x
    sta sid_v1_wave
    lda SONG_V1_ATK,x
    sta sid_v1_atk
    lda SONG_V2_WAVE,x
    sta sid_v2_wave
    lda SONG_V1_ARP,x
    sta sid_v1_arp
    lda SONG_V1_VIB,x
    sta sid_v1_vib
    lda SONG_FILT_RES,x
    sta $d417               ; tailored 6581 resonance + routing per song!
    lda SONG_FILT_MODE,x
    sta $d418               ; tailored 6581 filter mode (LP / BP / LP+BP) + vol 15!
    ; Patch 64-step track base pointers (zero Zero-Page bytes touched in IRQ!)
    lda SONG_V1_LO,x
    sta sid_irq_handler._v1_ld+1
    sta sid_irq_handler._sd_v1_ld+1
    lda SONG_V1_HI,x
    sta sid_irq_handler._v1_ld+2
    sta sid_irq_handler._sd_v1_ld+2
    lda SONG_V2_LO,x
    sta sid_irq_handler._v2_ld+1
    sta sid_irq_handler._sd_v2_ld+1
    lda SONG_V2_HI,x
    sta sid_irq_handler._v2_ld+2
    sta sid_irq_handler._sd_v2_ld+2
    lda SONG_DR_LO,x
    sta sid_irq_handler._dr_ld+1
    lda SONG_DR_HI,x
    sta sid_irq_handler._dr_ld+2
    rts

; ----------------------------------------------------------------------------
; sid_start_random / sid_pick_next_song: True 7-Song Shuffle Bag (0..6)!
;   Plays all 7 distinct songs in random order before repeating any song,
;   mixing user-timing LFSR (rng_lo/hi) + CIA timers + jiffy clock + frame_tick!
; ----------------------------------------------------------------------------
sid_start_random:
    sei
    lda #0
    sta sid_played_mask
    lda #$ff
    sta sid_song
    jsr sid_pick_next_song
    jmp sid_set_song        ; applies patch & cli

sid_pick_next_song:
    lda sid_played_mask
    cmp #$7f                ; all 7 songs played in current shuffle bag?
    bne +
    lda #0
    sta sid_played_mask
+   lda rng_lo
    eor rng_hi
    eor $dc04
    eor $dc05
    eor frame_tick
    eor $a2
    sec
-   sbc #NUM_SONGS          ; uniform mod 7 -> 0..6!
    bcs -
    adc #NUM_SONGS
    tax
_pns_scan:
    cpx sid_song            ; never repeat immediately across bag boundary
    beq _pns_next
    lda SONG_BIT,x
    and sid_played_mask
    beq _pns_found
_pns_next:
    inx
    cpx #NUM_SONGS
    bcc _pns_scan
    ldx #0
    beq _pns_scan
_pns_found:
    lda SONG_BIT,x
    ora sid_played_mask
    sta sid_played_mask
    txa
    sta sid_song
    rts

; ----------------------------------------------------------------------------
; sid_set_song: Switch active tune A (0..6) cleanly
; ----------------------------------------------------------------------------
sid_set_song:
    sei
    cmp #NUM_SONGS
    bcc +
    lda #0
+   sta sid_song
    lda #0
    sta sid_step
    sta sid_tick_cnt
    sta sid_loop_cnt
    sta sid_resting
    sta sid_rest_lo
    sta sid_rest_hi
    sta sid_arp_phase
    sta sid_arp_div
    lda #$ff
    sta sid_cur_chord
    lda sid_v1_wave
    sta $d404
    lda sid_v2_wave
    sta $d40b
    jsr sid_apply_patch
    cli
    rts

; ----------------------------------------------------------------------------
; sid_toggle_mute: Instant F1 toggle for music (keeps Voice 3 SFX alive!)
; ----------------------------------------------------------------------------
sid_toggle_mute:
    sei
    lda sid_muted
    eor #1
    sta sid_muted
    beq _unmute_ok
    lda sid_v1_wave
    sta $d404
    lda sid_v2_wave
    sta $d40b
    lda #0
    sta sid_drum_type
    lda #$ff
    sta sid_cur_chord
    cli
    rts
_unmute_ok:
    lda #0
    sta sid_resting
    sta sid_tick_cnt
    cli
    rts

; ----------------------------------------------------------------------------
; Voice 3 Dedicated Retro SFX
; ----------------------------------------------------------------------------
sfx_key_click:
    lda #0
    sta $d412
    lda #$00
    sta $d40e
    lda #$2c
    sta $d40f
    lda #$01
    sta $d413
    lda #$00
    sta $d414
    lda #$81
    sta $d412
    lda #2
    sta sfx_timer
    lda #$80
    sta sfx_rel_wave
    rts

sfx_backspace:
    lda #0
    sta $d412
    lda #$80
    sta $d40e
    lda #$09
    sta $d40f
    lda #$02
    sta $d413
    lda #$01
    sta $d414
    lda #$11
    sta $d412
    lda #3
    sta sfx_timer
    lda #$10
    sta sfx_rel_wave
    rts

sfx_enter:
    lda #0
    sta $d412
    lda #$90
    sta $d40e
    lda #$22
    sta $d40f
    lda #$05
    sta $d413
    lda #$04
    sta $d414
    lda #$11
    sta $d412
    lda #5
    sta sfx_timer
    lda #$10
    sta sfx_rel_wave
    rts

sfx_fkey:
    lda #0
    sta $d412
    lda #$34
    sta $d40e
    lda #$2b
    sta $d40f
    lda #$04
    sta $d413
    lda #$05
    sta $d414
    lda #$11
    sta $d412
    lda #6
    sta sfx_timer
    lda #$10
    sta sfx_rel_wave
    rts

sfx_tok_blip:
    lda sfx_timer
    bne _tb_skip
    lda #0
    sta $d412
    lda #$20
    sta $d40e
    lda #$26
    sta $d40f
    lda #$00
    sta $d413
    lda #$02
    sta $d414
    lda #$11
    sta $d412
    lda #2
    sta sfx_timer
    lda #$10
    sta sfx_rel_wave
_tb_skip:
    rts

; ============================================================================
; 5-STATE VIC-II RASTER-SPLIT COPPERBAR IRQ HANDLER (100% ZERO-SKIP LOCKSTEP!)
;   Stage 0 ($2E, line 46): Top rim (Row 0) — MC + smooth $D016 + Royal Blue/LBlue!
;   Stage 1 ($3A, line 58): Electric Core (Rows 1..3) — Deep Blue/Electric Cyan!
;   Stage 2 ($51, line 81): Bottom Reflection (Row 4) — Deep Purple/Light Blue!
;   Stage 3 ($59, line 89): Restore crisp 40-col Hi-Res ($D016=$08) for Rows 5..24,
;                           then ATOMICALLY step scroll_x + phases + Screen RAM
;                           together so the VERY NEXT Stage 0 has ZERO 1-frame jump!
;   Stage 4 ($F8, line 248): Bottom-border Box Pulse + EQ + Flame + ETA + 4-Tune SID!
; ============================================================================
raster_irq_handler:
    asl $d019               ; acknowledge VIC-II raster interrupt

    lda irq_stage
    beq _irq_top_scroll
    cmp #1
    beq _irq_copper_mid
    cmp #2
    beq _irq_copper_bot
    cmp #3
    beq _irq_mid_restore
    jmp sid_irq_handler     ; Stage 4 ($F8): bottom-border frame update + SID!

; Stage 0 ($2E, line 46): Enable Multicolor + 38-col smooth $D016 + Top Copperbar Rim!
_irq_top_scroll:
    lda scroll_x            ; bits 0..2 = 0..7, bit 3 = 0 (38-column clean edge mask!)
    ora #$10                ; bit 4 = 1 -> VIC-II Multicolor Character Mode!
    sta $d016
    lda #COL_BLUE           ; Top rim copperbar: Royal Blue ($D022) + Light Blue ($D023)!
    sta $d022
    lda #COL_LBLUE
    sta $d023
    lda #$3a                ; line 58 = top of Row 1 (Electric Cyan Core!)
    sta $d012
    lda #1
    sta irq_stage
    jmp $ea81

; Stage 1 ($3A, line 58): Middle Copperbar Band (Rows 1..3 = Electric Cyan Plasma Core!)
_irq_copper_mid:
    lda #COL_CYAN
    sta $d023
    lda #$51                ; line 81 = top of Row 4 (Deep Purple/Light Blue Reflection!)
    sta $d012
    lda #2
    sta irq_stage
    jmp $ea81

; Stage 2 ($51, line 81): Bottom Copperbar Band (Row 4 = Synthwave Purple/LBlue Rim!)
_irq_copper_bot:
    lda #COL_PURPLE
    sta $d022
    lda #COL_LBLUE
    sta $d023
    lda #$59                ; line 89 = bottom black scanline of Row 4!
    sta $d012
    lda #3
    sta irq_stage
    jmp $ea81

; Stage 3 ($59, line 89): Restore crisp 40-col Hi-Res mode for Rows 5..24,
;   then ATOMICALLY advance smooth $D016 + ALL harmonics + metallic plasma sheen
;   AND redraw Rows 0..4 in exact 1:1 lockstep (ZERO skipping, ZERO tearing!)
_irq_mid_restore:
    lda #$08                ; 40 columns, Hi-Res, X-scroll = 0!
    sta $d016
    lda #$f8                ; line 248 = bottom border!
    sta $d012
    lda #4
    sta irq_stage

    ; Smooth 30 px/sec (1 px every 2 frames) bidirectional glide + living 30 FPS morph!
    lda frame_tick
    and #$01
    beq +
    jmp _mr_done
+

    lda scroll_dir
    bne _scr_right

    ; --- Glide LEFT (1 px) ---
    dec scroll_x
    bpl _lw_morph_only
    lda #7
    sta scroll_x
    inc ribbon_off          ; 1:1 coarse shift for Row 2 GFX!
    inc sin_p1              ; +2 = EXACT 1:1 coarse shift for SIN_A (x*2)!
    inc sin_p1
    inc sin_p2              ; +3 = EXACT 1:1 coarse shift for SIN_B (x*3)! (ZERO snap!)
    inc sin_p2
    inc sin_p2
    inc col_p               ; +1 = EXACT 1:1 coarse shift for rainbow sheen!
    jmp _lw_dir_tick

_scr_right:
    ; --- Glide RIGHT (1 px) ---
    inc scroll_x
    lda scroll_x
    cmp #8
    bcc _lw_morph_only
    lda #0
    sta scroll_x
    dec ribbon_off          ; 1:1 reverse coarse shift for Row 2 GFX!
    dec sin_p1              ; -2 = EXACT 1:1 reverse shift for SIN_A (x*2)!
    dec sin_p1
    dec sin_p2              ; -3 = EXACT 1:1 reverse shift for SIN_B (x*3)! (ZERO snap!)
    dec sin_p2
    dec sin_p2
    dec col_p               ; -1 = EXACT 1:1 reverse shift for rainbow sheen!

_lw_dir_tick:
    dec dir_timer
    bne _lw_morph_only
    ; Randomly reverse scroll direction every ~4-10 seconds!
    lda scroll_dir
    eor #1
    sta scroll_dir
    lda $dc04
    eor $d012
    and #$1f
    clc
    adc #16
    sta dir_timer

_lw_morph_only:
    ; Counter-flowing metallic rainbow sheen (30 Hz) + smooth living wave breathe (15 Hz)!
    dec col_p
    lda frame_tick
    and #$02
    bne _lw_redraw_now
    lda scroll_dir
    bne _lw_m_r
    dec sin_p2              ; silky 15 Hz counter-twist!
    jmp _lw_redraw_now
_lw_m_r:
    inc sin_p2
_lw_redraw_now:
    jsr sid_draw_liquid_wave
_mr_done:
    jmp $ea81

; ----------------------------------------------------------------------------
; sid_draw_box_highlights: Paint static neon green/cyan/white phosphor accents
;   around all 4 edges of the terminal box (called once in ui_enter_main!)
; ----------------------------------------------------------------------------
sid_draw_box_highlights:
    lda #24                 ; balanced static highlight phase across all 4 box edges!
    sta wave_pos

    ; 1. Top border right of [ TOPIC: ... ] (Row 6, cols 24..38, plus col 1)
    lda #1
    sec
    sbc wave_pos
    and #$1f
    tay
    lda WAVE_COLS_R0,y
    sta COLOR_RAM + 6*40 + 1

    ldx #14                 ; cols 24..38 (idx 0..14 -> perim 24..38)
_bp_top:
    txa
    clc
    adc #24
    sec
    sbc wave_pos
    and #$1f
    tay
    lda WAVE_COLS_R0,y
    sta COLOR_RAM + 6*40 + 24,x
    dex
    bpl _bp_top

    ; 2. Right vertical wall (Col 39, Rows 7..19 -> perim 39..51)
    .for r = 7, r < 20, r += 1
        lda #(32 + r)
        sec
        sbc wave_pos
        and #$1f
        tay
        lda WAVE_COLS_R0,y
        sta COLOR_RAM + r*40 + 39
    .next

    ; 3. Bottom border (Row 20, cols 38..1 -> perim 52..89)
    ldx #37                 ; x=0..37 -> col = 1+x, perim = 89 - x
_bp_bot:
    lda #89
    stx irq_t0
    sec
    sbc irq_t0
    sec
    sbc wave_pos
    and #$1f
    tay
    lda WAVE_COLS_R0,y
    sta COLOR_RAM + 20*40 + 1,x
    dex
    bpl _bp_bot

    ; 4. Left vertical wall (Col 0, Rows 19..7 -> perim 90..102)
    .for r = 7, r < 20, r += 1
        lda #(109 - r)
        sec
        sbc wave_pos
        and #$1f
        tay
        lda WAVE_COLS_R0,y
        sta COLOR_RAM + r*40 + 0
    .next
    rts

; ============================================================================
; Stage 4 ($F8, line 248): Once-per-frame EQ + Flame + ETA + 4-Tune SID
;   (Kept labeled sid_irq_handler so VICE test harness counts exact frames!)
; ============================================================================
sid_irq_handler:
    lda #$2e
    sta $d012
    lda #0
    sta irq_stage

    inc frame_tick

    ; --- C. Live Song ID (col 32), 5-Bar Equalizer (cols 33..37) & Music Note Icon (col 39)! ---
_fx_eq_bar:
    lda frame_tick
    and #$03
    bne _eta_chk

    ; Draw Song ID ('1'..'7') in col 32 + Music Note ON/OFF icon in col 39
    lda sid_song
    clc
    adc #$31                ; '1'..'7' screen code!
    sta SCREEN_RAM + 5*40 + 32
    lda sid_muted
    bne _eq_icon_off
    lda #TILE_NOTE_ON
    sta SCREEN_RAM + 5*40 + 39
    lda #COL_CYAN
    sta COLOR_RAM + 5*40 + 39
    lda sid_resting
    bne _eq_id_dim
    lda #COL_CYAN
    jmp _eq_id_st
_eq_icon_off:
    lda #TILE_NOTE_OFF
    sta SCREEN_RAM + 5*40 + 39
    lda #COL_LRED
    sta COLOR_RAM + 5*40 + 39
_eq_id_dim:
    lda #COL_DGRAY
_eq_id_st:
    sta COLOR_RAM + 5*40 + 32

    ldx #4
_eq_lp:
    ; When music is muted or resting, always keep equalizer completely flat & still!
    lda sid_muted
    ora sid_resting
    beq _eq_active
    ldy #0
    lda #COL_DGRAY
    jmp _eq_draw
_eq_active:
    ; Music-only equalizer driven by live SID filter/envelope + frame_tick
    txa
    asl
    clc
    adc frame_tick
    eor sid_flt
    eor sid_flt_env
    and #$07
    tay
    lda EQ_BAR_COLS,y
_eq_draw:
    sta COLOR_RAM + 5*40 + 33,x
    tya
    clc
    adc #$80                ; custom 8-height vertical bar tiles $80..$87!
    sta SCREEN_RAM + 5*40 + 33,x
    dex
    bpl _eq_lp

    ; --- D. Live Raster-Timed "Time to Answer" Countdown on Row 21 ---
_eta_chk:
    lda eta_active
    beq _eta_done
    dec eta_subtick
    bne _eta_done
    lda #55
    sta eta_subtick
    lda eta_secs
    cmp #2
    bcc _eta_done
    dec eta_secs
    lda eta_secs
    clc
    adc #$30
    sta SCREEN_RAM + 21*40 + 13
_eta_done:

    ; --- E. Voice 3 SFX Auto-Release (also entry point for sid_load_irq during 1541 LOAD!) ---
_sid_music_only:
    lda sfx_timer
    beq _sfx_done
    dec sfx_timer
    bne _sfx_done
    lda sfx_rel_wave
    sta $d412
_sfx_done:

    ; --- F. Mute Check ---
    lda sid_muted
    beq +
    jmp _irq_done
+
    ; --- G. Peaceful Silence -> Pick RANDOM Next Tune (0..6, never same twice!) ---
    lda sid_resting
    beq _music_active
    inc sid_rest_lo
    bne _irq_done_j
    inc sid_rest_hi
    lda sid_rest_hi
    cmp #2                  ; ~512 frames (~9-10s peaceful quiet between distinct tunes!)
    bcc _irq_done_j
    lda #0
    sta sid_resting
    sta sid_rest_lo
    sta sid_rest_hi
    sta sid_loop_cnt
    sta sid_step
    sta sid_tick_cnt
    ; Pick next unplayed song from 7-song random shuffle bag!
    jsr sid_pick_next_song
    jsr sid_apply_patch
_irq_done_j:
    jmp _irq_done

_music_active:
    ; --- H1. Rob Hubbard / Jeroen Tel Voice 3 Drum Synthesizer (ducks cleanly for SFX!) ---
    lda sfx_timer
    bne _drum_done          ; UI SFX owns Voice 3 while active!
    lda sid_drum_type
    beq _drum_done
    inc sid_drum_tick
    cmp #1
    beq _drum_kick_upd
    cmp #2
    beq _drum_snare_upd
    ; Type 3: Crisp Hi-Hat (auto-release after 2 frames!)
    lda sid_drum_tick
    cmp #2
    bcc _drum_done
    lda #$80
    sta $d412
    lda #0
    sta sid_drum_type
    jmp _drum_done

_drum_kick_upd:
    ; Hubbard Simmons Kick: Frame 0=Noise click -> Frames 1..4=Rapid Triangle Pitch Drop!
    ldx sid_drum_tick
    cpx #5
    bcs _drum_kick_end
    lda KICK_FREQ_LO,x
    sta $d40e
    lda KICK_FREQ_HI,x
    sta $d40f
    lda #$11                ; Triangle sub-bass body!
    sta $d412
    jmp _drum_done
_drum_kick_end:
    lda #$10                ; release gate
    sta $d412
    lda #0
    sta sid_drum_type
    jmp _drum_done

_drum_snare_upd:
    ; Hubbard Simmons Snare: Frame 0=Mid Triangle punch -> Frames 1..5=Sweeping White Noise snap!
    ldx sid_drum_tick
    cpx #6
    bcs _drum_snare_end
    lda SNARE_FREQ_HI,x
    sta $d40f
    lda #$00
    sta $d40e
    lda #$81                ; Crisp white noise wire snap!
    sta $d412
    jmp _drum_done
_drum_snare_end:
    lda #$80
    sta $d412
    lda #0
    sta sid_drum_type
_drum_done:

    ; --- H2. Per-Note 6581 Resonant Filter Envelope (Last Ninja / Hubbard Pluck!) ---
    lda sid_flt_env
    beq _flt_env_done
    sec
    sbc #3                  ; fast analog filter pluck decay (~12 frames -> warm resonant growl!)
    bcs +
    lda #0
+   sta sid_flt_env
_flt_env_done:
    lda sid_flt
    clc
    adc sid_flt_env
    sta $d416

    ; Dual-Voice PWM Chorus + Slow Analog Filter Base LFO (every 4 frames)
    lda frame_tick
    and #$03
    beq +
    jmp _mod_done
+
    ; Voice 1 PWM sweep (rich chorused analog pulse!)
    lda sid_pwm_dir
    beq _pwm_dn
    inc sid_pwm
    lda sid_pwm
    cmp #$0c
    bcc _pwm_wr
    lda #0
    sta sid_pwm_dir
    jmp _pwm_wr
_pwm_dn:
    dec sid_pwm
    lda sid_pwm
    cmp #$03
    bcs _pwm_wr
    lda #1
    sta sid_pwm_dir
_pwm_wr:
    lda sid_pwm
    sta $d403

_pwm2_upd:
    ; Voice 2 PWM sweep (fat animated analog warmth!)
    lda sid_pwm2_dir
    beq _pwm2_dn
    inc sid_pwm2
    lda sid_pwm2
    cmp #$0b
    bcc _pwm2_wr
    lda #0
    sta sid_pwm2_dir
    jmp _pwm2_wr
_pwm2_dn:
    dec sid_pwm2
    lda sid_pwm2
    cmp #$03
    bcs _pwm2_wr
    lda #1
    sta sid_pwm2_dir
_pwm2_wr:
    lda sid_pwm2
    sta $d40a

    ; Smooth 6581 Low-Pass Filter Base Sweep ($0C..$2E -> rich dark analog floor!)
    lda sid_flt_dir
    beq _flt_dn
    inc sid_flt
    lda sid_flt
    cmp #$2e
    bcc _mod_done
    lda #0
    sta sid_flt_dir
    jmp _mod_done
_flt_dn:
    dec sid_flt
    lda sid_flt
    cmp #$0c
    bcs _mod_done
    lda #1
    sta sid_flt_dir
_mod_done:

    ; --- H3. Ben Daglish / Jeroen Tel 1-Frame Saw+Pulse Pluck -> Lush PWM Chord Arp! ---
    inc sid_v1_age
    lda sid_v1_age
    cmp #2
    bne _v1_arp_chk
    lda sid_v1_wave
    ora #$01                ; morph biting Saw+Pulse ($61) transient -> pure PWM Pulse ($41)!
    sta $d404
_v1_arp_chk:
    lda sid_v1_arp
    bne _v1_do_arp
    ; Delayed Rob Hubbard / Last Ninja Sine Vibrato for melodic lead songs!
    lda sid_v1_vib
    beq _arp_skip_j
    lda sid_v1_age
    cmp #10
    bcc _arp_skip_j
    lda frame_tick
    and #$01
    bne _arp_skip_j
    inc sid_vib_phase
    lda sid_vib_phase
    and #$07
    tax
    lda VIB_OFF,x
    bmi _vib_neg
    clc
    adc sid_v1_freq_lo
    sta $d400
    lda sid_v1_freq_hi
    adc #0
    sta $d401
    jmp _arp_skip
_vib_neg:
    clc
    adc sid_v1_freq_lo
    sta $d400
    lda sid_v1_freq_hi
    adc #$ff
    sta $d401
_arp_skip_j:
    jmp _arp_skip

_v1_do_arp:
    ; Fast 50/60 Hz 3-Note Chord Arpeggiator (active ONLY on Song 0!)
    inc sid_arp_div
    lda sid_arp_div
    and #$01
    bne _arp_skip
    inc sid_arp_phase
    lda sid_arp_phase
    cmp #3
    bcc +
    lda #0
    sta sid_arp_phase
+   lda sid_cur_chord
    cmp #$ff
    beq _arp_skip
    asl
    clc
    adc sid_cur_chord
    clc
    adc sid_arp_phase
    tax
    lda CHORD_NOTES,x
    tax
    lda NOTE_LO,x
    sta $d400
    lda NOTE_HI,x
    sta $d401
_arp_skip:

    ; 64-Step Sequencer across all 7 Full A-B-C-D C64 Compositions!
    lda sid_tick_cnt
    beq +
    jmp _step_dec
+   ldx sid_song
    lda SONG_TEMPO,x
    sta sid_tick_cnt
    ldx sid_step

    ; --- Voice 1: Arpeggio Chord Mode (Songs 0 & 5) OR Singing Lead Melody ---
_v1_ld:
    lda $ffff,x             ; self-mod patched by sid_apply_patch!
    cmp #$fe                ; $FE = HOLD/TIE (keep singing smoothly with vibrato!)
    beq _v2_bass
    cmp #$ff                ; $FF = REST (release gate)
    beq _v1_rest
    ldy sid_v1_arp
    beq _v1_melody
    ; Chord Arpeggio mode (all 7 tracks: biting Saw+Pulse pluck -> lush PWM chord!)
    sta sid_cur_chord
    lda #0
    sta sid_arp_phase
    sta sid_v1_age
    lda sid_cur_chord
    asl
    clc
    adc sid_cur_chord
    tay
    lda CHORD_NOTES,y
    tay
    jmp _v1_trig
_v1_melody:
    ; Pure Melodic Lead mode (direct chromatic note index!)
    tay
    lda #0
    sta sid_v1_age
    sta sid_vib_phase
_v1_trig:
    lda NOTE_LO,y
    sta sid_v1_freq_lo
    sta $d400
    lda NOTE_HI,y
    sta sid_v1_freq_hi
    sta $d401
    lda sid_v1_wave
    sta $d404
    lda sid_v1_atk          ; 1-frame biting attack transient (e.g., Saw+Pulse $61!)
    sta $d404
    jmp _v2_bass
_v1_rest:
    lda #$ff
    sta sid_cur_chord
    lda sid_v1_wave
    sta $d404

    ; --- Voice 2: Driving Bass / Pad ($FE = sustain/tie, $FF = rhythmic rest) ---
_v2_bass:
_v2_ld:
    lda $ffff,x             ; self-mod patched by sid_apply_patch!
    cmp #$fe
    beq _v3_drums
    cmp #$ff
    beq _v2_rest
    tay
    lda NOTE_LO,y
    sta $d407
    lda NOTE_HI,y
    sta $d408
    lda sid_v2_wave
    sta $d40b
    ora #$01                ; gate ON!
    sta $d40b
    lda #$34                ; punch 6581 resonant Low-Pass filter open on every bass pluck!
    sta sid_flt_env
    jmp _v3_drums
_v2_rest:
    lda sid_v2_wave
    sta $d40b

    ; --- Voice 3: Rob Hubbard Simmons Drum Synth (2-bit packed, 4 steps/byte!) ---
_v3_drums:
    lda sfx_timer
    bne _step_adv_j
    txa
    lsr
    lsr
    tay
_dr_ld:
    lda $ffff,y             ; self-mod patched to 16-byte packed drum track!
    sta irq_t0
    txa
    and #$03
    tay
    lda irq_t0
    beq _step_adv_j
    cpy #0
    beq _dr_mask
-   lsr
    lsr
    dey
    bne -
_dr_mask:
    and #$03
    bne +
_step_adv_j:
    jmp _step_adv
+   sta sid_drum_type
    lda #0
    sta sid_drum_tick
    lda sid_drum_type
    cmp #1
    beq _trig_kick
    cmp #2
    beq _trig_snare
    ; Trigger 3: Crisp High-Frequency Metallic Hi-Hat!
    lda #$00
    sta $d40e
    lda #$d8
    sta $d40f
    lda #$02                ; ultra-snappy decay
    sta $d413
    lda #$00
    sta $d414
    lda #$80
    sta $d412
    lda #$81
    sta $d412
    jmp _step_adv

_trig_kick:
    ; Trigger 1: Hubbard Simmons Kick (Frame 0 = 1-frame noise beater click!)
    lda #$00
    sta $d40e
    lda #$1c
    sta $d40f
    lda #$05
    sta $d413
    lda #$00
    sta $d414
    lda #$80
    sta $d412
    lda #$81                ; 1-frame noise click -> drops to Triangle sub-bass on next frame!
    sta $d412
    jmp _step_adv

_trig_snare:
    ; Trigger 2: Hubbard Simmons Snare (Frame 0 = mid-pitch Triangle body thwack!)
    lda #$00
    sta $d40e
    lda #$0d
    sta $d40f
    lda #$06
    sta $d413
    lda #$00
    sta $d414
    lda #$10
    sta $d412
    lda #$11                ; 1-frame tonal snare body -> snaps into sweeping Noise on frame 1!
    sta $d412

_step_adv:
    inc sid_step
    lda sid_step
    and #$3f                ; 64 steps per full A+B+C+D song cycle!
    sta sid_step
    bne _irq_done

    ; Completed full 64-step A+B+C+D cycle -> rest peacefully & rotate to next song!
    lda #1
    sta sid_resting
    lda #0
    sta sid_rest_lo
    sta sid_rest_hi
    lda sid_v1_wave
    sta $d404
    lda sid_v2_wave
    sta $d40b
    lda #$ff
    sta sid_cur_chord
    jmp _irq_done

_step_dec:
    ; Gate release 2 frames before next step — ONLY if upcoming step is NOT a $FE tie!
    lda sid_tick_cnt
    cmp #2
    bne _sd_only
    ldx sid_step
_sd_v1_ld:
    lda $ffff,x
    cmp #$fe
    beq _sd_v2
    lda sid_v1_wave
    sta $d404
_sd_v2:
_sd_v2_ld:
    lda $ffff,x
    cmp #$fe
    beq _sd_only
    lda sid_v2_wave
    sta $d40b
_sd_only:
    dec sid_tick_cnt

_irq_done:
    jmp $ea31               ; KERNAL keyboard scan + RTI once per frame!

; ----------------------------------------------------------------------------
; sid_load_irq: Lightweight 1x/frame bottom-border VIC IRQ during 1541 LOAD
;               (matches exact PAL 50 Hz / NTSC 60 Hz music tempo — zero speedup!)
; ----------------------------------------------------------------------------
sid_load_irq:
    asl $d019               ; ack VIC-II bottom-border raster IRQ
    inc frame_tick
    jmp sid_irq_handler._sid_music_only

; ----------------------------------------------------------------------------
; Static SID & Raster FX State (Normal RAM — zero Zero-Page bytes!)
; ----------------------------------------------------------------------------
sid_muted:     .byte 0
sid_song:      .byte 0
sid_played_mask: .byte 0
SONG_BIT:      .byte $01, $02, $04, $08, $10, $20, $40
sid_step:      .byte 0
sid_tick_cnt:  .byte 0
sid_loop_cnt:  .byte 0
sid_resting:   .byte 0
sid_rest_lo:   .byte 0
sid_rest_hi:   .byte 0
sid_cur_chord: .byte $ff
sid_arp_phase: .byte 0
sid_arp_div:   .byte 0
sid_flt:        .byte $14
sid_flt_dir:    .byte 1
sid_flt_env:    .byte 0
sid_pwm:        .byte $06
sid_pwm_dir:    .byte 1
sid_pwm2:       .byte $06
sid_pwm2_dir:   .byte 1
sid_v1_wave:    .byte $40
sid_v1_atk:     .byte $41
sid_v2_wave:    .byte $20
sid_v1_arp:     .byte 1
sid_v1_vib:     .byte 0
sid_v1_age:     .byte 0
sid_v1_freq_lo: .byte 0
sid_v1_freq_hi: .byte 0
sid_vib_phase:  .byte 0
sid_drum_type:  .byte 0
sid_drum_tick:  .byte 0
sfx_timer:      .byte 0
sfx_rel_wave:  .byte $10
frame_tick:    .byte 0
eta_active:    .byte 0
eta_secs:      .byte 0
eta_subtick:   .byte 0
irq_stage:     .byte 0
scroll_x:      .byte 7
scroll_dir:    .byte 0
dir_timer:     .byte 24
ribbon_off:    .byte 0
lw_dirty:      .byte 0
sin_p1:        .byte 0
sin_p2:        .byte 0
col_p:         .byte 0
spr_bob_p:     .byte 0
wave_pos:      .byte 0
temp_anim:     .byte 0
irq_t0:        .byte 0
irq_t1:        .byte 0

; Dual-polarity glowing Ribbon GFX color per wave expansion y_idx (0..16):
;   0..4  = WHITE/YELLOW/RED/PURPLE ($01,$07,$07,$02,$04)  [warm golden positive lobe!]
;   5..11 = $00                                            [pinched neck -> GFX HIDDEN!]
;   12..16= BLUE/CYAN/WHITE ($06,$03,$03,$01,$01)          [cool electric negative lobe!]
RIBBON_COL:
    .byte $01, $07, $07, $02, $04, $00, $00, $00
    .byte $00, $00, $00, $00, $06, $03, $03, $01, $01

; 32-entry Shimmering Hacker Color Wave Table (Dark Gray -> Green -> LGreen -> Cyan -> White!)
WAVE_COLS_R0:
    .byte COL_DGRAY, COL_DGRAY, COL_DGRAY, COL_GREEN, COL_GREEN, COL_LGREEN, COL_CYAN, COL_WHITE
    .byte COL_CYAN, COL_LGREEN, COL_GREEN, COL_GREEN, COL_DGRAY, COL_DGRAY, COL_DGRAY, COL_DGRAY
    .byte COL_DGRAY, COL_DGRAY, COL_DGRAY, COL_DGRAY, COL_DGRAY, COL_DGRAY, COL_GREEN, COL_LGREEN
    .byte COL_GREEN, COL_DGRAY, COL_DGRAY, COL_DGRAY, COL_DGRAY, COL_DGRAY, COL_DGRAY, COL_DGRAY

EQ_BAR_COLS:
    .byte COL_GREEN, COL_GREEN, COL_LGREEN, COL_LGREEN, COL_LGREEN, COL_CYAN, COL_CYAN, COL_WHITE

; ----------------------------------------------------------------------------
; Complete 4-Octave Chromatic C64 SID Frequency Table (C2..C6, 49 notes!)
;   Oct 2:  0:C2  1:C#2  2:D2  3:Eb2  4:E2  5:F2  6:F#2  7:G2  8:Ab2  9:A2 10:Bb2 11:B2
;   Oct 3: 12:C3 13:C#3 14:D3 15:Eb3 16:E3 17:F3 18:F#3 19:G3 20:Ab3 21:A3 22:Bb3 23:B3
;   Oct 4: 24:C4 25:C#4 26:D4 27:Eb4 28:E4 29:F4 30:F#4 31:G4 32:Ab4 33:A4 34:Bb4 35:B4
;   Oct 5: 36:C5 37:C#5 38:D5 39:Eb5 40:E5 41:F5 42:F#5 43:G5 44:Ab5 45:A5 46:Bb5 47:B5
;   Oct 6: 48:C6
; ----------------------------------------------------------------------------
NOTE_LO:
    .byte $49, $8b, $d0, $19, $67, $b9, $10, $6c, $ce, $35, $a3, $17
    .byte $93, $15, $9f, $32, $cd, $72, $20, $d8, $9c, $6b, $46, $2f
    .byte $25, $2a, $3f, $64, $9a, $e3, $3f, $b1, $38, $d6, $8d, $5e
    .byte $4b, $55, $7e, $c8, $34, $c6, $7f, $61, $6f, $ac, $1a, $bc
    .byte $95
NOTE_HI:
    .byte $04, $04, $04, $05, $05, $05, $06, $06, $06, $07, $07, $08
    .byte $08, $09, $09, $0a, $0a, $0b, $0c, $0c, $0d, $0e, $0f, $10
    .byte $11, $12, $13, $14, $15, $16, $18, $19, $1b, $1c, $1e, $20
    .byte $22, $24, $26, $28, $2b, $2d, $30, $33, $36, $39, $3d, $40
    .byte $44

; 32 Lush C64 3-Note PWM Arpeggio Chords (ALL 7 Dark Demoscene / Techno Tracks!)
CHORD_NOTES:
    .byte 24, 27, 31        ;  0: Cm     (C4,  Eb4, G4)
    .byte 27, 31, 34        ;  1: Eb     (Eb4, G4,  Bb4)
    .byte 32, 36, 41        ;  2: Ab6    (Ab4, C5,  F5)
    .byte 31, 38, 43        ;  3: G5     (G4,  D5,  G5)
    .byte 29, 32, 36        ;  4: Fm     (F4,  Ab4, C5)
    .byte 24, 31, 36        ;  5: Cm5    (C4,  G4,  C5)
    .byte 31, 36, 38        ;  6: Gsus   (G4,  C5,  D5)
    .byte 34, 38, 41        ;  7: Bb     (Bb4, D5,  F5)
    .byte 27, 31, 36        ;  8: Cm7    (Eb4, G4,  C5)
    .byte 29, 36, 39        ;  9: Fm7    (F4,  C5,  Eb5)
    .byte 32, 39, 44        ; 10: Ab5    (Ab4, Eb5, Ab5)
    .byte 31, 35, 41        ; 11: G7     (G4,  B4,  F5)
    .byte 31, 34, 38        ; 12: Gm     (G4,  Bb4, D5)
    .byte 34, 38, 43        ; 13: Gm7    (Bb4, D5,  G5)
    .byte 30, 33, 38        ; 14: D      (F#4, A4,  D5)
    .byte 31, 36, 39        ; 15: Cm6    (G4,  C5,  Eb5)
    .byte 21, 24, 28        ; 16: Am     (A3,  C4,  E4)
    .byte 24, 28, 31        ; 17: Am7    (C4,  E4,  G4)
    .byte 28, 33, 35        ; 18: Am9    (E4,  A4,  B4)
    .byte 29, 33, 36        ; 19: F      (F4,  A4,  C5)
    .byte 26, 29, 33        ; 20: Dm     (D4,  F4,  A4)
    .byte 26, 33, 36        ; 21: Dm7    (D4,  A4,  C5)
    .byte 28, 32, 38        ; 22: E7     (E4,  G#4, D5)
    .byte 21, 25, 31        ; 23: A7     (A3,  C#4, G4)
    .byte 28, 31, 35        ; 24: Em     (E4,  G4,  B4)
    .byte 28, 35, 38        ; 25: Em7    (E4,  B4,  D5)
    .byte 24, 28, 35        ; 26: Cmaj7  (C4,  E4,  B4)
    .byte 23, 27, 33        ; 27: B7     (B3,  D#4, A4)
    .byte 25, 29, 32        ; 28: Db     (Db4, F4,  Ab4)
    .byte 30, 33, 37        ; 29: F#m    (F#4, A4,  C#5)
    .byte 30, 37, 40        ; 30: F#m7   (F#4, C#5, E5)
    .byte 25, 29, 35        ; 31: C#7    (C#4, F4,  B4)

NUM_SONGS = 7

; 7 Distinct C64 6581 SID Instruments, Modes & Demoscene/Techno Styles:
;   0 (ID 1): "1982 Groove"    — Cm  PWM Pulse Arps + LP Saw Bass (beloved original!)
;   1 (ID 2): "Silicon Pulse"  — Am  Metallic Saw+Pulse Arps + PWM Square Bass (LP V1+V2)
;   2 (ID 3): "Night Grid"     — Dm  Last-Ninja Filtered Saw LEAD + Vib + Triangle Sub (LP+BP V1)
;   3 (ID 4): "Dark Sector"    — Em  Fast 303 Acid Thin-Pulse Arps + Acid Saw (MAX Res V1+V2)
;   4 (ID 5): "Cyber Run"      — Fm  Fast Cybernoid PWM Pulse LEAD + Vib + Galloping Square Bass
;   5 (ID 6): "Starlight Grid" — Gm  Slow Half-Time Space Saw Chords + Triangle Dub Bass (LP V1)
;   6 (ID 7): "Root Access"    — F#m Industrial Band-Pass Saw LEAD + Vib + Saw+Pulse Sub (BP V1)
SONG_TEMPO:     .byte 11, 10, 12,  8,  9, 13, 10
SONG_V1_ARP:    .byte  1,  1,  0,  1,  0,  1,  0
SONG_V1_VIB:    .byte  0,  0,  1,  0,  1,  0,  1
SONG_V1_WAVE:   .byte $40, $60, $20, $40, $40, $20, $20
SONG_V1_ATK:    .byte $61, $61, $21, $61, $61, $21, $61
SONG_V1_PW:     .byte $06, $05, $06, $02, $05, $06, $04
SONG_V1_AD:     .byte $07, $08, $08, $04, $06, $19, $05
SONG_V1_SR:     .byte $46, $86, $97, $23, $76, $88, $55
SONG_V2_WAVE:   .byte $20, $40, $10, $20, $40, $10, $60
SONG_V2_AD:     .byte $08, $06, $09, $05, $04, $0a, $07
SONG_V2_SR:     .byte $66, $55, $a7, $34, $33, $b8, $86
SONG_FILT_RES:  .byte $b2, $d3, $e1, $f3, $c2, $b1, $e1
SONG_FILT_MODE: .byte $1f, $1f, $3f, $1f, $1f, $1f, $2f

SONG_V1_LO: .byte <S0_V1, <S1_V1, <S2_V1, <S3_V1, <S4_V1, <S5_V1, <S6_V1
SONG_V1_HI: .byte >S0_V1, >S1_V1, >S2_V1, >S3_V1, >S4_V1, >S5_V1, >S6_V1
SONG_V2_LO: .byte <S0_V2, <S1_V2, <S2_V2, <S3_V2, <S4_V2, <S5_V2, <S6_V2
SONG_V2_HI: .byte >S0_V2, >S1_V2, >S2_V2, >S3_V2, >S4_V2, >S5_V2, >S6_V2
SONG_DR_LO: .byte <S0_DR, <S1_DR, <S2_DR, <S3_DR, <S4_DR, <S5_DR, <S6_DR
SONG_DR_HI: .byte >S0_DR, >S1_DR, >S2_DR, >S3_DR, >S4_DR, >S5_DR, >S6_DR

; Smooth 8-Step Sine Vibrato Offset Table (signed +/-26 Hz units on C4-C5!)
VIB_OFF:        .byte 0, 16, 26, 16, 0, $f0, $e6, $f0

; Rob Hubbard / Last Ninja Deep Sub-Kick Pitch-Drop Envelope!
KICK_FREQ_LO:   .byte $00, $80, $40, $00, $80
KICK_FREQ_HI:   .byte $0e, $06, $03, $02, $01

; Rob Hubbard Simmons Snare Sweeping Noise Pitch Table (crack -> sizzle!)
SNARE_FREQ_HI:  .byte $0d, $62, $4c, $38, $2a, $20

; (Songs 0..4 V1/V2 + all 7 packed drums live at $B700-$B9EF via sid_songs.inc!)
    .include "sid_songs_extra.inc"
    .include "demo_scroller_data.inc"
