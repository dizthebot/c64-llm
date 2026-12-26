"""
Automated Quality Control (QC) Benchmark for C64 PROGRAMMER'S LLM (640 Topics).

Simulates the EXACT 6502 integer pipeline bit-for-bit:
  1. Exact 6502 tokenizer (STOPWORDS first -> 4 KB Bloom -> plural stem -> 2-Hash / UNK)
  2. Exact 6502 int4/int8 Top-Level Router (512 -> 24 -> 17)
  3. Exact 6502 int4/int8 Expert Sub-Encoder (512 -> 12 -> 40)
  4. Tests 100+ natural unseen human questions, OOD refusals, & stopword collisions!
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
    STOPWORDS,
    encode_prompt_2hash,
)


def run_int4_net(d: Dict[str, np.ndarray], tids: List[int]) -> Tuple[int, np.ndarray]:
    emb = d["emb_nib"].astype(np.int32)
    b1 = d["b1"].astype(np.int32)
    w2 = d["w2"].astype(np.int32)
    b2 = d["b2"].astype(np.int32)
    u = b1.copy()
    for t in tids:
        u += emb[t]
    h = np.clip(u, 0, 127)
    lg = ((w2 @ h) >> 5) + b2
    return int(np.argmax(lg)), lg


# Curated suite of ~85 realistic, UNSEEN natural human questions a C64 user asks!
# Format: (question, list_of_acceptable_substrings_in_answer_OR_chapter_ids)
NATURAL_QC: List[Tuple[str, List[str]]] = [
    # --- C64 Architecture & History ---
    ("how much memory does c64 have", ["64 kb", "64kb"]),
    ("how much ram does c64 have", ["64 kb", "64kb"]),
    ("how can i check free memory", ["fre"]),
    ("how much free basic memory do i have", ["fre", "38911"]),
    ("who created c64", ["tramiel", "yannes", "charpentier", "peddle"]),
    ("who invented the commodore 64", ["tramiel", "yannes", "charpentier", "peddle"]),
    ("when was c64 released", ["1982"]),
    ("how much did c64 cost", ["595", "$595"]),
    ("what cpu does c64 have", ["6510", "6502"]),
    ("how fast is the c64 cpu", ["mhz", "1.023", "0.985"]),
    ("what is the clock speed of c64", ["mhz", "1.023", "0.985"]),
    ("ntsc vs pal c64", ["ntsc", "pal"]),
    ("how many colors does c64 have", ["16"]),
    ("what resolutions does c64 support", ["320x200", "160x200", "40x25"]),
    ("what is screen size of c64", ["40x25", "320x200"]),
    ("what is petscii", ["petscii"]),
    ("what sound chip does c64 use", ["6581", "sid"]),
    ("what graphics chip does c64 use", ["vic", "6567", "6569"]),

    # --- 6510 CPU & Opcodes ---
    ("who designed the cpu", ["peddle", "6502", "6510"]),
    ("what are 6510 registers", ["6510", "a", "x", "y", "sp", "pc"]),
    ("what is zero page", ["zero page", "$0000", "$00ff"]),
    ("where is the stack", ["$0100", "$01ff", "stack"]),
    ("what does $0001 do", ["$0001", "bank", "loram", "hiram", "port"]),
    ("what is bank switching", ["$0001", "bank", "loram", "hiram"]),
    ("tell me about lda", ["lda"]),
    ("what does sta do", ["sta"]),
    ("how does jsr work", ["jsr"]),
    ("how does rts work", ["rts"]),
    ("what is rti", ["rti"]),
    ("how does adc work", ["adc"]),
    ("what does cmp do", ["cmp"]),
    ("what does beq do", ["beq"]),
    ("what does bne do", ["bne"]),
    ("what does sei do", ["sei"]),
    ("what does cli do", ["cli"]),
    ("what does pha do", ["pha"]),
    ("what does nop do", ["nop"]),

    # --- VIC-II & Sprites ---
    ("what is vic-ii", ["vic", "$d000"]),
    ("how to change border color", ["53280", "$d020", "border"]),
    ("how to change background color", ["53281", "$d021", "background", "screen"]),
    ("how to change text color", ["646", "$0286", "color", "chr$"]),
    ("where is screen memory", ["$0400", "1024", "screen"]),
    ("where is color ram", ["$d800", "55296", "color"]),
    ("how many sprites does c64 have", ["8", "sprite"]),
    ("how big is a sprite", ["24x21", "63", "64", "sprite"]),
    ("how to enable a sprite", ["$d015", "53269", "sprite"]),
    ("how to move a sprite", ["$d000", "$d010", "sprite", "x", "y"]),
    ("sprite collision detection", ["$d01e", "$d01f", "collision"]),
    ("what is a raster interrupt", ["raster", "$d012", "irq"]),
    ("what is a badline", ["badline", "40", "cycle"]),
    ("how to scroll screen smoothly", ["$d016", "$d011", "scroll"]),
    ("how to open top and bottom borders", ["$d011", "249", "251", "border"]),

    # --- SID 6581 ---
    ("how many channels does sid have", ["3", "voice", "sid"]),
    ("how many voices does sid have", ["3", "voice", "sid"]),
    ("what waveforms does sid have", ["triangle", "saw", "pulse", "noise"]),
    ("what is sid adsr", ["attack", "decay", "sustain", "release", "adsr"]),
    ("how to set sid volume", ["$d418", "54296", "volume"]),
    ("what is sid filter", ["filter", "$d415", "$d417", "$d418"]),
    ("what is ring modulation on sid", ["ring", "mod"]),
    ("who made sid", ["yannes", "bob"]),

    # --- BASIC V2 ---
    ("tell me about print", ["print"]),
    ("how to clear the screen", ["147", "chr$", "clear"]),
    ("how does a for loop work", ["for", "next"]),
    ("tell me about for", ["for", "next"]),
    ("tell me about goto", ["goto"]),
    ("tell me about gosub", ["gosub", "return"]),
    ("what is poke", ["poke"]),
    ("what is peek", ["peek"]),
    ("what is sys", ["sys"]),
    ("how to get keyboard input in basic", ["get", "input"]),
    ("what is mid$", ["mid$"]),
    ("what is chr$", ["chr$"]),
    ("how to generate random numbers", ["rnd", "random"]),
    ("what is fre(0)", ["fre"]),
    ("what is 10 print", ["10 print", "maze"]),

    # --- KERNAL, CIA, 1541, Ports & Memory ---
    ("what is kernal", ["kernal", "$e000", "$ff"]),
    ("what is chrout", ["chrout", "$ffd2"]),
    ("what is getin", ["getin", "$ffe4"]),
    ("what is cia", ["cia", "6526", "$dc00", "$dd00"]),
    ("how to read joystick", ["$dc00", "$dc01", "56320", "56321", "joystick"]),
    ("how to load from 1541 disk", ["load", ",8", "1541"]),
    ("how to list disk directory", ["load", "$", ",8", "list"]),
    ("what is 1541 bam", ["bam", "18", "track"]),
    ("what is poke 53280", ["53280", "$d020", "border"]),
    ("what is poke 53281", ["53281", "$d021"]),
    ("what is poke 646", ["646", "$0286", "color"]),
    ("user port pinout", ["user port", "pin", "pb"]),
    ("what is the pla chip", ["pla", "906114", "memory"]),
    ("what is datasette", ["datasette", "1530", "tape"]),
    # --- Extra Real-World Paraphrases (Unseen Phrasings!) ---
    ("tell me about the 6510", ["6510"]),
    ("tell me about sprites", ["sprite", "8"]),
    ("tell me about vic-ii", ["vic", "$d000"]),
    ("tell me about sid", ["sid", "6581"]),
    ("tell me about 1541", ["1541"]),
    ("tell me about kernal", ["kernal"]),
    ("tell me about basic", ["basic"]),
    ("how do i save a program to disk", ["save", ",8"]),
    ("how do i load a program from disk", ["load", ",8"]),
    ("what is the screen address", ["$0400", "1024"]),
    ("what is $d020", ["$d020", "53280", "border"]),
    ("what is $d021", ["$d021", "53281", "background"]),
    ("what is $d400", ["$d400", "54272", "sid"]),
    ("what is $ffd2", ["$ffd2", "chrout"]),
    ("what is if then in basic", ["if", "then"]),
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
    "sid filer",
    "who is president of usa",
    "what is bitcoin",
    "tell me about mars",
    "what is kubernetes",
    "foobar baz qux",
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

    # 1. Natural unseen human questions
    print("=" * 72)
    print(f"1. NATURAL UNSEEN HUMAN QUESTIONS ({len(NATURAL_QC)} queries)")
    print("=" * 72)
    nat_pass = 0
    nat_fails = []
    for q, expected_subs in NATURAL_QC:
        tids = encode_prompt_2hash(q, bf)
        ch, lg = run_int4_net(router, tids)
        if ch == REFUSAL_CLASS:
            ans = "<REFUSAL>"
            name = "REFUSE"
            ok = False
        else:
            sub, _ = run_int4_net(sub_encs[ch], tids)
            it = by_ch[ch][sub]
            ans = it.answer
            name = f"E{ch:02d}:{it.name}"
            al = ans.lower()
            ok = any(s in al for s in expected_subs)
        if ok:
            nat_pass += 1
        else:
            nat_fails.append((q, name, ans, expected_subs))
    print(f"Natural QC Score: {nat_pass}/{len(NATURAL_QC)} ({100*nat_pass/len(NATURAL_QC):.1f}%)\n")
    for q, name, ans, exp in nat_fails:
        print(f"  FAIL: {q!r:38s} -> [{name}] {ans}")
        print(f"        expected any of: {exp}")

    # 2. OOD Refusal QC
    print("\n" + "=" * 72)
    print(f"2. OUT-OF-DOMAIN REFUSAL QC ({len(OOD_QC)} queries)")
    print("=" * 72)
    ood_pass = 0
    for q in OOD_QC:
        tids = encode_prompt_2hash(q, bf)
        ch, _ = run_int4_net(router, tids)
        if ch == REFUSAL_CLASS:
            ood_pass += 1
        else:
            sub, _ = run_int4_net(sub_encs[ch], tids)
            it = by_ch[ch][sub]
            print(f"  LEAK: {q!r:32s} -> [E{ch:02d}:{it.name}] {it.answer}")
    print(f"OOD Refusal Score: {ood_pass}/{len(OOD_QC)} ({100*ood_pass/len(OOD_QC):.1f}%)")

    # 3. Stopword collision audit (C64 keywords eaten by STOPWORDS)
    c64_keywords = [
        "for", "next", "if", "then", "on", "or", "and", "not", "to", "do",
        "get", "run", "new", "list", "end", "let", "read", "data", "open",
        "close", "stop", "save", "load", "print", "poke", "peek", "sys",
        "step", "dim", "rem", "def", "wait", "usr", "cmd", "tab", "spc",
    ]
    eaten = [k for k in c64_keywords if k in STOPWORDS]
    print("\n" + "=" * 72)
    print(f"3. C64 KEYWORDS EATEN BY STOPWORDS: {eaten}")
    print("=" * 72)

    # 4. Exact-training-prompt full 640-topic end-to-end router + sub-encoder accuracy
    tot_p = 0
    ok_r = 0
    ok_both = 0
    for ch in range(16):
        for sub_idx, it in enumerate(by_ch[ch]):
            for p in it.prompts:
                tids = encode_prompt_2hash(p, bf)
                pc, _ = run_int4_net(router, tids)
                tot_p += 1
                if pc == ch:
                    ok_r += 1
                    ps, _ = run_int4_net(sub_encs[ch], tids)
                    if ps == sub_idx:
                        ok_both += 1
    print(f"\n4. FULL 640-TOPIC TRAINING PROMPTS ({tot_p} prompts):")
    print(f"   Router exact: {ok_r}/{tot_p} ({100*ok_r/tot_p:.2f}%)")
    print(f"   Router + Sub-Encoder exact: {ok_both}/{tot_p} ({100*ok_both/tot_p:.2f}%)")


if __name__ == "__main__":
    main()
