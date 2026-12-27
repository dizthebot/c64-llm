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
    """Exact mirror of 6502 d64_run_router with confidence + margin gate."""
    mask = router_d["emb_nib"].shape[0] - 1
    best, lg = run_int4_net(router_d, tids, bucket_mask=mask)
    order = np.argsort(lg)[::-1]
    top1 = int(lg[order[0]])
    top2 = int(lg[order[1]])
    if best != REFUSAL_CLASS and (top1 < min_conf or (top1 - top2) < min_margin):
        return REFUSAL_CLASS, top1, top1 - top2
    return best, top1, top1 - top2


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
    ("how many kilobytes of rom in c64", ["20 kb", "rom"]),
    ("where is char memory", ["$d000", "$d018", "char"]),
    ("where is character memory", ["$d000", "$d018", "char"]),
    ("where is the font rom located", ["$d000", "char"]),
    ("what is petscii encoding", ["petscii"]),
    ("how do i switch to lowercase on c64", ["shift", "cbm", "lowercase"]),
    ("difference between breadbin and c64c", ["breadbin", "c64c", "8580"]),
    ("what is the sx-64", ["sx-64", "portable", "sx64"]),
    ("how does the c64 reset sequence work", ["ioinit", "ramtas", "reset", "cbm80"]),
    ("what is the pla chip for", ["pla", "906114", "memory"]),
    ("who designed the sound chip", ["yannes", "bob"]),
    ("who designed the video chip", ["charpentier", "al"]),
    ("who designed the processor", ["peddle", "chuck"]),

    # --- Ch 1: MOS 6510 Core ---
    ("what processor does c64 use", ["6510", "6502"]),
    ("tell me about the 6510 processor", ["6510", "6502"]),
    ("what registers does the 6510 have", ["a", "x", "y", "6510"]),
    ("explain the status register flags", ["nv-bdizc", "carry", "zero", "flag"]),
    ("what is zero page memory", ["zero page", "$0000", "$00ff"]),
    ("where is the hardware stack", ["$0100", "$01ff", "stack"]),
    ("where does the stack live", ["$0100", "$01ff", "stack"]),
    ("what is cpu port $0001", ["$0001", "loram", "hiram", "charen", "bank"]),
    ("how does memory banking work on c64", ["$0001", "loram", "hiram", "bank"]),
    ("how to bank out basic rom", ["$0001", "$36", "loram", "basic"]),
    ("how to bank out kernal rom", ["$0001", "$35", "hiram", "kernal"]),
    ("explain indirect indexed addressing", ["(zp),y", "indirect", "y"]),
    ("explain indexed indirect addressing", ["(zp,x)", "indirect", "x"]),
    ("difference between irq and nmi", ["irq", "nmi"]),
    ("how many interrupts are there", ["irq", "nmi"]),
    ("what is little endian byte order", ["low byte", "little", "endian"]),
    ("what are hardware vectors $fffa $fffc $fffe", ["$fffa", "$fffc", "$fffe", "nmi", "irq"]),

    # --- Ch 2 & 3: 6510 Opcodes ---
    ("what does lda instruction do", ["lda", "accumulator"]),
    ("what does ldx do in assembly", ["ldx", "x"]),
    ("what does sta instruction do", ["sta", "store"]),
    ("how to add numbers in 6502", ["adc", "clc", "carry"]),
    ("how to subtract in 6502 assembly", ["sbc", "sec", "borrow"]),
    ("what does cmp instruction do", ["cmp", "compare"]),
    ("what does bit instruction do", ["bit", "n", "v", "z"]),
    ("how does asl shift bits", ["asl", "left", "carry"]),
    ("what does lsr do", ["lsr", "right"]),
    ("what does rol do", ["rol", "rotate"]),
    ("what does ror do", ["ror", "rotate"]),
    ("how does jsr call a subroutine", ["jsr", "stack", "subroutine"]),
    ("how does rts return from subroutine", ["rts", "stack"]),
    ("what does rti do at end of interrupt", ["rti", "irq", "interrupt"]),
    ("what does pha and pla do", ["pha", "pla", "stack", "a"]),
    ("difference between jmp and jsr", ["jmp", "jsr"]),
    ("how does beq branch", ["beq", "zero", "z=1"]),
    ("how does bne branch", ["bne", "zero", "z=0"]),
    ("what do sei and cli do", ["sei", "cli", "irq", "interrupt"]),
    ("what does nop do", ["nop", "2 cycle"]),
    ("what does eor do", ["eor", "xor"]),
    ("what does ora do", ["ora", "or"]),
    ("what does inx and dex do", ["inx", "dex", "x"]),
    ("what does tax and txa do", ["tax", "txa"]),
    ("what is bcd decimal mode sed cld", ["sed", "cld", "bcd", "decimal"]),

    # --- Ch 4: VIC-II Graphics ---
    ("what graphics chip does c64 have", ["vic", "6567", "6569"]),
    ("tell me about the vic-ii video chip", ["vic", "$d000"]),
    ("how many colors can c64 display", ["16", "color"]),
    ("what screen resolutions does c64 have", ["320x200", "160x200", "40x25"]),
    ("how to change the border colour", ["53280", "$d020", "border"]),
    ("how to change background colour", ["53281", "$d021", "background", "screen"]),
    ("where is color ram located", ["$d800", "55296", "color"]),
    ("what does register $d018 control", ["$d018", "53272", "pointer"]),
    ("how to enable multicolor text mode", ["$d016", "bit 4", "multicolor"]),
    ("how to enable hires bitmap mode", ["$d011", "bit 5", "320x200", "bitmap"]),
    ("how to select vic memory bank", ["$dd00", "bank", "16 kb"]),
    ("how do raster interrupts work", ["$d012", "raster", "irq"]),
    ("what causes a vic-ii badline", ["badline", "40", "cycle"]),
    ("how to make a custom character font", ["$d000", "$d018", "char", "font"]),
    ("how does hardware smooth scrolling work", ["$d016", "$d011", "scroll"]),
    ("what is extended background color mode ecm", ["ecm", "$d011", "bit 6", "64"]),

    # --- Ch 5: Hardware Sprites ---
    ("how many hardware sprites does c64 have", ["8", "sprite"]),
    ("what are sprite dimensions in pixels", ["24x21", "63", "64"]),
    ("how do i turn on a sprite", ["$d015", "53269", "enable"]),
    ("where are sprite pointers stored", ["$07f8", "2040", "pointer"]),
    ("how to position a sprite past x 255", ["$d010", "msb", "bit", "255"]),
    ("how to expand sprite width and height", ["$d01d", "$d017", "double", "expand"]),
    ("how do multicolor sprites work", ["$d01c", "12x21", "$d025", "$d026"]),
    ("how to detect sprite collisions", ["$d01e", "$d01f", "collision"]),
    ("how to put a sprite behind background", ["$d01b", "priority", "behind"]),
    ("what is sprite multiplexing", ["multiplex", "raster", "8", "sprite"]),

    # --- Ch 6: SID 6581 Audio ---
    ("what audio chip does c64 use", ["6581", "sid", "$d400"]),
    ("how many sound channels does sid have", ["3", "voice", "sid"]),
    ("what waveforms can sid generate", ["triangle", "saw", "pulse", "noise"]),
    ("explain sid adsr envelope", ["attack", "decay", "sustain", "release", "adsr"]),
    ("how to control sid master volume", ["$d418", "54296", "volume"]),
    ("how does the sid analog filter work", ["filter", "$d415", "$d417", "$d418"]),
    ("what is ring modulation in sid", ["ring", "mod", "triangle"]),
    ("what is oscillator sync on sid", ["sync", "bit 1"]),
    ("difference between 6581 and 8580 sid", ["6581", "8580", "filter"]),
    ("how to play digitized samples on sid", ["$d418", "digi", "4-bit", "sample"]),
    ("how to make white noise explosion on sid", ["$81", "noise", "explosion"]),
    ("how does pulse width modulation pwm work", ["pwm", "pulse", "$d402", "$d403"]),

    # --- Ch 7 & 8: BASIC V2 Commands & Functions ---
    ("tell me about basic v2", ["basic", "$a000", "38911"]),
    ("how does print work in basic", ["print", "semicolon", "comma", "?"]),
    ("how to write a for next loop", ["for", "next", "step"]),
    ("tell me about for", ["for", "next"]),
    ("how does goto work", ["goto"]),
    ("how do subroutines work with gosub", ["gosub", "return"]),
    ("how does if then work in basic", ["if", "then"]),
    ("what does poke command do", ["poke", "byte"]),
    ("what does peek function do", ["peek", "read", "byte"]),
    ("how to call machine language with sys", ["sys", "rts"]),
    ("how to read a single key in basic", ["get", "a$"]),
    ("how to clear screen from basic", ["147", "chr$", "clear"]),
    ("how to check free basic memory", ["fre", "65536"]),
    ("what does fre(0) return", ["fre", "65536"]),
    ("how to get random numbers in basic", ["rnd", "random"]),
    ("how to extract a substring with mid$", ["mid$"]),
    ("how do left$ and right$ work", ["left$", "right$"]),
    ("what does chr$ function do", ["chr$", "petscii"]),
    ("what does asc function do", ["asc", "petscii"]),
    ("how to use data read and restore", ["data", "read", "restore"]),
    ("how to declare arrays with dim", ["dim", "array"]),
    ("what is the ti$ clock variable", ["ti$", "jiffies", "ti"]),
    ("what is the 10 print maze one liner", ["10 print", "maze", "205.5"]),
    ("how does basic store keywords as tokens", ["token", "$80", "$cb"]),

    # --- Ch 9: KERNAL ROM ---
    ("what is the kernal rom", ["kernal", "$e000", "$ff81"]),
    ("what does chrout $ffd2 do", ["chrout", "$ffd2", "petscii"]),
    ("what does getin $ffe4 do", ["getin", "$ffe4", "key"]),
    ("how to load a file using kernal", ["load", "$ffd5", "setlfs", "setnam"]),
    ("how to save memory using kernal", ["save", "$ffd8", "setlfs", "setnam"]),
    ("how to move cursor with plot $fff0", ["plot", "$fff0", "carry"]),
    ("what does rdtim $ffde return", ["rdtim", "$ffde", "jiff"]),
    ("what does scnkey $ff9f do", ["scnkey", "$ff9f", "keyboard"]),

    # --- Ch 10: CIA 6526 & I/O ---
    ("what do the two cia 6526 chips do", ["cia", "6526", "$dc00", "$dd00"]),
    ("how to read joystick port 2", ["$dc00", "56320", "joystick"]),
    ("how to read joystick port 1", ["$dc01", "56321", "joystick"]),
    ("how does the c64 keyboard matrix work", ["matrix", "8x8", "$dc00", "$dc01"]),
    ("how to disable cia timer interrupts", ["$7f", "$dc0d", "timer", "irq"]),
    ("what is the cia time of day tod clock", ["tod", "bcd", "$dc08"]),

    # --- Ch 11: 1541 Disk & Tape ---
    ("tell me about the 1541 floppy drive", ["1541", "170", "35", "664"]),
    ("what cpu is inside the 1541 drive", ["6502", "2 kb", "1541"]),
    ("how to view floppy disk directory", ["load", "$", ",8", "list"]),
    ("difference between load ,8 and load ,8,1", [",8,1", "$0801", "header"]),
    ("how to save a program to floppy", ["save", ",8"]),
    ("what is the 1541 bam on track 18", ["bam", "18", "track"]),
    ("what is gcr encoding on 1541", ["gcr", "4", "5"]),
    ("how to read the 1541 error channel", ["15", "error", "input#"]),
    ("how to scratch or delete a disk file", ["s0:", "scratch", "delete"]),
    ("how to format a new 1541 floppy disk", ["n0:", "format", "new"]),
    ("why is the stock 1541 serial bus slow", ["slow", "iec", "serial", "shift"]),
    ("what is the 1530 datasette tape drive", ["1530", "datasette", "tape"]),

    # --- Ch 12 & 13: Zero Page, Memory Map & POKEs ---
    ("what is zero page address $00c6", ["$00c6", "198", "key", "buffer"]),
    ("where is screen memory located", ["$0400", "1024", "screen"]),
    ("what is free ram at $c000", ["$c000", "49152", "4 kb"]),
    ("what does poke 53280 do", ["53280", "$d020", "border"]),
    ("what does poke 53281 do", ["53281", "$d021", "background", "screen"]),
    ("what does poke 646 do", ["646", "$0286", "text", "color"]),
    ("how to disable run stop restore keys", ["808", "$0328", "run/stop", "restore"]),
    ("how to change uppercase lowercase with poke 53272", ["53272", "21", "23", "$d018"]),
    ("what is the irq vector at $0314", ["$0314", "$0315", "irq"]),
    ("what is the nmi vector at $0318", ["$0318", "$0319", "nmi"]),

    # --- Ch 14 & 15: Hardware Ports & Demoscene Tricks ---
    ("what is on the user port connector", ["user port", "pb", "pin", "cia2"]),
    ("what signals are on the iec serial port", ["atn", "clk", "data", "iec"]),
    ("what voltages does c64 power supply output", ["5v", "9vac", "psu", "power"]),
    ("how does an autostart cartridge work", ["cbm80", "$8000", "$8004", "cartridge"]),
    ("how to open top and bottom borders", ["$d011", "249", "251", "border"]),
    ("how to open side borders", ["$d016", "38", "40", "border"]),
    ("what is double raster irq stabilization", ["double", "irq", "jitter", "stable"]),
    ("what is flexible line distance fld", ["fld", "$d011", "badline"]),
    ("what is flexible line interpretation fli", ["fli", "color", "8x1", "badline"]),
    ("how does quarter square multiplication work", ["quarter", "square", "lut", "multiply"]),
    ("how to make a 16-bit random number lfsr", ["lfsr", "eor", "random"]),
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
]


def main() -> None:
    items = load_all_items()
    by_ch: Dict[int, List] = {c: [] for c in range(16)}
    for it in items:
        by_ch[it.ch].append(it)

    bf = Path("c64/gen_d64/bloom_4kb.bin").read_bytes()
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
        ch, t1, mg = run_router_with_gate(router, tids)
        if ch == REFUSAL_CLASS:
            nat_refused += 1
            fails.append((q, f"REFUSE(t1={t1},mg={mg})", "<REFUSAL>", expected_subs))
        else:
            sub, _ = run_int4_net(sub_encs[ch], tids, bucket_mask=0x1FF)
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
        ch, t1, mg = run_router_with_gate(router, tids)
        if ch == REFUSAL_CLASS:
            ood_pass += 1
        else:
            sub, _ = run_int4_net(sub_encs[ch], tids, bucket_mask=0x1FF)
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


if __name__ == "__main__":
    main()
