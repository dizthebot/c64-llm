"""Assemble & validate all 16 Specialist Experts (640 C64 PRG/Manual Topics)."""

from __future__ import annotations

from typing import List

from .common import (
    CHAPTERS_16,
    MAX_EXP_WORDS,
    MAX_SEQ_LEN,
    NUM_EXPERTS,
    TOPICS_PER_EXPERT,
    QAItem,
    build_expert_out_vocab,
    build_shared_in_vocab,
    encode_prompt,
    format_token_display,
    tokenize_text,
)


def load_all_items() -> List[QAItem]:
    from .ch_00_03 import ITEMS as I0
    from .ch_04_07 import ITEMS as I1
    from .ch_08_11 import ITEMS as I2
    from .ch_12_15 import ITEMS as I3

    all_items = I0 + I1 + I2 + I3
    return all_items


def validate_all() -> None:
    items = load_all_items()
    by_ch = {c: [] for c in range(NUM_EXPERTS)}
    for it in items:
        by_ch[it.ch].append(it)

    in_v, in_t2i = build_shared_in_vocab(items)
    real_in = sum(1 for w in in_v[4:] if not w.startswith("<I"))
    print(f"Total topics: {len(items)} across {NUM_EXPERTS} experts | Shared IN_VOCAB: {real_in}/{len(in_v)-4}")

    errors = []
    for ch in range(NUM_EXPERTS):
        ch_items = by_ch[ch]
        if len(ch_items) != TOPICS_PER_EXPERT:
            errors.append(f"E{ch:02d}: expected {TOPICS_PER_EXPERT} topics, got {len(ch_items)}")
        answers = [it.answer for it in ch_items]
        try:
            ov, _ = build_expert_out_vocab(answers)
            used = sum(1 for w in ov[15:] if not w.startswith("<U"))
        except ValueError as e:
            errors.append(f"E{ch:02d}: {e}")
            used = -1
        max_len = 0
        for it in ch_items:
            toks = tokenize_text(it.answer)
            if len(toks) + 3 > MAX_SEQ_LEN:
                errors.append(f"E{ch:02d} {it.name}: answer too long ({len(toks)} toks > {MAX_SEQ_LEN-3})")
            max_len = max(max_len, len(toks))
        _, side, title, fname, _ = CHAPTERS_16[ch]
        print(f"  {fname} [Side {'B' if side else 'A'}] {title} : {len(ch_items):2d} topics | {used:3d}/{MAX_EXP_WORDS} words | max_len={max_len}")

    if errors:
        print("\nVALIDATION ERRORS:")
        for e in errors:
            print("  !", e)
        raise SystemExit(1)
    print("\nALL 16 EXPERTS (640 TOPICS) VALIDATED CLEANLY!")


if __name__ == "__main__":
    validate_all()
