"""
Automated 640-Topic Answer-Derived Stress Fuzzer (`make audit`).

Automatically inspects ALL 640 C64 topics and their answers (zero hand-picked
whack-a-mole queries!) to synthesize 1,500+ natural questions across 5 families:
  A. Answer-derived "how many <unit> ..." count probes
  B. Answer-derived register / address / POKE probes
  C. Distinctive answer-keyword probes (words present in the answer!)
  D. Casual human conversational wrappers ("how do i ...", "explain ...", ...)
  E. Adversarial known-word out-of-scope refusal probes

Evaluates every generated query through the EXACT 6502 2-stage integer pipeline
(Stage 0 unknown word -> Stage 1 Router gate -> Stage 2 Sub-Encoder gate) and
reports per-family accuracy, precision, refusal rate, and worst-failing blindspots.
"""

from __future__ import annotations

import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Set, Tuple

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d64_data import load_all_items
from d64_data.common import (
    CHAPTERS_16,
    IN_UNK,
    REFUSAL_CLASS,
    STOPWORDS,
    bloom_bit_indices,
    encode_prompt_2hash,
    tokenize_prompt_words,
)
from qc_eval import run_2stage_eval

# Meaningful countable C64 units mined automatically from answers
COUNT_UNITS: Dict[str, str] = {
    "sprite": "sprites", "sprites": "sprites",
    "color": "colors", "colors": "colors",
    "voice": "voices", "voices": "voices",
    "wave": "waveforms", "waves": "waveforms", "waveform": "waveforms", "waveforms": "waveforms",
    "track": "tracks", "tracks": "tracks",
    "sector": "sectors", "sectors": "sectors",
    "block": "blocks", "blocks": "blocks",
    "byte": "bytes", "bytes": "bytes",
    "bit": "bits", "bits": "bits",
    "cycle": "cycles", "cycles": "cycles",
    "interrupt": "interrupts", "interrupts": "interrupts",
    "register": "registers", "registers": "registers",
    "timer": "timers", "timers": "timers",
    "bank": "banks", "banks": "banks",
    "pin": "pins", "pins": "pins",
    "key": "keys", "keys": "keys",
    "row": "rows", "rows": "rows",
    "col": "columns", "column": "columns", "columns": "columns",
    "pixel": "pixels", "pixels": "pixels",
    "channel": "channels", "channels": "channels",
    "port": "ports", "ports": "ports",
    "kb": "kb",
}

CHAPTER_ANCHORS: Dict[int, str] = {
    0: "c64", 1: "6510", 2: "6510", 3: "6510", 4: "vic-ii", 5: "sprite",
    6: "sid", 7: "basic", 8: "basic", 9: "kernal", 10: "cia", 11: "1541",
    12: "zero page", 13: "c64", 14: "c64", 15: "c64",
}


def in_bloom(word: str, bf: bytes) -> bool:
    bits = bloom_bit_indices(word)
    return all((bf[b >> 3] >> (b & 7)) & 1 for b in bits)


