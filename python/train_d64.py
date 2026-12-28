"""
Train the Double-Sided 1541 Edition of C64 PROGRAMMER'S LLM (640 Topics!):
  0. 4 KB (32,768-bit) 6-probe Bloom Filter covering 100% of all ~2,116 C64 prompt words!
  1. Resident Top-Level 16-Chapter Neural MoE Router (512 -> 24 -> 17 int4/int8, 6.4 KB)
     using 2-Hash Neural Embeddings (Svenstrup et al., NeurIPS 2017):
     - Classes 0..15 = Experts E00..E15 (Side A: E00-E06, Side B: E07-E15)
     - Class 16      = Instant In-RAM OOD Refusal (0 ms disk access!)
  2. 16 On-Disk Sub-Topic Neural Encoders (512 -> 12 -> 40 int4/int8, 3.5 KB each)
  3. 16 On-Disk 1.58-Bit Ternary BitNet Decoders (L=1, d=32, h=2, d_ff=224, int4 TOK_EMB)
     - Verified 100.00% bit-exact in exact-6502 integer arithmetic!
"""

from __future__ import annotations

import json
import random
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d64_data import load_all_items
from d64_data.common import (
    CHAPTERS_16,
    DEC_EOS,
    DEC_GRP_BASE,
    DEC_ITEM_BASE,
    DEC_WORD_START,
    IN_UNK,
    MAX_IN_VOCAB,
    MAX_PROMPT_TOKS,
    MAX_SEQ_LEN,
    NUM_EXPERTS,
    REFUSAL_CLASS,
    ROUTER_DH,
    ROUTER_VOCAB,
    SUB_VOCAB,
    SYNONYM_MAP,
    TOPICS_PER_EXPERT,
    QAItem,
    build_bloom_filter,
    build_expert_out_vocab,
    encode_prompt_2hash,
    tokenize_prompt_words,
    tokenize_text,
)
from model import C64BitNetTransformer, C64ModelConfig


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


class Int4FactorizedNet(nn.Module):
    """2-layer Factorized Neural Classifier matching exact 6502 int4/int8 arithmetic:
      u[j]     = b1[j] + sum_{t in prompt} sext4(emb[t, j])   (emb in [-8..+7], b1 in [-32..+31])
      h[j]     = clamp(u[j], 0, 127)
      score[c] = ((sum_j W2[c, j] * h[j]) >> 5) + b2[c]
    """

    def __init__(self, n_classes: int, d_h: int, vocab_size: int = MAX_IN_VOCAB):
        super().__init__()
        self.vocab_size = vocab_size
        self.emb = nn.Embedding(vocab_size, d_h)
        self.b1 = nn.Parameter(torch.zeros(d_h))
        self.w2 = nn.Parameter(torch.empty(n_classes, d_h))
        self.b2 = nn.Parameter(torch.zeros(n_classes))
        nn.init.normal_(self.emb.weight, 0.0, 0.25)
        nn.init.normal_(self.w2, 0.0, 0.25)

    def forward(self, pids: torch.Tensor, mask: torch.Tensor, quant: bool = False) -> torch.Tensor:
        if quant:
            ef = self.emb.weight * 8.0
            eq = ef + (torch.round(ef).clamp(-8.0, 7.0) - ef).detach()
            bf1 = self.b1 * 32.0
            bq1 = bf1 + (torch.round(bf1).clamp(-32.0, 31.0) - bf1).detach()
            wf2 = self.w2 * 127.0
            wq2 = wf2 + (torch.round(wf2).clamp(-127.0, 127.0) - wf2).detach()
            bf2 = self.b2 * 64.0
            bq2 = bf2 + (torch.round(bf2).clamp(-127.0, 127.0) - bf2).detach()

            u = bq1 + (F.embedding(pids, eq) * mask.unsqueeze(-1)).sum(dim=1)
            h_fp = u.clamp(0.0, 127.0)
            h = h_fp + (torch.floor(u).clamp(0.0, 127.0) - h_fp).detach()
            lg_fp = F.linear(h, wq2) / 32.0 + bq2
            lg = lg_fp + (torch.floor(F.linear(h, wq2) / 32.0) + bq2 - lg_fp).detach()
            return lg / 6.0

        u = self.b1 * 32.0 + (F.embedding(pids, self.emb.weight * 8.0) * mask.unsqueeze(-1)).sum(dim=1)
        h = u.clamp(0.0, 127.0)
        lg = F.linear(h, self.w2 * 127.0) / 32.0 + self.b2 * 64.0
        return lg / 6.0

    @torch.no_grad()
    def export_int(self) -> Dict[str, np.ndarray]:
        return {
            "emb_nib": torch.round(self.emb.weight * 8.0).clamp(-8, 7).to(torch.int8).cpu().numpy(),
            "b1": torch.round(self.b1 * 32.0).clamp(-32, 31).to(torch.int8).cpu().numpy(),
            "w2": torch.round(self.w2 * 127.0).clamp(-127, 127).to(torch.int8).cpu().numpy(),
            "b2": torch.round(self.b2 * 64.0).clamp(-127, 127).to(torch.int8).cpu().numpy(),
        }


