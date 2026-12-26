; ============================================================================
; C64 PROGRAMMER'S LLM — Demoscene "Hacker" CRT Terminal Interface
;
; Visual Design (Pitch-Black Border & Screen: $D020=0, $D021=0):
;   Rows 0-2 : REAL 50/60 FPS VIC-II Multicolor Demoscene GFX Scroller!
;              (24px tall custom pixel-art panorama: Commodore C= logo,
;               6510 DIP chip, Neural Net constellation, Synthwave peaks &
;               braided 3D sine-wave ribbon via $D016 hardware scrolling!)
;   Row 3    : Hacker status rail + live 6-bar SID Audio / Neural Equalizer!
;   Row 4    : Top Hacker Terminal frame border + [LIVE]/[LOCK] badge
;   Rows 5-18: Framed Hacker Terminal console (shows startup modal on boot,
;              then echoes YOUR question in cyan above the streaming white
;              neural answer)
;   Row 19   : Shimmering neon phosphor bottom Hacker Terminal frame border
;   Row 20   : Clear prompt label ("ASK A C64 QUESTION:") or live raster
;              countdown bar ("THINKING... 2s [########] (TOK 2/2)")
;   Row 21   : Phosphor-green/yellow command prompt ("> ")
;   Row 23   : Subtle example hint line
;   Row 24   : Instant Function Key bar ([F1] SID    [F5] MODE    [F7] ASK)
; ============================================================================

SCREEN_RAM    = $0400
COLOR_RAM     = $d800
CHAR_RAM      = $3800       ; $3800-$3BFF = mixed-case Char ROM ($00-$7F)
EQ_TILES      = $3c00       ; $3C00-$3C3F = custom 8-height equalizer bars ($80-$87)
GFX_TILES_RAM = $3c40       ; $3C40-$3FAF = 110 multicolor GFX scroller tiles ($88-$F5)
TEMP_TILES    = $3fb0       ; $3FB0-$3FEF = 4 HOT flame ($F6-$F9) + 4 COLD ice ($FA-$FD)
TILE_FLAME0   = $f6
TILE_ICE0     = $fa
TILE_LINE     = $fe         ; $3FF0: crisp horizontal divider bar
TILE_BLOCK    = $ff         ; $3FF8: solid block (cursor / countdown bar)

COL_BLACK  = 0
COL_WHITE  = 1
COL_RED    = 2
COL_CYAN   = 3
COL_PURPLE = 4
COL_GREEN  = 5
COL_BLUE   = 6
COL_YELLOW = 7
COL_ORANGE = 8
COL_LRED   = 10
COL_DGRAY  = 11
COL_MGRAY  = 12
COL_LGREEN = 13
COL_LBLUE  = 14
COL_LGRAY  = 15

CMD_SUBMIT = 0
CMD_RANDOM = 1

; ----------------------------------------------------------------------------
; ui_init: Copy mixed-case Char ROM -> $3800, build custom hacker tiles, set
;          pitch-black Hacker CRT ($D020=0, $D021=0, $D018=$1E), start Raster IRQ
; ----------------------------------------------------------------------------
ui_init:
    sei
    lda #$32                ; expose Character ROM at $D000-$DFFF
    sta $01

    ldx #0
-   lda $d800,x
    sta CHAR_RAM+$000,x
    lda $d900,x
    sta CHAR_RAM+$100,x
    lda $da00,x
    sta CHAR_RAM+$200,x
    lda $db00,x
    sta CHAR_RAM+$300,x
    inx
    bne -

    lda #$36                ; I/O + KERNAL ON, BASIC ROM banked out
    sta $01
    cli

    ; Build 8 custom vertical equalizer bar tiles ($80..$87 at $3C00..$3C3F)!
    ; Tile $80+h has bottom (h+1) rows lit with crisp 6-px bar ($7E)!
    ldx #0                  ; tile index h = 0..7
_eq_t_lp:
    txa
    asl
    asl
    asl                     ; offset = h * 8
    tay
    lda #7
    sec
    sbc #0
    sta zp_tmp0             ; current pixel row r = 0..7
    lda #7
    sec
    sbc EQ_HEIGHT_INV,x     ; first lit row = 7 - h
    sta zp_tmp1
    lda #0
    sta zp_tmp2             ; r = 0..7
_eq_r_lp:
    lda zp_tmp2
    cmp zp_tmp1
    bcc _eq_blank
    lda #$7e                ; crisp 6-px wide neon equalizer bar!
    jmp _eq_st
_eq_blank:
    lda #$00
_eq_st:
    sta EQ_TILES,y
    iny
    inc zp_tmp2
    lda zp_tmp2
    cmp #8
    bne _eq_r_lp
    inx
    cpx #8
    bne _eq_t_lp

    ; Copy custom Multicolor Demoscene GFX Scroller tiles ($88..$FB -> $3C40..$3FDF)!
    lda #<GFX_TILES_DATA
    sta zp_ptr0_lo
    lda #>GFX_TILES_DATA
    sta zp_ptr0_hi
    lda #<GFX_TILES_RAM
    sta zp_scr_lo
    lda #>GFX_TILES_RAM
    sta zp_scr_hi
    ldx #GFX_TILE_COUNT
_gfx_cp_tile:
    ldy #7
-   lda (zp_ptr0_lo),y
    sta (zp_scr_lo),y
    dey
    bpl -
    lda zp_ptr0_lo
    clc
    adc #8
    sta zp_ptr0_lo
    bcc +
    inc zp_ptr0_hi
+   lda zp_scr_lo
    clc
    adc #8
    sta zp_scr_lo
    bcc +
    inc zp_scr_hi
+   dex
    bne _gfx_cp_tile

    ; Copy 8 custom Hi-Res HOT Flame ($F6-$F9) & COLD Ice ($FA-$FD) animation tiles!
    ldx #63
