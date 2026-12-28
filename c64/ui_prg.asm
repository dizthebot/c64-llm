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
TEMP_TILES    = $3fb0       ; $3FB0-$3FBF = custom 8x8 Music Note ON ($F6) & Slashed OFF ($F7)
TILE_NOTE_ON  = $f6
TILE_NOTE_OFF = $f7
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

    ; Copy custom 8x8 Music Note ON ($F6) & Slashed OFF ($F7) tiles!
    ldx #15
-   lda NOTE_ICON_TILES,x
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
    sta hist_count
    sta hist_head
    sta hist_nav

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

    ; Row 24 Hacker Function Key bar ("   [F1]MUSIC   [F3]TOPICS   [F7]RAND ?  ")
    ldx #39
-   lda STR_FOOTER,x
    sta SCREEN_RAM + 24*40,x
    lda #COL_GREEN
    sta COLOR_RAM + 24*40,x
    dex
    bpl -

    ; Highlight [F1], [F3], [F7] brackets in bright Cyan!
    ldx #3
-   lda #COL_CYAN
    sta COLOR_RAM + 24*40 + 3,x
    sta COLOR_RAM + 24*40 + 15,x
    sta COLOR_RAM + 24*40 + 28,x
    dex
    bpl -

    jsr sid_draw_box_highlights ; paint static green/cyan/white perimeter accents once!
    rts

; ----------------------------------------------------------------------------
; ui_draw_header: Update Row 5 Title + Equalizer & Row 6 [ TOPIC: ... ]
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
    ; Highlight "v<APP_VERSION>" (cols 22..22+len) in subtle Light Gray
    ldx #len(APP_VERSION)
-   lda #COL_LGRAY
    sta COLOR_RAM + 5*40 + 22,x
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
    rts

intro_shown: .byte 0

; ----------------------------------------------------------------------------
; ui_clear_terminal: Clear inner Hacker Terminal area (Rows 7..19, cols 1..38)
; ----------------------------------------------------------------------------
ui_clear_terminal:
    lda #0
    sta intro_shown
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
; ----------------------------------------------------------------------------
; ui_show_welcome: Show info directly inside the terminal box on launch
;                  (disappears cleanly as soon as the user starts typing!)
; ----------------------------------------------------------------------------
ui_show_welcome:
    jsr ui_clear_terminal
    lda #1
    sta intro_shown

    ; Draw welcome lines centered inside Terminal (Rows 8..17, cols 3..36 = 34 chars!)
    ldx #33
-   lda STR_M_L1,x
    sta SCREEN_RAM + 8*40 + 3,x
    lda #COL_CYAN
    sta COLOR_RAM + 8*40 + 3,x

    lda STR_M_L2,x
    sta SCREEN_RAM + 9*40 + 3,x
    lda #COL_WHITE
    sta COLOR_RAM + 9*40 + 3,x

    lda STR_M_L3,x
    sta SCREEN_RAM + 10*40 + 3,x
    lda #COL_WHITE
    sta COLOR_RAM + 10*40 + 3,x

    lda STR_M_L4,x
    sta SCREEN_RAM + 11*40 + 3,x
    lda #COL_LGRAY
    sta COLOR_RAM + 11*40 + 3,x

    lda STR_M_K1,x
    sta SCREEN_RAM + 15*40 + 3,x
    lda #COL_LGRAY
    sta COLOR_RAM + 15*40 + 3,x

    lda STR_M_KT,x
    sta SCREEN_RAM + 16*40 + 3,x
    lda #COL_LGRAY
    sta COLOR_RAM + 16*40 + 3,x

    lda STR_M_K3,x
    sta SCREEN_RAM + 17*40 + 3,x
    lda #COL_LGRAY
    sta COLOR_RAM + 17*40 + 3,x
    dex
    bpl -

    ; Subtle dark-gray separator on Row 13 (cols 4..35)
    ldx #31
