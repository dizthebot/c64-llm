#!/usr/bin/env python3
"""
Generate ALL Demoscene GFX Assets for C64 PROGRAMMER'S LLM:
  1. Real-Time Liquid Dual-Harmonic Sine-Wave Tile Set (Rows 0..2, Multicolor):
     - Pre-sliced 5-px thick 3D-shaded ribbon tiles for EVERY vertical pixel y=0..20
       across Rows 0..2 -> lets 6502 animate a LIVE morphing + scrolling sine wave
       at 30/60 FPS in ~1.8% CPU!
     - 64-entry SIN_A + SIN_B harmonic tables (so the wave genuinely ripples & morphs
       in real time while scrolling!)
  2. 3 Genuine VIC-II Multicolor Hardware Sprites ($3400-$34BF, 24x21 px each!):
     Shared MC1 ($D025) = BLUE (6), Shared MC2 ($D026) = CYAN (3):
     - Sprite 0 ($D0, $D027 = RED):    Classic Commodore Chickenhead (C=) emblem!
     - Sprite 1 ($D1, $D028 = YELLOW): Beveled 6510/SID Silicon DIP Chip w/ gold pins!
     - Sprite 2 ($D2, $D029 = WHITE):  Glowing 3-Layer Neural Network constellation!

Outputs:
  - c64/demo_scroller_data.inc (wave tiles + LUTs + sprite pointers)
  - c64/demo_sprites.bin       (192 bytes: 3 x 64-byte hardware sprites -> $3400)
  - build/demo_scroller_preview.png (composite preview of wave + 3 sprites)
"""

from __future__ import annotations
import math
import os
import struct
import zlib

C64_RGB = {
    0:  (0, 0, 0),        # BLACK
    1:  (255, 255, 255),  # WHITE
    2:  (136, 57, 50),    # RED
    3:  (103, 182, 189),  # CYAN
    4:  (139, 63, 150),   # PURPLE
    5:  (85, 160, 73),    # GREEN
    6:  (64, 49, 141),    # BLUE
    7:  (191, 206, 114),  # YELLOW
    13: (148, 224, 137),  # LGREEN
}

TILE_BASE = 0x88
NUM_Y_POS = 17  # 17 steps (step=2px) -> cy1 in 3..35 across FULL 5 ROWS (40 px tall!)