-   lda TEMP_ANIM_TILES,x
    sta TEMP_TILES,x
    dex
    bpl -

    ; Tile $FE ($3FF0) = crisp horizontal divider bar (row 3 only)
    ldx #7
    lda #0
-   sta $3ff0,x
    dex
    bpl -
    lda #$ff
    sta $3ff3

    ; Tile $FF ($3FF8) = solid phosphor cursor/progress block
    ldx #7
    lda #$ff
-   sta $3ff8,x
    dex
    bpl -

    ; Pitch-Black Hacker CRT ($D020 = 0, $D021 = 0)!
    lda #COL_BLACK
    sta $d020
    sta $d021
    lda #$1e                ; Screen=$0400, Charset=$3800
    sta $d018
    lda #0
    sta $d015

    jsr ui_clear_all
    jsr sid_install_irq     ; installs 3-state VIC-II raster split + 4-tune SID!
    rts

EQ_HEIGHT_INV: .byte 0, 1, 2, 3, 4, 5, 6, 7

ui_clear_all:
    ldx #0
    lda #$20
-   sta SCREEN_RAM+$000,x
    sta SCREEN_RAM+$100,x
    sta SCREEN_RAM+$200,x
    sta SCREEN_RAM+$2e8,x
    inx
    bne -
    ldx #0
    lda #COL_GREEN
-   sta COLOR_RAM+$000,x
    sta COLOR_RAM+$100,x
    sta COLOR_RAM+$200,x
    sta COLOR_RAM+$2e8,x
    inx
    bne -
    rts

; ----------------------------------------------------------------------------
; ui_enter_main: Draw sleek black/green/cyan Demoscene Hacker Terminal chrome!
; ----------------------------------------------------------------------------
ui_enter_main:
    jsr ui_clear_all
    jsr sid_init_gfx_scroller   ; populate TALL 5-row (40px!) Multicolor GFX Scroller (Rows 0..4)!

    ; Rows 6 & 20: Framed Hacker Terminal horizontal borders with '+' corners!
    ldx #37
-   lda #TILE_LINE
    sta SCREEN_RAM + 6*40 + 1,x
    sta SCREEN_RAM + 20*40 + 1,x
    lda #COL_DGRAY
    sta COLOR_RAM + 6*40 + 1,x
    sta COLOR_RAM + 20*40 + 1,x
    dex
    bpl -

    ; Glowing Cyan '+' corner nodes on Rows 6 & 20!
    lda #$2b
    sta SCREEN_RAM + 6*40 + 0
    sta SCREEN_RAM + 6*40 + 39
    sta SCREEN_RAM + 20*40 + 0
    sta SCREEN_RAM + 20*40 + 39
    lda #COL_CYAN
    sta COLOR_RAM + 6*40 + 0
    sta COLOR_RAM + 6*40 + 39
    sta COLOR_RAM + 20*40 + 0
    sta COLOR_RAM + 20*40 + 39

    ; Topic frame tag embedded in Row 6 top border: "[ TOPIC:             ]"
    ldx #21
-   lda STR_TOPIC_TAG,x
    sta SCREEN_RAM + 6*40 + 2,x
    lda #COL_GREEN
    sta COLOR_RAM + 6*40 + 2,x
    dex
    bpl -

    ; Subtle Dark-Gray vertical side rails ($5D) on Rows 7..19 (cols 0 & 39)!
    ldx #7
-   lda ROW_LO,x
    sta zp_scr_lo
    sta zp_col_lo
    lda ROW_HI,x
    sta zp_scr_hi
    clc
    adc #$d4
    sta zp_col_hi
    ldy #0
    lda #$5d
    sta (zp_scr_lo),y
    lda #COL_DGRAY
    sta (zp_col_lo),y
    ldy #39
    lda #$5d
    sta (zp_scr_lo),y
    lda #COL_DGRAY
    sta (zp_col_lo),y
    inx
    cpx #20
    bne -

    ; Row 24 Hacker Function Key bar (" [F1]SID [F3]TOPICS [F5]TEMP [F7]RAND ? ")
    ldx #39
-   lda STR_FOOTER,x
    sta SCREEN_RAM + 24*40,x
    lda #COL_GREEN
    sta COLOR_RAM + 24*40,x
    dex
    bpl -

    ; Highlight [F1], [F3], [F5], [F7] brackets in bright Cyan!
    ldx #3
-   lda #COL_CYAN
    sta COLOR_RAM + 24*40 + 1,x
    sta COLOR_RAM + 24*40 + 9,x
    sta COLOR_RAM + 24*40 + 20,x
    sta COLOR_RAM + 24*40 + 29,x
    dex
    bpl -

    jsr sid_draw_box_highlights ; paint static green/cyan/white perimeter accents once!
    rts

; ----------------------------------------------------------------------------
; ui_draw_header: Update Row 5 Title + Flame/Ice + Equalizer & Row 6 [ TOPIC: ... ]
; ----------------------------------------------------------------------------
ui_draw_header:
    ldx #39
-   lda STR_STATUS_R2,x
    sta SCREEN_RAM + 5*40,x
    lda #COL_DGRAY
    sta COLOR_RAM + 5*40,x
    dex
    bpl -

    ; Highlight "C64 PROGRAMMER'S LLM" (cols 1..20) in Bright Green/Cyan!
    ldx #19
-   lda #COL_LGREEN
    sta COLOR_RAM + 5*40 + 1,x
    dex
    bpl -
    ldx #2
-   lda #COL_CYAN
    sta COLOR_RAM + 5*40 + 1,x
    dex
    bpl -

    ; Highlight "TOPIC:" (Row 6 cols 4..9) in Bright Cyan & update 11-char chapter (cols 11..21)
    ldx #5