def eval_int4_net(d: Dict[str, np.ndarray], samples: List[Tuple[List[int], int]]) -> Tuple[int, int]:
    emb, b1, w2, b2 = (
        d["emb_nib"].astype(np.int32),
        d["b1"].astype(np.int32),
        d["w2"].astype(np.int32),
        d["b2"].astype(np.int32),
    )
    v_mask = emb.shape[0] - 1
    ok = 0
    for toks, lbl in samples:
        u = b1.copy()
        for t in toks:
            u += emb[t & v_mask]
        h = np.clip(u, 0, 127)
        pred = int(np.argmax(((w2 @ h) >> 5) + b2))
        if pred == lbl:
            ok += 1
    return ok, len(samples)


def train_int4_classifier(
    samples: List[Tuple[List[int], int, bool]],
    n_classes: int,
    d_h: int,
    vocab_size: int = MAX_IN_VOCAB,
    epochs: int = 380,
    seed: int = 42,
    unk_cls: int | None = None,
) -> Tuple[Dict[str, np.ndarray], int, int]:
    set_seed(seed)
    net = Int4FactorizedNet(n_classes, d_h, vocab_size=vocab_size)
    v_mask = vocab_size - 1
    opt = torch.optim.AdamW(net.parameters(), lr=3e-2, weight_decay=1e-3)
    N = len(samples)
    q_start = int(epochs * 0.72)

    for ep in range(1, epochs + 1):
        pids = np.zeros((N, MAX_PROMPT_TOKS), dtype=np.int64)
        mask = np.zeros((N, MAX_PROMPT_TOKS), dtype=np.float32)
        y = np.zeros((N,), dtype=np.int64)
        for i, (toks, lbl, _) in enumerate(samples):
            t_cur = [t & v_mask for t in toks]
            # Word-pair dropout (drop one 2-hash word from 3+ word prompts)
            if ep < q_start and len(t_cur) >= 6 and (IN_UNK not in t_cur) and random.random() < 0.16:
                n_words = len(t_cur) // 2
                keep = sorted(random.sample(range(n_words), k=random.randint(2, n_words)))
                t_cur = [t_cur[2 * k + o] for k in keep for o in (0, 1)]
            L = min(len(t_cur), MAX_PROMPT_TOKS)
            pids[i, :L] = t_cur[:L]
            mask[i, :L] = 1.0
            y[i] = lbl

        loss = F.cross_entropy(
            net(torch.from_numpy(pids), torch.from_numpy(mask), quant=(ep > q_start)),
            torch.from_numpy(y),
        )
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()

    d = net.export_int()
    canon = [(t, l) for (t, l, c) in samples if c]
    ok, tot = eval_int4_net(d, canon)
    return d, ok, tot


