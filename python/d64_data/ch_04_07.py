"""
C64 PROGRAMMER'S LLM — Double-Sided 1541 Edition
Chapters 4-7 (160 Topics: 40 per chapter):
  ch=4: VIC-II VIDEO & MODES
  ch=5: HARDWARE SPRITES
  ch=6: SID 6581 SOUND & MUSIC
  ch=7: BASIC V2 COMMANDS
"""

from __future__ import annotations

from typing import List

from .common import QAItem

ITEMS: List[QAItem] = [
    # =========================================================================
    # CHAPTER 4: VIC-II VIDEO & MODES (40 Topics)
    # =========================================================================
    QAItem(
        4, "VIC_OVERVIEW",
        [
            "colors", "what is vic-ii", "what is vic", "vic-ii overview", "c64 video chip",
            "what graphics chip does c64 use", "which chip draws graphics", "which chip draws sprites",
            "how many colors does c64 have", "what is 6567 6569", "vic-ii specs",
        ],
        "MOS 6567/6569 VICII at $D000 gives 16 colors, 40x25 text, 320x200 bitmap, and 8 sprites.",
    ),
    QAItem(
        4, "VIC_NTSC_PAL",
        [
            "ntsc vs pal vic-ii", "6567 vs 6569", "vic-ii raster lines ntsc pal",
            "cycles per line ntsc pal", "pal 50hz ntsc 60hz vic",
        ],
        "6567 NTSC runs 60 Hz, 263 lines, 65 cycles/line; 6569 PAL runs 50 Hz, 312 lines, 63 cycles/line.",
    ),
    QAItem(
        4, "VIC_COLORS_0_3",
        [
            "c64 color codes 0 1 2 3", "vic colors 0 to 3", "what color is 0 1 2 3",
            "black white red cyan c64", "first four c64 colors",
        ],
        "VICII colors 0 to 3: 0 black, 1 white, 2 red, 3 cyan.",
    ),
    QAItem(
        4, "VIC_COLORS_4_7",
        [
            "c64 color codes 4 5 6 7", "vic colors 4 to 7", "what color is 4 5 6 7",
            "purple green blue yellow c64", "c64 color 6 blue",
        ],
        "VICII colors 4 to 7: 4 purple, 5 green, 6 blue, 7 yellow.",
    ),
    QAItem(
        4, "VIC_COLORS_8_11",
        [
            "c64 color codes 8 9 10 11", "vic colors 8 to 11", "what color is 8 9 10 11",
            "orange brown light red dark grey c64", "c64 color 8 orange",
        ],
        "VICII colors 8 to 11: 8 orange, 9 brown, 10 light red, 11 dark grey.",
    ),
    QAItem(
        4, "VIC_COLORS_12_15",
        [
            "c64 color codes 12 13 14 15", "vic colors 12 to 15", "what color is 12 13 14 15",
            "grey light green light blue light grey", "c64 color 14 light blue",
        ],
        "VICII colors 12 to 15: 12 grey, 13 light green, 14 light blue, 15 light grey.",
    ),
    QAItem(
        4, "VIC_BORDER_D020",
        [
            "poke 53280", "what is $d020", "change border color", "c64 border register",
            "default border color", "set border color black",
        ],
        "$D020 (53280) sets border color 0 to 15; default is 14 (light blue) and POKE 53280,0 sets black.",
    ),
    QAItem(
        4, "VIC_BG_D021",
        [
            "poke 53281", "what is $d021", "change background color", "c64 background register",
            "default screen background color", "set screen color black",
        ],
        "$D021 (53281) sets background color 0 to 15; default is 6 (blue) and POKE 53281,0 sets black.",
    ),
    QAItem(
        4, "VIC_EXTRA_BG",
        [
            "what is $d022 $d023 $d024", "extra background colors vic", "poke 53282 53283 53284",
            "vic background colors 1 2 3", "ecm multicolor background registers",
        ],
        "$D022, $D023, and $D024 set background colors 1 to 3 for multicolor text and ECM.",
    ),
    QAItem(
        4, "VIC_SCREEN_RAM",
        [
            "screen", "where is screen ram", "what is $0400", "poke 1024", "screen memory address",
            "how big is screen ram", "c64 screen matrix",
        ],
        "Screen RAM is at $0400 (1024) by default, 1000 bytes for 40x25 text or bitmap cell colors.",
    ),
    QAItem(
        4, "VIC_COLOR_RAM",
        [
            "where is color ram", "what is $d800", "poke 55296", "c64 color memory",
            "color ram nybbles", "how many bytes color ram",
        ],
        "Color RAM is at $D800 (55296), 1000 4-bit nybbles for cell colors 0 to 15.",
    ),
    QAItem(
        4, "VIC_STD_TEXT",
        [
            "standard text mode", "40x25 text mode", "hires text mode c64",
            "how does c64 text mode work", "8x8 character cells",
        ],
        "40x25 text mode uses 8x8 chars with background $D021 and one Color RAM color per cell.",
    ),
    QAItem(
        4, "VIC_MC_TEXT",
        [
            "multicolor text mode", "how to enable multicolor text", "$d016 bit 4 text",
            "4x8 multicolor characters", "multicolor character colors",
        ],
        "Multicolor text ($D016 bit 4) uses 4x8 pixels for Color RAM bit 3=1 with $D021-$D023 and 0-7.",
    ),
    QAItem(
        4, "VIC_ECM_MODE",
        [
            "what is ecm mode", "extended color mode", "extended background color mode",
            "$d011 bit 6", "4 background colors text",
        ],
        "ECM ($D011 bit 6) picks 4 background colors ($D021-$D024) via screen bits 6-7 with 64 chars.",
    ),
    QAItem(
        4, "VIC_HIRES_BITMAP",
        [
            "bitmap", "320x200 hires bitmap", "enable hires bitmap mode", "$d011 bit 5",
            "how does c64 bitmap mode work", "hires bitmap colors",
        ],
        "HiRes bitmap ($D011 bit 5) is 320x200 (8000 bytes), 2 colors per 8x8 cell from Screen RAM nybbles.",
    ),
    QAItem(
        4, "VIC_MC_BITMAP",
        [
            "160x200 multicolor bitmap", "enable multicolor bitmap", "koala multicolor bitmap",
            "4 colors per cell bitmap", "multicolor bitmap colors",
        ],
        "Multicolor bitmap ($D011 bit 5, $D016 bit 4) is 160x200, 4 colors/cell from $D021, Screen RAM, Color RAM.",
    ),
    QAItem(
        4, "VIC_RESOLUTIONS",
        [
            "what resolutions", "c64 screen resolutions", "320x200 vs 160x200",
            "c64 graphics modes summary", "what video modes does c64 have",
        ],
        "VICII gives 40x25 text (320x200), 320x200 HiRes bitmap (2 colors/cell), and 160x200 multicolor (4 colors/cell).",
    ),
    QAItem(
        4, "VIC_BANKS_OVERVIEW",
        [
            "vic-ii memory banks", "how to switch vic bank", "vic-ii $dd00 16kb banks",
            "16kb vic banks", "select vic-ii bank",
        ],
        "VICII uses one 16 KB bank at a time; CIA2 $DD00 bits 0-1 (inverted) select bank 0 to 3.",
    ),
    QAItem(
        4, "VIC_BANK_0",
        [
            "vic bank 0", "default vic bank", "$0000 vic bank",
            "char rom shadow bank 0", "$dd00 bank 0",
        ],
        "Bank 0 ($0000-$3FFF, $DD00 bits 0-1=3) is default, with Char ROM shadow at $1000-$1FFF.",
    ),
    QAItem(
        4, "VIC_BANK_1",
        [
            "vic bank 1", "$4000 vic bank", "bank 1 no char rom",
            "$dd00 bank 1", "best vic bank for bitmap",
        ],
        "Bank 1 ($4000-$7FFF, $DD00 bits 0-1=2) is pure 16 KB RAM with no Char ROM shadow.",
    ),
    QAItem(
        4, "VIC_BANK_2",
        [
            "vic bank 2", "$8000 vic bank", "char rom shadow bank 2",
            "$dd00 bank 2", "$9000 char rom",
        ],
        "Bank 2 ($8000-$BFFF, $DD00 bits 0-1=1) has Char ROM shadow at $9000-$9FFF.",
    ),
    QAItem(
        4, "VIC_BANK_3",
        [
            "vic bank 3", "$c000 vic bank", "bank 3 under rom",
            "$dd00 bank 3", "vic bank 3 ram",
        ],
        "Bank 3 ($C000-$FFFF, $DD00 bits 0-1=0) is pure 16 KB RAM under IO/ROM with no Char ROM shadow.",
    ),
    QAItem(
        4, "VIC_D018_PTRS",
        [
            "what is $d018", "poke 53272", "vic memory pointers",
            "screen and charset pointer", "bitmap pointer $d018",
        ],
        "$D018 (53272) sets bank pointers: bits 4-7 Screen RAM, bits 1-3 chars, bit 3 bitmap.",
    ),
    QAItem(
        4, "VIC_CASE_SWITCH",
        [
            "poke 53272 21", "poke 53272 23", "uppercase lowercase poke",
            "switch character set basic", "c64 shift cbm charset",
        ],
        "POKE 53272,21 picks uppercase/graphics ($1000); POKE 53272,23 picks lowercase/uppercase ($1800).",
    ),
    QAItem(
        4, "VIC_CUSTOM_FONT",
        [
            "custom character set", "copy char rom to ram", "how to make custom font c64",
            "edit 8x8 characters", "char rom $d000 custom font",
        ],
        "Set $0001 bit 2=0, copy Char ROM at $D000 to RAM, edit 8x8 chars, then set $D018.",
    ),
    QAItem(
        4, "VIC_D011_CTRL1",
        [
            "what is $d011", "poke 53265", "vic control register 1",
            "$d011 bits", "vic y scroll register",
        ],
        "$D011 bits: 0-2 Y-scroll, 3 24/25 rows, 4 screen on, 5 bitmap, 6 ECM, 7 raster.",
    ),
    QAItem(
        4, "VIC_D016_CTRL2",
        [
            "what is $d016", "poke 53270", "vic control register 2",
            "$d016 bits", "vic x scroll register",
        ],
        "$D016 bits: 0-2 X-scroll (0-7), 3 38/40 cols, and 4 multicolor mode.",
    ),
    QAItem(
        4, "VIC_RASTER_D012",
        [
            "what is $d012", "poke 53266", "vic raster line register",
            "read current raster line", "set raster compare line",
        ],
        "$D012 gives raster line bits 0-7 (bit 8 in $D011 bit 7) and sets raster IRQ line on write.",
    ),
    QAItem(
        4, "VIC_IRQ_D019_D01A",
        [
            "what is $d019 $d01a", "vic irq registers", "enable raster interrupt",
            "acknowledge vic irq", "clear raster irq flag",
        ],
        "$D01A enables VICII IRQ (bit 0 raster, bits 1-2 sprites, bit 3 lightpen); write 1 to $D019 to clear.",
    ),
    QAItem(
        4, "VIC_RASTER_SPLIT",
        [
            "raster split trick", "split screen c64", "raster bars vic-ii",
            "change mode mid screen", "why use raster irq",
        ],
        "Raster IRQ sets $D020/$D021, scroll, or mode mid-frame for split screen and color bars.",
    ),
    QAItem(
        4, "VIC_BADLINES",
        [
            "what is a badline", "vic-ii badlines", "why does vic stall cpu",
            "40 cycles badline", "badline condition $d011 $d012",
        ],
        "Badlines hit every 8 lines (48 to 247, $D012 bits 0-2 match $D011 Y-scroll), stalling CPU 40-43 cycles.",
    ),
    QAItem(
        4, "VIC_CYCLE_STEAL",
        [
            "vic-ii cycle stealing", "how does vic share bus", "ba aec cycle stealing",
            "cpu cycles lost to vic", "vic dma bus sharing",
        ],
        "VICII shares RAM via PHI2 and BA/AEC, stealing 40 cycles on badlines and 2 cycles per sprite.",
    ),
    QAItem(
        4, "VIC_LIGHTPEN",
        [
            "what is $d013 $d014", "vic-ii lightpen registers", "c64 light pen",
            "lightpen x y register", "lightpen irq bit 3",
        ],
        "Lightpen latches X/2 in $D013 and Y in $D014 on trigger, setting $D019 bit 3.",
    ),
    QAItem(
        4, "VIC_SMOOTH_SCROLL",
        [
            "smooth scrolling c64", "hardware scroll $d016 $d011", "38 column scroll trick",
            "how to smooth scroll vic-ii", "fine scroll pixels",
        ],
        "Smooth scroll shifts $D016 (X) or $D011 (Y) 0-7 pixels in 38 cols / 24 rows, then shifts Screen RAM.",
    ),
    QAItem(
        4, "VIC_OPEN_BORDERS",
        [
            "open borders trick", "remove top bottom border", "open side borders vic",
            "24 row border trick", "how to open c64 borders",
        ],
        "Open top/bottom border by setting $D011 bit 3 (25 to 24 rows) at line 249, or side via $D016 bit 3.",
    ),
    QAItem(
        4, "VIC_FLD",
        [
            "what is fld", "flexible line distance", "fld vic-ii trick",
            "skip badlines $d011", "shift screen rows down fld",
        ],
        "FLD shifts $D011 Y-scroll per line to skip badlines and push screen rows down.",
    ),
    QAItem(
        4, "VIC_FLI",
        [
            "what is fli", "flexible line interpretation", "fli color mode c64",
            "8x1 attribute cells fli", "high color mode vic-ii",
        ],
        "FLI triggers badlines every line via $D011 and sets $D018 Screen RAM for 8x1 color cells.",
    ),
    QAItem(
        4, "VIC_SCREEN_VS_PETSCII",
        [
            "screen codes vs petscii", "why poke 1024 1 prints a", "screen code table",
            "petscii vs screen ram", "difference screen code petscii",
        ],
        "Screen RAM uses Screen Codes (1=A, 32=space), not PETSCII (65=A); POKE 1024,1 sets A.",
    ),
    QAItem(
        4, "VIC_BLANK_SCREEN",
        [
            "blank c64 screen", "disable screen $d011 bit 4", "speed up cpu blank screen",
            "turn off vic display", "no badlines blank screen",
        ],
        "Setting $D011 bit 4=0 blanks screen to border color, skipping badlines for 7% faster CPU.",
    ),
    QAItem(
        4, "VIC_INVALID_MODES",
        [
            "invalid vic-ii modes", "ecm plus bitmap mode", "illegal black mode vic",
            "ecm and multicolor together", "black screen ecm bitmap",
        ],
        "Setting ECM ($D011 bit 6) with bitmap or multicolor gives black pixels while sprites still show.",
    ),

    # =========================================================================
    # CHAPTER 5: HARDWARE SPRITES (40 Topics)
    # =========================================================================
    QAItem(
        5, "SPR_OVERVIEW",
        [
            "sprites", "how many sprites", "how many sprites c64", "what are hardware sprites",
            "what are mobs c64", "c64 sprite overview", "8 hardware sprites",
        ],
        "VICII draws 8 hardware sprites (MOBs 0 to 7) over text or bitmap with X/Y, color, and collision.",
    ),
    QAItem(
        5, "SPR_GEOMETRY",
        [
            "sprite pixel size", "24x21 vs 12x21 sprite", "hires vs multicolor sprite size",
            "how big is a c64 sprite", "sprite resolution",
            "how many colors do sprites have", "how many colors per sprite",
        ],
        "HiRes sprites are 24x21 pixels (1 color + transparent); multicolor sprites are 12x21 (3 color + transparent).",
    ),
    QAItem(
        5, "SPR_DATA_LAYOUT",
        [
            "how many bytes per sprite", "63 bytes sprite data", "64 byte sprite alignment",
            "sprite memory layout", "3 bytes per row sprite",
        ],
        "Each sprite uses 63 bytes (3 bytes x 21 rows), aligned on 64-byte blocks (byte 63 unused).",
    ),
    QAItem(
        5, "SPR_POINTERS",
        [
            "sprite pointers $07f8", "what is 2040 2047", "where are sprite pointers",
            "sprite 0 pointer address", "screen ram sprite pointers",
        ],
        "Sprite pointers sit at the end of Screen RAM ($07F8-$07FF, 2040-2047) for sprites 0 to 7.",
    ),
    QAItem(
        5, "SPR_PTR_MATH",
        [
            "sprite pointer math", "calculate sprite pointer", "why pointer 13 is 832",
            "sprite address divided by 64", "how do sprite pointers work",
        ],
        "Sprite pointer is bank address / 64 (832 / 64 = 13).",
    ),
    QAItem(
        5, "SPR_ENABLE_D015",
        [
            "what is $d015", "poke 53269", "enable sprite register",
            "turn on sprite bitmask", "how to enable sprite", "enable sprite",
        ],
        "$D015 (53269) enables sprites 0 to 7 via bits 0 to 7 (1=on, 0=off) using bit n.",
    ),
    QAItem(
        5, "SPR_ENABLE_ALL",
        [
            "enable all 8 sprites", "poke 53269 255", "turn on all sprites",
            "disable all sprites", "poke 53269 0",
        ],
        "POKE 53269,255 ($FF to $D015) enables all 8 sprites; POKE 53269,0 turns all sprites off.",
    ),
    QAItem(
        5, "SPR_XY_REGS",
        [
            "how to move sprite", "sprite x y registers", "move sprite position",
            "what is $d000 $d00f", "poke 53248 53249",
            "sprite position addresses", "53248 to 53263", "set sprite x y",
        ],
        "$D000-$D00F (53248+) hold sprite X/Y pairs: sprite n uses X at $D000+2n and Y at $D001+2n.",
    ),
    QAItem(
        5, "SPR_X_MSB",
        [
            "what is $d010", "poke 53264", "sprite x msb",
            "sprite x past 255", "move sprite beyond 255",
        ],
        "$D010 (53264) holds X bit 8 (MSB) for sprites 0 to 7, for X from 0 to 511.",
    ),
    QAItem(
        5, "SPR_X_BOUNDS",
        [
            "visible sprite x range", "sprite left right edge x", "sprite x 24 to 343",
            "sprite screen x coordinates", "where does sprite appear x",
        ],
        "Visible screen X is 24 (left) to 343 (right); a 24px sprite fits onscreen at X 24 to 320.",
    ),
    QAItem(
        5, "SPR_Y_BOUNDS",
        [
            "visible sprite y range", "sprite top bottom edge y", "sprite y 50 to 249",
            "sprite screen y coordinates", "where does sprite appear y",
        ],
        "Visible screen Y is 50 (top) to 249 (bottom); a 21px sprite fits onscreen at Y 50 to 229.",
    ),
    QAItem(
        5, "SPR_EXPAND_Y",
        [
            "what is $d017", "poke 53271", "sprite y expand",
            "double height sprite", "42 pixels tall sprite", "expand sprite height",
        ],
        "$D017 (53271) bits 0 to 7 double sprite height from 21 to 42 pixels using the same 63 bytes.",
    ),
    QAItem(
        5, "SPR_EXPAND_X",
        [
            "what is $d01d", "poke 53277", "sprite x expand",
            "double width sprite", "48 pixels wide sprite", "expand sprite width",
        ],
        "$D01D (53277) bits 0 to 7 double sprite width from 24 to 48 pixels (48x42 with $D017).",
    ),
    QAItem(
        5, "SPR_MC_ENABLE",
        [
            "what is $d01c", "poke 53276", "enable multicolor sprite",
            "sprite multicolor mode register", "turn on multicolor sprite",
        ],
        "$D01C (53276) bits 0 to 7 set each sprite to HiRes (0) or multicolor (1).",
    ),
    QAItem(
        5, "SPR_MC_SHARED",
        [
            "what is $d025 $d026", "poke 53285 53286", "shared sprite multicolor",
            "sprite multicolor 1 and 2", "extra sprite colors",
        ],
        "$D025 (53285) and $D026 (53286) set shared multicolor 1 and 2 for all multicolor sprites.",
    ),
    QAItem(
        5, "SPR_INDIV_COLORS",
        [
            "sprite color registers", "what is $d027 $d02e", "poke 53287",
            "change sprite color", "sprite color", "53287 to 53294",
        ],
        "$D027-$D02E (53287+) set sprite color 0 to 15 for sprites 0 to 7.",
    ),
    QAItem(
        5, "SPR_MC_BITPAIRS",
        [
            "multicolor sprite bit pairs", "sprite 00 01 10 11 colors", "multicolor sprite pixels",
            "how multicolor sprite colors work", "2 bits per pixel sprite",
        ],
        "Multicolor bit pairs: 00 transparent, 01 $D025, 10 sprite color $D027+n, 11 $D026.",
    ),
    QAItem(
        5, "SPR_BG_PRIORITY",
        [
            "what is $d01b", "poke 53275", "sprite background priority",
            "put sprite behind text", "sprite behind background",
        ],
        "$D01B (53275) sets sprite-background priority: 0 in front of text/bitmap, 1 behind foreground.",
    ),
    QAItem(
        5, "SPR_SPR_PRIORITY",
        [
            "sprite to sprite priority", "which sprite is in front", "sprite 0 over sprite 7",
            "hardware sprite layer order", "change sprite z order",
        ],
        "Sprite-to-sprite priority is fixed: sprite 0 is in front of 1, to sprite 7 in back.",
    ),
    QAItem(
        5, "SPR_COLL_SPR",
        [
            "sprite collision", "what is $d01e", "poke 53278", "peek 53278",
            "sprite to sprite collision", "detect sprite hit",
        ],
        "$D01E (53278) latches bits for sprite-sprite collision; reading $D01E clears all bits to 0.",
    ),
    QAItem(
        5, "SPR_COLL_BG",
        [
            "sprite background collision", "what is $d01f", "peek 53279",
            "detect sprite hitting background", "sprite wall collision",
        ],
        "$D01F (53279) latches bits for sprite-background collision; reading $D01F clears all bits to 0.",
    ),
    QAItem(
        5, "SPR_COLL_IRQ",
        [
            "sprite collision irq", "vic collision interrupt", "$d01a sprite collision",
            "trigger irq on sprite hit", "acknowledge collision irq",
        ],
        "$D01A bit 2 enables sprite-sprite IRQ and bit 1 sprite-background IRQ; write $D019 to clear.",
    ),
    QAItem(
        5, "SPR_COLL_MC_RULE",
        [
            "multicolor background collision", "which multicolor pixels collide",
            "sprite collision bit pair 01", "multicolor text sprite hit",
            "multicolor collision rule",
        ],
        "In multicolor screen, bit pairs 01 skip collision; 10 and 11 set $D01F.",
    ),
    QAItem(
        5, "SPR_BALLOON_RECIPE",
        [
            "basic balloon sprite", "sprite 0 at 832", "poke 2040 13",
            "how to draw sprite in basic", "c64 manual balloon sprite",
        ],
        "Put 63 bytes at 832 ($0340), POKE 2040,13, X/Y 53248/53249, color 53287, POKE 53269,1.",
    ),
    QAItem(
        5, "SPR_MOVE_0",
        [
            "how to move sprite 0", "move sprite in basic", "set sprite 0 x y",
            "sprite 0 position poke", "move sprite across screen",
        ],
        "Move sprite 0 with POKE 53248,X AND 255, POKE 53249,Y, and bit 0 of $D010 over 255.",
    ),
    QAItem(
        5, "SPR_MOVE_RIGHT",
        [
            "cross x 255 sprite", "set $d010 bit", "move sprite right side screen",
            "sprite x coordinate formula", "sprite msb math",
        ],
        "For X over 255, set bit n in $D010 (53264) and write X-256 to $D000+2n.",
    ),
    QAItem(
        5, "SPR_ANIMATE",
        [
            "how to animate sprites", "sprite animation pointer flip", "flip sprite frames",
            "fast sprite animation c64", "change sprite shape",
        ],
        "Animate a sprite: set pointer $07F8+n (2040+n) to the next 64-byte frame.",
    ),
    QAItem(
        5, "SPR_DMA_COST",
        [
            "sprite dma cycles", "how many cycles do sprites steal", "sprite cpu slowdown",
            "sprite cycle cost per line", "vic sprite dma",
        ],
        "Each active sprite steals 2 CPU cycles per raster line via DMA (16 cycles for all 8).",
    ),
    QAItem(
        5, "SPR_MULTIPLEX",
        [
            "what is sprite multiplexing", "more than 8 sprites c64", "sprite multiplexer",
            "how to show 24 sprites", "reuse hardware sprites raster",
        ],
        "Sprite multiplexer uses raster IRQ to move finished hardware sprites lower and draw 24 to 64+ sprites.",
    ),
    QAItem(
        5, "SPR_SORT_Y",
        [
            "sort sprites by y", "multiplexer y sorting", "why sort sprites in multiplexer",
            "bubble sort sprites y", "sprite multiplexer algorithm",
        ],
        "A multiplexer sorts sprites by Y each frame; raster IRQ reuses free hardware slots in order.",
    ),
    QAItem(
        5, "SPR_MUX_LIMIT",
        [
            "max sprites per scanline", "8 sprites per line limit", "sprite flicker multiplexer",
            "9 sprites on one line", "horizontal sprite limit", "how many sprites per line",
        ],
        "VICII draws at most 8 sprites on a raster line; a 9th sprite on the line flickers.",
    ),
    QAItem(
        5, "SPR_OVERLAY_LAYER",
        [
            "layer hires over multicolor sprite", "sprite overlay outline", "4 color sprite trick",
            "combine two sprites", "hires outline multicolor sprite",
        ],
        "Layer a HiRes sprite (lower bit) over a multicolor sprite at the same X/Y for outlines.",
    ),
    QAItem(
        5, "SPR_CUSTOM_BANK",
        [
            "sprites in custom vic bank", "sprite pointers bank 1 2 3", "relocate sprites to $4000 $c000",
            "custom vic bank sprite pointers", "vic bank sprite data",
        ],
        "Sprites must sit in the active 16 KB VICII bank; pointers sit at Screen RAM + $03F8.",
    ),
    QAItem(
        5, "SPR_HIDE_METHOD",
        [
            "hide sprite offscreen vs $d015", "best way to hide sprite", "turn off single sprite",
            "park sprite y 255", "disable sprite dma", "hide sprite", "disable sprite",
        ],
        "Clear bit n in $D015 to disable a sprite, or set Y=255 (offscreen) to skip DMA and collision.",
    ),
    QAItem(
        5, "SPR_TAPE_BUFFER",
        [
            "cassette buffer sprites", "832 to 1023 sprites", "pointers 13 14 15",
            "safe ram for basic sprites", "where to put sprites in basic",
        ],
        "Tape buffer $0340-$03FF (832 to 1023, pointers 13 to 15) holds 3 sprites in BASIC.",
    ),
    QAItem(
        5, "SPR_FREE_RAM",
        [
            "store multiple sprite frames", "ram at $c000 for sprites", "12288 sprite ram",
            "where to store game sprites", "64 byte sprite blocks",
        ],
        "RAM at $2000-$3FFF (Bank 0) or $C000-$CFFF (Bank 3) holds 64-byte sprite blocks.",
    ),
    QAItem(
        5, "SPR_STRETCH_TRICK",
        [
            "sprite stretching trick", "sprite crunching $d017", "tall stretched sprite",
            "raster sprite expand trick", "repeat sprite scanlines",
        ],
        "Sprite stretch toggles $D017 on timed raster line to repeat or skip rows to any height.",
    ),
    QAItem(
        5, "SPR_OPEN_BORDER",
        [
            "sprites in border", "draw sprites in open borders", "border sprites c64",
            "show sprites outside screen", "demo border sprites",
        ],
        "Sprites draw inside open top, bottom, and side border for demo logos and scrollers.",
    ),
    QAItem(
        5, "SPR_COLL_TIMING",
        [
            "when do sprite collisions register", "sprite collision frame delay",
            "transparent pixels collision", "offscreen sprite collision",
            "sprite collision timing",
        ],
        "Hardware collision sets bits for visible non-transparent sprite pixels onscreen.",
    ),
    QAItem(
        5, "SPR_BITMASK_OPS",
        [
            "toggle sprite bit in basic", "or and bitmask sprite register", "turn off sprite 0 only",
            "set bit in $d015", "clear bit in 53269",
        ],
        "In BASIC, set bit n with OR (mask) and clear with AND (255-mask) on $D015, $D017, $D01C, $D01D.",
    ),

    # =========================================================================
    # CHAPTER 6: SID 6581 SOUND & MUSIC (40 Topics)
    # =========================================================================
    QAItem(
        6, "SID_OVERVIEW",
        [
            "sid", "sound", "voices", "$d400", "what is sid", "what is 6581", "how many channels sid",
            "how many voices sid", "sid sound chip overview", "what is $d400 54272",
            "which chip makes sound", "what audio chip does c64 use",
            "how many waveforms does sid have",
        ],
        "6581 SID by Bob Yannes at $D400 (54272) has 3 voices, 4 waves, ADSR, and analog filter.",
    ),
    QAItem(
        6, "SID_6581_VS_8580",
        [
            "8580", "6581 vs 8580", "difference between 6581 and 8580", "c64c sid 8580",
            "which sid sounds better", "8580 digi bug fix",
        ],
        "6581 (12V) has gritty filter and $D418 digis; 8580 (9V) has clean filter, 2-wave mix, low digis.",
    ),
    QAItem(
        6, "SID_VOICE_1",
        [
            "sid voice 1 registers", "what is $d400 $d406", "54272 to 54278",
            "voice 1 addresses sid", "channel 1 sid registers",
        ],
        "Voice 1 uses $D400-$D406: Freq Lo/Hi, PW Lo/Hi, Ctrl, Attack/Decay, Sustain/Release.",
    ),
    QAItem(
        6, "SID_VOICE_2",
        [
            "sid voice 2 registers", "what is $d407 $d40d", "54279 to 54285",
            "voice 2 addresses sid", "channel 2 sid registers",
        ],
        "Voice 2 uses $D407-$D40D with Voice 1 7-byte format.",
    ),
    QAItem(
        6, "SID_VOICE_3",
        [
            "sid voice 3 registers", "what is $d40e $d414", "54286 to 54292",
            "voice 3 addresses sid", "mute voice 3 sid",
        ],
        "Voice 3 uses $D40E-$D414, mute via $D418 bit 7, and feeds $D41B/$D41C.",
    ),
    QAItem(
        6, "SID_FREQ_FORMULA",
        [
            "sid frequency formula", "calculate sid note pitch", "16 bit frequency sid",
            "$d400 $d401 frequency", "how to set sid pitch",
        ],
        "16-bit freq = Hz * 16777216 / clock (NTSC 1022727, PAL 985248); write Lo and Hi.",
    ),
    QAItem(
        6, "SID_NTSC_PAL_PITCH",
        [
            "ntsc vs pal sid pitch", "sid note table ntsc pal", "why pal music sounds lower",
            "sid tuning ntsc pal", "sid clock frequency",
        ],
        "PAL clock (985248 Hz) runs slow vs NTSC (1022727 Hz); PAL uses high freq values.",
    ),
    QAItem(
        6, "SID_PULSE_WIDTH",
        [
            "sid pulse width", "what is $d402 $d403", "12 bit pulse width",
            "square wave duty cycle sid", "50 percent square wave sid",
        ],
        "12-bit PW ($D402 lo, $D403 bits 0-3) sets pulse from $000 to $800 (50%) to $FFF.",
    ),
    QAItem(
        6, "SID_PWM_SOUND",
        [
            "what is pwm on sid", "pulse width modulation sid", "sid pwm lead sound",
            "sweep pulse width", "how to make sid chorus",
        ],
        "Sweep 12-bit PW ($D402/$D403) each frame for rich PWM synth lead tones.",
    ),
    QAItem(
        6, "SID_CTRL_D404",
        [
            "what is $d404", "sid control register", "poke 54276",
            "sid waveform register bits", "$d404 bits",
        ],
        "$D404 (54276): 0 Gate, 1 Sync, 2 RingMod, 3 Test, 4 Triangle, 5 Sawtooth, 6 Pulse, 7 Noise.",
    ),
    QAItem(
        6, "SID_WAVE_TRIANGLE",
        [
            "sid triangle wave", "triangle waveform $d404", "poke 54276 17",
            "flute tone sid", "how to play triangle sid",
        ],
        "Triangle ($D404 bit 4, $11 gated) makes flute tones with low harmonics.",
    ),
    QAItem(
        6, "SID_WAVE_SAWTOOTH",
        [
            "sid sawtooth wave", "sawtooth waveform $d404", "poke 54276 33",
            "brass string tone sid", "how to play sawtooth sid",
        ],
        "Sawtooth ($D404 bit 5, $21 gated) makes synth tones rich in all harmonics.",
    ),
    QAItem(
        6, "SID_WAVE_PULSE",
        [
            "sid pulse wave", "square wave sid $d404", "poke 54276 65",
            "how to play pulse sid", "why is pulse silent",
        ],
        "Pulse ($D404 bit 6, $41 gated) makes square lead tones; set PW ($D402/$D403) to $800.",
    ),
    QAItem(
        6, "SID_WAVE_NOISE",
        [
            "sid noise wave", "noise waveform $d404", "poke 54276 129",
            "white noise sid", "sid lfsr noise",
        ],
        "Noise ($D404 bit 7, $81 gated) uses a 23-bit LFSR for drums, explosion, and SFX.",
    ),
    QAItem(
        6, "SID_WAVE_COMBINED",
        [
            "sid combined waveforms", "mix waveforms $d404", "triangle plus sawtooth sid",
            "metallic waveform sid", "value $31 $51 $61 sid",
        ],
        "Mix 2 wave bits ($31 tri+saw, $51 tri+pulse, $61 saw+pulse) for metallic synth tones.",
    ),
    QAItem(
        6, "SID_TEST_BIT",
        [
            "sid test bit", "$d404 bit 3", "reset sid oscillator",
            "unjam sid noise", "what does test bit do sid",
        ],
        "$D404 bit 3 (Test) resets and locks oscillator at 0 to sync or reset Noise.",
    ),
    QAItem(
        6, "SID_HARD_SYNC",
        [
            "sid hard sync", "sid oscillator sync", "$d404 bit 1 sync",
            "how does sid sync work", "voice 1 sync voice 3",
        ],
        "Sync ($D404 bit 1) resets oscillator by prior voice (1 by 3, 2 by 1, 3 by 2).",
    ),
    QAItem(
        6, "SID_RING_MOD",
        [
            "sid ring modulation", "what is ringmod sid", "$d404 bit 2",
            "ring mod triangle only", "bell sound sid",
        ],
        "RingMod ($D404 bit 2) multiplies Triangle (triangle only) by prior voice for metallic bell tones.",
    ),
    QAItem(
        6, "SID_ADSR_OVERVIEW",
        [
            "adsr", "what is adsr", "sid envelope generator",
            "attack decay sustain release", "how does sid adsr work",
        ],
        "Each SID voice has a hardware ADSR envelope (Attack, Decay, Sustain, Release) for note volume.",
    ),
    QAItem(
        6, "SID_ATTACK_DECAY",
        [
            "what is $d405", "poke 54277", "sid attack decay register",
            "set attack and decay sid", "attack decay timing",
        ],
        "$D405 (54277): Attack 4-7 (2 ms-8 s), Decay 0-3 (6 ms-24 s).",
    ),
    QAItem(
        6, "SID_SUSTAIN_RELEASE",
        [
            "what is $d406", "poke 54278", "sid sustain release register",
            "set sustain and release sid", "sustain level 0 to 15",
        ],
        "$D406 (54278) sets Sustain volume bits 4-7 (0 to 15) and Release bits 0-3 (6 ms to 24 s).",
    ),
    QAItem(
        6, "SID_GATE_TRIGGER",
        [
            "sid gate bit", "how to trigger note sid", "gate on gate off sid",
            "release note sid", "trigger adsr envelope",
        ],
        "Set $D404 bit 0 (Gate=1) for Attack-Decay-Sustain; clear Gate=0 (with wave bits) for Release.",
    ),
    QAItem(
        6, "SID_ADSR_BUG",
        [
            "sid adsr bug", "adsr delay bug 6581", "why hard restart sid",
            "sid note misses attack", "sid hard restart trick",
        ],
        "ADSR delay bug: hard-restart needs write 0 to $D405/$D406 and Gate=0 before a note.",
    ),
    QAItem(
        6, "SID_FILTER_OVERVIEW",
        [
            "sid filter", "what is sid analog filter", "12db octave filter sid",
            "lowpass bandpass highpass sid", "how many filters sid",
        ],
        "SID has one 12 dB analog filter with LowPass, BandPass, and HighPass mode.",
    ),
    QAItem(
        6, "SID_FILTER_CUTOFF",
        [
            "sid filter cutoff", "what is $d415 $d416", "poke 54293 54294",
            "11 bit filter cutoff", "sweep sid filter cutoff", "sid filter register",
        ],
        "11-bit filter cutoff ($D415 bits 0-2, $D416 bits 0-7) sweeps 30 Hz to 12 kHz.",
    ),
    QAItem(
        6, "SID_FILTER_RES_ROUTE",
        [
            "what is $d417", "poke 54295", "sid filter resonance",
            "route voice to sid filter", "filter routing register",
        ],
        "$D417 (54295) sets filter resonance in bits 4-7 (0 to 15) and routes voices 1-3 via bits 0-2.",
    ),
    QAItem(
        6, "SID_FILTER_MODES_VOL",
        [
            "what is $d418", "poke 54296", "sid master volume", "sid volume register",
            "sid filter mode bits", "set sid volume 15",
        ],
        "$D418 (54296) bits: 0-3 volume, 4 LowPass, 5 BandPass, 6 HighPass, 7 mute Voice 3.",
    ),
    QAItem(
        6, "SID_VOICE3_RNG",
        [
            "what is $d41b", "peek 54299", "sid random number generator",
            "voice 3 oscillator readout", "hardware rng sid",
        ],
        "$D41B reads Voice 3 oscillator bits; set Noise ($80) and high freq for hardware RNG.",
    ),
    QAItem(
        6, "SID_VOICE3_LFO",
        [
            "what is $d41c", "peek 54300", "voice 3 envelope readout",
            "sid lfo modulation", "read voice 3 adsr",
        ],
        "$D41C reads Voice 3 8-bit ADSR for LFO sweep on freq or filter cutoff.",
    ),
    QAItem(
        6, "SID_PADDLES",
        [
            "what is $d419 $d41a", "peek 54297 54298", "sid paddle registers",
            "potx poty c64", "1351 mouse registers",
        ],
        "$D419 (POTX) and $D41A (POTY): 8-bit analog paddle or 1351 mouse every 512 cycles.",
    ),
    QAItem(
        6, "SID_BASIC_NOTE",
        [
            "play a note in basic", "basic sid sound example", "simple sid poke music",
            "how to make sound in basic", "basic play note sid",
            "how to make sound", "how to play sound", "make sound c64",
        ],
        "POKE 54296,15; 54277,9; 54278,0; 54273,28; 54276,33 to play sawtooth; 54276,32 clear Gate.",
    ),
    QAItem(
        6, "SID_WHY_SILENT",
        [
            "why is sid silent", "no sound from sid", "sid not playing sound",
            "debug silent sid", "forgot volume $d418",
        ],
        "Silent SID: check $D418 volume=0, Gate=0, Sustain/Decay=0, or Pulse PW=0.",
    ),
    QAItem(
        6, "SID_SFX_LASER",
        [
            "sid laser sound effect", "how to make laser sfx", "pew laser sound c64",
            "sweep frequency laser sid", "arcade laser sfx",
        ],
        "Laser SFX uses Sawtooth ($21) or Pulse ($41) with fast Attack and down sweep on $D401.",
    ),
    QAItem(
        6, "SID_SFX_EXPLOSION",
        [
            "sid explosion sound effect", "how to make explosion sfx", "boom sfx c64",
            "noise explosion sid", "lowpass explosion sid",
        ],
        "Explosion SFX uses low-freq Noise ($81), fast Attack, slow Decay/Release ($0A), and LowPass sweep.",
    ),
    QAItem(
        6, "SID_SFX_DRUMS",
        [
            "sid drum sounds", "kick and snare drums sid", "c64 percussion sfx",
            "how to make snare kick sid", "sid synth drums",
        ],
        "Kick and snare drums switch fast from Noise ($81) to a down-sweep Triangle ($11).",
    ),
    QAItem(
        6, "SID_ARPEGGIO",
        [
            "sid arpeggio", "50hz chord arpeggio", "c64 chiptune chords",
            "how to play chords on 3 voices", "fast arpeggio sid",
        ],
        "50 Hz arpeggios play 3 note chords on one voice each frame.",
    ),
    QAItem(
        6, "SID_VIBRATO_PORTA",
        [
            "sid vibrato and portamento", "pitch bend sid", "slide notes sid",
            "how to do vibrato c64", "portamento glide sid",
        ],
        "Vibrato sweeps freq on a note each frame; portamento sweeps freq to a new note.",
    ),
    QAItem(
        6, "SID_DIGI_4BIT",
        [
            "sid digis", "4 bit $d418 samples", "how does c64 play speech",
            "sampled audio on sid", "6581 volume register digi",
        ],
        "Write 4-bit samples to $D418 volume with 6581 DC bias to play voice and drums.",
    ),
    QAItem(
        6, "SID_CLEAR_REGS",
        [
            "clear sid registers", "silence sid cleanly", "reset sid chip",
            "stop all sid sound", "poke 54272 to 54296 zero",
        ],
        "Reset SID: write 0 to all 25 write-only $D400-$D418 (54272-54296).",
    ),
    QAItem(
        6, "SID_HUBBARD_GALWAY",
        [
            "rob hubbard martin galway", "famous sid composers", "c64 music techniques",
            "hubbard sid tricks", "galway digi drums",
        ],
        "Rob Hubbard and Martin Galway: 50 Hz arpeggios, PWM lead, filter sweep, hard-restart drums, $D418 digis.",
    ),

    # =========================================================================
    # CHAPTER 7: BASIC V2 COMMANDS (40 Topics)
    # =========================================================================
    QAItem(
        7, "BAS_OVERVIEW",
        [
            "basic", "basic v2", "what is basic v2", "c64 basic overview",
            "what version of basic", "c64 basic version",
            "what basic is built into c64", "what basic comes with c64", "builtin basic c64",
            "where is basic memory", "basic memory address",
            "ready prompt basic",
        ],
        "BASIC V2 is in 8 KB ROM at $A000-$BFFF with READY. and 38911 byte free ($0801-$9FFF).",
    ),
    QAItem(
        7, "BAS_PRINT",
        [
            "print", "basic print", "print command basic", "semicolon vs comma print",
            "question mark print basic", "how to format print output",
        ],
        "PRINT (or ?) prints values; ; joins with no space, , uses 10 col tab, end ; stays on line.",
    ),
    QAItem(
        7, "BAS_LIST",
        [
            "basic list", "list command basic", "list range of lines",
            "how to list program", "stop scrolling list",
        ],
        "LIST prints lines (LIST 10-50, LIST -50, LIST 50-); CTRL slows, RUN/STOP stops.",
    ),
    QAItem(
        7, "BAS_RUN",
        [
            "run", "basic run", "run command basic", "run from line number",
            "does run clear variables", "start basic program",
        ],
        "RUN clears vars (CLR) and runs from the first line, or RUN 100 from line 100.",
    ),
    QAItem(
        7, "BAS_NEW",
        [
            "basic new", "new command basic", "erase basic program",
            "clear program memory", "how to delete basic program",
        ],
        "NEW clears the BASIC program at $0801, resets RAM ptr, and clears vars and arrays.",
    ),
    QAItem(
        7, "BAS_CLR",
        [
            "basic clr", "clr command basic", "clear variables only",
            "difference between clr and new", "reset basic variables",
        ],
        "CLR clears vars, arrays, FOR/GOSUB stack, and DATA ptr; program stays.",
    ),
    QAItem(
        7, "BAS_END_STOP_CONT",
        [
            "end vs stop basic", "cont command basic", "resume stopped program",
            "break in line basic", "how to continue basic",
        ],
        "END stops; STOP prints BREAK IN line; CONT runs after STOP or RUN/STOP.",
    ),
    QAItem(
        7, "BAS_GOTO",
        [
            "goto", "basic goto", "goto command basic", "unconditional jump basic",
            "jump to line number", "goto vs gosub",
        ],
        "GOTO line jumps to a line number without pushing return on the stack.",
    ),
    QAItem(
        7, "BAS_GOSUB_RETURN",
        [
            "basic gosub return", "gosub command basic", "subroutines in basic",
            "how does gosub work", "return statement basic",
        ],
        "GOSUB line calls code, pushing return on the stack; RETURN jumps after GOSUB.",
    ),
    QAItem(
        7, "BAS_ON_GOTO",
        [
            "on goto basic", "on gosub basic", "computed goto basic",
            "switch case in basic v2", "multiway branch basic",
        ],
        "ON N GOTO 10,20 (or ON N GOSUB) jumps to the Nth line for 1,2,... if in range.",
    ),
    QAItem(
        7, "BAS_FOR_NEXT",
        [
            "for", "for loop", "for/next", "for to step next basic",
            "how does a for loop work", "how to write loop basic", "negative step for loop",
        ],
        "FOR I=1 TO 10 STEP 2: loop to NEXT I; STEP defaults to 1 or negative.",
    ),
    QAItem(
        7, "BAS_IF_THEN",
        [
            "if then basic", "conditional branch basic", "if then goto basic",
            "how does if then work", "multiple statements after if",
        ],
        "IF X THEN runs the rest of the line when non-zero or skips the line when 0.",
    ),
    QAItem(
        7, "BAS_INPUT",
        [
            "basic input", "input command basic", "prompt user input basic",
            "input vs get basic", "question mark prompt input",
        ],
        "INPUT prints ? , waits for RETURN, and reads values into vars.",
    ),
    QAItem(
        7, "BAS_GET",
        [
            "basic get", "get a$ basic", "read single key basic",
            "non blocking key input", "wait for keypress basic",
        ],
        "GET A$ reads one key without wait (empty if none); loop IF A$=\"\" THEN.",
    ),
    QAItem(
        7, "BAS_DATA_READ",
        [
            "data read restore basic", "basic data statement", "how to use read data",
            "restore command basic", "inline tables basic",
        ],
        "DATA stores values; READ reads items in order into vars; RESTORE resets to the first DATA.",
    ),
    QAItem(
        7, "BAS_DIM",
        [
            "basic dim", "dim arrays basic", "array size basic",
            "2d array basic v2", "default array size 10",
        ],
        "DIM A(50) sets arrays from index 0 (DIM A(10) gives 11 items); max defaults to 10.",
    ),
    QAItem(
        7, "BAS_LET",
        [
            "basic let", "let command basic", "is let optional basic",
            "assign variable basic", "why omit let",
        ],
        "LET X=5 sets vars; LET is optional in BASIC V2 (X=5 runs faster, save RAM).",
    ),
    QAItem(
        7, "BAS_REM",
        [
            "basic rem", "rem comment basic", "how to add comments basic",
            "rem and colons basic", "basic remarks",
        ],
        "REM starts a comment; BASIC skips the rest of the line after REM, with :.",
    ),
    QAItem(
        7, "BAS_DEF_FN",
        [
            "def fn basic", "user defined function basic", "how to use def fn",
            "custom math function basic", "fn call basic",
        ],
        "DEF FN A(X)=X*X+1 sets a one-line function called as FN A(5).",
    ),
    QAItem(
        7, "BAS_POKE_PEEK",
        [
            "poke", "peek", "poke and peek", "what is poke", "what is peek",
            "poke syntax basic", "read write memory basic",
        ],
        "POKE addr,val writes byte 0-255 to 0-65535; PEEK(addr) reads byte at addr for IO.",
    ),
    QAItem(
        7, "BAS_SYS",
        [
            "sys", "basic sys", "sys command basic", "call machine language basic",
            "sys 49152", "return from sys rts",
        ],
        "SYS addr calls 6510 machine code at 0-65535; end code with RTS to return to BASIC.",
    ),
    QAItem(
        7, "BAS_WAIT",
        [
            "basic wait", "wait command basic", "wait addr mask inv",
            "poll hardware register wait", "wait 6502 bit basic",
        ],
        "WAIT addr,mask,inv waits for (PEEK(addr) XOR inv) AND mask non-zero (inv=0 default).",
    ),
    QAItem(
        7, "BAS_USR",
        [
            "basic usr", "usr function $0311", "what is 785 786 usr",
            "call ml with argument usr", "usr vector basic",
        ],
        "USR(X) sends X in FAC1 to machine code at $0311/$0312 (785) and returns FAC1.",
    ),
    QAItem(
        7, "BAS_LOAD",
        [
            "basic load", "load 8 vs load 8 1", "load from disk tape",
            "load dollar 8", "why use ,8,1",
        ],
        "LOAD \"NAME\",1 loads tape; ,8 loads BASIC to $0801; ,8,1 loads to file header addr.",
    ),
    QAItem(
        7, "BAS_SAVE_VERIFY",
        [
            "basic save", "basic verify", "save program to disk",
            "verify saved program", "save to tape device 1",
        ],
        "SAVE \"NAME\",8 writes BASIC RAM to disk (,1 tape); VERIFY \"NAME\",8 checks RAM to file.",
    ),
    QAItem(
        7, "BAS_OPEN_CLOSE",
        [
            "basic open close", "open file device basic", "open 1 8 15",
            "secondary address open", "close logical file basic",
        ],
        "OPEN lfn,dev,sa,\"name\" opens file 1-255 (1 tape, 4 printer, 8 disk); CLOSE lfn.",
    ),
    QAItem(
        7, "BAS_CMD",
        [
            "basic cmd", "cmd command basic", "redirect print to printer",
            "list program to printer", "cancel cmd basic",
        ],
        "CMD lfn sends PRINT and LIST to open file (printer 4); PRINT#lfn before CLOSE lfn.",
    ),
    QAItem(
        7, "BAS_FILE_IO",
        [
            "print# input# get# basic", "file io commands basic", "read disk file basic",
            "write sequential file basic", "no space print#",
        ],
        "PRINT#lfn writes, INPUT#lfn and GET#lfn read open file (no space before #, no ? for PRINT#).",
    ),
    QAItem(
        7, "BAS_TAB_SPC",
        [
            "tab and spc basic", "difference tab vs spc", "print tab basic",
            "print spc spaces basic", "column alignment print",
        ],
        "In PRINT, TAB(N) sets cursor to col N (0-255), and SPC(N) prints N space.",
    ),
    QAItem(
        7, "BAS_LINE_NUMBERS",
        [
            "basic line numbers", "max line number 63999", "line number range basic",
            "why number by 10s", "order of basic lines",
        ],
        "Line number runs 0 to 63999 in order; step 10 leaves room for new lines.",
    ),
    QAItem(
        7, "BAS_MULTISTMT",
        [
            "multi statement lines basic", "colon in basic", "multiple commands one line",
            "max basic line length", "80 chars basic line",
        ],
        ": joins commands on one line (80 chars max) to save ptr RAM and run faster.",
    ),
    QAItem(
        7, "BAS_DIRECT_PROG",
        [
            "direct vs program mode", "immediate mode basic", "what is direct mode",
            "run command without line number", "program mode basic",
        ],
        "Without a line number, commands run at once (Direct mode); a line number stores in RAM.",
    ),
    QAItem(
        7, "BAS_ABBREV",
        [
            "basic keyword abbreviations", "shifted letter basic shortcuts", "c64 basic shorthand",
            "question mark print shortcut", "abbreviate list goto poke",
        ],
        "Keywords abbreviate with shifted chars (?=PRINT, lI=LIST, gO=GOTO, pO=POKE).",
    ),
    QAItem(
        7, "BAS_TOKENS",
        [
            "basic tokenization", "basic tokens $80 $cb", "how basic stores keywords",
            "what token is print poke", "1 byte basic tokens",
        ],
        "BASIC stores keywords as 1-byte tokens $80-$CB ($80=END, $97=POKE, $99=PRINT) to save RAM.",
    ),
    QAItem(
        7, "BAS_LINE_FORMAT",
        [
            "basic line linked list", "basic memory format $0801", "how basic lines stored in ram",
            "next line pointer basic", "end of basic program 00 00",
        ],
        "Lines at $0801 form a list: 2-byte next ptr, 2-byte line number, tokens, $00; $00 $00 end.",
    ),
    QAItem(
        7, "BAS_ERR_SYNTAX",
        [
            "syntax error basic", "illegal quantity error", "common basic errors",
            "what causes syntax error", "what causes illegal quantity",
        ],
        "?SYNTAX ERROR flags bad syntax; ?ILLEGAL QUANTITY flags out-of-range values (POKE over 255).",
    ),
    QAItem(
        7, "BAS_ERR_MEM_SUB",
        [
            "out of memory error", "bad subscript error", "basic array error",
            "what causes out of memory", "what causes bad subscript",
        ],
        "?OUT OF MEMORY means RAM or stack is full; ?BAD SUBSCRIPT means arrays index over DIM.",
    ),
    QAItem(
        7, "BAS_ERR_STACK",
        [
            "next without for error", "return without gosub error", "basic loop stack error",
            "what causes next without for", "what causes return without gosub",
        ],
        "?NEXT WITHOUT FOR flags bad NEXT; ?RETURN WITHOUT GOSUB means RETURN with no GOSUB.",
    ),
    QAItem(
        7, "BAS_ERR_MATH_DATA",
        [
            "division by zero error", "out of data error", "basic math data errors",
            "what causes division by zero", "what causes out of data",
        ],
        "?DIVISION BY ZERO flags /0; ?OUT OF DATA means READ hit end of DATA with no RESTORE.",
    ),
    QAItem(
        7, "BAS_VAR_NAMES",
        [
            "basic variable names", "2 character variable names", "string dollar integer percent",
            "basic variable types", "why only first 2 letters matter",
        ],
        "BASIC reads only the first 2 chars of vars; A$ is string and A% is 16-bit int.",
    ),
]