-   lda #COL_CYAN
    sta COLOR_RAM + 6*40 + 4,x
    dex
    bpl -

    lda cur_ch
    asl
    asl
    asl
    sta zp_tmp0
    lda cur_ch
    asl
    clc
    adc cur_ch
    adc zp_tmp0
    tax
    ldy #0
-   lda CH_NAMES,x
    sta SCREEN_RAM + 6*40 + 11,y
    lda #COL_LGREEN
    sta COLOR_RAM + 6*40 + 11,y
    inx
    iny
    cpy #11
    bne -

ui_draw_temp_icon:
    ; Draw single animated Flame / Ice Crystal GFX badge on Row 5 cols 25..27 (beside equalizer!)
    lda #$1b                ; '['
    sta SCREEN_RAM + 5*40 + 25
    lda #$1d                ; ']'
    sta SCREEN_RAM + 5*40 + 27
    lda llm_sample_mode
    bne _hm_cold
    lda #COL_RED
    sta COLOR_RAM + 5*40 + 25
    sta COLOR_RAM + 5*40 + 27
    lda #TILE_FLAME0
    sta SCREEN_RAM + 5*40 + 26
    lda #COL_YELLOW
    sta COLOR_RAM + 5*40 + 26
    rts
_hm_cold:
    lda #COL_LBLUE
    sta COLOR_RAM + 5*40 + 25
    sta COLOR_RAM + 5*40 + 27
    lda #TILE_ICE0
    sta SCREEN_RAM + 5*40 + 26
    lda #COL_CYAN
    sta COLOR_RAM + 5*40 + 26
    rts

; ----------------------------------------------------------------------------
; ui_clear_terminal: Clear inner Hacker Terminal area (Rows 7..19, cols 1..38)
; ----------------------------------------------------------------------------
ui_clear_terminal:
    ldx #7
_ct_r:
    lda ROW_LO,x
    sta zp_scr_lo
    sta zp_col_lo
    lda ROW_HI,x
    sta zp_scr_hi
    clc
    adc #$d4
    sta zp_col_hi
    ldy #38
_ct_c:
    lda #$20
    sta (zp_scr_lo),y
    lda #COL_WHITE
    sta (zp_col_lo),y
    dey
    bne _ct_c
    inx
    cpx #20
    bne _ct_r
    rts

; ----------------------------------------------------------------------------
; ui_show_modal: Centered Hacker Intro Dialog inside Terminal (Rows 7..18)
; ----------------------------------------------------------------------------
ui_show_modal:
    jsr ui_clear_terminal

    ; Top & bottom cyan modal box bars on Rows 7 & 18 (cols 2..37)
    ldx #35
-   lda #TILE_LINE
    sta SCREEN_RAM + 7*40 + 2,x
    sta SCREEN_RAM + 18*40 + 2,x
    lda #COL_CYAN
    sta COLOR_RAM + 7*40 + 2,x
    sta COLOR_RAM + 18*40 + 2,x
    dex
    bpl -

    ; Draw modal lines (Rows 8..17, cols 3..36 = 34 chars wide!)
    ldx #33
-   lda STR_M_L1,x
    sta SCREEN_RAM + 8*40 + 3,x
    lda #COL_LGREEN
    sta COLOR_RAM + 8*40 + 3,x

    lda STR_M_L2,x
    sta SCREEN_RAM + 9*40 + 3,x
    lda #COL_CYAN
    sta COLOR_RAM + 9*40 + 3,x

    lda STR_M_L3,x
    sta SCREEN_RAM + 10*40 + 3,x
    lda #COL_WHITE
    sta COLOR_RAM + 10*40 + 3,x

    lda STR_M_L4,x
    sta SCREEN_RAM + 11*40 + 3,x
    lda #COL_WHITE
    sta COLOR_RAM + 11*40 + 3,x

    lda STR_M_K1,x
    sta SCREEN_RAM + 13*40 + 3,x
    lda #COL_LGRAY
    sta COLOR_RAM + 13*40 + 3,x

    lda STR_M_KT,x
    sta SCREEN_RAM + 14*40 + 3,x
    lda #COL_LGRAY
    sta COLOR_RAM + 14*40 + 3,x

    lda STR_M_K2,x
    sta SCREEN_RAM + 15*40 + 3,x
    lda #COL_LGRAY
    sta COLOR_RAM + 15*40 + 3,x

    lda STR_M_K3,x
    sta SCREEN_RAM + 16*40 + 3,x
    lda #COL_LGRAY
    sta COLOR_RAM + 16*40 + 3,x

    lda STR_M_L7,x
    sta SCREEN_RAM + 17*40 + 3,x
    lda #COL_YELLOW
    sta COLOR_RAM + 17*40 + 3,x
    dex
    bpl -

    ; Subtle dark-gray separator inside modal on Row 12 (cols 4..35)
    ldx #31
-   lda #TILE_LINE
    sta SCREEN_RAM + 12*40 + 4,x
    lda #COL_DGRAY
    sta COLOR_RAM + 12*40 + 4,x
    dex
    bpl -

    ; Highlight "F1 SID", "F3 TOPICS", "F5 TEMP", "F7 RAND ?" key labels in Bright Cyan!
    ldx #8
-   lda #COL_CYAN
    sta COLOR_RAM + 13*40 + 4,x
    sta COLOR_RAM + 14*40 + 4,x
    sta COLOR_RAM + 15*40 + 4,x
    sta COLOR_RAM + 16*40 + 4,x
    dex
    bpl -

    ; Embed real pixel-art Flame & Ice Crystal icons right inside Row 15 of the modal!
    lda #TILE_FLAME0
    sta SCREEN_RAM + 15*40 + 15
    lda #COL_ORANGE
    sta COLOR_RAM + 15*40 + 15
    ldx #5
    lda #COL_YELLOW
