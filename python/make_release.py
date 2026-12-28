"""Build a clean, path-free CSDb / GitHub Releases ZIP package + VICE screenshot."""

from __future__ import annotations

import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from versioning import release_version


def build_readme_txt(version: str) -> str:
    return f"""========================================================================
  C64 PROGRAMMER'S LLM v{version}
  1.58-Bit Ternary (BitNet) Neural Reference Guide for Stock 64 KB C64
========================================================================

A real 1.58-bit Ternary (BitNet) Mixture-of-Experts LLM running natively
in pure 6502/6510 assembly on a 100% stock, unexpanded 64 KB Commodore 64
+ standard 1541 floppy drive (zero REU, zero turbo, zero cartridge).

Distills 640 topics from the 1982 "Commodore 64 Programmer's Reference
Guide" and "User's Guide" across 16 on-disk specialist experts (E00-E15),
verified 640/640 bit-exact in pure 6502 integer arithmetic.

FILES IN THIS ARCHIVE
---------------------
  c64prg_llm_a.d64  - Side A: C64PRGLLM + Experts E00-E06 (280 topics)
  c64prg_llm_b.d64  - Side B: Experts E07-E15             (360 topics)
  README.txt        - This file

HOW TO RUN
----------
Real C64 + 1541 / SD2IEC / Ultimate II+:
  1. Insert Side A (c64prg_llm_a.d64) in Drive #8.
  2. Type:  LOAD"*",8,1   then   RUN
  3. When a question needs Side B (or back to Side A), the screen
     prompts "INSERT DISK SIDE B / A IN #8". Flip/attach the other
     disk image and press any key.
  (Dual-drive setups with Side A in #8 and Side B in #9 load seamlessly
   with zero disk swapping!)

VICE (x64sc):
  Dual-drive (zero swapping):
    x64sc -9 c64prg_llm_b.d64 -autostart c64prg_llm_a.d64

  Single-drive (#8 only):
    Attach c64prg_llm_a.d64 to Drive 8 and autostart. When prompted
    to swap sides, attach c64prg_llm_b.d64 (or Side A) in Drive 8
    and press any key.

CONTROLS
--------
  Type any C64 question + RETURN (up to 68 chars across 2 lines)
    Examples: "who created c64", "how many sprites", "what does lda do",
              "how do i move sprite 2", "which register controls joystick",
              "what basic is built into c64", "what is $d020", "53280"
  F1          - Mute / unmute 7-track 6581 SID music (works mid-stream)
  F3          - Browse all 16 chapters / 640 topics (Page 1 / Page 2)
  F7          - Ask a random Programmer's Reference Guide question
  RUN/STOP    - Interrupt streaming (ESC in VICE; keeps partial answer)
  CRSR UP/DN  - Recall your last 6 past questions

HIGHLIGHTS
----------
  - 640 C64 topics across 16 on-disk 17 KB BitNet experts (E00-E15)
  - 4 KB Bloom filter (2,027 words) + 1-edit programming typo recovery
  - 6.2 KB hashed bag-of-words Router + 2-stage refusal gate (0 ms OOD)
  - 5-row (40 px) multicolor plasma sine-wave GFX ribbon (zero sprites)
  - 7 distinct shuffled 6581 SID tracks (PWM arps, vibrato leads, 303
    acid, space dub, industrial BP) with frame-locked disk-load music

SOURCE CODE & FULL TECHNICAL DOCS
---------------------------------
  https://github.com/ediril/c64-llm
"""


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    build = root / "build"
    version = release_version(root)

    side_a = build / "c64prg_llm_a.d64"
    side_b = build / "c64prg_llm_b.d64"
    for f in (side_a, side_b):
        if not f.exists():
            raise SystemExit(f"Missing {f} — run `make d64` first!")

    zip_path = build / f"c64-llm-v{version}.zip"
    readme_txt = build_readme_txt(version)

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.write(side_a, arcname="c64prg_llm_a.d64")
        zf.write(side_b, arcname="c64prg_llm_b.d64")
        zf.writestr("README.txt", readme_txt)

    print(f"Created {zip_path} ({zip_path.stat().st_size:,} bytes)")
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            print(f"  {info.filename:20s}  {info.file_size:7,d} B -> {info.compress_size:7,d} B")

    # Capture a crisp native-resolution VICE screenshot for CSDb / GitHub Releases!
    shot_path = build / f"c64-llm-v{version}-screenshot.png"
    subprocess.run(
        [
            "x64sc", "-default", "-silent", "+confirmonexit",
            "-warp", "-limitcycles", "38000000",
            "-sounddev", "dummy",
            "+drive8truedrive", "-trapdevice8",
            "-keybuf", "who created c64\\n",
            "-exitscreenshot", str(shot_path),
            "-autostart", str(side_a),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if shot_path.exists():
        print(f"Captured CSDb screenshot: {shot_path} ({shot_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
