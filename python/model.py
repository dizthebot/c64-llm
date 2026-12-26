"""
1.58-Bit Ternary BitNet Causal Transformer designed specifically for stock 6502 (C64).

Every operation has an exact 8-bit/16-bit integer twin matching the 6502 assembly:
- Token + Positional Embeddings: int8 in [-63, +63], summed & clamped to [-127, +127]
- RMSNorm: 128-byte SQ_DIV64 LUT + 256-byte INV_RMS LUT (target RMS = 64)
- Linear layers: 1.58-bit ternary weights {-1, 0, +1}, exact int16 sum, fixed >> shift
- Attention: int8 Q, K, V, quarter-square dot product ((q*k)>>7), 64-byte EXP_LUT softmax
- FFN: ReLU(W_up @ x >> s_up) -> W_down @ h >> s_down
- LM Head: ternary 256x32 -> raw int16 logits (argmax on C64!)
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

# ---------------------------------------------------------------------------
# Precomputed 6502 Lookup Tables (shared across PyTorch QAT, ref sim, and C64!)
# ---------------------------------------------------------------------------
def build_c64_luts() -> Dict[str, np.ndarray]:
    # SQ_DIV64[0..127] = round(v^2 / 64), fits in uint8 (max 252)
    v = np.arange(128, dtype=np.int32)
    sq_div64 = np.clip(np.round((v * v) / 64.0), 0, 255).astype(np.uint8)

    # INV_RMS[0..255]: idx ≈ mean(x^2)/64, so rms ≈ 8*sqrt(idx).
    # Target RMS = 64, Q6 fixed point: inv = round(64 * 64 / (8 * sqrt(max(idx, 1))))
    idx = np.arange(256, dtype=np.float64)
    inv_rms = np.clip(np.round(4096.0 / (8.0 * np.sqrt(np.maximum(idx, 1.0)))), 1, 255).astype(
        np.uint8
    )

    # EXP_LUT[0..63] = round(128 * exp(-d / 8.0)), range 1..128 (0 if >63)
    d = np.arange(64, dtype=np.float64)
    exp_lut = np.clip(np.round(128.0 * np.exp(-d / 8.0)), 1, 128).astype(np.uint8)

    # RECIP_LUT[64..127]: for normalized sum s in [64..127], round(16384 / s) in [129..255]
    # Wait: let's store 128-entry table indexed by 0..127 where [64..127] = round(16384 / s)
    # clamped to 255 (16384/64 = 256 -> clamp 255).
    recip_lut = np.zeros(128, dtype=np.uint8)
    for s in range(1, 128):
        recip_lut[s] = min(255, int(round(16384.0 / s)))

    return {
        "sq_div64": sq_div64,
        "inv_rms": inv_rms,
        "exp_lut": exp_lut,
        "recip_lut": recip_lut,
    }


C64_LUTS = build_c64_luts()


@dataclass
class C64ModelConfig:
    vocab_size: int = 256
    max_seq_len: int = 40
    d_model: int = 32
    n_layers: int = 2
    n_heads: int = 2
    d_ff: int = 64
    # Fixed power-of-two right shifts matching 6502 ASR instructions
    shift_qkv: int = 3
    shift_o: int = 3
    shift_up: int = 3
    shift_down: int = 3
    tok_emb_int4: bool = False


def ste_round_clamp(x: torch.Tensor, lo: float, hi: float) -> torch.Tensor:
    q = torch.round(x).clamp(lo, hi)
    return x + (q - x).detach()


def ste_floor_shift_clamp(x: torch.Tensor, shift: int, lo: float = -127.0, hi: float = 127.0) -> torch.Tensor:
    scale = float(1 << shift)
    y_fp = (x / scale).clamp(lo, hi)
    # 6502 arithmetic right shift on signed int16 is floor(x / 2^shift)
    y_int = torch.floor(x / scale).clamp(lo, hi)
    return y_fp + (y_int - y_fp).detach()


def ternary_weight_ste(w: torch.Tensor) -> torch.Tensor:
    """Stable BitNet b1.58 ternary quantization {-1, 0, +1} with detached scale + STE."""
    # Fixed threshold 0.5 on clamped latent weights [-1.5, 1.5] prevents threshold drift!
    w_clamped = w.clamp(-1.5, 1.5)
    w_tern = torch.round(w_clamped).clamp(-1.0, 1.0)
    return w_clamped + (w_tern - w_clamped).detach()


def c64_rmsnorm(x: torch.Tensor, exact_lut: bool, sq_div64_t: torch.Tensor, inv_rms_t: torch.Tensor) -> torch.Tensor:
    """Parameter-free RMSNorm to target RMS=64 in [-127, +127]."""
    rms = torch.sqrt(torch.mean(x * x, dim=-1, keepdim=True) + 1e-4)
    y_fp = (x * (64.0 / rms)).clamp(-127.0, 127.0)
    if not exact_lut:
        return ste_round_clamp(y_fp, -127.0, 127.0)

    # Exact 6502 LUT forward pass with STE
    with torch.no_grad():
        xi = torch.round(x).clamp(-127, 127).to(torch.int32)
        abs_x = xi.abs().clamp(0, 127)
        s = sq_div64_t[abs_x].sum(dim=-1, keepdim=True)  # sum over d=32
        idx = (s >> 5).clamp(0, 255)
        inv = inv_rms_t[idx]  # uint8 in 1..255
        # Signed 8x8 -> 16-bit product, arithmetic shift right by 6
        yi = ((xi * inv) >> 6).clamp(-127, 127).to(x.dtype)
    return y_fp + (yi - y_fp).detach()


class BitLinear(nn.Module):
    def __init__(self, in_features: int, out_features: int, shift: int | None = 3):
        super().__init__()
        self.in_features = in_features
        self.out_features = out_features
        self.shift = shift
        self.weight = nn.Parameter(torch.empty(out_features, in_features))
        nn.init.normal_(self.weight, mean=0.0, std=0.65)

    def get_ternary_weight(self) -> np.ndarray:
        with torch.no_grad():
            return torch.round(self.weight.clamp(-1.5, 1.5)).clamp(-1, 1).to(torch.int8).cpu().numpy()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        w_q = ternary_weight_ste(self.weight)
        acc = F.linear(x, w_q)
        if self.shift is None:
            return acc
        return ste_floor_shift_clamp(acc, self.shift, -127.0, 127.0)


class C64TransformerBlock(nn.Module):
    def __init__(self, cfg: C64ModelConfig):
        super().__init__()
        self.cfg = cfg
        self.d_model = cfg.d_model
        self.n_heads = cfg.n_heads
        self.head_dim = cfg.d_model // cfg.n_heads

        # Concatenated QKV projection (shares 4-trit LUT on 6502!)
        self.w_qkv = BitLinear(cfg.d_model, 3 * cfg.d_model, shift=cfg.shift_qkv)
        self.w_o = BitLinear(cfg.d_model, cfg.d_model, shift=cfg.shift_o)

        self.w_up = BitLinear(cfg.d_model, cfg.d_ff, shift=cfg.shift_up)
        self.w_down = BitLinear(cfg.d_ff, cfg.d_model, shift=cfg.shift_down)

    def forward(
        self,
        x: torch.Tensor,
        exact_int: bool,
        luts_t: Dict[str, torch.Tensor],
    ) -> torch.Tensor:
        B, T, D = x.shape
        H = self.n_heads
        HD = self.head_dim

        # --- Attention Block ---
        xn = c64_rmsnorm(x, exact_int, luts_t["sq_div64"], luts_t["inv_rms"])
        qkv = self.w_qkv(xn)  # [B, T, 3*D] in [-127, 127]
        q, k, v = qkv.split(D, dim=-1)

        q = q.view(B, T, H, HD).transpose(1, 2)  # [B, H, T, HD]
        k = k.view(B, T, H, HD).transpose(1, 2)
        v = v.view(B, T, H, HD).transpose(1, 2)

        # Smooth differentiable attention for gradients (matched scale: 1 / (128 * 4 * 8) = 1/4096)
        # Note: dot = sum((q*k)/128), score = dot/4, softmax(-d/8) => effective temp = 128*4*8 = 4096
        scores_fp = torch.matmul(q, k.transpose(-2, -1)) / 4096.0
        causal_mask = torch.triu(
            torch.ones(T, T, device=x.device, dtype=torch.bool), diagonal=1
        )
        scores_fp = scores_fp.masked_fill(causal_mask, float("-inf"))
        attn_fp = F.softmax(scores_fp, dim=-1)
        ctx_fp = torch.matmul(attn_fp, v).clamp(-127.0, 127.0)

        if exact_int:
            with torch.no_grad():
                qi = torch.round(q).clamp(-127, 127).to(torch.int32)
                ki = torch.round(k).clamp(-127, 127).to(torch.int32)
                vi = torch.round(v).clamp(-127, 127).to(torch.int32)

                # Exact 6502 per-element product >> 7, summed over head_dim, then >> 2
                # [B, H, T, 1, HD] * [B, H, 1, T, HD]
                prod = (qi.unsqueeze(3) * ki.unsqueeze(2)) >> 7
                dot = prod.sum(dim=-1)  # [B, H, T, T]
                score = dot >> 2  # Q3 fixed point
                score = score.masked_fill(causal_mask, -32768)

                m = score.max(dim=-1, keepdim=True).values
                diff = (m - score).clamp(0, 64)
                w = torch.where(
                    diff >= 64,
                    torch.zeros_like(diff),
                    luts_t["exp_lut"][diff.clamp(0, 63)],
                )
                w = w.masked_fill(causal_mask, 0)
                w_sum = w.sum(dim=-1, keepdim=True).clamp(min=1)  # [B, H, T, 1]

                # Exact 6502 normalization using shift + RECIP_LUT:
                # Find shift k >= 0 such that (w_sum >> k) in [64..127] (if w_sum >= 128)
                # Note: w_sum >= 128 always because max element has diff=0 => w=128!
                # Let's compute exact floor(log2(w_sum)) - 6
                k_shift = torch.zeros_like(w_sum)
                tmp = w_sum.clone()
                for _ in range(8):
                    ge = tmp >= 128
                    tmp = torch.where(ge, tmp >> 1, tmp)
                    k_shift = torch.where(ge, k_shift + 1, k_shift)
                inv = luts_t["recip_lut"][tmp.clamp(1, 127)]  # round(16384 / tmp)
                # p = ((w * inv) >> (7 + k_shift)), so sum(p) ≈ 128
                p = (w * inv) >> (7 + k_shift)  # [B, H, T, T] in 0..128

                # Context: sum_t ((p[t] * v[t, j]) >> 7)
                ctx_int = ((p.unsqueeze(-1) * vi.unsqueeze(2)) >> 7).sum(dim=3)
                ctx_int = ctx_int.clamp(-127, 127).to(x.dtype)
            ctx = ctx_fp + (ctx_int - ctx_fp).detach()
        else:
            ctx = ste_round_clamp(ctx_fp, -127.0, 127.0)

        ctx = ctx.transpose(1, 2).contiguous().view(B, T, D)
        attn_out = self.w_o(ctx)
        x = ste_round_clamp(x + attn_out, -127.0, 127.0)

        # --- FFN Block ---
        xn2 = c64_rmsnorm(x, exact_int, luts_t["sq_div64"], luts_t["inv_rms"])
        h = F.relu(self.w_up(xn2))  # [B, T, d_ff] in [0, 127]
        ffn_out = self.w_down(h)
        x = ste_round_clamp(x + ffn_out, -127.0, 127.0)
        return x


class C64BitNetTransformer(nn.Module):
    def __init__(self, cfg: C64ModelConfig):
        super().__init__()
        self.cfg = cfg
        # Stored in float scaled near [-1, 1], quantized to int8 [-63, +63]
        self.tok_emb = nn.Embedding(cfg.vocab_size, cfg.d_model)
        self.pos_emb = nn.Embedding(cfg.max_seq_len, cfg.d_model)
        nn.init.normal_(self.tok_emb.weight, mean=0.0, std=0.45)
        nn.init.normal_(self.pos_emb.weight, mean=0.0, std=0.30)

        self.blocks = nn.ModuleList([C64TransformerBlock(cfg) for _ in range(cfg.n_layers)])
        self.lm_head = BitLinear(cfg.d_model, cfg.vocab_size, shift=None)

        # Register 6502 LUTs as non-persistent buffers
        self.register_buffer("sq_div64", torch.tensor(C64_LUTS["sq_div64"], dtype=torch.int32), persistent=False)
        self.register_buffer("inv_rms", torch.tensor(C64_LUTS["inv_rms"], dtype=torch.int32), persistent=False)
        self.register_buffer("exp_lut", torch.tensor(C64_LUTS["exp_lut"], dtype=torch.int32), persistent=False)
        self.register_buffer("recip_lut", torch.tensor(C64_LUTS["recip_lut"], dtype=torch.int32), persistent=False)

    def get_quantized_embeddings(self) -> Tuple[np.ndarray, np.ndarray]:
        with torch.no_grad():
            if self.cfg.tok_emb_int4:
                q = torch.round(self.tok_emb.weight * 8.0).clamp(-8, 7).to(torch.int8).cpu().numpy()
                e = (q.astype(np.int32) * 8).astype(np.int8)
            else:
                e = torch.round(self.tok_emb.weight * 64.0).clamp(-63, 63).to(torch.int8).cpu().numpy()
            p = torch.round(self.pos_emb.weight * 64.0).clamp(-63, 63).to(torch.int8).cpu().numpy()
        return e, p

    def get_int4_tok_emb_nibbles(self) -> np.ndarray:
        with torch.no_grad():
            return torch.round(self.tok_emb.weight * 8.0).clamp(-8, 7).to(torch.int8).cpu().numpy()

    def forward(self, idx: torch.Tensor, exact_int: bool = False) -> torch.Tensor:
        B, T = idx.shape
        pos = torch.arange(T, device=idx.device).unsqueeze(0)

        if self.cfg.tok_emb_int4:
            e = ste_round_clamp(self.tok_emb(idx) * 8.0, -8.0, 7.0) * 8.0
        else:
            e = ste_round_clamp(self.tok_emb(idx) * 64.0, -63.0, 63.0)
        p = ste_round_clamp(self.pos_emb(pos) * 64.0, -63.0, 63.0)
        x = ste_round_clamp(e + p, -127.0, 127.0)

        luts_t = {
            "sq_div64": self.sq_div64,
            "inv_rms": self.inv_rms,
            "exp_lut": self.exp_lut,
            "recip_lut": self.recip_lut,
        }
        for blk in self.blocks:
            x = blk(x, exact_int=exact_int, luts_t=luts_t)

        xn = c64_rmsnorm(x, exact_int, self.sq_div64, self.inv_rms)
        logits = self.lm_head(xn)  # raw int16 range (std ~ 300)
        return logits / 16.0  # temperature scaling for CrossEntropy (does not affect argmax)

    @torch.no_grad()
    def generate_greedy(
        self, header: list[int], eos_id: int = 2, exact_int: bool = True
    ) -> list[int]:
        self.eval()
        device = next(self.parameters()).device
        seq = list(header)
        while len(seq) < self.cfg.max_seq_len:
            inp = torch.tensor([seq], dtype=torch.long, device=device)
            logits = self.forward(inp, exact_int=exact_int)
            next_tok = int(logits[0, -1].argmax().item())
            if next_tok == eos_id:
                break
            seq.append(next_tok)
        return seq[len(header) :]