-   sta COLOR_RAM + 15*40 + 16,x
    dex
    bpl -

    lda #TILE_ICE0
    sta SCREEN_RAM + 15*40 + 27
    lda #COL_WHITE
    sta COLOR_RAM + 15*40 + 27
    ldx #4
    lda #COL_CYAN
-   sta COLOR_RAM + 15*40 + 28,x
    dex
    bpl -

    ; Modal side edges & '+' corners (Rows 7..18, cols 2 & 37)
    ldx #7
-   lda ROW_LO,x
    sta zp_scr_lo
    sta zp_col_lo
    lda ROW_HI,x
    sta zp_scr_hi
    clc
    adc #$d4
    sta zp_col_hi
    lda #$2b
    cpx #7
    beq _ms_l
    cpx #18
    beq _ms_l
    lda #$5d
_ms_l:
    ldy #2
    sta (zp_scr_lo),y
    lda #COL_CYAN
    sta (zp_col_lo),y
    ldy #37
    lda #$2b
    cpx #7
    beq _ms_r
    cpx #18
    beq _ms_r
    lda #$5d
_ms_r:
    sta (zp_scr_lo),y
    lda #COL_CYAN
    sta (zp_col_lo),y
    inx
    cpx #19
    bne -

    ; Clear input rows while modal is open
    ldx #39
    lda #$20
-   sta SCREEN_RAM + 21*40,x
    sta SCREEN_RAM + 22*40,x
    dex
    bpl -
    rts

; ----------------------------------------------------------------------------
; ui_show_how_can_i_help: Clear modal & print clean greeting (no example clutter!)
; ----------------------------------------------------------------------------
ui_show_how_can_i_help:
    jsr ui_clear_terminal
    ldx #35
-   lda STR_HELP_L1,x
    sta SCREEN_RAM + 10*40 + 2,x
    lda #COL_WHITE
    sta COLOR_RAM + 10*40 + 2,x

    lda STR_HELP_L2,x
    sta SCREEN_RAM + 11*40 + 2,x
    lda #COL_WHITE
    sta COLOR_RAM + 11*40 + 2,x

    lda STR_HELP_L3,x
    sta SCREEN_RAM + 14*40 + 2,x
    lda #COL_CYAN
    sta COLOR_RAM + 14*40 + 2,x

    lda STR_HELP_L4,x
    sta SCREEN_RAM + 15*40 + 2,x
    lda #COL_LGREEN
    sta COLOR_RAM + 15*40 + 2,x
    dex
    bpl -
    rts

; ----------------------------------------------------------------------------
; ui_show_topics: Display full PRG Topics Directory inside Terminal (Rows 8..18)!
; ----------------------------------------------------------------------------
ui_show_topics:
    jsr ui_clear_terminal

    ; Update Row 6 window tag to "[ TOPIC: ALL TOPICS  ]"
    ldx #10
-   lda STR_TOP_ALL,x
    sta SCREEN_RAM + 6*40 + 11,x
    lda #COL_YELLOW
    sta COLOR_RAM + 6*40 + 11,x
    dex
    bpl -

    ; Header on Row 8 + subtle divider on Row 9
    ldx #35
-   lda STR_TOP_HDR,x
    sta SCREEN_RAM + 8*40 + 2,x
    lda #COL_LGREEN
    sta COLOR_RAM + 8*40 + 2,x
    lda #TILE_LINE
    sta SCREEN_RAM + 9*40 + 2,x
    lda #COL_DGRAY
    sta COLOR_RAM + 9*40 + 2,x
    dex
    bpl -

    ; Draw 8 chapter topic rows (Rows 10..17, 36 chars each!)
    .if IS_D64_BUILD == 1
    lda topics_page
    eor #1
    sta topics_page
    beq _top_pg1
    lda #<TOP_ROWS_P2
    sta zp_ptr0_lo
    lda #>TOP_ROWS_P2
    sta zp_ptr0_hi
    jmp _top_pg_go
_top_pg1:
    lda #<TOP_ROWS_DATA
    sta zp_ptr0_lo
    lda #>TOP_ROWS_DATA
    sta zp_ptr0_hi
_top_pg_go:
    .else
    lda #<TOP_ROWS_DATA
    sta zp_ptr0_lo
    lda #>TOP_ROWS_DATA
    sta zp_ptr0_hi
    .endif
    ldx #10                 ; row 10..17
_top_r_lp:
    lda ROW_LO,x
    clc
    adc #2
    sta zp_scr_lo
    sta zp_col_lo
    lda ROW_HI,x
    adc #0
    sta zp_scr_hi
    clc
    adc #$d4
    sta zp_col_hi

    ldy #35
_top_c_lp:
    lda (zp_ptr0_lo),y
    sta (zp_scr_lo),y
    lda #COL_WHITE
    .if IS_D64_BUILD == 1
    cpy #8                  ; highlight full "A0 ARCH:", "B8 BAS2:", "BF DEMO:" in Cyan!
    .else
    cpy #6                  ; highlight category label ("ARCH :", "6510 :", etc.) in Cyan!
    .endif
    bcs _top_col_st
    lda #COL_CYAN
_top_col_st:
    sta (zp_col_lo),y
    dey
    bpl _top_c_lp

    lda zp_ptr0_lo
    clc
    adc #36
    sta zp_ptr0_lo
    bcc +
    inc zp_ptr0_hi
+   inx
    cpx #18
    bne _top_r_lp

    ; Helpful bottom note on Row 19
    ldx #35
-   lda STR_TOP_FTR,x
    sta SCREEN_RAM + 19*40 + 2,x
    lda #COL_YELLOW
    sta COLOR_RAM + 19*40 + 2,x
    dex
    bpl -
    rts

    .if IS_D64_BUILD == 1