-   lda #TILE_LINE
    sta SCREEN_RAM + 13*40 + 4,x
    lda #COL_DGRAY
    sta COLOR_RAM + 13*40 + 4,x
    dex
    bpl -

    ; Highlight "F1 SID", "F3 TOPICS", "F7 RAND ?" key labels in Bright Cyan!
    ldx #8
-   lda #COL_CYAN
    sta COLOR_RAM + 15*40 + 4,x
    sta COLOR_RAM + 16*40 + 4,x
    sta COLOR_RAM + 17*40 + 4,x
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

unk_word_start: .byte 0
unk_word_len:   .byte 0

; tk_record_unk: Save start/length of FIRST unknown word in INPUT_BUF for refusal UI
tk_record_unk:
    lda unk_word_len
    bne +
    lda zp_word_start
    sta unk_word_start
    lda zp_word_len
    sta unk_word_len
+   rts

; ui_print_refusal: Print specific unknown word (or general refusal) in RAM (0 ms!)
ui_print_refusal:
    ldx #35
-   lda STR_REFUSAL_2,x
    sta SCREEN_RAM + 12*40 + 2,x
    lda #COL_LGRAY
    sta COLOR_RAM + 12*40 + 2,x
    dex
    bpl -

    lda unk_word_len
    bne _ref_unk_word

    ; All words recognized, but neural router wasn't sure about the topic
    ldx #35
-   lda STR_REFUSAL_1,x
    sta SCREEN_RAM + 11*40 + 2,x
    lda #COL_WHITE
    sta COLOR_RAM + 11*40 + 2,x
    dex
    bpl -
    rts

_ref_unk_word:
    ; Print: Unknown word: "<word>".  (with <word> in Bright Yellow, capped at 19 chars!)
    ldx #14
-   lda STR_REFUSAL_UNK,x
    sta SCREEN_RAM + 11*40 + 2,x
    lda #COL_WHITE
    sta COLOR_RAM + 11*40 + 2,x
    dex
    bpl -

    lda unk_word_len
    cmp #19
    bcc +
    lda #19
+   sta zp_tmp0             ; capped word length (1..19)
    ldx unk_word_start
    ldy #0
_ref_cp:
    lda INPUT_BUF,x
    sta SCREEN_RAM + 11*40 + 17,y
    lda #COL_YELLOW
    sta COLOR_RAM + 11*40 + 17,y
    inx
    iny
    cpy zp_tmp0
    bcc _ref_cp

    lda #$22                ; '"'
    sta SCREEN_RAM + 11*40 + 17,y
    lda #COL_WHITE
    sta COLOR_RAM + 11*40 + 17,y
    iny
    lda #$2e                ; '.'
    sta SCREEN_RAM + 11*40 + 17,y
    lda #COL_WHITE
    sta COLOR_RAM + 11*40 + 17,y
    rts
    .endif

    .if IS_REU_BUILD == 1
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
    .endif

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

    ; Activate 2-second raster countdown on Row 21!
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

    ; Clear bottom prompt box as soon as question is echoed inside terminal!
    jsr ui_clear_prompt_rows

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

; ----------------------------------------------------------------------------
; 6-Slot Command History Ring Buffer (Up/Down arrow recall, max 68 chars each)
; Stored in unused BSS gaps: $C458-$C4E7, $C558-$C5E7, $CB40-$CBD8 (0 overlap!)
; ----------------------------------------------------------------------------
HIST_MAX   = 6
HIST_LENS  = $cbd0          ; 6 bytes: saved length per slot
hist_count = $cbd6          ; 0..6
hist_head  = $cbd7          ; 0..5 (next write slot)
hist_nav   = $cbd8          ; 0 = fresh line, 1..hist_count = steps back

HIST_LO: .byte $58, $a0, $58, $a0, $40, $88
HIST_HI: .byte $c4, $c4, $c5, $c5, $cb, $cb

; Helper: set zp_ptr0 = history slot X (0..5), preserves X
ui_hist_ptr_x:
    lda HIST_LO,x
    sta zp_ptr0_lo
    lda HIST_HI,x
    sta zp_ptr0_hi
    rts

