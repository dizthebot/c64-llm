"""
Proactive Blind Held-Out Quality Control (QC) Benchmark for C64 PROGRAMMER'S LLM.

CRITICAL RULE:
  The 200+ natural questions in BLIND_HELD_OUT_QC below are NEVER added into
  python/d64_data/ training prompts. They test genuine generalization across
  unseen synonyms, casual human phrasings, short 1-2 word lookups, cross-chapter
  disambiguation, and out-of-domain / typo refusals using the EXACT 6502 integer
  pipeline (STOPWORDS -> 4KB Bloom -> 2-Hash -> 1024-bucket Router + Confidence
  Margin Gate -> 512-bucket Sub-Encoder).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d64_data import load_all_items
from d64_data.common import (
    CHAPTERS_16,
    IN_UNK,
    REFUSAL_CLASS,
    ROUTER_MIN_CONF,
    ROUTER_MIN_MARGIN,
    STOPWORDS,
    encode_prompt_2hash,
)


def run_int4_net(
    d: Dict[str, np.ndarray],
    tids: List[int],
    bucket_mask: int = 0x1FF,
) -> Tuple[int, np.ndarray]:
    emb = d["emb_nib"].astype(np.int32)
    b1 = d["b1"].astype(np.int32)
    w2 = d["w2"].astype(np.int32)
    b2 = d["b2"].astype(np.int32)
    u = b1.copy()
    for t in tids:
        u += emb[t & bucket_mask]
    h = np.clip(u, 0, 127)
    lg = ((w2 @ h) >> 5) + b2
    return int(np.argmax(lg)), lg


def run_router_with_gate(
    router_d: Dict[str, np.ndarray],
    tids: List[int],
    min_conf: int = ROUTER_MIN_CONF,
    min_margin: int = ROUTER_MIN_MARGIN,
) -> Tuple[int, int, int]:
    """Exact mirror of 6502 Stage 0 (unknown word) + Stage 1 (Router confidence/margin gate)."""
    if IN_UNK in tids:
        return REFUSAL_CLASS, 0, 0
    mask = router_d["emb_nib"].shape[0] - 1
    best, lg = run_int4_net(router_d, tids, bucket_mask=mask)
    order = np.argsort(lg)[::-1]
    top1 = int(lg[order[0]])
    top2 = int(lg[order[1]])
    mg = top1 - top2
    if best != REFUSAL_CLASS and (
        top1 < min_conf
        or mg < min_margin
        or (len(tids) >= 4 and top1 < 36 and mg < 6)
    ):
        return REFUSAL_CLASS, top1, mg
    return best, top1, mg


def run_2stage_eval(
    router_d: Dict[str, np.ndarray],
    sub_encs: List[Dict[str, np.ndarray]],
    tids: List[int],
) -> Tuple[int, int, int, int]:
    """Exact mirror of 6502 Stage 0 + Stage 1 (Router) + Stage 2 (Sub-Encoder) gate."""
    ch, t1, mg = run_router_with_gate(router_d, tids)
    if ch == REFUSAL_CLASS:
        return REFUSAL_CLASS, -1, t1, mg
    sub, lg = run_int4_net(sub_encs[ch], tids, bucket_mask=0x1FF)
    order = np.argsort(lg)[::-1]
    s1 = int(lg[order[0]])
    smg = int(lg[order[0]] - lg[order[1]])
    if len(tids) >= 4 and (s1 < 40 or (s1 < 65 and smg < 12)):
        return REFUSAL_CLASS, -1, s1, smg
    return ch, sub, t1, mg


# ---------------------------------------------------------------------------
# 160+ DIVERSE HELD-OUT NATURAL HUMAN QUESTIONS ACROSS ALL 16 CHAPTERS
# (NEVER copy these into training prompts — this measures real generalization!)
# ---------------------------------------------------------------------------
BLIND_HELD_OUT_QC: List[Tuple[str, List[str]]] = [
    # --- Ch 0: C64 Architecture & History ---
    ("how much memory does c64 have", ["64 kb", "64kb"]),
    ("how much ram is in a commodore 64", ["64 kb", "64kb"]),
    ("who built the commodore 64", ["tramiel", "yannes", "charpentier", "peddle"]),
    ("who invented commodore 64", ["tramiel", "yannes", "charpentier", "peddle"]),
    ("when did the c64 come out", ["1982"]),
    ("what was the original price of the c64", ["595", "$595"]),
    ("how much did a c64 cost in 1982", ["595", "$595"]),
    ("how fast does the c64 run", ["mhz", "1.023", "0.985"]),
    ("compare pal and ntsc c64", ["pal", "ntsc"]),
    ("how many kilobytes of rom in c64", ["20 kb"]),
    ("where is char memory", ["$d000", "$d018"]),
    ("where is character memory", ["$d000", "$d018"]),
    ("where is the font rom located", ["$d000", "$d018"]),
    ("what is petscii encoding", ["petscii"]),
    ("how do i switch to lowercase on c64", ["shift", "cbm", "lowercase", "53272"]),
    ("difference between breadbin and c64c", ["breadbin", "c64c", "8580"]),
    ("what is the sx-64", ["sx-64", "portable", "sx64"]),
    ("how does the c64 reset sequence work", ["ioinit", "ramtas", "cbm80", "$fffc"]),
    ("what is the pla chip for", ["pla", "906114"]),
    ("who designed the sound chip", ["yannes"]),
    ("who designed the video chip", ["charpentier"]),
    ("who designed the processor", ["peddle"]),

    # --- Ch 1: MOS 6510 Core ---
    ("what processor does c64 use", ["6510", "6502"]),
    ("tell me about the 6510 processor", ["6510"]),
    ("what registers does the 6510 have", ["a, x", "accumulator", "6510"]),
    ("explain the status register flags", ["nv-bdizc", "n, v, b", "7 flag"]),
    ("what is zero page memory", ["$0000", "$00ff", "zero page"]),
    ("where is the hardware stack", ["$0100", "$01ff"]),
    ("where does the stack live", ["$0100", "$01ff"]),
    ("what is cpu port $0001", ["$0001", "loram", "hiram", "charen"]),
    ("how does memory banking work on c64", ["$0001", "loram", "hiram", "$37"]),
    ("how to bank out basic rom", ["$36", "loram"]),
    ("how to bank out kernal rom", ["$35", "hiram"]),
    ("explain indirect indexed addressing", ["(zp),y", "indirect"]),
    ("explain indexed indirect addressing", ["(zp,x)", "indirect"]),
    ("difference between irq and nmi", ["nmi"]),
    ("how many interrupts are there", ["3 interrupt"]),
    ("what is little endian byte order", ["low byte", "little", "endian"]),
    ("what are hardware vectors $fffa $fffc $fffe", ["$fffa", "$fffc", "$fffe"]),

    # --- Ch 2 & 3: 6510 Opcodes ---
    ("what does lda instruction do", ["lda"]),
    ("what does ldx do in assembly", ["ldx"]),
    ("what does sta instruction do", ["sta"]),
    ("how to add numbers in 6502", ["adc"]),
    ("how to subtract in 6502 assembly", ["sbc"]),
    ("what does cmp instruction do", ["cmp"]),
    ("what does bit instruction do", ["bit "]),
    ("how does asl shift bits", ["asl"]),
    ("what does lsr do", ["lsr"]),
    ("what does rol do", ["rol"]),
    ("what does ror do", ["ror"]),
    ("how does jsr call a subroutine", ["jsr"]),
    ("how does rts return from subroutine", ["rts"]),
    ("what does rti do at end of interrupt", ["rti"]),
    ("what does pha and pla do", ["pha", "pla"]),
    ("difference between jmp and jsr", ["jmp", "jsr"]),
    ("how does beq branch", ["beq"]),
    ("how does bne branch", ["bne"]),
    ("what do sei and cli do", ["sei", "cli"]),
    ("what does nop do", ["nop"]),
    ("what does eor do", ["eor"]),
    ("what does ora do", ["ora"]),
    ("what does inx and dex do", ["inx", "dex"]),
    ("what does tax and txa do", ["tax", "txa"]),
    ("what is bcd decimal mode sed cld", ["sed", "cld", "bcd"]),

    # --- Ch 4: VIC-II Graphics ---
    ("what graphics chip does c64 have", ["vic", "6567", "6569"]),
    ("tell me about the vic-ii video chip", ["vic", "$d000"]),
    ("how many colors can c64 display", ["16 color"]),
    ("what screen resolutions does c64 have", ["320x200", "160x200", "40x25"]),
    ("how to change the border colour", ["53280", "$d020"]),
    ("how to change background colour", ["53281", "$d021"]),
    ("where is color ram located", ["$d800", "55296"]),
    ("what does register $d018 control", ["$d018", "53272"]),
    ("how to enable multicolor text mode", ["$d016", "bit 4"]),
    ("how to enable hires bitmap mode", ["$d011", "bit 5", "320x200"]),
    ("how to select vic memory bank", ["$dd00", "16 kb"]),
    ("how do raster interrupts work", ["$d012", "raster"]),
    ("what causes a vic-ii badline", ["badline"]),
    ("how to make a custom character font", ["$d000", "$d018"]),
    ("how does hardware smooth scrolling work", ["$d016", "$d011", "scroll"]),
    ("what is extended background color mode ecm", ["ecm", "bit 6"]),

    # --- Ch 5: Hardware Sprites ---
    ("how many hardware sprites does c64 have", ["8 hardware sprite", "8 sprite"]),
    ("what are sprite dimensions in pixels", ["24x21", "12x21", "63 byte"]),
    ("how do i turn on a sprite", ["$d015", "53269"]),
    ("where are sprite pointers stored", ["$07f8", "2040"]),
    ("how to position a sprite past x 255", ["$d010", "53264"]),
    ("how to expand sprite width and height", ["$d01d", "$d017"]),
    ("how do multicolor sprites work", ["$d01c", "12x21", "$d025", "$d026"]),
    ("how to detect sprite collisions", ["$d01e", "$d01f"]),
    ("how to put a sprite behind background", ["$d01b"]),
    ("what is sprite multiplexing", ["multiplex"]),

    # --- Ch 6: SID 6581 Audio ---
    ("what audio chip does c64 use", ["6581", "sid", "$d400"]),
    ("how many sound channels does sid have", ["3 voice", "3 channel"]),
    ("what waveforms can sid generate", ["triangle", "saw", "pulse", "noise"]),
    ("explain sid adsr envelope", ["adsr", "attack", "sustain"]),
    ("how to control sid master volume", ["$d418", "54296"]),
    ("how does the sid analog filter work", ["$d415", "$d417", "filter"]),
    ("what is ring modulation in sid", ["ring"]),
    ("what is oscillator sync on sid", ["sync"]),
    ("difference between 6581 and 8580 sid", ["8580"]),
    ("how to play digitized samples on sid", ["$d418", "digi", "4-bit"]),
    ("how to make white noise explosion on sid", ["$81", "noise"]),
    ("how does pulse width modulation pwm work", ["pwm", "$d402", "$d403"]),

    # --- Ch 7 & 8: BASIC V2 Commands & Functions ---
    ("tell me about basic v2", ["basic v2", "$a000", "38911"]),
    ("how does print work in basic", ["print"]),
    ("how to write a for next loop", ["for", "next"]),
    ("tell me about for", ["for", "next"]),
    ("how does goto work", ["goto"]),
    ("how do subroutines work with gosub", ["gosub", "return"]),
    ("how does if then work in basic", ["if ", "then"]),
    ("what does poke command do", ["poke"]),
    ("what does peek function do", ["peek"]),
    ("how to call machine language with sys", ["sys"]),
    ("how to read a single key in basic", ["get a$", "get "]),
    ("how to clear screen from basic", ["147"]),
    ("how to check free basic memory", ["fre("]),
    ("what does fre(0) return", ["fre("]),
    ("how to get random numbers in basic", ["rnd("]),
    ("how to extract a substring with mid$", ["mid$"]),
    ("how do left$ and right$ work", ["left$", "right$"]),
    ("what does chr$ function do", ["chr$"]),
    ("what does asc function do", ["asc("]),
    ("how to use data read and restore", ["data", "restore"]),
    ("how to declare arrays with dim", ["dim "]),
    ("what is the ti$ clock variable", ["ti$"]),
    ("what is the 10 print maze one liner", ["10 print", "205.5"]),
    ("how does basic store keywords as tokens", ["token", "$80"]),

    # --- Ch 9: KERNAL ROM ---
    ("what is the kernal rom", ["kernal", "$e000", "$ff81"]),
    ("what does chrout $ffd2 do", ["chrout", "$ffd2"]),
    ("what does getin $ffe4 do", ["getin", "$ffe4"]),
    ("how to load a file using kernal", ["$ffd5", "setlfs", "setnam"]),
    ("how to save memory using kernal", ["$ffd8", "setlfs", "setnam"]),
    ("how to move cursor with plot $fff0", ["plot", "$fff0"]),
    ("what does rdtim $ffde return", ["rdtim", "$ffde"]),
    ("what does scnkey $ff9f do", ["scnkey", "$ff9f"]),

    # --- Ch 10: CIA 6526 & I/O ---
    ("what do the two cia 6526 chips do", ["cia1", "6526", "$dc00", "$dd00"]),
    ("how to read joystick port 2", ["$dc00", "56320"]),
    ("how to read joystick port 1", ["$dc01", "56321"]),
    ("how does the c64 keyboard matrix work", ["8x8", "matrix"]),
    ("how to disable cia timer interrupts", ["$7f", "$dc0d"]),
    ("what is the cia time of day tod clock", ["tod", "$dc08"]),

    # --- Ch 11: 1541 Disk & Tape ---
    ("tell me about the 1541 floppy drive", ["170 kb", "35 track", "664"]),
    ("what cpu is inside the 1541 drive", ["6502", "2 kb"]),
    ("how to view floppy disk directory", ["load", "$", ",8"]),
    ("difference between load ,8 and load ,8,1", [",8,1", "$0801"]),
    ("how to save a program to floppy", ["save", ",8"]),
    ("what is the 1541 bam on track 18", ["bam", "track 18"]),
    ("what is gcr encoding on 1541", ["gcr"]),
    ("how to read the 1541 error channel", ["15", "input#", "error"]),
    ("how to scratch or delete a disk file", ["s0:", "scratch"]),
    ("how to format a new 1541 floppy disk", ["n0:", "format"]),
    ("why is the stock 1541 serial bus slow", ["shift", "slow", "fastload", "iec"]),
    ("what is the 1530 datasette tape drive", ["1530", "datasette"]),

    # --- Ch 12 & 13: Zero Page, Memory Map & POKEs ---
    ("what is zero page address $00c6", ["$00c6", "198"]),
    ("where is screen memory located", ["$0400", "1024"]),
    ("what is free ram at $c000", ["$c000", "49152"]),
    ("what does poke 53280 do", ["53280", "$d020"]),
    ("what does poke 53281 do", ["53281", "$d021"]),
    ("what does poke 646 do", ["646", "$0286"]),
    ("how to disable run stop restore keys", ["808", "$0328"]),
    ("how to change uppercase lowercase with poke 53272", ["53272", "21", "23", "$d018"]),
    ("what is the irq vector at $0314", ["$0314", "$0315"]),
    ("what is the nmi vector at $0318", ["$0318", "$0319"]),

    # --- Ch 14 & 15: Hardware Ports & Demoscene Tricks ---
    ("what is on the user port connector", ["user port", "pb", "cia2"]),
    ("what signals are on the iec serial port", ["atn", "clk", "iec"]),
    ("what voltages does c64 power supply output", ["5v", "9vac"]),
    ("how does an autostart cartridge work", ["cbm80", "$8004"]),
    ("how to open top and bottom borders", ["249", "251"]),
    ("how to open side borders", ["38 col", "38 to 40", "40 to 38"]),
    ("what is double raster irq stabilization", ["double", "jitter", "stable"]),
    ("what is flexible line distance fld", ["fld"]),
    ("what is flexible line interpretation fli", ["fli"]),
    ("how does quarter square multiplication work", ["quarter", "lut"]),
    ("how to make a 16-bit random number lfsr", ["lfsr"]),
]

# Short 2-4 word casual human phrasings (exact style real users type!)
SHORT_CASUAL_QC: List[Tuple[str, List[str]]] = [
    ("how many sprites", ["8 hardware sprite", "8 sprite"]),
    ("how many colors", ["16 color"]),
    ("how many voices", ["3 voice"]),
    ("how much memory", ["64 kb", "64kb"]),
    ("how many interrupts", ["3 interrupt"]),
    ("how many tracks on 1541", ["35", "tracks 1-17"]),
    ("how many bytes per sprite", ["63 byte"]),
    ("where is screen ram", ["$0400", "1024"]),
    ("where is color ram", ["$d800", "55296"]),
    ("where is char rom", ["$d000", "$d018"]),
    ("where is basic rom", ["$a000"]),
    ("where is kernal rom", ["$e000"]),
    ("where is stack", ["$0100", "$01ff"]),
    ("who made c64", ["tramiel", "yannes", "charpentier", "peddle"]),
    ("who designed sid", ["yannes"]),
    ("who designed vic", ["charpentier"]),
    ("border color poke", ["53280", "$d020"]),
    ("background color poke", ["53281", "$d021"]),
    ("text color poke", ["646", "$0286"]),
    ("clear screen basic", ["147", "58692", "$e544"]),
    ("how to make sound", ["54296", "54276"]),
    ("how to play a song", ["54296", "54276", "$1000", "$1003"]),
    ("where is sid volume register", ["54296"]),
    ("where is sprite enable register", ["$d015", "53269"]),
    ("where is raster register", ["$d012", "53266"]),
    ("where is sid filter register", ["$d415", "$d416", "$d417", "$d418"]),
    ("where is border color register", ["$d020", "53280"]),
    ("where is cia timer register", ["$dc04", "$dc05", "$dc06"]),
    ("where is joystick register", ["$dc00", "$dc01", "56320"]),
    ("where is vic bank register", ["$dd00", "56576"]),
]

# Core single-concept C64 lookups (strict regression guard for 1-word / 'what is X' queries!)
CORE_CONCEPT_QC: List[Tuple[str, List[str]]] = [
    ("c64", ["1982", "6510", "64 kb"]),
    ("cpu", ["6510", "6502"]),
    ("6510", ["6510"]),
    ("registers", ["a, x, y"]),
    ("flags", ["n, v, b", "sr"]),
    ("stack", ["$0100", "$01ff"]),
    ("zero page", ["$0000", "$00ff", "zero page"]),
    ("interrupts", ["3 interrupt", "irq"]),
    ("nmi", ["nmi", "$fffa"]),
    ("vic", ["vicii", "$d000"]),
    ("vic-ii", ["vicii", "$d000"]),
    ("colors", ["16 color"]),
    ("screen", ["$0400", "1024"]),
    ("charset", ["character rom", "$d000", "charset"]),
    ("bitmap", ["320x200", "bitmap"]),
    ("badline", ["badline"]),
    ("raster", ["raster"]),
    ("scroll", ["scroll"]),
    ("sprites", ["8 hardware sprite", "8 sprite"]),
    ("mobs", ["8 hardware sprite", "mob"]),
    ("collision", ["collision"]),
    ("multiplexing", ["multiplex"]),
    ("sid", ["6581", "$d400"]),
    ("6581", ["6581"]),
    ("8580", ["8580"]),
    ("adsr", ["adsr"]),
    ("filter", ["filter"]),
    ("voices", ["3 voice", "$d400"]),
    ("sound", ["sid", "$d400", "54296"]),
    ("pwm", ["pwm"]),
    ("basic", ["basic v2", "$a000"]),
    ("print", ["print"]),
    ("for", ["for ", "next"]),
    ("poke", ["poke"]),
    ("peek", ["peek"]),
    ("goto", ["goto"]),
    ("gosub", ["gosub"]),
    ("dim", ["dim "]),
    ("rnd", ["rnd"]),
    ("mid$", ["mid$"]),
    ("chr$", ["chr$"]),
    ("fre", ["fre("]),
    ("kernal", ["kernal", "$e000"]),
    ("chrout", ["chrout", "$ffd2"]),
    ("getin", ["getin", "$ffe4"]),
    ("load", ["load"]),
    ("save", ["save"]),
    ("cia", ["6526", "$dc00"]),
    ("timers", ["timer"]),
    ("joystick", ["joystick", "$dc00"]),
    ("1541", ["1541", "170 kb"]),
    ("bam", ["bam", "track 18"]),
    ("gcr", ["gcr"]),
    ("datasette", ["1530", "datasette"]),
    ("fastloader", ["fastloader"]),
    ("memory", ["64 kb", "64kb"]),
    ("ram", ["64 kb", "64kb"]),
    ("rom", ["20 kb", "rom"]),
    ("banking", ["$0001", "loram"]),
    ("user port", ["user port", "24-pin"]),
    ("serial", ["iec", "serial"]),
    ("psu", ["5v", "9vac"]),
    ("pinout", ["pin", "user port"]),
]

# Adversarial phrasing templates & raw decimal/hex address stress-test (Section 7)
ADVERSARIAL_TEMPLATE_QC: List[Tuple[str, List[str]]] = [
    # Raw decimal & hex addresses
    ("53280", ["$d020", "border"]),
    ("53281", ["$d021", "background"]),
    ("53269", ["$d015", "sprite"]),
    ("54296", ["$d418", "volume"]),
    ("54272", ["$d400", "sid"]),
    ("56320", ["$dc00", "joystick", "cia1"]),
    ("55296", ["$d800", "color"]),
    ("1024", ["$0400", "screen"]),
    ("2040", ["$07f8", "sprite"]),
    ("646", ["$0286", "text"]),
    ("198", ["$00c6", "key"]),
    ("64738", ["$fce2", "reset"]),
    ("$d020", ["border", "53280"]),
    ("$d015", ["sprite", "53269"]),
    ("$d418", ["volume", "54296"]),
    ("$ffd2", ["chrout"]),
    ("$ffe4", ["getin"]),
    ("$0001", ["loram", "hiram", "bank"]),
    # "which poke" / "what address" / "what register controls" / conversational filler
    ("which poke changes border color", ["53280", "$d020"]),
    ("what poke sets sid volume", ["54296", "$d418"]),
    ("which poke sets text color", ["646", "$0286"]),
    ("which poke enables sprites", ["53269", "$d015"]),
    ("what address is chrout", ["$ffd2"]),
    ("what address is getin", ["$ffe4"]),
    ("what address is screen ram", ["$0400", "1024"]),
    ("what address is sid", ["$d400", "54272"]),
    ("what register controls border color", ["$d020", "53280"]),
    ("what register controls sid volume", ["$d418", "54296"]),
    ("what register controls sprite enable", ["$d015", "53269"]),
    ("what register controls vic bank", ["$dd00", "56576"]),
    ("which register controls joystick", ["$dc00", "56320", "active-low"]),
    ("which register controls keyboard", ["$dc00", "$dc01", "matrix"]),
    ("what basic is built into c64", ["basic v2", "$a000"]),
    ("what version of basic does c64 have", ["basic v2", "$a000"]),
    ("how do i reset c64", ["64738", "$fce2", "64760"]),
    ("i need to reset the c64", ["64738", "$fce2", "64760"]),
    ("show me how to clear the screen", ["147", "58692", "$e544", "clr/home"]),
    ("help me make a sound in basic", ["54296", "54276"]),
    ("help me enable sprites", ["$d015", "53269"]),
    ("run", ["run "]),
    # "which chip ..." hardware ownership checks across all main C64 chips
    ("which chip controls the joystick", ["cia1", "6526", "$dc00"]),
    ("which chip reads the keyboard", ["cia1", "6526", "$dc00"]),
    ("which chip drives timers", ["cia1", "6526", "$dc00"]),
    ("which chip makes sound", ["6581", "sid", "$d400"]),
    ("which chip draws graphics", ["vicii", "6567", "6569"]),
    ("which chip draws sprites", ["vicii", "6567", "6569", "8 hardware sprite"]),
    # Filler-verb & stopword collision guards
    ("which poke switches to lowercase", ["53272", "23", "$d018"]),
    ("what causes a badline", ["badline", "40"]),
    ("define sprite", ["8 hardware sprite", "8 sprite"]),
    ("what gives 16 colors", ["16 color", "vicii"]),
    ("basic let", ["let "]),
]

OOD_QC: List[str] = [
    "where is london",
    "what is the capital of france",
    "who won the world cup",
    "tell me a joke",
    "what is the weather today",
    "how to cook pasta",
    "what is python programming",
    "poke 52343",
    "poke 53676",
    "sid banana",
    "who is president of usa",
    "what is bitcoin",
    "tell me about mars",
    "what is kubernetes",
    "foobar baz qux",
    "how to drive a car",
    "best pizza recipe",
    "what is react js",
    "tell me about shakespeare",
    "how tall is mount everest",
    "how do i square a number",
    "how to play chess on c64",
    "how to print a circle",
    "how to connect to internet on c64",
]


def main() -> None:
    items = load_all_items()
    by_ch: Dict[int, List] = {c: [] for c in range(16)}
    for it in items:
        by_ch[it.ch].append(it)

    bf = Path("build/d64/bloom_4kb.bin").read_bytes()
    router = torch.load("build/d64/router.pt", map_location="cpu", weights_only=False)
    sub_encs = [
        torch.load(f"build/d64/sub_enc_e{c:02d}.pt", map_location="cpu", weights_only=False)
        for c in range(16)
    ]

    r_buckets = router["emb_nib"].shape[0]
    r_dh = router["emb_nib"].shape[1]
    print(f"Router geometry: {r_buckets} buckets x {r_dh} hidden -> 17 | Gate: conf>={ROUTER_MIN_CONF}, margin>={ROUTER_MIN_MARGIN}")

    # 1. Blind Held-Out Natural Questions
    print("=" * 76)
    print(f"1. BLIND HELD-OUT NATURAL QUESTIONS ({len(BLIND_HELD_OUT_QC)} unseen queries)")
    print("=" * 76)
    nat_pass = 0
    nat_refused = 0
    nat_wrong = 0
    fails = []
    for q, expected_subs in BLIND_HELD_OUT_QC:
        tids = encode_prompt_2hash(q, bf)
        ch, sub, t1, mg = run_2stage_eval(router, sub_encs, tids)
        if ch == REFUSAL_CLASS:
            nat_refused += 1
            fails.append((q, f"REFUSE(t1={t1},mg={mg})", "<REFUSAL>", expected_subs))
        else:
            it = by_ch[ch][sub]
            al = it.answer.lower()
            if any(s in al for s in expected_subs):
                nat_pass += 1
            else:
                nat_wrong += 1
                fails.append((q, f"E{ch:02d}:{it.name}(t1={t1},mg={mg})", it.answer, expected_subs))

    answered = nat_pass + nat_wrong
    prec = 100.0 * nat_pass / answered if answered else 0.0
    print(f"  Correct : {nat_pass}/{len(BLIND_HELD_OUT_QC)} ({100*nat_pass/len(BLIND_HELD_OUT_QC):.1f}%)")
    print(f"  Refused : {nat_refused}/{len(BLIND_HELD_OUT_QC)} (clean 'not sure' instead of wrong!)")
    print(f"  Wrong   : {nat_wrong}/{len(BLIND_HELD_OUT_QC)} | Precision on answered: {prec:.1f}%\n")
    for q, tag, ans, exp in fails[:25]:
        print(f"  MISS: {q!r:42s} -> [{tag}] {ans[:68]}")
    if len(fails) > 25:
        print(f"  ... and {len(fails) - 25} more misses")

    # 2. OOD Refusal QC
    print("\n" + "=" * 76)
    print(f"2. OUT-OF-DOMAIN REFUSAL QC ({len(OOD_QC)} queries)")
    print("=" * 76)
    ood_pass = 0
    for q in OOD_QC:
        tids = encode_prompt_2hash(q, bf)
        ch, sub, t1, mg = run_2stage_eval(router, sub_encs, tids)
        if ch == REFUSAL_CLASS:
            ood_pass += 1
        else:
            it = by_ch[ch][sub]
            print(f"  LEAK: {q!r:32s} -> [E{ch:02d}:{it.name}(t1={t1},mg={mg})] {it.answer[:60]}")
    print(f"  OOD Refusal Score: {ood_pass}/{len(OOD_QC)} ({100*ood_pass/len(OOD_QC):.1f}%)")

    # 3. Full 640-Topic Training Prompt Accuracy (sanity check)
    tot_p, ok_r, ok_both = 0, 0, 0
    for ch in range(16):
        for sub_idx, it in enumerate(by_ch[ch]):
            for p in it.prompts:
                tids = encode_prompt_2hash(p, bf)
                pc, _, _ = run_router_with_gate(router, tids)
                tot_p += 1
                if pc == ch:
                    ok_r += 1
                    ps, _ = run_int4_net(sub_encs[ch], tids, bucket_mask=0x1FF)
                    if ps == sub_idx:
                        ok_both += 1
    print(f"\n3. FULL 640-TOPIC TRAINING PROMPTS ({tot_p} prompts):")
    print(f"   Router exact             : {ok_r}/{tot_p} ({100*ok_r/tot_p:.2f}%)")
    print(f"   Router + Sub-Encoder     : {ok_both}/{tot_p} ({100*ok_both/tot_p:.2f}%)")

    # 4. Selective Programming Typo Recovery QC
    typo_tests = [
        ("how much memoy does c64 have", ["64 kb", "64kb"]),
        ("where is charcter memory", ["$d000", "$d018", "char"]),
        ("how to change boder color", ["53280", "$d020", "border"]),
        ("how many sprtie does c64 have", ["8", "sprite"]),
        ("what is sid fliter", ["filter", "$d415", "$d417"]),
        ("how to clear the screne", ["147", "chr$", "clear"]),
        ("what are 6510 regitser", ["6510", "a", "x", "y"]),
        ("what are 6510 regiters", ["6510", "a", "x", "y"]),
        ("how many sprtes", ["8 hardware sprite", "8 sprite"]),
        ("how many interupts", ["3 interrupt"]),
        ("what is a raster interupt", ["raster", "$d012", "irq"]),
        ("how to list disk directry", ["load", "$", ",8", "list"]),
        ("tell me about prnit", ["print"]),
    ]
    tp_ok = 0
    print("\n" + "=" * 76)
    print(f"4. PROGRAMMING TYPO RECOVERY QC ({len(typo_tests)} typo queries)")
    print("=" * 76)
    for q, exp in typo_tests:
        tids = encode_prompt_2hash(q, bf)
        ch, t1, mg = run_router_with_gate(router, tids)
        if ch == REFUSAL_CLASS:
            print(f"  MISS: {q!r:34s} -> REFUSE")
        else:
            sub, _ = run_int4_net(sub_encs[ch], tids, bucket_mask=0x1FF)
            ans = by_ch[ch][sub].answer
            if any(s in ans.lower() for s in exp):
                tp_ok += 1
            else:
                print(f"  MISS: {q!r:34s} -> [E{ch:02d}] {ans[:65]}")
    print(f"  Typo Recovery Score: {tp_ok}/{len(typo_tests)} ({100*tp_ok/len(typo_tests):.1f}%)")

    # 5. Short Casual Human Queries (2-4 words, strict answer checks!)
    sc_ok = 0
    print("\n" + "=" * 76)
    print(f"5. SHORT CASUAL QUERIES QC ({len(SHORT_CASUAL_QC)} queries)")
    print("=" * 76)
    for q, exp in SHORT_CASUAL_QC:
        tids = encode_prompt_2hash(q, bf)
        ch, t1, mg = run_router_with_gate(router, tids)
        if ch == REFUSAL_CLASS:
            print(f"  MISS: {q!r:34s} -> REFUSE(t1={t1},mg={mg})")
        else:
            sub, _ = run_int4_net(sub_encs[ch], tids, bucket_mask=0x1FF)
            ans = by_ch[ch][sub].answer
            if any(s in ans.lower() for s in exp):
                sc_ok += 1
            else:
                print(f"  MISS: {q!r:34s} -> [E{ch:02d}:{by_ch[ch][sub].name}] {ans[:62]}")
    print(f"  Short Casual Score: {sc_ok}/{len(SHORT_CASUAL_QC)} ({100*sc_ok/len(SHORT_CASUAL_QC):.1f}%)")

    # 6. Core Single-Concept C64 Lookups (63 core nouns)
    cc_ok = 0
    print("\n" + "=" * 76)
    print(f"6. CORE SINGLE-CONCEPT LOOKUPS QC ({len(CORE_CONCEPT_QC)} concepts)")
    print("=" * 76)
    for q, exp in CORE_CONCEPT_QC:
        tids = encode_prompt_2hash(q, bf)
        ch, t1, mg = run_router_with_gate(router, tids)
        if ch == REFUSAL_CLASS:
            print(f"  MISS: {q!r:20s} -> REFUSE(t1={t1},mg={mg})")
        else:
            sub, _ = run_int4_net(sub_encs[ch], tids, bucket_mask=0x1FF)
            ans = by_ch[ch][sub].answer
            if any(s in ans.lower() for s in exp):
                cc_ok += 1
            else:
                print(f"  MISS: {q!r:20s} -> [E{ch:02d}:{by_ch[ch][sub].name}] {ans[:62]}")
    print(f"  Core Concept Score: {cc_ok}/{len(CORE_CONCEPT_QC)} ({100*cc_ok/len(CORE_CONCEPT_QC):.1f}%)")

    # 7. Adversarial Phrasing Templates & Raw Decimal/Hex Addresses
    adv_ok = 0
    print("\n" + "=" * 76)
    print(f"7. ADVERSARIAL TEMPLATES & RAW ADDRESSES QC ({len(ADVERSARIAL_TEMPLATE_QC)} queries)")
    print("=" * 76)
    for q, exp in ADVERSARIAL_TEMPLATE_QC:
        tids = encode_prompt_2hash(q, bf)
        ch, t1, mg = run_router_with_gate(router, tids)
        if ch == REFUSAL_CLASS:
            print(f"  MISS: {q!r:38s} -> REFUSE(t1={t1},mg={mg})")
        else:
            sub, _ = run_int4_net(sub_encs[ch], tids, bucket_mask=0x1FF)
            ans = by_ch[ch][sub].answer
            if any(s in ans.lower() for s in exp):
                adv_ok += 1
            else:
                print(f"  MISS: {q!r:38s} -> [E{ch:02d}:{by_ch[ch][sub].name}] {ans[:54]}")
    print(f"  Adversarial Template Score: {adv_ok}/{len(ADVERSARIAL_TEMPLATE_QC)} ({100*adv_ok/len(ADVERSARIAL_TEMPLATE_QC):.1f}%)")

    # 8. Numbered C64 Objects & Per-Sprite 0..7 Sweep
    numbered_tests = [
        ("how do i move sprite 2", ["$d000", "53248"]),
        ("move sprite 0", ["$d000", "53248"]),
        ("move sprite 1", ["$d000", "53248"]),
        ("move sprite 2", ["$d000", "53248"]),
        ("move sprite 3", ["$d000", "53248"]),
        ("move sprite 4", ["$d000", "53248"]),
        ("move sprite 5", ["$d000", "53248"]),
        ("move sprite 6", ["$d000", "53248"]),
        ("move sprite 7", ["$d000", "53248"]),
        ("enable sprite 2", ["$d015", "53269"]),
        ("enable sprite 6", ["$d015", "53269"]),
        ("change sprite 2 color", ["$d027", "53287"]),
        ("sprite 3 color", ["$d027", "53287"]),
        ("sprite 6 color", ["$d027", "53287"]),
        ("hide sprite 2", ["$d015", "y=255"]),
        ("hide sprite 5", ["$d015", "y=255"]),
        ("disable sprite 4", ["$d015", "y=255"]),
        ("expand sprite 2 width", ["$d01d", "53277"]),
        ("expand sprite 3 height", ["$d017", "53271"]),
        ("animate sprite 3", ["$07f8", "2040"]),
        ("joystick 1", ["$dc01", "56321"]),
        ("joystick 2", ["$dc00", "56320"]),
        ("cia 1", ["cia1", "$dc00"]),
        ("cia 2", ["cia2", "$dd00"]),
        ("voice 1", ["$d400"]),
        ("voice 2", ["$d407"]),
        ("voice 3", ["$d40e"]),
        ("vic bank 0", ["$0000"]),
        ("vic bank 1", ["$4000"]),
        ("vic bank 2", ["$8000"]),
        ("vic bank 3", ["$c000"]),
        ("drive 8", ["1541", "device 8"]),
        ("drive 9", ["8-11", "device"]),
    ]
    num_ok = 0
    print("\n" + "=" * 76)
    print(f"8. NUMBERED OBJECTS & PER-SPRITE 0..7 SWEEP ({len(numbered_tests)} queries)")
    print("=" * 76)
    for q, exp in numbered_tests:
        tids = encode_prompt_2hash(q, bf)
        ch, t1, mg = run_router_with_gate(router, tids)
        if ch == REFUSAL_CLASS:
            print(f"  MISS: {q!r:30s} -> REFUSE(t1={t1},mg={mg})")
        else:
            sub, _ = run_int4_net(sub_encs[ch], tids, bucket_mask=0x1FF)
            ans = by_ch[ch][sub].answer
            if any(s in ans.lower() for s in exp):
                num_ok += 1
            else:
                print(f"  MISS: {q!r:30s} -> [E{ch:02d}:{by_ch[ch][sub].name}] {ans[:54]}")
    print(f"  Numbered Object Score: {num_ok}/{len(numbered_tests)} ({100*num_ok/len(numbered_tests):.1f}%)")

    # 9. Automated Cross-Chapter Duplicate Prompt Hygiene Check
    from d64_data.common import tokenize_prompt_words
    by_norm: Dict[Tuple[str, ...], List[Tuple[int, str, str]]] = {}
    for it in items:
        for p in it.prompts:
            key = tuple(sorted(set(tokenize_prompt_words(p))))
            if key:
                by_norm.setdefault(key, []).append((it.ch, it.name, p))
    dups = [(k, v) for k, v in sorted(by_norm.items()) if len({c for c, _, _ in v}) >= 2]
    print("\n" + "=" * 76)
    print(f"9. CROSS-CHAPTER DUPLICATE PROMPT HYGIENE ({len(dups)} conflicts)")
    print("=" * 76)
    for k, v in dups[:15]:
        info = [(f"E{c:02d}:{n}", p) for c, n, p in v]
        print(f"  CONFLICT: {list(k)} -> {info}")
    if not dups:
        print("  PASS: 0 exact cross-chapter duplicate prompts!")


if __name__ == "__main__":
    main()