; ----------------------------------------------------------------------------
; Double-Sided 1541 UI Helpers: Loading Bar, Side A/B Swap Prompt & In-RAM Refusal
; ----------------------------------------------------------------------------
topics_page: .byte 1        ; flips 0 (Page 1) <-> 1 (Page 2) on each F3 press!

; ui_show_loading_disk: Show " LOADING E## FROM 1541 DISK... " on Row 21
ui_show_loading_disk:
    pha
    ldx #39
-   lda STR_D64_LOAD,x
    sta SCREEN_RAM + 21*40,x
    lda #COL_YELLOW
    sta COLOR_RAM + 21*40,x
    dex
    bpl -
    pla
    cmp #10
    bcc _ld_lt10
    sec
    sbc #10
    ora #$30
    sta SCREEN_RAM + 21*40 + 11
    lda #$31
    sta SCREEN_RAM + 21*40 + 10
    rts
_ld_lt10:
    ora #$30
    sta SCREEN_RAM + 21*40 + 11
    lda #$30
    sta SCREEN_RAM + 21*40 + 10
    rts

; ui_show_disk_swap: Prompt user to flip 1541 disk (Side A <-> Side B) & wait key
ui_show_disk_swap:
    pha
    jsr ui_clear_terminal
    ldx #35
-   lda STR_SWAP_L1,x
    sta SCREEN_RAM + 10*40 + 2,x
    lda #COL_YELLOW
    sta COLOR_RAM + 10*40 + 2,x
    lda STR_SWAP_L2,x
    sta SCREEN_RAM + 12*40 + 2,x
    lda #COL_CYAN
    sta COLOR_RAM + 12*40 + 2,x
    lda STR_SWAP_L3,x
    sta SCREEN_RAM + 14*40 + 2,x
    lda #COL_LGREEN
    sta COLOR_RAM + 14*40 + 2,x
    dex
    bpl -
    ; Patch "A" ($41) vs "B" ($42) in "      INSERT DISK SIDE ? IN #8      " (col 2+23 = 25!)
    pla
    cmp #7
    bcc _sw_side_a
    lda #$42                ; 'B'
    jmp _sw_put
_sw_side_a:
    lda #$41                ; 'A'
_sw_put:
    sta SCREEN_RAM + 10*40 + 25
    jsr sfx_fkey
    ; Wait for any keypress while SID & plasma wave keep animating live!
_sw_wait:
    jsr rng_next
    jsr KERNAL_GETIN
    beq _sw_wait
    jsr sfx_enter
    rts

; ui_print_refusal: Print crisp OOD refusal immediately in RAM (0 ms, 0 disk I/O!)
ui_print_refusal:
    ldx #35
-   lda STR_REFUSAL_1,x
    sta SCREEN_RAM + 11*40 + 2,x
    lda #COL_WHITE
    sta COLOR_RAM + 11*40 + 2,x
    lda STR_REFUSAL_2,x
    sta SCREEN_RAM + 12*40 + 2,x
    lda #COL_WHITE
    sta COLOR_RAM + 12*40 + 2,x
    dex
    bpl -
    rts
    .endif

ui_show_reu_error:
    jsr ui_clear_terminal
    ldx #35
-   lda STR_REU_ERR1,x
    sta SCREEN_RAM + 10*40 + 2,x
    lda #COL_YELLOW
    sta COLOR_RAM + 10*40 + 2,x
    lda STR_REU_ERR2,x
    sta SCREEN_RAM + 12*40 + 2,x
    lda #COL_WHITE
    sta COLOR_RAM + 12*40 + 2,x
    dex
    bpl -
    rts

; ----------------------------------------------------------------------------
; ui_begin_answer: Clear terminal, echo user's question in Cyan on Row 8
;                  (wrapping indented to Row 9 if >34 chars!), draw divider,
;                  & start live countdown on Row 21!
; ----------------------------------------------------------------------------
ui_begin_answer:
    jsr ui_clear_terminal

    ; Echo user's question in Bright Cyan inside Terminal (Row 8: "> <line 1>")
    lda #$3e                ; '>'
    sta SCREEN_RAM + 8*40 + 2
    lda #COL_YELLOW
    sta COLOR_RAM + 8*40 + 2
    ldx #0
-   cpx input_len
    bcs _ba_short_div
    lda INPUT_BUF,x
    sta SCREEN_RAM + 8*40 + 4,x
    lda #COL_CYAN
    sta COLOR_RAM + 8*40 + 4,x
    inx
    cpx #34
    bne -

    ; If input_len > 34, echo continuation on Row 9 aligned at col 4 (NOT under '>'!)
    cpx input_len
    bcs _ba_short_div
    ldy #0
-   cpx input_len
    bcs _ba_long_div
    lda INPUT_BUF,x
    sta SCREEN_RAM + 9*40 + 4,y
    lda #COL_CYAN
    sta COLOR_RAM + 9*40 + 4,y
    inx
    iny
    cpy #34
    bne -

_ba_long_div:
    ; Divider on Row 10 when question wraps to 2 lines (answer still starts at Row 11!)
    ldx #35
-   lda #TILE_LINE
    sta SCREEN_RAM + 10*40 + 2,x
    lda #COL_DGRAY
    sta COLOR_RAM + 10*40 + 2,x
    dex
    bpl -
    jmp _ba_qdone

_ba_short_div:
    ; Subtle dark-gray separator on Row 9 inside terminal (cols 2..37)
    ldx #35
-   lda #TILE_LINE
    sta SCREEN_RAM + 9*40 + 2,x
    lda #COL_DGRAY
    sta COLOR_RAM + 9*40 + 2,x
    dex
    bpl -
_ba_qdone:

    ; Activate live equalizer boost & 2-second raster countdown on Row 21!
    lda #1
    sta eq_thinking
    lda #2
    sta eta_secs
    lda #45
    sta eta_subtick

    ldx #39
