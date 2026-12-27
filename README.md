# C64 PROGRAMMER'S LLM — 1.58-Bit Neural Reference Guide for Stock 64 KB C64 + 1541

The entire 1982 ***Commodore 64 Programmer's Reference Guide*** and ***User's Guide*** distilled into **16 on-disk 1.58-bit Ternary (BitNet) Specialist Neural Experts (640 C64 topics, 3,856 chapter-specialized vocabulary slots)** running natively in pure 6502/6510 assembly on a **completely stock, unexpanded 64 KB Commodore 64 + standard 1541 floppy drive** — zero REU, zero expansion cartridges, and **zero hardcoded keyword-to-topic lookup tables**.

---

## Architecture (Double-Sided 1541 Edition — 640 Topics!)

Every question you type runs end-to-end through **learned integer-only neural weights** inside stock 64 KB RAM:

1. **4 KB Bloom Filter + 2-Hash Neural Tokenizer ([tokenizer_d64.asm](c64/tokenizer_d64.asm)):**
   - Covers **100% of all 2,116+ C64 prompt words** (every 6510 opcode, BASIC V2 keyword, KERNAL routine, VIC-II/SID/CIA register, and `$0000–$FFFF` address) in **4 KB** (`32,768` bits, 6 hash probes, ~0.1 ms lookup!), with trailing-`'s'` plural stemming, 90+ filtered stopwords, and explicit `<UNK>` emission for out-of-domain queries.
   - Maps each recognized word via 2 independent 16-bit hashes into a **1,024-bucket** neural embedding space for the Top-Level Router (`& $01FF` → 512 buckets for each on-disk Sub-Encoder).
2. **Always-Resident 16-Chapter Neural MoE Router ([d64_router.asm](c64/d64_router.asm)):**
   - Learned 2-layer 4-bit/8-bit integer classifier (`1024 → 12 → 17`, **6.2 KB** at `$9E00–$B6E8`, **`88.4%`** on 172 truly held-out blind paraphrases / **`97.3%`** on training prompts) with an on-C64 confidence/margin gate.
   - Routes to Chapters `E00–E15` — or directly to **Class 16 (Instant In-RAM Refusal)** in ~14 ms with **zero disk access** on out-of-domain queries (`"where is london"`, `"poke 53676"`, `"sid filer"`).
3. **16 On-Disk 17 KB Specialist Experts (`E00–E15`) on 1 Double-Sided 1541 Floppy ([d64_loader.asm](c64/d64_loader.asm), [llm.asm](c64/llm.asm)):**
   - **Side A (`build/c64prg_llm_a.d64`, 589/664 blocks):** Main program (`C64PRGLLM`) + `E00–E06` (**280 topics** — C64 Architecture, MOS 6510 Core, 6510 Opcodes A–L, 6510 Opcodes N–Z, VIC-II Graphics, Hardware Sprites, SID 6581).
   - **Side B (`build/c64prg_llm_b.d64`, 620/664 blocks):** `E07–E15` (**360 topics** — BASIC V2 Commands, BASIC V2 Functions & Math, KERNAL Jump Table, CIA 6526 & I/O, 1541 Disk & Tape, Zero Page & Low RAM Map, Full Memory Map & POKEs, Hardware Ports & Pinouts, Game & Demoscene Tricks).
   - Each 17 KB expert loads straight into `$5800–$9DFF` and brings its own **4-bit Sub-Topic Encoder (`512 → 12 → 40`)**, **4-bit `TOK_EMB`**, **1.58-Bit Ternary BitNet (`L=1, d=32, h=2, d_ff=224`)**, and **dedicated 241-word output dictionary** (`640/640 = 100.00%` exact integer match!).
   - Follow-up questions in the same chapter hit RAM cache (**0 ms** disk load). Works seamlessly with **either 1 single 1541 drive (`#8`)** — prompting **`INSERT DISK SIDE B / A IN #8`** when you cross sides — **or 2 drives (`#8` Side A + `#9` Side B)** with zero disk swapping (`make play` mounts both automatically!).