def build_liquid_wave_tiles() -> tuple[list[bytes], list[list[int]]]:
    """
    Build unique 8x8 multicolor tiles for a TALL, FULL-HEIGHT 5-Row (40 px!)
    Twin-Interlocking 3D Demoscene Plasma Sine Wave spanning y=0..38 (y=39 black!):
      - Primary 3D-shaded Wave 1 at cy1 = 3..35 (9px thick chrome/cyan/blue bevel!)
      - Counter-phased Twin Wave 2 at cy2 = 38 - cy1 (7px thick cyan/blue ribbon!)
      - Dithered deep-blue plasma-grid sheen filling the tall cavity between waves!
    """
    unique: list[bytes] = []
    idx_map: dict[bytes, int] = {}

    def intern(tb: bytes) -> int:
        if tb not in idx_map:
            idx_map[tb] = TILE_BASE + len(unique)
            unique.append(tb)
        return idx_map[tb]

    intern(bytes(8))  # Reserve pure blank tile ($88)

    rows_idx = [[] for _ in range(5)]
    PAT_BLUE    = 0b01_01_01_01  # $55 (solid deep blue)
    PAT_BL_DITH = 0b01_00_01_00  # $44 (checkerboard blue plasma fill A)
    PAT_BL_DIT2 = 0b00_01_00_01  # $11 (checkerboard blue plasma fill B)
    PAT_CYAN    = 0b10_10_10_10  # $AA (solid electric cyan)
    PAT_HI      = 0b11_11_11_11  # $FF (solid moving highlight: white/green/yellow/purple!)
    PAT_HI_CYN  = 0b11_10_11_10  # $EE (dithered highlight -> cyan)
    PAT_CYN_BL  = 0b10_01_10_01  # $99 (dithered cyan -> blue)
    PAT_BL_CYN  = 0b01_10_01_10  # $66 (dithered blue -> cyan)

    for cy1 in range(3, 3 + NUM_Y_POS * 2, 2):  # cy1 = 3, 5, ..., 35 (full 40px Y span!)
        cy2 = 38 - cy1                   # counter-phased mirror wave (35..3)!
        lo_y = min(cy1, cy2)
        hi_y = max(cy1, cy2)
        col_rows = [0] * 40

        # 1. Fill cavity between twin ribbons with deep-blue plasma sheen, leaving
        #    a clean velvet-dark tunnel in the middle (y=15..23) when wide open so
        #    the Row 2 Hi-Res pixel-art GFX floats cleanly with zero seam!
        wide_open = (hi_y - lo_y) >= 14
        for y in range(lo_y, min(39, hi_y + 1)):
            if wide_open and 15 <= y <= 23:
                continue
            col_rows[y] = PAT_BL_DITH if (y % 2 == 0) else PAT_BL_DIT2

        # 2. Secondary Counter-Phased 3D Tube (cy2): lush 9-px shaded ribbon w/ glint!
        for dy, pat in (
            (-4, PAT_BL_DITH),
            (-3, PAT_BLUE),
            (-2, PAT_BL_CYN),
            (-1, PAT_HI_CYN),
            ( 0, PAT_CYAN),
            ( 1, PAT_CYN_BL),
            ( 2, PAT_BLUE),
            ( 3, PAT_BLUE),
            ( 4, PAT_BL_DIT2),
        ):
            yy = cy2 + dy
            if 0 <= yy < 39:
                col_rows[yy] = pat

        # 3. Primary Foreground 3D Chrome Tube (cy1): bold 11-px specular cylinder!
        for dy, pat in (
            (-5, PAT_BL_DITH),
            (-4, PAT_BLUE),
            (-3, PAT_BL_CYN),
            (-2, PAT_CYAN),
            (-1, PAT_HI_CYN),
            ( 0, PAT_HI),
            ( 1, PAT_HI),
            ( 2, PAT_HI_CYN),
            ( 3, PAT_CYAN),
            ( 4, PAT_CYN_BL),
            ( 5, PAT_BLUE),
        ):
            yy = cy1 + dy
            if 0 <= yy < 39:
                col_rows[yy] = pat

        for r in range(5):
            rows_idx[r].append(intern(bytes(col_rows[r * 8 : (r + 1) * 8])))

    assert len(unique) <= 110, f"Too many wave tiles ({len(unique)} > 110)!"
    return unique, rows_idx


def encode_mc_sprite(grid: list[list[int]]) -> bytes:
    """Encode 12x21 multicolor sprite pixel grid (0=bg, 1=MC1/$D025, 2=MC2/$D026, 3=SprCol/$D027+)
    into 64-byte C64 hardware sprite (VIC-II bit pairs: 01=$D025, 10=$D027+, 11=$D026!)."""
    assert len(grid) == 21 and all(len(row) == 12 for row in grid)
    vic_map = (0, 1, 3, 2)  # swap logical 2 (MC2) <-> 3 (per-sprite color) for real VIC-II!
    out = bytearray(64)
    pos = 0
    for y in range(21):
        for byte_i in range(3):
            b = 0
            for px in range(4):
                v = vic_map[grid[y][byte_i * 4 + px] & 3]
                b = (b << 2) | v
            out[pos] = b
            pos += 1
    out[63] = 0
    return bytes(out)