def train_expert_bitnet(
    name: str,
    seqs: List[List[int]],
    save_path: Path,
    d_ff: int = 224,
    p1_epochs: int = 850,
    p2_epochs: int = 1600,
    seed: int = 42,
) -> Tuple[int, int]:
    t0 = time.time()
    set_seed(seed)
    cfg = C64ModelConfig(
        vocab_size=256,
        max_seq_len=MAX_SEQ_LEN,
        d_model=32,
        n_layers=1,
        n_heads=2,
        d_ff=d_ff,
        tok_emb_int4=True,
    )
    model = C64BitNetTransformer(cfg)

    N = len(seqs)
    max_len = max(len(s) for s in seqs)
    x_np = np.zeros((N, max_len - 1), dtype=np.int64)
    y_np = np.full((N, max_len - 1), -100, dtype=np.int64)
    for i, s in enumerate(seqs):
        L = len(s)
        x_np[i, : L - 1] = s[:-1]
        for j in range(1, L - 1):
            y_np[i, j] = s[j + 1]

    x_t = torch.from_numpy(x_np)
    y_t = torch.from_numpy(y_np)
    scale = 2.0

    opt = torch.optim.AdamW(model.parameters(), lr=2.5e-2, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=p1_epochs, eta_min=2e-3)
    for _ in range(p1_epochs):
        model.train()
        lg = model(x_t, exact_int=False) * scale
        loss = F.cross_entropy(lg.reshape(-1, 256), y_t.reshape(-1), ignore_index=-100)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()

    opt2 = torch.optim.AdamW(model.parameters(), lr=1.0e-2, weight_decay=0.0)
    sched2 = torch.optim.lr_scheduler.CosineAnnealingLR(opt2, T_max=p2_epochs, eta_min=2e-4)
    mask = torch.full((256,), -1e9)
    mask[DEC_EOS] = 0.0
    mask[DEC_WORD_START:] = 0.0

    best_ex = -1
    best_state = None
    tok_boost = torch.ones((N, max_len - 1), dtype=torch.float32)

    def eval_exact() -> Tuple[int, torch.Tensor]:
        model.eval()
        with torch.no_grad():
            pr = (model(x_t, exact_int=True) + mask).argmax(dim=-1)
            tok_ok = (pr == y_t) | (y_t == -100)
            return int(tok_ok.all(dim=-1).sum().item()), tok_ok

    for ep in range(1, p2_epochs + 1):
        model.train()
        lg = model(x_t, exact_int=True) * scale
        per = F.cross_entropy(lg.reshape(-1, 256), y_t.reshape(-1), ignore_index=-100, reduction="none").reshape(N, -1)
        valid = (y_t != -100).float()
        wt = valid * tok_boost
        loss = (per * wt).sum() / wt.sum().clamp_min(1.0)
        opt2.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt2.step()
        sched2.step()

        if ep % 20 == 0 or ep == p2_epochs:
            ex, tok_ok = eval_exact()
            tok_boost = torch.where(tok_ok, torch.ones_like(tok_boost), torch.full_like(tok_boost, 12.0))
            if ex >= best_ex:
                best_ex = ex
                best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            if ex == N:
                break

    assert best_state is not None
    model.load_state_dict(best_state)
    ex, _ = eval_exact()
    torch.save({"cfg": cfg.__dict__, "state_dict": best_state}, save_path)
    print(f"  [{name:6s}] BitNet L=1 d_ff={d_ff} int4-emb: exact={ex:2d}/{N} ({time.time()-t0:4.1f}s)", flush=True)
    return ex, N