4. **Demoscene Hacker UI, Tall 5-Row Sine-Wave GFX Ribbon & 3-Voice SID ([make_demo_scroller.py](python/make_demo_scroller.py), [sid_music.asm](c64/sid_music.asm), [ui_prg.asm](c64/ui_prg.asm)):**
   - **5-Row (40 px tall!) Live Twin-Interlocking 3D Plasma Sine-Wave GFX Ribbon** (`$D016` multicolor smooth scroll + dual-harmonic 6502 morphing, slower drift, random direction reversals every ~6–16 seconds, zero sprites): leverages VIC-II's per-cell Hi-Res-in-Multicolor hardware mode so custom 8×8 C64 pixel-art motifs (**Commodore `C=` logo, 6510/SID DIP chip, 3-layer neural network, SID synth waveforms, 1541 5.25" floppy disk, and demoscene circuit chevrons**) smoothly reveal (fading Blue → Cyan → Yellow/White) whenever the twin ribbons expand open, and vanish cleanly whenever the wave pinches shut!
   - **5-state VIC-II Raster-Split Copperbar IRQ (`$2E → $3A → $51 → $59 → $F8`)** seamlessly separating the 40-px multicolor plasma banner from the crisp 40-column Hi-Res Hacker Terminal, with static glowing neon green/cyan perimeter accents on all 4 box edges and a live **8-bar SID / Neural Equalizer**.
   - **3-Voice Hubbard/Galway/Tel SID Engine:** **7 randomly rotating 64-step compositions** (*1982 Groove*, *Neon Hero*, *Midnight Bell*, *Bit Funk 64*, *Cyber Chase*, *Starlight Arp*, *8-Bit Boogie*) with 2-bit packed Voice 3 synthesized Simmons Kick/Snare/Hi-Hat drums, 1-frame biting attack transients, delayed vibrato, dual-voice PWM, and **continuous music playback during 1541 disk loads** (`sid_load_irq`).

---

## Quick Start (Play in VICE)

Requires VICE (`x64sc`, VICE's cycle-exact C64 core):

```bash
# Play with instant virtual drives (Side A in #8, Side B in #9 — zero disk swapping!):
make play

# Play with authentic cycle-exact 1541-II True Drive Emulation (Side A in #8, Side B in #9):
make play-1541
```

### Controls

- **Type any free-form C64 question + `RETURN`** — e.g.:
  - *Side A:* `who created c64`, `who designed the cpu`, `what does lda do`, `how does rts work`, `what is vic-ii`, `how to enable sprite 0`, `how many channels does sid have`, `what is sid adsr`
  - *Side B:* `what is chrout`, `how does a for loop work`, `what is mid$`, `what is poke 53280`, `what is $0001`, `1541 bam track 18`, `user port pinout`, `how to open top and bottom borders`
- **`F1`** — Mute / unmute 3-voice 50 Hz C64 SID music (equalizer drops flat when muted)
- **`F3`** — **`TOPICS`**: browse all **16 chapters / 640 topics** (press `F3` again to toggle Page 1 / Page 2)
- **`F7`** — **`RAND ?`**: ask a random 1982 *Programmer's Reference Guide* question
- **Single-drive mode (`#8` only):** If you only attach Side A to Drive `#8`, the app automatically prompts **`INSERT DISK SIDE B / A IN #8`** whenever you ask for a chapter on the other side (attach the other `.d64` via VICE's **File → Attach disk image → Drive 8** and press any key).

---

## Cycle-Exact VICE `x64sc` Verification

| Metric | Specification / Result |
|---|---|
| **Hardware Required** | Stock, unexpanded 64 KB C64 + standard 1541 floppy drive (zero REU!) |
| **Distribution Media** | 1 Double-Sided 1541 Floppy (`c64prg_llm_a.d64` + `c64prg_llm_b.d64` + `c64prg_llm.vfl`) |
| **Knowledge Scope** | **640 topics** across **16 specialist chapters** (`40` topics/expert) |
| **Output Vocabulary** | **3,856** chapter-specialized word slots (`16 × 241`) |
| **Input Tokenizer** | **4 KB Bloom Filter** (`2,118` words + synonyms, 6-probe hash) + 2-Hash 1,024-bucket neural embeddings |
| **Blind Held-Out QC (`make qc`)** | **`152/172 (88.4%)`** unseen paraphrases (`89.9%` precision) + **`19/20`** OOD refusal |
| **BitNet Pure-Int Exactness** | **`640/640 (100.00%)`** bit-exact integer match |
| **VICE `x64sc` Verification** | **PASS** (Side A experts + Instant OOD Refusal + Live Side A→B Disk Swap!) |

---

## Rebuilding From Scratch

Requires Python 3.10+ (PyTorch & NumPy in `.venv`), `64tass`, and VICE (`x64sc`):

```bash
make scroller   # Generate 5-row (40px) plasma sine wave & pixel-art GFX ribbon tiles
make train      # Train 16-chapter Router + 16 Specialist Sub-Encoders & BitNets (640 topics)
make export     # Export 6502 binary weights/LUTs & build Side A/B .d64 + .vfl fliplist
make d64        # Assemble build/c64prg_d64.prg & rebuild Side A/B .d64 + .vfl fliplist
make qc         # Run 172-question truly held-out blind paraphrase & OOD QC suite
make test       # Run automated cycle-exact VICE x64sc + 1541-II Side A/B verification
```
