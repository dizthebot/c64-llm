; ============================================================================
; C64 PROGRAMMER'S LLM — Double-Sided 1541 Expert Loader & Disk-Swap Manager
;
; Loads any of the 16 Specialist BitNet Experts ("E00".."E15", ~17.2 KB each)
; directly into $5800-$9DFF from Drive 8 (1541 / 1541-II / SD2IEC / VICE)!
;   - Zero disk access if requested expert is already resident in RAM!
;   - Automatically detects Side A (E00-E06) vs Side B (E07-E15) disk swap:
;     prompts user cleanly inside the Hacker Terminal, sends "I0" after flip,
;     and resumes seamlessly while preserving SID music & plasma waves!
; ============================================================================

KERNAL_SETLFS = $ffba
KERNAL_SETNAM = $ffbd
KERNAL_OPEN   = $ffc0
KERNAL_CLOSE  = $ffc3
KERNAL_CLRCHN = $ffcc
KERNAL_LOAD   = $ffd5

loaded_expert: .byte $ff    ; $FF = none loaded yet, 0..15 = active expert in $5800
d64_device:    .byte 8      ; primary boot drive (captured from $BA, default #8)
d64_cur_dev:   .byte 8      ; active target device for current KERNAL LOAD (#8 or #9)

d64_fname:    .byte $45, $30, $30
d64_i0_cmd:   .byte $49, $30       ; "I0" (Initialize 1541 after disk flip!)
d64_want:     .byte 0

; ----------------------------------------------------------------------------
; d64_init_device: Capture boot device from $BA (default 8 if < 8)
; ----------------------------------------------------------------------------
d64_init_device:
    lda $ba
    cmp #8
    bcc +
    cmp #12
    bcs +
    sta d64_device
    rts
+   lda #8
    sta d64_device
    rts

; ----------------------------------------------------------------------------
; d64_ensure_expert: Ensure Expert A (0..15) is loaded in $5800-$9DFF!
;   In : A = desired expert ID (0..15)
;   Out: loaded_expert == A, RAM $5800-$9DFF holds that specialist expert!
; ----------------------------------------------------------------------------
d64_ensure_expert:
    cmp loaded_expert
    bne +
    rts                     ; ALREADY IN RAM -> 0 ms instant hit!
+   sta d64_want

_d64_retry:
    ; Build PETSCII filename "E00".."E15"
    lda #$45                ; 'E'
    sta d64_fname+0
    lda d64_want
    cmp #10
    bcc _d64_lt10
    sec
    sbc #10
    ora #$30
    sta d64_fname+2
    lda #$31                ; '1'
    sta d64_fname+1
    jmp _d64_show_ld
_d64_lt10:
    ora #$30
    sta d64_fname+2
    lda #$30                ; '0'
    sta d64_fname+1

_d64_show_ld:
    lda d64_want
    jsr ui_show_loading_disk

    ; Dual-drive aware universal CBM KERNAL LOAD (#8 + auto-probe #9 if present!):
    ;   Side A (E00-E06): try #8 first, then #9
    ;   Side B (E07-E15): try #9 first (zero-swap dual drive!), then #8 (single drive!)
    lda d64_device
    ldx d64_want
    cpx #7
    bcc +
    clc
    adc #1
+   sta d64_cur_dev
    jsr d64_kernal_load
    bcc _d64_loaded_ok

    ; Fallback to the alternate drive (#8 <-> #9)
    lda d64_cur_dev
    cmp d64_device
    bne _d64_fb_pri
    clc
    adc #1
    bne _d64_fb_go          ; always taken (d64_device+1 >= 9 != 0)!
_d64_fb_pri:
    lda d64_device
_d64_fb_go:
    sta d64_cur_dev
    jsr d64_kernal_load
    bcc _d64_loaded_ok

_d64_need_swap:
    ; Not found on #8 or #9 -> prompt single-drive user to flip Side A / Side B in #8!
    lda d64_want
    jsr ui_show_disk_swap   ; displays crisp modal prompt & waits for any key!
    jsr d64_send_init       ; send "I0" to refresh 1541 BAM on #8 after disk flip!
    jmp _d64_retry

_d64_loaded_ok:
    lda d64_want
    sta loaded_expert
    rts

; ----------------------------------------------------------------------------
; d64_suspend_irq / d64_resume_irq: Music-While-Loading Safe IEC I/O Wrapper!
;   Pauses only the heavy VIC raster-split wave (keeps SID volume & 60 Hz music
;   playing continuously via lightweight sid_load_irq during 1541 LOAD!)
; ----------------------------------------------------------------------------
d64_suspend_irq:
    sei
    lda #$7f
    sta $dc0d               ; keep 60 Hz CIA1 timer IRQ off (prevents +20% PAL speedup!)
    lda $dc0d
    lda #$00
    sta $d015               ; keep sprites off
    lda #$08
    sta $d016               ; crisp 40-col Hi-Res while loading
    lda #<sid_load_irq
    sta $0314
    lda #>sid_load_irq
    sta $0315               ; 1x/frame bottom-border VIC IRQ -> exact PAL/NTSC music tempo!
    lda #$1b
    sta $d011
    lda #$f8
    sta $d012               ; single lightweight raster IRQ at bottom border ($F8)
    lda #$01
    sta $d01a
    asl $d019               ; ack pending VIC IRQ
    cli
    rts

d64_resume_irq:
    sei
    lda #$00
    sta $d015               ; keep sprites off (pure expanding ribbon sine wave!)
    jsr sid_reattach_irq    ; restore 5-state copperbar raster-split + live SID IRQ!
    cli
    rts

; ----------------------------------------------------------------------------
; d64_kernal_load: Load d64_fname ("E00".."E15") to $5800 via KERNAL LOAD
;   Out: C=0 success, C=1 error (e.g., wrong disk side!)
; ----------------------------------------------------------------------------
d64_kernal_load:
    jsr d64_suspend_irq

    lda #0
    sta $90                 ; clear KERNAL ST status byte
    lda #1                  ; logical file #1
    ldx d64_cur_dev         ; target drive (#8 or #9!)
    ldy #1                  ; SA=1 -> use 2-byte PRG load header ($5800)!
    jsr KERNAL_SETLFS

    lda #3                  ; filename length = 3 ("E00".."E15")
    ldx #<d64_fname
    ldy #>d64_fname
    jsr KERNAL_SETNAM

    lda #0                  ; 0 = LOAD (not VERIFY)
    jsr KERNAL_LOAD
    php                     ; preserve Carry (error flag!)
    jsr d64_resume_irq
    plp
    rts

; ----------------------------------------------------------------------------
; d64_send_init: Send "I0" to drive command channel 15 after disk flip
; ----------------------------------------------------------------------------
d64_send_init:
    jsr d64_suspend_irq

    lda #15
    ldx d64_device
    ldy #15
    jsr KERNAL_SETLFS

    lda #2
    ldx #<d64_i0_cmd
    ldy #>d64_i0_cmd
    jsr KERNAL_SETNAM

    jsr KERNAL_OPEN
    lda #15
    jsr KERNAL_CLOSE
    jsr KERNAL_CLRCHN

    jsr d64_resume_irq
    rts