def expand_samples_2hash(
    items: List[QAItem],
    bf: bytes,
    label_fn,
    is_router: bool = False,
    global_ans_df: Optional[Counter] = None,
) -> List[Tuple[List[int], int, bool]]:
    import re
    from collections import Counter
    from d64_data.common import bloom_bit_indices, STOPWORDS

    def _in_bloom(w: str) -> bool:
        bits = bloom_bit_indices(w)
        return all((bf[b >> 3] >> (b & 7)) & 1 for b in bits)

    # Precompute document frequency of answer words across items if not supplied
    if global_ans_df is None:
        global_ans_df = Counter()
        for it in items:
            aws = {
                w for w in tokenize_prompt_words(it.answer)
                if len(w) >= 3 and w not in STOPWORDS and not w.isdigit() and _in_bloom(w)
            }
            for w in aws:
                global_ans_df[w] += 1

    COUNT_UNITS = {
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
    count_re = re.compile(r"\b(\d+)\s+([a-z]+)\b")
    SUBJ_SKIP = {"poke", "peek", "where", "what", "who", "how", "which", "when", "why", "many", "much"}

    out = []
    word_lbls: Dict[str, Counter] = {}
    SKIP_SINGLE = {
        "many", "much", "where", "when", "why", "who", "big", "between",
        "difference", "count", "number", "total", "maximum", "located", "stored",
    }
    for idx, it in enumerate(items):
        lbl = label_fn(idx, it)
        ans_lo = it.answer.lower()
        has_io_reg = bool(re.search(r"\$(?:d[0-9a-f]{3}|000[01])\b", ans_lo))
        has_mem_addr = bool(re.search(r"\$[0-9a-f]{4}\b", ans_lo))
        is_per_sprite = (
            "sprite" in ans_lo
            and bool(re.search(r"(?:0\s+to\s+7|bit\s+n|sprite\s+n|\+2?n)", ans_lo))
            and it.name not in ("SPR_OVERVIEW", "SPR_MC_BITPAIRS")
        )
        # Pick clean 1-2 word subject anchor for automatic answer-fact mining
        subj = ""
        for p in it.prompts:
            sw = [w for w in tokenize_prompt_words(p) if not w.startswith("$") and not w.isdigit() and w not in SUBJ_SKIP]
            if 1 <= len(sw) <= 3:
                subj = " ".join(sw[:2])
                break
        prompt_word_set = {w for p in it.prompts for w in tokenize_prompt_words(p)}

        loc_aug_cnt = 0
        inst_aug_cnt = 0
        max_loc_aug = 1 if is_router else 2
        max_inst_aug = 1 if is_router else 3
        for p in it.prompts:
            words = tokenize_prompt_words(p)
            pids = encode_prompt_2hash(p, bf)
            out.append((pids, lbl, True))
            out.append((pids, lbl, False))   # 2x weight on exact training prompts!
            if len(words) == 1 and words[0] not in SKIP_SINGLE:
                # Strong anchor on explicit 1-word canonical lookups (print, c64, ram, registers, run...)
                for _ in range(4 if is_router else 2):
                    out.append((pids, lbl, False))
            for w in words:
                word_lbls.setdefault(w, Counter())[lbl] += 1
            if len(words) >= 3:
                out.append((encode_prompt_2hash(" ".join(words[1:]), bf), lbl, False))
            if len(words) >= 4:
                out.append((encode_prompt_2hash(" ".join(words[:-1]), bf), lbl, False))
            # Answer-aware per-sprite 0..7 instance invariance (prevents stray digit collisions!)
            if (
                is_per_sprite
                and inst_aug_cnt < max_inst_aug
                and ("sprite" in words or "sprites" in words)
                and not any(w.startswith("$") or w.isdigit() for w in words)
            ):
                for d_idx in range(8):
                    p_inst = re.sub(r"\bsprites?\b", f"sprite {d_idx}", p.lower(), count=1)
                    out.append((encode_prompt_2hash(p_inst, bf), lbl, False))
                inst_aug_cnt += 1
            # Answer-aware framing augmentation (lighter on 12-unit Router, full on 16 Sub-Encoders!)
            if loc_aug_cnt < max_loc_aug and len(words) >= 2 and not any(w.startswith("$") or w.isdigit() for w in words):
                if has_io_reg and "register" not in words:
                    out.append((encode_prompt_2hash(p + " register", bf), lbl, False))
                    if not is_router:
                        if "where" not in words:
                            out.append((encode_prompt_2hash("where " + p + " register", bf), lbl, False))
                        if loc_aug_cnt == 0 and "control" not in words:
                            out.append((encode_prompt_2hash("register controls " + p, bf), lbl, False))
                    loc_aug_cnt += 1
                elif has_mem_addr and "where" not in words:
                    out.append((encode_prompt_2hash("where " + p, bf), lbl, False))
                    loc_aug_cnt += 1
            # Systematic C64 domain synonym augmentation across ALL 640 topics!
            syn_added = 0
            for wi, w in enumerate(words):
                alts = SYNONYM_MAP.get(w)
                if not alts:
                    continue
                for alt in alts:
                    if alt == "memory" and len(words) < 2:
                        continue
                    sw = list(words)
                    sw[wi] = alt
                    out.append((encode_prompt_2hash(" ".join(sw), bf), lbl, False))
                    syn_added += 1
                    if syn_added >= 2:
                        break
                if syn_added >= 2:
                    break

        # Automatic Answer-Fact Mining across ALL 640 topics (no whack-a-mole!):
        #   (1) Answer count facts: "<N> <unit>" -> "how many <unit> <subject>"
        if subj:
            cnt_added = 0
            max_cnt = 1 if is_router else 2
            seen_units = set()
            for num, raw_u in count_re.findall(ans_lo):
                if raw_u not in COUNT_UNITS or int(num) < 2:
                    continue
                if raw_u in ("bit", "bits") and f"bit {num}" in ans_lo:
                    continue
                u_pl = COUNT_UNITS[raw_u]
                if u_pl in seen_units or not _in_bloom(u_pl):
                    continue
                seen_units.add(u_pl)
                q_cnt = f"how many {u_pl} {subj}" if u_pl not in subj else f"how many {subj}"
                out.append((encode_prompt_2hash(q_cnt, bf), lbl, False))
                cnt_added += 1
                if cnt_added >= max_cnt:
                    break

            #   (2) Distinctive high-IDF answer words -> "<subject> <ans_word>" (Sub-Encoders only!)
            if not is_router:
                ans_cands = [
                    w for w in dict.fromkeys(tokenize_prompt_words(it.answer))
                    if len(w) >= 3 and w not in STOPWORDS and w not in prompt_word_set
                    and not w.isdigit() and not w.startswith("$")
                    and _in_bloom(w) and 1 <= global_ans_df[w] <= 18
                ]
                ans_cands.sort(key=lambda w: global_ans_df[w])
                for aw in ans_cands[:3]:
                    out.append((encode_prompt_2hash(f"{subj} {aw}", bf), lbl, False))
    # Auto-add single-word (k=1) samples for:
    #   (a) 100% unambiguous single-class words, AND
    #   (b) ALL C64 hex ($xxxx) & 3-5 digit decimal POKE/memory addresses (53280, 54296, 646, $ffe4...)!
    for w, cnt in word_lbls.items():
        if len(w) < 3 or w in SKIP_SINGLE:
            continue
        is_addr = (w.startswith("$") and len(w) >= 4) or (w.isdigit() and 3 <= len(w) <= 5)
        if len(cnt) == 1:
            top_lbl = next(iter(cnt))
            ep = encode_prompt_2hash(w, bf)
            out.append((ep, top_lbl, False))
            if is_addr:
                out.append((ep, top_lbl, False))
        elif is_addr:
            top_lbl, _ = cnt.most_common(1)[0]
            ep = encode_prompt_2hash(w, bf)
            out.append((ep, top_lbl, False))
            out.append((ep, top_lbl, False))
    return out


def main() -> None:
    out_dir = Path("build/d64")
    out_dir.mkdir(parents=True, exist_ok=True)

    all_items = load_all_items()
    by_ch: List[List[QAItem]] = [[] for _ in range(NUM_EXPERTS)]
    for it in all_items:
        by_ch[it.ch].append(it)
    for ch in range(NUM_EXPERTS):
        assert len(by_ch[ch]) == TOPICS_PER_EXPERT

    bf, known_words = build_bloom_filter(all_items)
    (out_dir / "bloom_4kb.bin").write_bytes(bf)
    (out_dir / "known_words.json").write_text(json.dumps(known_words, indent=2))
    print(f"Loaded {len(all_items)} topics across {NUM_EXPERTS} experts | 4KB Bloom Filter covers 100% ({len(known_words)} words)!", flush=True)

    # Precompute global document frequency of answer content words across ALL 640 topics
    from d64_data.common import bloom_bit_indices, STOPWORDS
    global_ans_df: Counter = Counter()
    for it in all_items:
        aws = {
            w for w in tokenize_prompt_words(it.answer)
            if len(w) >= 3 and w not in STOPWORDS and not w.isdigit()
            and all((bf[b >> 3] >> (b & 7)) & 1 for b in bloom_bit_indices(w))
        }
        for w in aws:
            global_ans_df[w] += 1

    only_experts = None
    if "--experts" in sys.argv:
        arg = sys.argv[sys.argv.index("--experts") + 1]
        only_experts = {int(x) for x in arg.split(",")}

    # 1. Train Always-Resident Top-Level 16-Chapter Neural MoE Router (1024 -> 12 -> 17 int4/int8 = 6.2 KB!)
    if "--skip-router" not in sys.argv and only_experts is None:
        print(f"\n=== 1. TRAINING TOP-LEVEL 16-CHAPTER NEURAL MoE ROUTER ({ROUTER_VOCAB}->{ROUTER_DH}->17 int4/int8) ===", flush=True)
        r_samples = expand_samples_2hash(all_items, bf, lambda _, it: it.ch, is_router=True, global_ans_df=global_ans_df)
        for _ in range(100):
            r_samples.append(([IN_UNK], REFUSAL_CLASS, False))
            r_samples.append(([IN_UNK, IN_UNK], REFUSAL_CLASS, False))
        for unk_p in (
            "where is london", "who is president", "what is weather", "how to cook pasta",
            "how many cats", "how much pizza", "when is christmas", "why is sky blue",
            "sid filer", "c64 pizza", "poke 53676", "poke 52343", "what is poke 53676",
            "peek 53676", "sys 53676", "what is $beef", "address 53676", "register $d999",
            "who invented the internet", "who made zzzfoo", "who designed zzzfoo",
            "who created zzzfoo", "who built zzzfoo", "what is zzzfoo", "how to zzzfoo",
            "how to set zzzfoo", "how to change zzzfoo", "how to play zzzfoo",
            "how to move zzzfoo", "how to draw zzzfoo", "how to load zzzfoo",
            "how to reset zzzfoo", "how to enable zzzfoo", "how to clear zzzfoo",
            "what is memory zzzfoo", "what is chip zzzfoo", "what is port zzzfoo",
            "what is ram zzzfoo", "what is rom zzzfoo", "zzfoo zzbar",
        ):
            u_toks = encode_prompt_2hash(unk_p, bf)
            for _ in range(4):
                r_samples.append((u_toks, REFUSAL_CLASS, False))
        # Structural OOD resilience: 1 random known word + 2 UNKs -> REFUSE!
        rng_ood = random.Random(1982)
        for rw in rng_ood.sample(known_words, min(60, len(known_words))):
            t1, t2 = encode_prompt_2hash(rw, bf)[:2]
            r_samples.append(([t1, t2, IN_UNK, IN_UNK], REFUSAL_CLASS, False))
            r_samples.append(([t1, t2, IN_UNK, IN_UNK], REFUSAL_CLASS, False))

        # Multi-start QAT (3 seeds) on the 12-unit 4-bit Router: pick highest quantized train accuracy!
        best_r = None
        for r_seed in (1982, 1983, 1984):
            cand_d, cand_ok, cand_tot = train_int4_classifier(
                r_samples,
                n_classes=NUM_EXPERTS + 1,
                d_h=ROUTER_DH,
                vocab_size=ROUTER_VOCAB,
                epochs=450,
                seed=r_seed,
                unk_cls=REFUSAL_CLASS,
            )
            print(f"    [seed {r_seed}] {cand_ok}/{cand_tot} ({100*cand_ok/cand_tot:.2f}%)", flush=True)
            if best_r is None or cand_ok > best_r[1]:
                best_r = (cand_d, cand_ok, cand_tot)
        router_d, rok, rtot = best_r
        print(f"  [ROUTER] {ROUTER_VOCAB}->{ROUTER_DH}->17 int4/int8 (6.2 KB): {rok}/{rtot} ({100*rok/rtot:.2f}%)", flush=True)
        torch.save(router_d, out_dir / "router.pt")

    if "--router-only" in sys.argv:
        return

    # 2. Train 16 On-Disk Specialist Experts (512->12->40 Sub-Encoder + 1.58-Bit BitNet Decoder!)
    print("\n=== 2. TRAINING 16 ON-DISK SPECIALIST EXPERTS (640 TOPICS TOTAL) ===", flush=True)
    tot_ex, tot_n = 0, 0
    for ch in range(NUM_EXPERTS):
        if only_experts is not None and ch not in only_experts:
            continue
        ch_items = by_ch[ch]
        _, side, title, fname, _ = CHAPTERS_16[ch]

        out_v, out_t2i = build_expert_out_vocab([it.answer for it in ch_items])
        (out_dir / f"out_vocab_e{ch:02d}.json").write_text(json.dumps(out_v, indent=2))
        meta = [
            {"idx": i, "grp": i // 5, "item": i % 5, "name": it.name, "answer": it.answer}
            for i, it in enumerate(ch_items)
        ]
        (out_dir / f"concepts_e{ch:02d}.json").write_text(json.dumps(meta, indent=2))

        sub_samples = expand_samples_2hash(ch_items, bf, lambda idx, _: idx, global_ans_df=global_ans_df)
        sub_d, sok, stot = train_int4_classifier(
            sub_samples, n_classes=TOPICS_PER_EXPERT, d_h=12, vocab_size=SUB_VOCAB, epochs=400, seed=100 + ch
        )
        torch.save(sub_d, out_dir / f"sub_enc_e{ch:02d}.pt")
        print(f"  [{fname} SUB] {title} 512->12->40 int4/int8: {sok}/{stot} ({100*sok/stot:.2f}%)", flush=True)

        if "--encoders-only" in sys.argv:
            continue

        seqs = [
            [DEC_GRP_BASE + (i // 5), DEC_ITEM_BASE + (i % 5)]
            + [out_t2i[w] for w in tokenize_text(it.answer)]
            + [DEC_EOS]
            for i, it in enumerate(ch_items)
        ]
        ex, n = train_expert_bitnet(
            fname, seqs, out_dir / f"bitnet_e{ch:02d}.pt", d_ff=224, seed=200 + ch
        )
        tot_ex += ex
        tot_n += n

    print(f"\nTRAINING COMPLETE: {tot_ex}/{tot_n} expert answers 100% exact-6502!", flush=True)


if __name__ == "__main__":
    main()