-   lda STR_THINKING,x
    sta SCREEN_RAM + 21*40,x
    lda #COL_CYAN
    sta COLOR_RAM + 21*40,x
    dex
    bpl -

    lda #$32
    sta SCREEN_RAM + 21*40 + 13
    lda #COL_YELLOW
    sta COLOR_RAM + 21*40 + 13
    sta COLOR_RAM + 21*40 + 14
    lda #$32
    sta SCREEN_RAM + 21*40 + 36

    lda #1
    sta eta_active

    ; Start streaming answer at Row 11, Col 2 (inside cols 2..37!)
    lda #11
    sta text_row
    lda #2
    sta text_col
    lda #1
    sta text_cap_next
    lda #0
    sta text_need_space
    sta gen_tok_count
    sta zp_alt_tok
    rts

ui_update_countdown:
    sta zp_tmp0
    clc
    adc #$30
    sta SCREEN_RAM + 21*40 + 34
    lda zp_tmp0
    asl
    asl
    sta zp_tmp1
    ldy #0
_uc_lp:
    cpy zp_tmp1
    bcs _uc_dot
    lda #TILE_BLOCK
    sta SCREEN_RAM + 21*40 + 18,y
    lda #COL_LGREEN
    sta COLOR_RAM + 21*40 + 18,y
    jmp _uc_nxt
_uc_dot:
    lda #$2e
    sta SCREEN_RAM + 21*40 + 18,y
    lda #COL_DGRAY
    sta COLOR_RAM + 21*40 + 18,y
_uc_nxt:
    iny
    cpy #8
    bne _uc_lp
    rts

ui_begin_streaming:
    lda #0
    sta eta_active
    ldx #39
-   lda STR_STREAMING,x
    sta SCREEN_RAM + 21*40,x
    lda #COL_LGREEN
    sta COLOR_RAM + 21*40,x
    dex
    bpl -
    rts

ui_show_ready:
    lda #0
    sta eta_active
    sta eq_thinking
    ldx #39
-   lda STR_READY,x
    sta SCREEN_RAM + 21*40,x
    lda #COL_GREEN
    sta COLOR_RAM + 21*40,x
    dex
    bpl -
    rts

; ----------------------------------------------------------------------------
; ui_print_token: Stream generated PRG word inside Hacker Terminal (cols 2..37)
; ----------------------------------------------------------------------------
ui_print_token:
    sta zp_cur_tok
    inc gen_tok_count

    tax
    lda DICT_PTR_LO,x
    sta zp_ptr0_lo
    lda DICT_PTR_HI,x
    sta zp_ptr0_hi

    ldy #0
    lda (zp_ptr0_lo),y
    sta zp_tmp3
    and #$1f
    bne +
    jmp _pt_done
+   sta zp_word_len

    lda zp_tmp3
    and #$80
    beq _pt_normal_space
    lda #0
    sta text_need_space
    lda text_col
    clc
    adc zp_word_len
    cmp #39
    bcc _pt_same_row
    jmp _pt_wrap

_pt_normal_space:
    lda text_col
    clc
    adc text_need_space
    adc zp_word_len
    cmp #37
    bcc _pt_same_row
_pt_wrap:
    inc text_row
    lda #2
    sta text_col
    lda #0
    sta text_need_space
_pt_same_row:
    lda text_need_space
    beq _pt_draw
    inc text_col

_pt_draw:
    ldx text_row
    cpx #20
    bcs _pt_done
    lda ROW_LO,x
    clc
    adc text_col
    sta zp_scr_lo
    sta zp_col_lo
    lda ROW_HI,x
    adc #0
    sta zp_scr_hi
    clc
    adc #$d4
    sta zp_col_hi

    ldy #1
_pt_ch:
    lda (zp_ptr0_lo),y
    cpy #1
    bne _pt_nocap
    cmp #$2e
    beq _pt_set_cap
    cmp #$21
    beq _pt_set_cap
    cmp #$3f
    beq _pt_set_cap
    ldx text_cap_next
    beq _pt_nocap
    ldx #0
    stx text_cap_next
    cmp #$01
    bcc _pt_nocap
    cmp #$1b
    bcs _pt_nocap
    ora #$40
    jmp _pt_nocap
_pt_set_cap:
    ldx #1
    stx text_cap_next
_pt_nocap:
    dey
    sta (zp_scr_lo),y
    lda #COL_WHITE
    sta (zp_col_lo),y
    iny
    iny
    dec zp_word_len
    bne _pt_ch

    dey
    tya
    clc
    adc text_col
    sta text_col

    lda zp_tmp3
    and #$40
    bne _pt_no_trail
    lda #1
    sta text_need_space
    jmp _pt_sfx
_pt_no_trail:
    lda #0
    sta text_need_space

_pt_sfx:
    jsr sfx_tok_blip
_pt_done:
    rts

; Helper: write screen char A with color Y at prompt slot X (0..68):
;   X = 0..33  -> Row 22, col 3 + X
;   X = 34..68 -> Row 23, col 3 + (X - 34)  (indented cleanly under text, NOT under '>'!)
ui_put_prompt_cell:
    cpx #34
    bcs _upc_row23
    sta SCREEN_RAM + 22*40 + 3,x
    tya
    sta COLOR_RAM + 22*40 + 3,x
    rts
_upc_row23:
    pha
    txa
    sec
    sbc #34
    tax
    pla
    sta SCREEN_RAM + 23*40 + 3,x
    tya
    sta COLOR_RAM + 23*40 + 3,x
    rts

ui_clear_prompt_rows:
    ldx #39
    lda #$20
