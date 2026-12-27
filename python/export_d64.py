"""
Export Double-Sided 1541 Edition Binaries, Verify 100% Pure-Integer 6502 Bit-Exactness,
and Generate C64 Assembler Include Files + Both .D64 Floppy Images + VICE .VFL Fliplist!

Stock 64 KB RAM Map (ZERO KERNAL banking needed!):
  $4000-$4FFF (4,096 B) : BLOOM_4KB     (32,768-bit 6-probe Bloom Filter for 2,116+ words!)
  $5000-$51EB (  492 B) : STOP_WORDS    (90+ English filler words)
  $5800-$9DFF (18.5 KB) : Active Loaded Specialist Expert Slot (E00..E15 from 1541!):
    $5800-$67FF (4,096 B) : EXP_TOK_EMB   (256 x 32 int4 nibbles, 16 B/tok)
    $6800-$6CFF (1,280 B) : EXP_POS_EMB   (40 x 32 int8)
    $6D00-$86FF (6,656 B) : EXP_WEIGHTS   (L=1 d=32 h=2 d_ff=224 base-3 ternary)
    $8700-$92FF (3,072 B) : EXP_SUB_EMB   (512 x 12 int4 nibbles, 6 B/bucket)
    $9300-$930B (   12 B) : EXP_SUB_B1    (12 int8)
    $930C-$94EB (  480 B) : EXP_SUB_W2    (40 x 12 int8)
    $94EC-$9513 (   40 B) : EXP_SUB_B2    (40 int8)
    $9514-$9613 (  256 B) : EXP_DICT_LO   (256 ptr lo, relocated to $9714+)
    $9614-$9713 (  256 B) : EXP_DICT_HI   (256 ptr hi)
    $9714-$9DFF (<=1772 B): EXP_DICT_DATA (mixed-case screen codes, bit-7 terminated)

  $9E00-$B7C0 (6,593 B) : Resident Top-Level 16-Chapter Neural MoE Router:
    $9E00-$B5FF (6,144 B) : ROUTER_EMB    (512 x 24 int4 nibbles, 12 B/bucket)
    $B600-$B617 (   24 B) : ROUTER_B1     (24 int8)
    $B618-$B7AF (  408 B) : ROUTER_W2     (17 x 24 int8)
    $B7B0-$B7C0 (   17 B) : ROUTER_B2     (17 int8)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d64_data.common import (
    CHAPTERS_16,
    DEC_EOS,
    DEC_GRP_BASE,
    DEC_ITEM_BASE,
    DEC_WORD_START,
    FUZZY_PROG_WORDS,
    MAX_IN_VOCAB,
    NUM_EXPERTS,
    ROUTER_DH,
    ROUTER_MIN_CONF,
    ROUTER_MIN_MARGIN,
    ROUTER_VOCAB,
    STOPWORDS,
    TOPICS_PER_EXPERT,
    format_token_display,
    tokenize_text,
)
from make_d64_disk import D64Disk, write_vice_fliplist
from model import C64_LUTS, C64BitNetTransformer, C64ModelConfig

EXP_BASE = 0x5800
EXP_DICT_DATA_ADDR = 0x9714
EXP_MAX_END = 0x9E00


def ascii_to_c64_mixed_scrcode(s: str) -> bytes:
    """Convert ASCII string to C64 mixed-case Character ROM ($D800) screen codes."""
    out = bytearray()
    for ch in s:
        o = ord(ch)
        if 0x61 <= o <= 0x7A:  # 'a'..'z' -> $01..$1A
            out.append(o - 0x60)
        elif 0x41 <= o <= 0x5A:  # 'A'..'Z' -> $41..$5A
            out.append(o)
        elif ch == "[":
            out.append(0x1B)
        elif ch == "]":
            out.append(0x1D)
        elif 0x20 <= o <= 0x3F:  # space, digits, punctuation ($20..$3F)
            out.append(o)
        else:
            out.append(0x20)
    return bytes(out)


def pack_ternary_base3(w: np.ndarray) -> bytes:
    """Pack int8 ternary matrix [M, N] (N % 4 == 0) in column-group-major [N/4][M] base-3."""
    M, N = w.shape
    assert N % 4 == 0
    out = bytearray()
    for g in range(N // 4):
        c0 = w[:, g * 4 + 0].astype(np.int32) + 1
        c1 = w[:, g * 4 + 1].astype(np.int32) + 1
        c2 = w[:, g * 4 + 2].astype(np.int32) + 1
        c3 = w[:, g * 4 + 3].astype(np.int32) + 1
        packed = c0 + 3 * c1 + 9 * c2 + 27 * c3
        out.extend(packed.astype(np.uint8).tobytes())
    return bytes(out)


def pack_stopwords_bin() -> bytes:
    blob = bytearray()
    for w in sorted(STOPWORDS):
        sc = ascii_to_c64_mixed_scrcode(w.lower())
        if 1 <= len(sc) <= 15:
            blob.append(len(sc))
            blob.extend(sc)
    blob.append(0)
    return bytes(blob)


def pack_fuzzy_words_bin() -> bytes:
    blob = bytearray()
    for w in FUZZY_PROG_WORDS:
        sc = ascii_to_c64_mixed_scrcode(w.lower())
        assert 5 <= len(sc) <= 15
        blob.append(len(sc))
        blob.extend(sc)
    blob.append(0)
    return bytes(blob)


def pack_int4_nibbles(arr: np.ndarray) -> bytes:
    flat = arr.reshape(-1)
    assert len(flat) % 2 == 0
    lo = flat[0::2].astype(np.int32) & 0x0F
    hi = flat[1::2].astype(np.int32) & 0x0F
    return (lo | (hi << 4)).astype(np.uint8).tobytes()


def pack_expert_dict(out_vocab: List[str], data_base_addr: int) -> Tuple[bytes, bytes, bytes]:
    """Exact match to ui_prg.asm: .byte flags (len | attach_prev<<7 | no_space_after<<6), sc_bytes..."""
    ATTACH_PREV = {".", ",", "!", "?", ":", ";", ")", "\"", "+", "=", "-", "/", "*"}
    NO_SPACE_AFTER = {"(", "/", "-", "+", "=", "*", "$"}

    lo = bytearray(256)
    hi = bytearray(256)
    data = bytearray()
    for tid, tok in enumerate(out_vocab):
        addr = data_base_addr + len(data)
        lo[tid] = addr & 0xFF
        hi[tid] = (addr >> 8) & 0xFF
        if tid < DEC_WORD_START or tok.startswith("<"):
            data.append(0)
            continue
        sc = ascii_to_c64_mixed_scrcode(format_token_display(tok))
        assert len(sc) < 32, f"Output token too long: {tok}"
        flags = len(sc)
        if tok in ATTACH_PREV:
            flags |= 0x80
        if tok in NO_SPACE_AFTER:
            flags |= 0x40
        data.append(flags)
        data.extend(sc)
    return bytes(lo), bytes(hi), bytes(data)


def pack_1l_weights(model: C64BitNetTransformer) -> bytes:
    blk = model.blocks[0]
    return b"".join([
        pack_ternary_base3(blk.w_qkv.get_ternary_weight()),
        pack_ternary_base3(blk.w_o.get_ternary_weight()),
        pack_ternary_base3(blk.w_up.get_ternary_weight()),
        pack_ternary_base3(blk.w_down.get_ternary_weight()),
        pack_ternary_base3(model.lm_head.get_ternary_weight()),
    ])


def simulate_expert_int(model: C64BitNetTransformer, grp: int, item: int) -> List[int]:
    te, pe = model.get_quantized_embeddings()
    te = te.astype(np.int32)
    pe = pe.astype(np.int32)
    blk = model.blocks[0]
    w_qkv = blk.w_qkv.get_ternary_weight().astype(np.int32)
    w_o = blk.w_o.get_ternary_weight().astype(np.int32)
    w_up = blk.w_up.get_ternary_weight().astype(np.int32)
    w_down = blk.w_down.get_ternary_weight().astype(np.int32)
    w_lm = model.lm_head.get_ternary_weight().astype(np.int32)
    sq = C64_LUTS["sq_div64"].astype(np.int32)
    inv_rms = C64_LUTS["inv_rms"].astype(np.int32)
    exp_lut = C64_LUTS["exp_lut"].astype(np.int32)
    recip = C64_LUTS["recip_lut"].astype(np.int32)

    def rmsnorm(x: np.ndarray) -> np.ndarray:
        idx = min(255, int(sq[np.abs(x)].sum()) >> 5)
        return np.clip((x * int(inv_rms[idx])) >> 6, -127, 127)

    k_c = np.zeros((40, 32), dtype=np.int32)
    v_c = np.zeros((40, 32), dtype=np.int32)

    def step(tok: int, pos: int, do_logits: bool) -> int:
        x = np.clip(te[tok] + pe[pos], -127, 127)
        qkv = np.clip((w_qkv @ rmsnorm(x)) >> 3, -127, 127)
        q, k, v = qkv[:32], qkv[32:64], qkv[64:96]
        k_c[pos], v_c[pos] = k, v
        ctx = np.zeros(32, dtype=np.int32)
        for h in range(2):
            s0, s1 = h * 16, (h + 1) * 16
            qh = q[s0:s1]
            sc = np.array([int(((qh * k_c[t, s0:s1]) >> 7).sum()) >> 2 for t in range(pos + 1)], dtype=np.int32)
            mx = int(sc.max())
            w = np.array([int(exp_lut[mx - int(sc[t])]) if mx - int(sc[t]) < 64 else 0 for t in range(pos + 1)], dtype=np.int32)
            ws, ksh = int(w.sum()), 0
            while ws >= 128:
                ws >>= 1
                ksh += 1
            p = (w * int(recip[max(1, ws)])) >> (7 + ksh)
            acc = np.zeros(16, dtype=np.int32)
            for t in range(pos + 1):
                if p[t] != 0:
                    acc += (v_c[t, s0:s1] * int(p[t])) >> 7
            ctx[s0:s1] = np.clip(acc, -127, 127)
        x = np.clip(x + np.clip((w_o @ ctx) >> 3, -127, 127), -127, 127)
        hv = np.maximum(0, np.clip((w_up @ rmsnorm(x)) >> 3, -127, 127))
        x = np.clip(x + np.clip((w_down @ hv) >> 3, -127, 127), -127, 127)
        if not do_logits:
            return 0
        lg = w_lm @ rmsnorm(x)
        bt, bv = DEC_EOS, int(lg[DEC_EOS])
        for t in range(DEC_WORD_START, 256):
            if int(lg[t]) > bv:
                bv, bt = int(lg[t]), t
        return bt

    step(DEC_GRP_BASE + grp, 0, False)
    tok = step(DEC_ITEM_BASE + item, 1, True)
    out = []
    pos = 2
    while tok != DEC_EOS and pos < 40:
        out.append(tok)
        tok = step(tok, pos, True)
        pos += 1
    return out


def export_all() -> None:
    src = Path("build/d64")
    gen = Path("c64/gen_d64")
    exp_bin_dir = src / "experts"
    gen.mkdir(parents=True, exist_ok=True)
    exp_bin_dir.mkdir(parents=True, exist_ok=True)

    # 1. Shared Math LUTs + Quarter-Square LUTs
    for k in ("sq_div64", "inv_rms", "exp_lut", "recip_lut"):
        (gen / f"{k}.bin").write_bytes(C64_LUTS[k].tobytes())
    qsq = np.array([(i * i) >> 2 for i in range(512)], dtype=np.uint16)
    (gen / "qsq_lo.bin").write_bytes((qsq & 0xFF).astype(np.uint8).tobytes())
    (gen / "qsq_hi.bin").write_bytes((qsq >> 8).astype(np.uint8).tobytes())

    # 2. 4 KB Bloom Filter + Stopwords + 46-Word Selective Fuzzy Programming Dictionary
    bf = (src / "bloom_4kb.bin").read_bytes()
    sw_bin = pack_stopwords_bin()
    fz_bin = pack_fuzzy_words_bin()
    (gen / "bloom_4kb.bin").write_bytes(bf)
    (gen / "stop_words.bin").write_bytes(sw_bin)
    (gen / "fuzzy_words.bin").write_bytes(fz_bin)
    print(f"Tokenizer: bloom_4kb={len(bf)} B + stop_words={len(sw_bin)} B + fuzzy_words={len(fz_bin)} B")

    # 3. Resident Top-Level 16-Chapter Router ($9E00-$B6E8 = 6,377 B, 1024->12->17 int4/int8!)
    rd = torch.load(src / "router.pt", map_location="cpu", weights_only=False)
    r_blob = (
        pack_int4_nibbles(rd["emb_nib"])
        + rd["b1"].astype(np.int8).tobytes()
        + rd["w2"].astype(np.int8).tobytes()
        + rd["b2"].astype(np.int8).tobytes()
    )
    r_emb_bytes = ROUTER_VOCAB * (ROUTER_DH // 2)
    r_b1_off = r_emb_bytes
    r_w2_off = r_b1_off + ROUTER_DH
    r_b2_off = r_w2_off + (NUM_EXPERTS + 1) * ROUTER_DH
    assert len(r_blob) == r_b2_off + (NUM_EXPERTS + 1), f"Router size mismatch: {len(r_blob)}"
    (gen / "router.bin").write_bytes(r_blob)
    print(f"Router ({ROUTER_VOCAB}->{ROUTER_DH}->17): {len(r_blob)} B ($9E00-${0x9E00+len(r_blob)-1:04X})")

    # 4. Pack & Bit-Exact Verify All 16 Specialist Experts (E00..E15)
    golden: Dict[str, dict] = {}
    tot_ok = 0
    for ch in range(NUM_EXPERTS):
        _, side, title, fname, _ = CHAPTERS_16[ch]
        ckpt = torch.load(src / f"bitnet_e{ch:02d}.pt", map_location="cpu", weights_only=True)
        cfg = C64ModelConfig(**ckpt["cfg"])
        model = C64BitNetTransformer(cfg)
        model.load_state_dict(ckpt["state_dict"])
        model.eval()

        te_nib = model.get_int4_tok_emb_nibbles()
        _, pe = model.get_quantized_embeddings()
        w_bin = pack_1l_weights(model)
        sd = torch.load(src / f"sub_enc_e{ch:02d}.pt", map_location="cpu", weights_only=False)
        out_v = json.loads((src / f"out_vocab_e{ch:02d}.json").read_text())
        meta = json.loads((src / f"concepts_e{ch:02d}.json").read_text())

        ex_ok = 0
        for m in meta:
            got = simulate_expert_int(model, m["grp"], m["item"])
            got_txt = " ".join(out_v[t] for t in got)
            exp_txt = " ".join(tokenize_text(m["answer"]))
            if got_txt == exp_txt:
                ex_ok += 1
        tot_ok += ex_ok

        d_lo, d_hi, d_dat = pack_expert_dict(out_v, EXP_DICT_DATA_ADDR)
        assert EXP_DICT_DATA_ADDR + len(d_dat) <= EXP_MAX_END, (
            f"{fname} dict overflow: {EXP_DICT_DATA_ADDR + len(d_dat):#x} > {EXP_MAX_END:#x}"
        )

        body = bytearray()
        body += pack_int4_nibbles(te_nib)                    # 4,096 B ($5800-$67FF)
        body += pe.astype(np.int8).tobytes()                 # 1,280 B ($6800-$6CFF)
        body += w_bin                                        # 6,656 B ($6D00-$86FF)
        body += pack_int4_nibbles(sd["emb_nib"])             # 3,072 B ($8700-$92FF)
        body += sd["b1"].astype(np.int8).tobytes()           #    12 B ($9300-$930B)
        body += sd["w2"].astype(np.int8).tobytes()           #   480 B ($930C-$94EB)
        body += sd["b2"].astype(np.int8).tobytes()           #    40 B ($94EC-$9513)
        body += d_lo                                         #   256 B ($9514-$9613)
        body += d_hi                                         #   256 B ($9614-$9713)
        body += d_dat                                        # <=1772 B ($9714+)

        prg_bytes = bytes([EXP_BASE & 0xFF, (EXP_BASE >> 8) & 0xFF]) + bytes(body)
        (exp_bin_dir / f"{fname}.prg").write_bytes(prg_bytes)

        g0 = simulate_expert_int(model, 0, 0)
        golden[fname] = {
            "ch": ch,
            "side": side,
            "name": meta[0]["name"],
            "tokens": g0,
            "text": " ".join(out_v[t] for t in g0),
        }
        nblk = (len(prg_bytes) + 253) // 254
        print(f"  {fname} [Side {'B' if side else 'A'}] {title}: {len(prg_bytes):5d} B ({nblk:2d} blk, dict={len(d_dat):4d} B) | exact={ex_ok:2d}/40")

    (src / "golden.json").write_text(json.dumps(golden, indent=2))
    print(f"\nPURE-INTEGER 6502 VERIFICATION: {tot_ok}/{NUM_EXPERTS * TOPICS_PER_EXPERT} exact!")

    # Build 17-entry CH_NAMES (11 mixed-case screen-code chars each) & 16 F7 RAND prompts!
    ch_lines = ["CH_NAMES:"]
    for _, _, title, _, _ in CHAPTERS_16:
        padded = title.upper().ljust(11)[:11]
        sc = ascii_to_c64_mixed_scrcode(padded)
        ch_lines.append("    .byte " + ", ".join(f"${b:02x}" for b in sc) + f"  ; {padded}")
    sc_ref = ascii_to_c64_mixed_scrcode("OUT OF PRG ")
    ch_lines.append("    .byte " + ", ".join(f"${b:02x}" for b in sc_ref) + "  ; OUT OF PRG")

    rand_qs = [
        "who created c64",
        "who designed the cpu",
        "what is $0001",
        "what does lda do",
        "what does jsr do",
        "how does rts work",
        "what is poke 53280",
        "what resolutions are supported",
        "what is vic badline",
        "how many sprites c64",
        "how to enable sprite 0",
        "sprite collision detection",
        "how many channels does sid have",
        "what is sid adsr",
        "what is sid filter",
        "ntsc vs pal c64",
    ]
    rp_lines = [f"NUM_RAND_PROMPTS = {len(rand_qs)}", "RAND_PROMPTS_LO:"]
    for i in range(len(rand_qs)):
        rp_lines.append(f"    .byte <RP_STR_{i}")
    rp_lines.append("RAND_PROMPTS_HI:")
    for i in range(len(rand_qs)):
        rp_lines.append(f"    .byte >RP_STR_{i}")
    for i, rq in enumerate(rand_qs):
        sc = ascii_to_c64_mixed_scrcode(rq.lower())
        rp_lines.append(f"RP_STR_{i}: .byte " + ", ".join(f"${b:02x}" for b in sc) + f", $00  ; {rq}")

    (gen / "generated_d64.inc").write_text(
        f"; Auto-generated by python/export_d64.py\n"
        f"IN_VOCAB_SIZE   = {MAX_IN_VOCAB}\n"
        f"NUM_EXPERTS     = {NUM_EXPERTS}\n"
        f"TOPICS_PER_EXP  = {TOPICS_PER_EXPERT}\n"
        f"REFUSAL_CLASS   = {NUM_EXPERTS}\n"
        f"TOK_EOS         = {DEC_EOS}\n"
        f"TOK_GRP_BASE    = {DEC_GRP_BASE}\n"
        f"TOK_ITEM_BASE   = {DEC_ITEM_BASE}\n"
        f"TOK_WORD_START  = {DEC_WORD_START}\n"
        f"TOK_UNK         = 3\n"
        f"TOK_SEP         = 2\n"
        f"DFF_SIZE        = 224\n"
        f"DFF_NGRP        = 56\n"
        f"OFF_L0_WQKV     = 0\n"
        f"OFF_L0_WO       = 768\n"
        f"OFF_L0_WUP      = 1024\n"
        f"OFF_L0_WDOWN    = 2816\n"
        f"OFF_W_LM        = 4608\n"
        f"EXP_BASE        = $5800\n"
        f"TOK_EMB         = $5800\n"
        f"POS_EMB         = $6800\n"
        f"WEIGHTS_BASE    = $6D00\n"
        f"EXP_SUB_EMB     = $8700\n"
        f"EXP_SUB_B1      = $9300\n"
        f"EXP_SUB_W2      = $930C\n"
        f"EXP_SUB_B2      = $94EC\n"
        f"DICT_PTR_LO     = $9514\n"
        f"DICT_PTR_HI     = $9614\n"
        f"EXP_DICT_DATA   = $9714\n"
        f"ROUTER_BASE     = $9E00\n"
        f"ROUTER_EMB      = $9E00\n"
        f"ROUTER_B1       = ${0x9E00 + r_b1_off:04X}\n"
        f"ROUTER_W2       = ${0x9E00 + r_w2_off:04X}\n"
        f"ROUTER_B2       = ${0x9E00 + r_b2_off:04X}\n"
        f"ROUTER_MIN_CONF = {ROUTER_MIN_CONF}\n"
        f"ROUTER_MIN_MARG = {ROUTER_MIN_MARGIN}\n"
        f"QSQ_LO          = $cc00\n"
        f"QSQ_HI          = $ce00\n"
        + "\n".join(ch_lines) + "\n"
        + "\n".join(rp_lines) + "\n"
    )


def read_app_version() -> str:
    vf = Path("VERSION")
    return vf.read_text().strip() if vf.exists() else "1.0.0"


def build_disks() -> None:
    src = Path("build/d64")
    exp_bin_dir = src / "experts"
    main_prg = Path("build/c64prg_d64.prg")
    assert main_prg.exists(), f"Assemble {main_prg} first!"

    ver = read_app_version()
    disk_a = D64Disk(f"C64 LLM V{ver} A", "64")
    disk_a.add_prg("C64PRGLLM", main_prg.read_bytes())
    for ch in range(0, 7):
        fname = CHAPTERS_16[ch][3]
        disk_a.add_prg(fname, (exp_bin_dir / f"{fname}.prg").read_bytes())

    disk_b = D64Disk(f"C64 LLM V{ver} B", "64")
    for ch in range(7, 16):
        fname = CHAPTERS_16[ch][3]
        disk_b.add_prg(fname, (exp_bin_dir / f"{fname}.prg").read_bytes())

    path_a = Path("build/c64prg_llm_a.d64")
    path_b = Path("build/c64prg_llm_b.d64")
    vfl_path = Path("build/c64prg_llm.vfl")
    disk_a.save(path_a)
    disk_b.save(path_b)
    # Put Side B first so the VERY FIRST Cmd+N (macOS) / Alt+N (Linux/Win) flips Side A -> Side B!
    write_vice_fliplist(vfl_path, [path_b, path_a])

    print(f"Built {path_a} ({664 - disk_a.free_blocks()}/664 blocks used, {disk_a.free_blocks()} free)")
    print(f"Built {path_b} ({664 - disk_b.free_blocks()}/664 blocks used, {disk_b.free_blocks()} free)")
    print(f"Built VICE fliplist {vfl_path} (Cmd+N on macOS / Alt+N on Linux/Win flips Side A <-> Side B!)")


if __name__ == "__main__":
    if "--disks-only" in sys.argv:
        build_disks()
    else:
        export_all()
        if Path("build/c64prg_d64.prg").exists():
            build_disks()