; ui_hist_push: Save current INPUT_BUF into ring buffer (skips consecutive dupes!)
ui_hist_push:
    lda input_len
    beq _hp_done
    lda hist_count
    beq _hp_store
    ; Check previous slot for consecutive duplicate
    ldx hist_head
    dex
    bpl +
    ldx #(HIST_MAX - 1)
+   lda HIST_LENS,x
    cmp input_len
    bne _hp_store
    jsr ui_hist_ptr_x
    ldy #0
-   cpy input_len
    bcs _hp_done            ; identical to last question -> don't duplicate!
    lda (zp_ptr0_lo),y
    cmp INPUT_BUF,y
    bne _hp_store
    iny
    bne -
_hp_store:
    ldx hist_head
    lda input_len
    sta HIST_LENS,x
    jsr ui_hist_ptr_x
    ldy #0
-   cpy input_len
    bcs +
    lda INPUT_BUF,y
    sta (zp_ptr0_lo),y
    iny
    bne -
+   inx
    cpx #HIST_MAX
    bcc +
    ldx #0
+   stx hist_head
    lda hist_count
    cmp #HIST_MAX
    bcs _hp_done
    inc hist_count
_hp_done:
    rts

; ui_hist_load: Recall history entry hist_nav (1..hist_count) into INPUT_BUF
ui_hist_load:
    lda hist_head
    sec
    sbc hist_nav
    bpl +
    clc
    adc #HIST_MAX
+   tax
    lda HIST_LENS,x
    sta input_len
    jsr ui_hist_ptr_x
    ldy #0
-   cpy input_len
    bcs +
    lda (zp_ptr0_lo),y
    sta INPUT_BUF,y
    iny
    bne -
+   ldy #COL_WHITE
    jmp ui_redraw_prompt

ui_echo_input_buf:
    ldy #COL_CYAN
ui_redraw_prompt:
    sty zp_tmp2
    jsr ui_clear_prompt_rows
    ldx #0
-   cpx input_len
    bcs +
    stx zp_tmp3
    lda INPUT_BUF,x
    ldy zp_tmp2
    jsr ui_put_prompt_cell
    ldx zp_tmp3
    inx
    bne -
+   rts

; ----------------------------------------------------------------------------
; ui_read_question: 2-Line Phosphor-Green Hacker Prompt (Rows 22-23, max 68)
;                   + Up/Down History Recall + Instant F1/F3/F7 Hotkeys
; ----------------------------------------------------------------------------
ui_read_question:
    jsr ui_show_ready
    lda #0
    sta input_len
    sta hist_nav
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
+   cmp #$88
    bne +
    jmp _rq_f7
+   cmp #$8c
    bne +
    jmp _rq_f7
+   cmp #$0d
    bne +
    jmp _rq_enter
+   cmp #$91                ; CRSR UP -> recall older question from history!
    beq _rq_up
    cmp #$11                ; CRSR DOWN -> recall newer question / blank prompt!
    beq _rq_down
    cmp #$03                ; ESC / RUN-STOP clears current typed question cleanly!
    bne +
    jmp _rq_esc
+   cmp #$14
    bne +
    jmp _rq_del
+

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
    pha
    lda intro_shown
    beq +
    jsr ui_clear_terminal   ; wipe welcome text cleanly on first keystroke!
+   pla
    ldx input_len
    sta INPUT_BUF,x
    ldy #COL_WHITE
    jsr ui_put_prompt_cell
    inc input_len
    jsr sfx_key_click
_rq_loop_j:
    jmp _rq_loop

_rq_up:
    lda hist_nav
    cmp hist_count
    bcs _rq_loop_j
    inc hist_nav
    jsr ui_hist_load
    jsr sfx_key_click
    jmp _rq_loop

_rq_down:
    lda hist_nav
    beq _rq_loop_j
    dec hist_nav
    beq _rq_down_clr
    jsr ui_hist_load
    jsr sfx_key_click
    jmp _rq_loop