-   sta SCREEN_RAM + 22*40,x
    sta SCREEN_RAM + 23*40,x
    lda #COL_WHITE
    sta COLOR_RAM + 22*40,x
    sta COLOR_RAM + 23*40,x
    lda #$20
    dex
    bpl -
    lda #$3e
    sta SCREEN_RAM + 22*40 + 1
    lda #COL_LGREEN
    sta COLOR_RAM + 22*40 + 1
    rts

ui_echo_input_buf:
    jsr ui_clear_prompt_rows
    ldx #0
-   cpx input_len
    bcs +
    stx zp_tmp3
    lda INPUT_BUF,x
    ldy #COL_CYAN
    jsr ui_put_prompt_cell
    ldx zp_tmp3
    inx
    bne -
+   rts

; ----------------------------------------------------------------------------
; ui_read_question: 2-Line Phosphor-Green Hacker Prompt (Rows 22-23, max 68)
;                   + Instant F1/F3/F5/F7 Hotkeys
; ----------------------------------------------------------------------------
ui_read_question:
    jsr ui_show_ready
    lda #0
    sta input_len
    jsr ui_clear_prompt_rows

_rq_loop:
    ldx input_len
    lda frame_tick
    and #$10
    bne _rq_cur_off
    lda #TILE_BLOCK
    ldy #COL_LGREEN
    jsr ui_put_prompt_cell
    jmp _rq_poll
_rq_cur_off:
    lda #$20
    ldy #COL_LGREEN
    jsr ui_put_prompt_cell

_rq_poll:
    jsr rng_next
    jsr KERNAL_GETIN
    beq _rq_loop

    cmp #$85
    bne +
    jmp _rq_f1
+   cmp #$89
    bne +
    jmp _rq_f1
+   cmp #$86
    bne +
    jmp _rq_f3
+   cmp #$8a
    bne +
    jmp _rq_f3
+   cmp #$87
    bne +
    jmp _rq_f5
+   cmp #$8b
    bne +
    jmp _rq_f5
+   cmp #$88
    bne +
    jmp _rq_f7
+   cmp #$8c
    bne +
    jmp _rq_f7
+   cmp #$0d
    bne +
    jmp _rq_enter
+   cmp #$14
    beq _rq_del

    cmp #$20
    bcc _rq_loop_j
    cmp #$40
    bcc _rq_accept
    cmp #$41
    bcc _rq_loop_j
    cmp #$5b
    bcc _rq_letter
    cmp #$c1
    bcc _rq_loop_j
    cmp #$db
    bcs _rq_loop_j
    sec
    sbc #$c0
    jmp _rq_accept
_rq_letter:
    sec
    sbc #$40

_rq_accept:
    ldx input_len
    cpx #68                 ; 2 full indented lines (34 + 34 = 68 chars max!)
    bcs _rq_loop_j
    sta INPUT_BUF,x
    ldy #COL_WHITE
    jsr ui_put_prompt_cell
    inc input_len
    jsr sfx_key_click
_rq_loop_j:
    jmp _rq_loop

_rq_del:
    ldx input_len
    beq _rq_loop_j
    lda #$20
    ldy #COL_WHITE
    jsr ui_put_prompt_cell
    dec input_len
    ldx input_len
    lda #$20
    ldy #COL_WHITE
    jsr ui_put_prompt_cell
    jsr sfx_backspace
    jmp _rq_loop

_rq_f1:
    jsr sid_toggle_mute
    jsr sfx_fkey
    jmp _rq_loop

_rq_f3:
    jsr sfx_fkey
    jsr ui_show_topics
    jmp _rq_loop

_rq_f5:
    lda llm_sample_mode
    eor #1
    sta llm_sample_mode
    jsr sfx_fkey
    jsr ui_draw_temp_icon   ; update ONLY flame/ice icon (keep F3 TOPICS & equalizer intact!)
    jmp _rq_loop

_rq_f7:
    ldx input_len
    lda #$20
    ldy #COL_WHITE
    jsr ui_put_prompt_cell
    jsr sfx_enter
    lda #CMD_RANDOM
    rts

_rq_enter:
    lda input_len
    beq _rq_loop_j
    ldx input_len
    lda #$20
    ldy #COL_WHITE
    jsr ui_put_prompt_cell
    jsr sfx_enter
    lda #CMD_SUBMIT
    rts

; ----------------------------------------------------------------------------
; Hacker UI Tables & Mixed-Case Strings
; ----------------------------------------------------------------------------
ROW_LO:
    .for r = 0, r < 25, r += 1
        .byte <(SCREEN_RAM + r * 40)
    .next
ROW_HI:
    .for r = 0, r < 25, r += 1
        .byte >(SCREEN_RAM + r * 40)
    .next

    .enc "c64mixed"
    .cdef "AZ", $41
    .cdef "az", $01
    .cdef " ?", $20
    .edef "[", $1b
    .edef "]", $1d
    .edef "_", $64

    .if IS_D64_BUILD == 1
STR_M_L2:
    .text " 16 Experts / 640 Topics (1541)   "
STR_M_L3:
    .text " Double-sided 1982 PRG & Manual   "
    .elsif IS_REU_BUILD == 1
STR_M_L2:
    .text "  16MB REU 8-Expert Neural MoE    "
STR_M_L3:
    .text " Trained on 73 topics, 8 chapters "
    .else
STR_M_L2:
    .text " 42K 1.58-Bit Neural LLM on 64KB  "
STR_M_L3:
    .text " Trained on 33 topics, 8 chapters "
    .endif

STR_STATUS_R2: .text " C64 PROGRAMMER'S LLM    [ ] [........] "
STR_TOPIC_TAG: .text "[ TOPIC:             ]"
STR_READY:     .text " ASK A QUESTION (OR F3 FOR TOPICS):     "
STR_THINKING:  .text " THINKING... 2s  [........]  (TOK 0/2)  "
STR_STREAMING: .text " STREAMING NEURAL OUTPUT...             "
STR_FOOTER:    .text " [F1]SID [F3]TOPICS [F5]TEMP [F7]RAND ? "