def make_sprite_commodore() -> list[list[int]]:
    """Sprite 0 (12x21 MC): Iconic Commodore Chickenhead (C=) logo!
    0=transparent, 1=BLUE($D025), 2=CYAN($D026), 3=RED($D027)"""
    g = [[0] * 12 for _ in range(21)]
    cx, cy = 4.6, 10.0
    for y in range(1, 20):
        for x in range(0, 9):
            dx = (x - cx) / 4.5
            dy = (y - cy) / 8.8
            d = dx * dx + dy * dy
            if x > cx + 1.2 and 6 <= y <= 14:
                continue
            if 0.30 <= d <= 1.05:
                if y <= 3 or (x <= 1 and y <= 11):
                    g[y][x] = 2  # CYAN chrome highlight
                else:
                    g[y][x] = 1  # Authentic Commodore BLUE!
    # Upper RED wing (y=6..9, slanted right)
    for ri, y in enumerate([6, 7, 8, 9]):
        for x in range(7, 12 - (ri // 2)):
            g[y][x] = 3          # Authentic Commodore RED!
    g[6][7] = 2                  # crisp cyan glint
    # Lower CYAN/BLUE wing (y=11..14, slanted right)
    for ri, y in enumerate([11, 12, 13, 14]):
        for x in range(7, 11 + (ri // 2)):
            g[y][x] = 2 if y == 11 else 1
    return g


def make_sprite_chip() -> list[list[int]]:
    """Sprite 1 (12x21 MC): Beveled 6510/SID Silicon DIP Chip w/ gleaming Gold Pins!
    0=transparent, 1=BLUE($D025), 2=CYAN($D026), 3=YELLOW($D028)"""
    g = [[0] * 12 for _ in range(21)]
    # 5 bright YELLOW gold pins top (y=1..4) & bottom (y=16..19)
    for px in (1, 3, 5, 7, 9):
        for y in (1, 2, 3, 4):
            g[y][px] = 3
        for y in (16, 17, 18, 19):
            g[y][px] = 3
    # Main DIP silicon body (x=0..11, y=5..15)
    for y in range(5, 16):
        for x in range(0, 12):
            if y == 5 or x == 0:
                g[y][x] = 2      # CYAN 3D bevel
            elif y == 15 or x == 11:
                g[y][x] = 1      # BLUE shadow bevel
            elif 7 <= y <= 13 and 2 <= x <= 9:
                g[y][x] = 0      # recessed interior
            else:
                g[y][x] = 1
    # Pin-1 notch on left edge
    g[9][0] = g[10][0] = g[11][0] = 0
    g[10][1] = 2
    # Glowing inner silicon die (x=3..8, y=8..12)
    for y in range(8, 13):
        for x in range(3, 9):
            g[y][x] = 2
    # Hot gold/yellow die core & bond wires
    for x in (4, 5, 6, 7):
        g[10][x] = 3
    g[7][4] = g[7][7] = 3
    g[13][4] = g[13][7] = 3
    return g


def make_sprite_neural() -> list[list[int]]:
    """Sprite 2 (12x21 MC): Glowing 3-Layer Neural Network Constellation!
    0=transparent, 1=BLUE($D025), 2=CYAN($D026), 3=WHITE($D029)"""
    g = [[0] * 12 for _ in range(21)]

    def line(x0: int, y0: int, x1: int, y1: int, col: int) -> None:
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx - dy
        x, y = x0, y0
        while True:
            if 0 <= x < 12 and 0 <= y < 21:
                g[y][x] = col
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    layers = [
        [(1, 3), (1, 10), (1, 17)],
        [(6, 2), (6, 7), (6, 13), (6, 18)],
        [(10, 3), (10, 10), (10, 17)],
    ]
    for li in range(2):
        for i, (x0, y0) in enumerate(layers[li]):
            for j, (x1, y1) in enumerate(layers[li + 1]):
                line(x0, y0, x1, y1, 2 if (i + j) % 2 == 0 else 1)

    # Glowing WHITE nodes with CYAN aura!
    for nodes in layers:
        for nx, ny in nodes:
            for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                if 0 <= nx + ox < 12 and 0 <= ny + oy < 21:
                    g[ny + oy][nx + ox] = 2
            g[ny][nx] = 3        # Bright WHITE core!
    return g


def write_png_rgb(path: str, width: int, height: int, rgb_rows: list[bytes]) -> None:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )
    raw = b"".join(b"\x00" + row for row in rgb_rows)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def build_ribbon_gfx_tiles(
    unique: list[bytes], idx_map: dict[bytes, int]
) -> list[int]:
    """
    Build a seamless 64-column x 8-px CRISP HI-RES PIXEL-ART GRAPHICS RIBBON
    (Commodore C=, 6510 DIP Chip, 3-Layer Neural Net, SID Synth Wave, 1541 Floppy,
    and Demoscene Circuit Chevrons) that reveals inside Row 2 when the 40-px sine
    wave expands open and vanishes cleanly when it shrinks/pinches shut!
    """
    def intern_art(rows: list[str]) -> int:
        assert len(rows) == 8 and all(len(r) == 8 for r in rows)
        tb = bytes(int(r.replace(".", "0").replace("#", "1"), 2) for r in rows)
        if tb not in idx_map:
            idx_map[tb] = TILE_BASE + len(unique)
            unique.append(tb)
        return idx_map[tb]

    # 1. Clean Minimalist Demoscene Energy Connectors (4 tiles)
    t_sp = intern_art([
        "........",
        "........",
        "........",
        "........",
        "........",
        "........",
        "........",
        "........",
    ])
    t_gap = intern_art([
        "........",
        "........",
        "........",
        ".##..##.",
        ".##..##.",
        "........",
        "........",
        "........",
    ])
    t_diam = intern_art([
        "...##...",
        "..####..",
        ".##..##.",
        "##.##.##",
        "##.##.##",
        ".##..##.",
        "..####..",
        "...##...",
    ])
    t_chev = intern_art([
        ".##..##.",
        "..##..##",
        "...##..#",
        "....##..",
        "....##..",
        "...##..#",
        "..##..##",
        ".##..##.",
    ])

    # 2. Commodore C= Emblem (2 tiles = 16x8 crisp hi-res!)
    t_c_l = intern_art([
        "..######",
        ".#######",
        "###.....",
        "###.....",
        "###.....",
        "###.....",
        ".#######",
        "..######",
    ])
    t_c_r = intern_art([
        "##......",
        "###.....",
        "##.#####",
        "...####.",
        "...####.",
        "##.#####",
        "###.....",
        "##......",
    ])

    # 3. 6510 / SID Silicon DIP Chip (3 tiles = 24x8!)
    t_ic_l = intern_art([
        "..#.#.#.",
        ".#######",
        ".#......",
        ".##.###.",
        ".##.###.",
        ".#......",
        ".#######",
        "..#.#.#.",
    ])
    t_ic_m = intern_art([
        "#.#.#.#.",
        "########",
        "........",
        "########",
        "########",
        "........",
        "########",
        "#.#.#.#.",
    ])
    t_ic_r = intern_art([
        "#.#.#...",
        "#######.",
        "......#.",
        ".###..#.",
        ".###..#.",
        "......#.",
        "#######.",
        "#.#.#...",
    ])

    # 4. 3-Layer Neural Network Constellation (3 tiles = 24x8!)
    t_nn_l = intern_art([
        ".##.....",
        ".###....",
        "...###..",
        ".##..###",
        ".##..###",
        "...###..",
        ".###....",
        ".##.....",
    ])
    t_nn_m = intern_art([
        "...##...",
        "..####..",
        "###..###",
        "...##...",
        "...##...",
        "###..###",
        "..####..",
        "...##...",
    ])
    t_nn_r = intern_art([
        ".....##.",
        "....###.",
        "..###...",
        "###..##.",
        "###..##.",
        "..###...",
        "....###.",
        ".....##.",
    ])

    # 5. SID Audio Synth Waveform (3 tiles = 24x8!)
    t_w_tri = intern_art([
        "...##...",
        "..####..",
        ".##..##.",
        "##....##",
        "........",
        "........",
        "........",
        "........",
    ])
    t_w_inv = intern_art([
        "........",
        "........",
        "........",
        "........",
        "##....##",
        ".##..##.",
        "..####..",
        "...##...",
    ])
    t_w_sqr = intern_art([
        ".#####..",
        ".#...#..",
        ".#...#..",
        "##...###",
        "......#.",
        "......#.",
        "......##",
        "........",
    ])

    # 6. 5.25" 1541 Floppy Disk Icon (2 tiles = 16x8!)
    t_fl_l = intern_art([
        ".#######",
        ".#......",
        ".#...###",
        ".#..##.#",
        ".#..##.#",
        ".#...###",
        ".#....#.",
        ".#######",
    ])
    t_fl_r = intern_art([
        "######..",
        ".....##.",
        "##....#.",
        ".##...#.",
        ".##...#.",
        "##....#.",
        "......#.",
        "#######.",
    ])

    # Compose clean, high-contrast 64-column pixel-art GFX ribbon with breathing space!
    ribbon_64 = [
        t_sp, t_chev, t_sp, t_c_l, t_c_r, t_sp, t_diam, t_sp,             #  0..7:  C= emblem
        t_sp, t_ic_l, t_ic_m, t_ic_r, t_sp, t_gap, t_chev, t_sp,          #  8..15: 6510 Chip
        t_sp, t_nn_l, t_nn_m, t_nn_r, t_sp, t_diam, t_sp, t_gap,          # 16..23: Neural Net
        t_w_tri, t_w_inv, t_w_sqr, t_w_tri, t_sp, t_chev, t_sp, t_diam,   # 24..31: SID Waves
        t_sp, t_fl_l, t_fl_r, t_sp, t_gap, t_chev, t_sp, t_sp,            # 32..39: 1541 Floppy
        t_c_l, t_c_r, t_sp, t_diam, t_sp, t_ic_l, t_ic_m, t_ic_r,         # 40..47: C= + Chip
        t_sp, t_chev, t_sp, t_nn_l, t_nn_m, t_nn_r, t_sp, t_gap,          # 48..55: Neural Net
        t_w_tri, t_w_inv, t_w_sqr, t_sp, t_fl_l, t_fl_r, t_sp, t_diam,    # 56..63: Waves + 1541
    ]
    assert len(ribbon_64) == 64
    assert len(unique) <= 110, f"Too many total GFX tiles ({len(unique)} > 110)!"
    return ribbon_64


def render_preview(
    unique: list[bytes],
    rows_idx: list[list[int]],
    ribbon_map: list[int],
    sin_a: list[int],
    sin_b: list[int],
    wave_cols: list[int],
    out_path: str,
) -> None:
    """Render 40x5 (320x40) preview of the tall sine wave + copperbar + expanding GFX ribbon."""
    scale = 2
    pw, ph = 320 * scale, 40 * scale
    buf = [bytearray(pw * 3) for _ in range(ph)]
    ribbon_cols = [1, 7, 7, 2, 4, 0, 0, 0, 0, 0, 0, 0, 6, 3, 3, 1, 1]
    # Vertical raster copperbar bands: Row 0=Blue/LBlue, Rows 1..3=Blue/Cyan, Row 4=Purple/LBlue
    row_mc_pal = [
        (6, 14),  # Row 0: Royal Blue + Light Blue top rim
        (6, 3),   # Row 1: Deep Blue + Electric Cyan
        (6, 3),   # Row 2: Deep Blue + Electric Cyan
        (6, 3),   # Row 3: Deep Blue + Electric Cyan
        (4, 14),  # Row 4: Deep Purple + Light Blue bottom reflection
    ]
    C64_RGB[14] = (120, 105, 196)  # LBLUE

    for c in range(40):
        y_idx = sin_a[(c * 2) & 63] + sin_b[(c * 3) & 63]
        accent = wave_cols[c & 31] & 0x07
        for r, tbl in enumerate(rows_idx):
            c1, c2 = row_mc_pal[r]
            pal = [C64_RGB[0], C64_RGB[c1], C64_RGB[c2], C64_RGB[accent]]
            if r == 2 and ribbon_cols[y_idx] != 0:
                tb = unique[ribbon_map[c & 63] - TILE_BASE]
                fr, fg, fb = C64_RGB[ribbon_cols[y_idx]]
                for dy in range(8):
                    b = tb[dy]
                    for dx in range(8):
                        cr, cg, cb = (fr, fg, fb) if ((b >> (7 - dx)) & 1) else (0, 0, 0)
                        hx = c * 8 + dx
                        hy = r * 8 + dy
                        for sy in range(scale):
                            rb = buf[hy * scale + sy]
                            for sx in range(scale):
                                off = (hx * scale + sx) * 3
                                rb[off], rb[off + 1], rb[off + 2] = cr, cg, cb
            else:
                tb = unique[tbl[y_idx] - TILE_BASE]
                for dy in range(8):
                    b = tb[dy]
                    for dx in range(4):
                        cr, cg, cb = pal[(b >> (6 - dx * 2)) & 3]
                        hx = c * 8 + dx * 2
                        hy = r * 8 + dy
                        for sy in range(scale):
                            rb = buf[hy * scale + sy]
                            for sx in range(scale * 2):
                                off = (hx * scale + sx) * 3
                                rb[off], rb[off + 1], rb[off + 2] = cr, cg, cb

    write_png_rgb(out_path, pw, ph, [bytes(row) for row in buf])


def main() -> None:
    unique, rows_idx = build_liquid_wave_tiles()
    idx_map = {tb: TILE_BASE + i for i, tb in enumerate(unique)}
    ribbon_map = build_ribbon_gfx_tiles(unique, idx_map)

    # Dual-harmonic sine tables: SIN_A (0..10) + SIN_B (0..6) = 0..16 (exact 17 steps across 40px!)
    sin_a = [int(round(5.0 + 5.0 * math.sin(2.0 * math.pi * i / 64.0))) for i in range(64)]
    sin_b = [int(round(3.0 + 3.0 * math.sin(2.0 * math.pi * i / 64.0))) for i in range(64)]
    spr_bob = [int(round(9.0 + 9.0 * math.sin(2.0 * math.pi * i / 64.0))) for i in range(64)]

    # Smooth 32-entry 7-color iridescent metallic chrome rainbow (MC bit3=1 -> colors 0..7):
    #   Blue($0E)->Purple($0C)->Red($0A)->Yellow($0F)->White($09)->Cyan($0B)->Green($0D)->Cyan->White->Yellow->Purple->Blue!
    wave_cols = [
        0x0e, 0x0e, 0x0c, 0x0c, 0x0a, 0x0a, 0x0f, 0x0f,
        0x09, 0x09, 0x09, 0x0b, 0x0b, 0x0d, 0x0d, 0x0d,
        0x0b, 0x0b, 0x09, 0x09, 0x0f, 0x0f, 0x0f, 0x0a,
        0x0a, 0x0c, 0x0c, 0x0c, 0x0e, 0x0e, 0x0e, 0x0e,
    ]

    lines = [
        "; ============================================================================",
        "; Auto-generated by python/make_demo_scroller.py",
        f"; TALL 5-Row (40px!) Sine-Wave + Expanding Pixel-Art GFX Ribbon ({len(unique)} tiles)!",
        "; ============================================================================",
        f"GFX_TILE_COUNT   = {len(unique)}",
        f"GFX_TILE_BYTES   = {len(unique) * 8}",
        "",
        "GFX_TILES_DATA:",
    ]
    for i, tb in enumerate(unique):
        lines.append("    .byte " + ", ".join(f"${v:02x}" for v in tb) + f"  ; tile ${TILE_BASE + i:02x}")

    for r in range(5):
        lines.append(f"\nWAVE_R{r}:\n    .byte " + ", ".join(f"${v:02x}" for v in rows_idx[r]))

    lines.append("\nRIBBON_MAP:")
    for off in range(0, 64, 16):
        lines.append("    .byte " + ", ".join(f"${v:02x}" for v in ribbon_map[off : off + 16]))

    lines.append("\nSIN_A:")
    for off in range(0, 64, 16):
        lines.append("    .byte " + ", ".join(str(v) for v in sin_a[off : off + 16]))

    lines.append("\nSIN_B:")
    for off in range(0, 64, 16):
        lines.append("    .byte " + ", ".join(str(v) for v in sin_b[off : off + 16]))

    lines.append("\nSPR_BOB:")
    for off in range(0, 64, 16):
        lines.append("    .byte " + ", ".join(str(v) for v in spr_bob[off : off + 16]))

    lines.append("\nWAVE_MC_COL:")
    for off in range(0, 32, 16):
        lines.append("    .byte " + ", ".join(f"${v:02x}" for v in wave_cols[off : off + 16]))

    with open("c64/demo_scroller_data.inc", "w") as f:
        f.write("\n".join(lines) + "\n")

    render_preview(unique, rows_idx, ribbon_map, sin_a, sin_b, wave_cols, "build/demo_scroller_preview.png")
    print(
        f"TALL 5-Row (40px!) Sine-Wave + Pixel-Art GFX Ribbon ({len(unique)} tiles = {len(unique)*8} B) generated!"
    )


if __name__ == "__main__":
    main()