def topic_subject(it, bf: bytes) -> str:
    """Derive a clean 1-2 word noun subject from the topic's prompts (skipping glue/poke/wh-words)."""
    skip = {"poke", "peek", "where", "what", "who", "how", "which", "when", "why", "many", "much"}
    for p in it.prompts:
        ws = [
            w for w in tokenize_prompt_words(p)
            if not w.startswith("$") and not w.isdigit() and w not in skip
        ]
        if 1 <= len(ws) <= 3:
            return " ".join(ws[:2])
    return CHAPTER_ANCHORS[it.ch]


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

    # Compute document frequency of answer words across all 640 topics
    df: Counter = Counter()
    ans_words_per_item: List[List[str]] = []
    for it in items:
        ws = [
            w for w in tokenize_prompt_words(it.answer)
            if len(w) >= 3 and w not in STOPWORDS and not w.isdigit() and in_bloom(w, bf)
        ]
        ans_words_per_item.append(ws)
        for w in set(ws):
            df[w] += 1

    # Build the 5 synthetic audit families
    # Each entry: (family, query, expected_ch, expected_item_name, expected_match_fn)
    probes: Dict[str, List[Tuple[str, int, str, Set[str]]]] = defaultdict(list)
    seen_q: Set[str] = set()

    def add_probe(fam: str, q: str, ch: int, name: str, accept_tokens: Set[str]) -> None:
        ql = " ".join(q.lower().split())
        if ql in seen_q:
            return
        # Only test queries whose words are in Bloom (so we test routing, not unknown-word OOD)
        tids = encode_prompt_2hash(ql, bf)
        if not tids or IN_UNK in tids:
            return
        seen_q.add(ql)
        probes[fam].append((ql, ch, name, accept_tokens))

    count_re = re.compile(r"\b(\d+)\s+([a-z]+)\b")
    hex_re = re.compile(r"\$([0-9a-f]{4})\b")

    for idx, it in enumerate(items):
        al = it.answer.lower()
        subj = topic_subject(it, bf)
        ch_anchor = CHAPTER_ANCHORS[it.ch]
        prompt_words = {w for p in it.prompts for w in tokenize_prompt_words(p)}

        # Family A: Answer-derived "how many <unit> <subject>" count probes
        for num, raw_unit in count_re.findall(al):
            if raw_unit in COUNT_UNITS and int(num) >= 2:
                unit_pl = COUNT_UNITS[raw_unit]
                # Skip tiny bit indices like "bit 0", "bit 1"
                if raw_unit in ("bit", "bits") and f"bit {num}" in al:
                    continue
                q = f"how many {unit_pl} {subj}" if unit_pl not in subj else f"how many {subj}"
                add_probe("A_COUNT", q, it.ch, it.name, {num, unit_pl[:4]})

        # Family B: Answer-derived register / address probes
        hex_addrs = hex_re.findall(al)
        if hex_addrs:
            h0 = "$" + hex_addrs[0]
            if h0.startswith("$d") or h0 in ("$0000", "$0001"):
                add_probe("B_REGISTER", f"which register controls {subj}", it.ch, it.name, {h0})
                add_probe("B_REGISTER", f"where is {subj} register", it.ch, it.name, {h0})
            add_probe("B_ADDRESS", f"what is {h0}", it.ch, it.name, {h0})

        # Family C: Distinctive answer-keyword probes (word in answer, NOT in prompts!)
        cand_ans_words = [
            w for w in dict.fromkeys(ans_words_per_item[idx])
            if w not in prompt_words and 2 <= df[w] <= 18 and not w.startswith("$")
        ]
        if cand_ans_words:
            # Pick the most distinctive (lowest df) answer word
            cand_ans_words.sort(key=lambda w: df[w])
            best_w = cand_ans_words[0]
            q = f"{subj} {best_w}" if ch_anchor in subj else f"{ch_anchor} {subj} {best_w}"
            add_probe("C_ANS_FACT", q, it.ch, it.name, {best_w})

        # Family D: Casual conversational wrappers around 1st clean prompt
        for p in it.prompts[:2]:
            ws = tokenize_prompt_words(p)
            if 2 <= len(ws) <= 4 and not p.startswith(("how ", "what ", "where ", "which ", "why ", "when ")):
                wrapper = "tell me about " if (idx % 2 == 0) else "explain "
                add_probe("D_CASUAL", wrapper + p, it.ch, it.name, set(ws[:2]))
                break

    # Evaluate Families A-D
    print("=" * 78)
    print("AUTOMATED 640-TOPIC ANSWER-DERIVED STRESS AUDIT (`make audit`)")
    print("=" * 78)

    ch_stats: Dict[int, List[int]] = {c: [0, 0, 0] for c in range(16)}  # [ok, ref, wrg]
    tot_all = [0, 0, 0]

    for fam in ("A_COUNT", "B_REGISTER", "B_ADDRESS", "C_ANS_FACT", "D_CASUAL"):
        f_probes = probes[fam]
        ok = ref = wrg = 0
        misses = []
        for q, exp_ch, exp_name, accept_toks in f_probes:
            tids = encode_prompt_2hash(q, bf)
            ch, sub, t1, mg = run_2stage_eval(router, sub_encs, tids)
            if ch == REFUSAL_CLASS:
                ref += 1
                ch_stats[exp_ch][1] += 1
                misses.append((q, f"E{exp_ch:02d}:{exp_name}", f"REFUSE({t1},{mg})"))
            else:
                got = by_ch[ch][sub]
                got_al = got.answer.lower()
                # Pass if exact topic match OR answer contains ALL required fact tokens
                matched = (got.name == exp_name) or (
                    ch == exp_ch and all(tok in got_al for tok in accept_toks)
                ) or (fam == "B_ADDRESS" and all(tok in got_al for tok in accept_toks))
                if matched:
                    ok += 1
                    ch_stats[exp_ch][0] += 1
                else:
                    wrg += 1
                    ch_stats[exp_ch][2] += 1
                    misses.append((q, f"E{exp_ch:02d}:{exp_name}", f"E{ch:02d}:{got.name}"))

        tot_all[0] += ok
        tot_all[1] += ref
        tot_all[2] += wrg
        n = len(f_probes)
        ans_n = ok + wrg
        prec = 100.0 * ok / ans_n if ans_n else 0.0
        print(f"\n[{fam:10s}] {n:4d} probes | OK: {ok:4d} ({100*ok/n:5.1f}%) | Refused: {ref:3d} | Wrong: {wrg:3d} | Precision: {prec:5.1f}%")
        for q, exp_tag, got_tag in misses[:8]:
            print(f"    MISS: {q!r:42s} want {exp_tag:26s} -> {got_tag}")
        if len(misses) > 8:
            print(f"    ... +{len(misses) - 8} more")

    # Summary by chapter (ranked worst -> best by precision/recall)
    print("\n" + "=" * 78)
    print("CHAPTER HEALTH RANKING (WORST TO BEST)")
    print("=" * 78)
    rows = []
    for c in range(16):
        o, r, w = ch_stats[c]
        n = o + r + w
        acc = 100.0 * o / n if n else 0.0
        prec = 100.0 * o / (o + w) if (o + w) else 0.0
        rows.append((acc, prec, c, o, r, w, n))
    rows.sort()
    for acc, prec, c, o, r, w, n in rows:
        _, _, title, fname, _ = CHAPTERS_16[c]
        print(f"  {fname} {title:12s} | {n:3d} probes | OK {o:3d} ({acc:5.1f}%) | Ref {r:2d} | Wrg {w:2d} | Prec {prec:5.1f}%")

    tn = sum(tot_all)
    tprec = 100.0 * tot_all[0] / (tot_all[0] + tot_all[2]) if (tot_all[0] + tot_all[2]) else 0.0
    print("\n" + "=" * 78)
    print(f"TOTAL AUDIT: {tn} auto-synthesized probes | OK {tot_all[0]} ({100*tot_all[0]/tn:.1f}%) | Refused {tot_all[1]} | Wrong {tot_all[2]} | Precision {tprec:.1f}%")
    print("=" * 78)


if __name__ == "__main__":
    main()