; 34-char centered modal lines (cols 3..36 inside cols 2..37 box!)
STR_M_L1:      .text "       C64 PROGRAMMER'S LLM       "
STR_M_L4:      .text " 6510, VIC-II, SID, BASIC & POKEs "
STR_M_K1:      .text " F1 SID   : Mute / unmute music   "
STR_M_KT:      .text " F3 TOPICS: Browse askable topics "
STR_M_K2:      .text " F5 TEMP  : *varied  /  *exact    "
STR_M_K3:      .text " F7 RAND ?: Ask a random question "
STR_M_L7:      .text "     [PRESS ANY KEY TO START]     "

; 36-char clean greeting lines (cols 2..37)
STR_HELP_L1:   .text "How can I help with the 1982 C64    "
STR_HELP_L2:   .text "Programmer's Reference Guide?       "
STR_HELP_L3:   .text "Type your question below + RETURN,  "
STR_HELP_L4:   .text "or press F3 to browse all topics.   "

; 36-char F3 Topics Directory lines
STR_TOP_ALL:   .text "ALL TOPICS "
    .if IS_D64_BUILD == 1
STR_TOP_HDR:   .text "640 TOPICS (PRESS F3 FOR PAGE 1/2): "
TOP_ROWS_DATA:
    .text "A0 ARCH: creators, specs, NTSC, bus "
    .text "A1 6510: regs, flags, ZP, $0001     "
    .text "A2 OP1 : ADC/AND/ASL/BCC/CMP/JMP/LDA"
    .text "A3 OP2 : NOP/ORA/PHA/ROL/SBC/STA/TXA"
    .text "A4 VIC : 16 colors, bitmap, $D018   "
    .text "A5 SPR : 8 MOBs, $D015, move, MUX   "
    .text "A6 SID : 3 voices, ADSR, filter, SFX"
    .text "B7 BAS1: PRINT, FOR/NEXT, POKE, LOAD"
TOP_ROWS_P2:
    .text "B8 BAS2: CHR$, MID$, RND, SIN, TI$  "
    .text "B9 KERN: CHROUT, GETIN, LOAD, PLOT  "
    .text "BA CIA : timers, TOD, keys, joystick"
    .text "BB 1541: tracks, BAM, DOS, fastload "
    .text "BC ZP  : $00-$03FF ptrs & vectors   "
    .text "BD MEM : $0400-$FFFF map & POKEs    "
    .text "BE HW  : DIN pinouts, PSU, PLA chips"
    .text "BF DEMO: scroll, raster, open border"
STR_TOP_FTR:   .text "A=Side A  B=Side B  F3=Next  F7=Rand"
STR_D64_LOAD:  .text " LOADING E00 EXPERT FROM 1541 DISK...   "
STR_SWAP_L1:   .text "      INSERT DISK SIDE ? IN #8      "
STR_SWAP_L2:   .text "   In VICE: press Option+N / Alt+N  "
STR_SWAP_L3:   .text "     Then press any key to load     "
STR_REFUSAL_1: .text "Sorry, I do not know what you mean. "
STR_REFUSAL_2: .text "Try F3 for topics or F7.            "
    .else
STR_TOP_HDR:   .text "TOPICS YOU CAN ASK ABOUT:           "
TOP_ROWS_DATA:
    .text "ARCH : creators, specs, NTSC vs PAL "
    .text "6510 : CPU, Zero Page, stack, $0001 "
    .text "VIC  : resolution, colors, 53280    "
    .text "SPR  : 8 sprites, enable, move, hit "
    .text "SID  : 3 voices, ADSR, filter, play "
    .text "BASIC: POKE/PEEK, FOR loop, LOAD    "
    .text "KERN : CHROUT, GETIN, 1541, joystick"
    .text "MEM  : memory map, POKE 646, reset  "
STR_TOP_FTR:   .text "Type any question or press F7 RAND ?"
    .endif

STR_REU_ERR1:  .text "   16MB REU IMAGE NOT DETECTED!     "
STR_REU_ERR2:  .text " RUN: x64sc -reu -reusize 16384     "

    .enc "none"

; ----------------------------------------------------------------------------
; 8 Custom Hi-Res 8x8 Animated GFX Tiles:
;   $F6-$F9 = 4-Frame Burning Flame (HOT: varied sampling)
;   $FA-$FD = 4-Frame Sparkling Ice Crystal (COLD: exact deterministic)
; ----------------------------------------------------------------------------
TEMP_ANIM_TILES:
    ; $F6: Flame frame 0 (classic licking flame)
    .byte $08, $18, $38, $7c, $7c, $6c, $7c, $38
    ; $F7: Flame frame 1 (tall peak + rising spark)
    .byte $10, $34, $3c, $7c, $76, $7e, $7c, $38
    ; $F8: Flame frame 2 (leaning left + spark right)
    .byte $24, $30, $70, $7c, $6e, $7e, $7c, $38
    ; $F9: Flame frame 3 (wide crackling tongue + hot core)
    .byte $08, $4c, $3c, $7e, $66, $7e, $7c, $38
    ; $FA: Ice crystal frame 0 (classic 8-point snowflake)
    .byte $10, $54, $38, $fe, $38, $54, $10, $00
    ; $FB: Ice crystal frame 1 (shimmering frost diamond)
    .byte $10, $38, $54, $ee, $54, $38, $10, $00
    ; $FC: Ice crystal frame 2 (sparkling star crystal)
    .byte $92, $38, $38, $ee, $38, $38, $92, $00
    ; $FD: Ice crystal frame 3 (delicate ice lattice)
    .byte $10, $44, $28, $92, $28, $44, $10, $00