_rq_down_clr:
    lda #0
    sta input_len
    jsr ui_clear_prompt_rows
    jsr sfx_backspace
    jmp _rq_loop

_rq_esc:
    lda #0
    sta hist_nav
    lda input_len
    beq _rq_loop_j
    lda #0
    sta input_len
    jsr ui_clear_prompt_rows
    jsr sfx_backspace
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
    bne +
    jmp _rq_loop
+   ldx input_len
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
STR_M_L1:
    .text " 16-Expert MoE / 640 C64 Topics   "
STR_M_L2:
    .text " Experts loaded from 2-sided 1541 "
STR_M_L3:
    .text " Based on 1982 PRG & User's Guide "
    .elsif IS_REU_BUILD == 1
STR_M_L1:
    .text "  16MB REU 8-Expert Neural MoE    "
STR_M_L2:
    .text " Trained on 73 topics, 8 chapters "
STR_M_L3:
    .text " Based on 1982 PRG & User's Guide "
    .else
STR_M_L1:
    .text " 42K 1.58-Bit Neural LLM on 64KB  "
STR_M_L2:
    .text " Trained on 33 topics, 8 chapters "
STR_M_L3:
    .text " Based on 1982 PRG & User's Guide "
    .endif

    .cerror len(APP_VERSION) > 7, "APP_VERSION max 7 chars (e.g. 1.99.99)!"
STR_STATUS_R2:
    .text " C64 PROGRAMMER'S LLM v", APP_VERSION
    .fill 8 - len(APP_VERSION), $20
    .text "[1.....] "
    .cerror * - STR_STATUS_R2 != 40, "STR_STATUS_R2 must be 40 chars!"
STR_TOPIC_TAG: .text "[ TOPIC:             ]"
STR_READY:     .text " ASK A QUESTION (OR F3 FOR TOPICS):     "
STR_THINKING:  .text " THINKING... 2s  [........]  (TOK 0/2)  "
STR_STREAMING: .text " STREAMING... (ESC / RUN-STOP TO STOP)  "
STR_FOOTER:    .text "   [F1]MUSIC   [F3]TOPICS   [F7]RAND ?  "

; 34-char centered welcome lines (cols 3..36 inside Terminal box!)
STR_M_L4:      .text " 6510, VIC-II, SID, BASIC & POKEs "
STR_M_K1:      .text " F1 MUSIC : Mute / unmute music   "
STR_M_KT:      .text " F3 TOPICS: Browse askable topics "
STR_M_K3:      .text " F7 RAND ?: Ask a random question "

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
STR_SWAP_L2:   .text "   In VICE: Attach Disk in Drive 8  "
STR_SWAP_L3:   .text "     Then press any key to load     "
STR_REFUSAL_1:   .text "Not sure about that C64 topic.      "
STR_REFUSAL_2:   .text "Try rephrasing, F3 topics, or F7.   "
STR_REFUSAL_UNK: .text 'Unknown word: "'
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

    .if IS_REU_BUILD == 1
STR_REU_ERR1:  .text "   16MB REU IMAGE NOT DETECTED!     "
STR_REU_ERR2:  .text " RUN: x64sc -reu -reusize 16384     "
    .endif

    .enc "none"

; ----------------------------------------------------------------------------
; 2 Custom Hi-Res 8x8 Music Note Icons (right of Equalizer on Row 5, col 38):
;   $F6 (TILE_NOTE_ON)  = Crisp beamed eighth notes (SID music ON)
;   $F7 (TILE_NOTE_OFF) = Eighth note with bold diagonal slash (SID muted)
; ----------------------------------------------------------------------------
NOTE_ICON_TILES:
    ; $F6: Beamed double eighth note (♫)
    .byte $1f, $1f, $11, $11, $33, $77, $33, $00
    ; $F7: Slashed eighth note (muted!)
    .byte $8e, $4a, $28, $10, $08, $74, $72, $01
