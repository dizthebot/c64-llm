# C64 PROGRAMMER'S LLM: 1.58-Bit Neural Reference Guide for Stock 64 KB C64 + 1541

A real 1.58-bit Ternary (**BitNet**) Mixture-of-Experts LLM running natively in pure 6502/6510 assembly on a **100% stock, unexpanded 64 KB Commodore 64 + standard 1541 floppy drive**. It serves **640 distilled topics** from the 1982 ***Commodore 64 Programmer's Reference Guide*** and ***User's Guide*** across 16 on-disk specialist experts (`3,856` chapter-specialized output vocabulary slots), with **zero REU**, **zero expansion cartridges**, and **zero hardcoded keyword-to-topic lookup tables**.

- **Watch the Demo:** [YouTube (1080p 50fps + 6581 SID audio)](https://www.youtube.com/watch?v=cI6B3hXNZog)
- **Download D64 Images:** [GitHub Releases](https://github.com/ediril/c64-llm/releases/latest) | [itch.io](https://emrahdiril.itch.io/c64-programmers-llm) | [CSDb Release #267026](https://csdb.dk/release/?id=267026)

[![Watch C64 PROGRAMMER'S LLM Demo on YouTube](assets/demo.gif)](https://www.youtube.com/watch?v=cI6B3hXNZog)
*Click the preview above to watch the full 1080p 50fps demo with 6581 SID audio on YouTube (preview sped up ~1.8x).*


## Features

- **100% Stock 64 KB C64 + Standard 1541 Floppy:** Runs on a completely unexpanded breadbin or C64C (zero REU, zero accelerator, zero expansion cartridge), packaged on a single **double-sided 1541 disk** (Side A + Side B) with automatic single-drive swap prompts (`#8`) or zero-swap dual-drive support (`#8` + `#9`).
- **640 Topics Across 16 On-Disk BitNet Specialist Experts (`E00–E15`):** Covers C64 architecture, MOS 6510 core & full opcode set, VIC-II graphics, hardware sprites, 6581/8580 SID sound, BASIC V2 commands & functions, KERNAL jump table, CIA 6526 timers/I/O, 1541 disk & tape, Zero Page & full memory map/POKEs, hardware ports/pinouts, and demoscene tricks, verified **640/640 bit-exact** between PyTorch integer math and 6502 execution.
- **Free-Form Natural Language + Selective Typo Recovery:** Understands everyday phrasings, synonyms, raw decimal/hex addresses (`53280`, `$D418`, `$FFE4`), and arbitrary numbered sprites (`0..7`), with a **4 KB Bloom filter** (2,027 C64 words), plural stemming, and **1-edit programming typo recovery** (`memoy`, `regiters`, `sprtes`, `interupts`, `prnit`).
- **2-Stage Refusal Gate (Zero Disk Seek on OOD):** Catches unrecognized words (`Unknown word: "<word>".`) and low-confidence / low-margin out-of-scope queries (`I don't know that C64 topic.`) via Stage 0 unknown-word + Stage 1 Router + Stage 2 Sub-Encoder gates (`24/24 = 100%` OOD refusal).
- **Interactive Hacker Terminal UX:**
  - **2-line 68-character prompt** with clean wrapped indentation (never spilling under `>`).
  - **6-question `↑` / `↓` command history** (with duplicate suppression and full editing/re-run support).
  - **Instant `ESC` (`RUN/STOP`) interrupt** to stop thinking or streaming mid-answer while keeping the partial response visible until the next question starts.
  - **Live `F1` Music toggle** (works even mid-stream), **`F3` 2-page Topics Browser**, **`F7` Random Question**, and automatic git-derived version display (`v<major>.<day>.<commits>`).
- **5-Row (40 px) Multicolor Plasma Sine-Wave GFX Ribbon:** 5-state VIC-II raster-split copperbar banner (`$D016` smooth scrolling, random direction reversals, zero sprites) revealing 8×8 C64 pixel-art motifs (`C=` logo, 6510 DIP chip, neural net, SID waves, 1541 disk) whenever the ribbon expands open.
- **7-Track 6581 SID Soundtrack with Frame-Locked Disk-Load Audio:** 7 distinct dark/techy 64-step tracks spanning PWM chord arpeggios, delayed-vibrato minor-scale synth leads, 303 acid squelch, industrial Band-Pass rave, and slow half-time space dub (with per-song waveforms, LP/BP/LP+BP filter modes, per-note *Last Ninja*-style resonant filter envelopes, 2-bit packed Voice 3 drums, a true 7-song shuffle bag, a **music-only Song ID + 5-bar equalizer + custom Music Note ON/OFF icon**, and uninterrupted frame-locked playback during 1541 disk loads).

## Quick Start (Play in VICE)

Requires VICE (`x64sc`, VICE's cycle-exact C64 core):

```bash
# Play with instant virtual drives (Side A in #8, Side B in #9, zero disk swapping!):
make play

# Play with authentic cycle-exact 1541-II True Drive Emulation (Side A in #8, Side B in #9):
make play-1541
```

### Controls

- **Type any free-form C64 question (up to 68 chars across 2 lines) + `RETURN`:**
  - *Side A:* `who created c64`, `how many interrupts are there`, `what does lda do`, `how does rts work`, `where is char memory`, `how do i move sprite 2`, `how many sprites`, `where is sid volume register`
  - *Side B:* `what is chrout`, `how does a for loop work`, `what is mid$`, `which chip controls the joystick`, `what is poke 53280`, `what is $0001`, `1541 bam track 18`, `how to open top and bottom borders`
- **`F1` (`MUSIC`):** Mute / unmute 3-voice 50 Hz C64 SID music at any time (even mid-stream; equalizer drops flat and note icon slashes red when muted)
- **`F3` (`TOPICS`):** Browse all **16 chapters / 640 topics** (press `F3` again to toggle Page 1 / Page 2)
- **`F7` (`RAND ?`):** Ask a random 1982 *Programmer's Reference Guide* question
- **`ESC` (`RUN/STOP` on C64):** Interrupt thinking or streaming mid-answer (keeps the partial response on screen until your next question starts, and resets the prompt cleanly; also clears the current typed prompt)
- **`↑` / `↓` (`CRSR UP` / `DOWN`):** Cycle through your last **6 past questions** (recalled directly into the prompt so you can re-run or edit them)
- **Single-drive mode (`#8` only):** If you only attach Side A to Drive `#8`, the app automatically prompts **`INSERT DISK SIDE B / A IN #8`** whenever you ask for a chapter on the other side (attach the other `.d64` via VICE's **File → Attach disk image → Drive 8** and press any key).

## How It Works (Adapting an LLM to a 1982 Stock 64 KB C64)

### Why We Didn't Just Train Raw Text on the Whole Book

A standard next-token LLM trained directly on raw book prose has to learn English grammar, general reasoning, *and* factual recall inside a single set of weights, which takes millions to billions of parameters (megabytes to gigabytes of RAM). Inside a **64 KB / 1 MHz Commodore 64** with only **~17 KB** of free RAM per loaded floppy file, a raw-text language model would produce grammatical gibberish.

Instead, this project adapts the modern **Distilled Mixture-of-Experts (MoE)** architecture to 8-bit hardware by splitting the job cleanly into two neural stages:

1. **Knowledge Distillation (Book → 640 Concise Topics):** The *Programmer's Reference Guide* and *User's Guide* are distilled into **640 screen-sized technical facts** across **16 specialist domains** (`E00`–`E15`, 40 topics each).
2. **Decoupled Neural "Understanding" + Neural "Generation":**
   - **Understanding (Router + Sub-Encoder):** Two tiny 4-bit/8-bit integer neural classifiers map your free-form English question onto 1 of the 640 topics, or refuse cleanly if it's out of domain.
   - **Generation (16 BitNet Causal Transformers):** Once the topic is selected, a real **1.58-bit ternary causal Transformer** runs autoregressive token-by-token inference in pure 6502 integer math to stream the answer.

Every answer you see on screen really is generated token-by-token by integer matrix multiplications on the 6510 CPU.


### End-to-End Inference Pipeline on the C64

```text
  Your Question ("how do i move sprite 2")
         │
         ▼
  ┌─────────────────────────────────────────────────────────────────────┐
  │ 1. BLOOM FILTER + 2-HASH TOKENIZER (tokenizer_d64.asm, tk_fuzzy.asm)│
  │    • Strip pure glue stopwords (keep semantic words: where/many/...)│
  │    • 4 KB Bloom Filter (32,768 bits, 6 probes, 2,027 C64 words)     │
  │    • Trailing-'s' plural stemming + 46-word 1-edit typo recovery    │
  │    • Emit 2 independent 10-bit hash buckets per word (or <UNK>)     │
  └──────────────────────────────────┬──────────────────────────────────┘
                                     │  ~0.1 ms/word
                                     ▼
  ┌─────────────────────────────────────────────────────────────────────┐
  │ 2. RESIDENT 16-CHAPTER MoE ROUTER  (d64_router.asm, $9E00–$B6E8)    │
  │    • 2-layer int4/int8 MLP: 1024 → 12 (ReLU) → 17 classes (6.2 KB)  │
  │    • Confidence + margin gate → Class 16 = Instant In-RAM Refusal   │
  └──────────────────────────────────┬──────────────────────────────────┘
                                     │  ~14 ms (0 ms disk on refusal!)
                                     ▼
  ┌─────────────────────────────────────────────────────────────────────┐
  │ 3. DEMAND-PAGED 1541 EXPERT LOADER  (d64_loader.asm → $5800–$9DFF)  │
  │    • Cache hit if same chapter (0 ms); else loads 17 KB E00..E15    │
  │    • Supports 1 drive (#8 + Side A/B swap) or 2 drives (#8 + #9)    │
  │    • Keeps 50 Hz SID music running continuously during disk I/O     │
  └──────────────────────────────────┬──────────────────────────────────┘
                                     │
                                     ▼
  ┌─────────────────────────────────────────────────────────────────────┐
  │ 4. ON-DISK SUB-TOPIC ENCODER  (inside loaded 17 KB expert)          │
  │    • 2-layer int4/int8 MLP: 512 → 12 (ReLU) → 40 topics             │
  │    • Stage-2 uncertainty gate + latent (group, item) output tokens  │
  └──────────────────────────────────┬──────────────────────────────────┘
                                     │  ~11 ms
                                     ▼
  ┌─────────────────────────────────────────────────────────────────────┐
  │ 5. 1.58-BIT TERNARY BitNet TRANSFORMER  (llm.asm, pure 6502 math)   │
  │    • L=1, d_model=32, n_heads=2 (hd=16), d_ff=224, int4 TOK_EMB     │
  │    • 4-trit base-3 packed ternary weights ({-1,0,+1} → 81-entry LUT)│
  │    • Integer RMSNorm + KV-cached Causal Attention + 241-word dict   │
  │    • Streams answer token-by-token (640/640 bit-exact with PyTorch!)│
  └─────────────────────────────────────────────────────────────────────┘
```

#### Deep Dive Into Each Stage

1. **4 KB Bloom Filter, Selective Typo Recovery & 2-Hash Tokenizer ([tokenizer_d64.asm](c64/tokenizer_d64.asm), [tk_fuzzy.asm](c64/tk_fuzzy.asm)):**
   - **Semantic-aware stopword filtering:** Pure glue words (`what`, `how`, `which`, `the`, `tell`, `controls`, ...) are stripped, while meaning-bearing question words (`many`, `much`, `where`, `when`, `why`, `difference`, `big`, ...) and BASIC keywords (`let`, `for`, `run`, ...) are kept.
   - **4 KB Bloom Filter (`$4000–$4FFF`):** Packs **2,027 C64 vocabulary words + synonyms** (every 6510 opcode, BASIC V2 keyword, KERNAL entry point, VIC-II/SID/CIA register, and `$0000–$FFFF` address) into `32,768` bits using 6 hash probes (`h1` shift-5 + `i * h2` shift-3) in ~0.1 ms.
   - **Plural stemming & selective 1-edit typo recovery:** Unrecognized words ending in `'s'` retry their singular stem. If still unrecognized, `tk_fuzzy.asm` checks 1-edit distance (substitution, deletion, insertion, adjacent transposition, plus plural-stripped retry) against a selective 46-word core C64 programming dictionary (`memoy → memory`, `charcter → character`, `regiters → register`, `sprtes → sprite`, `interupts → interrupt`, `prnit → print`).
   - **Specific unknown-word refusal:** Truly unknown non-stopwords emit `<UNK>` and record the first unknown word so Stage 0 immediately refuses in RAM with `Unknown word: "<word>".` instead of hallucinating.
   - **Dual-compatible 2-hash embeddings:** Each recognized word emits two 10-bit bucket IDs (`[4..1023]` for the 1,024-bucket Router, masked with `& $01FF` → `[4..511]` for each 512-bucket Sub-Encoder).

2. **Always-Resident 16-Chapter Neural MoE Router & 2-Stage Refusal Gate ([d64_router.asm](c64/d64_router.asm), [main_prg_core.asm](c64/main_prg_core.asm)):**
   - A 2-layer factorized **hashed bag-of-words** integer MLP (`1024 → 12 → 17`, **6,377 bytes** relocated to `$9E00–$B6E8` at boot under banked-out BASIC ROM), evaluating in ~14 ms by summing 4-bit packed embeddings over the unordered input tokens, passing through 12 ReLU hidden neurons, and scoring 17 classes with 8-bit weights.
   - **3-layer refusal guard (`d64_check_uncertain`):**
     - **Stage 0 (Unknown word, 0 ms disk):** Any unrecognized non-stopword refuses immediately with `Unknown word: "<word>".`.
     - **Stage 1 (Multi-word Router gate, 0 ms disk):** Refuses if `top1 < 18`, or on 2+ word queries if `top1 < 36` and `margin < 6` (`"I don't know that C64 topic."`).
     - **Stage 2 (Multi-word Sub-Encoder gate):** After loading the chapter, refuses if `s_top1 < 40`, or if `s_top1 < 65` and `s_margin < 12`, preventing low-confidence guesses on out-of-scope questions like `"how do i square a number?"`.

3. **16 On-Disk Specialist Experts on 1 Double-Sided 1541 Floppy ([d64_loader.asm](c64/d64_loader.asm)):**
   - **Side A (`build/c64prg_llm_a.d64`, 591/664 blocks, 73 free):** Main program (`C64PRGLLM`) + `E00–E06` (**280 topics:** C64 Architecture, MOS 6510 Core, 6510 Opcodes A–L, 6510 Opcodes N–Z, VIC-II Graphics, Hardware Sprites, SID 6581).
   - **Side B (`build/c64prg_llm_b.d64`, 620/664 blocks, 44 free):** `E07–E15` (**360 topics:** BASIC V2 Commands, BASIC V2 Functions & Math, KERNAL Jump Table, CIA 6526 & I/O, 1541 Disk & Tape, Zero Page & Low RAM Map, Full Memory Map & POKEs, Hardware Ports & Pinouts, Game & Demoscene Tricks).
   - Each ~17 KB binary loads straight into `$5800–$9DFF` and bundles its own **Sub-Topic Encoder (`512 → 12 → 40`)**, **int4 `TOK_EMB`**, **1.58-bit Ternary BitNet weights**, and **241-word chapter dictionary**.
   - Follow-up questions in the same chapter hit RAM cache (**0 ms** disk load). Works seamlessly with **1 drive (`#8`)** (prompting **`INSERT DISK SIDE B / A IN #8`** when crossing sides) or **2 drives (`#8` Side A + `#9` Side B)** with zero swapping.

4. **1.58-Bit Ternary (BitNet) Causal Transformer in Pure 6502 ([llm.asm](c64/llm.asm)):**
   - **Zero-multiply ternary matvecs via 4-trit base-3 LUTs:** Every ternary weight `w ∈ {-1, 0, +1}` is packed **4 trits per byte** (`3⁴ = 81` states, `0..80`, ~1.58 bits/weight). For each 4-input column group `(x0, x1, x2, x3)`, the 6502 builds an **81-entry signed 16-bit LUT (`LUT_LO`/`LUT_HI` at `$C400–$C5FF`)** holding all 81 linear combinations `w0·x0 + w1·x1 + w2·x2 + w3·x3`. The inner matvec loop then becomes a pure table lookup + 16-bit accumulate (~9.75 CPU cycles per weight, zero bit shifts, zero branches, zero multiplies).
   - **Fast integer non-linearities & multiplies:**
     - **Quarter-square 8×8 → 16-bit multiply** (`QSQ_LO`/`QSQ_HI` at `$CC00–$CFFF`, generated in 2 ms at boot via `qsq[i] = qsq[i-1] + (i >> 1)`): `a·b = QSQ[a+b] - QSQ[|a-b|]` in ~36 cycles.
     - **Integer RMSNorm & Causal Self-Attention:** Precomputed lookup tables `SQ_DIV64`, `INV_RMS`, `EXP_LUT`, and `RECIP_LUT` (`$3580–$37FF`) plus a full **2.5 KB KV-cache** (`$BA00–$C3FF`) so prior tokens are never recomputed.
   - **Bit-for-bit integer equivalence:** The PyTorch reference integer simulator ([ref_c64_sim.py](python/ref_c64_sim.py)) and the 6502 engine in [llm.asm](c64/llm.asm) agree **640/640 (100.00%)** token-for-token.

### Training, Data Augmentation & Quality Control Workflow

Because there is no hardcoded routing table on the C64, improving how the system understands natural phrasing follows a real tiny-LLM data-and-eval loop in [train_d64.py](python/train_d64.py) and [qc_eval.py](python/qc_eval.py):

- **Router & Sub-Encoder Training (`--encoders-only`, ~2 min):**
  - Trained in PyTorch with **Quantization-Aware Training (QAT)** (float warmup → straight-through 4-bit/8-bit quantization), **3-seed multi-start QAT** on the 12-unit Router (selecting the highest quantized train accuracy, completely blind to eval sets), and word-pair dropout so the network doesn't over-rely on any single word.
  - **Systematic domain & answer-fact augmentations** (never hardcoding eval questions!):
    - Domain synonym expansion (`char/charset/font`, `ram/memory`, `sound/audio/tone`, `music/song/melody`, `disk/floppy/drive`, `move/position`, etc.).
    - Answer-aware I/O register & memory-address framing (`"<topic> register"`, `"where <topic>"`) automatically derived from `$Dxxx`/`$xxxx` addresses present in each answer.
    - Automatic standalone calibration for all hex (`$xxxx`) and 3–5 digit decimal C64 addresses (`53280`, `54296`, `646`, `$ffe4`, ...).
    - Answer-aware per-sprite `0..7` instance-invariance augmentation so arbitrary sprite indices (`"how do i move sprite 2"`, `"enable sprite 6"`, `"sprite 3 color"`) don't get hijacked by stray single-digit hash collisions.
    - **Automatic Answer-Fact Mining (Sub-Encoders):** Automatically mines `<N> <unit>` counts (`"how many <unit> <subject>"`) and global high-IDF content words directly from all 640 answers so every Sub-Encoder knows what its own answers actually say.
- **BitNet Decoder Training (2-Phase Integer-Exact):**
  - **Phase 1:** Float Straight-Through Estimator (STE) cosine-scheduled training for 850 epochs.
  - **Phase 2:** Exact-integer simulation fine-tuning with 12× hard-token loss boosting until all **40/40** answers per expert hit **100% exact integer reproduction** (`640/640` total).
- **Automated Auditing & Honest 64 KB Hardware Trade-Off:**
  - Packing **640 topics** and **2,027 words** into an order-independent **6.2 KB / 12-neuron hashed bag-of-words router** (`1,024` shared hash buckets) is what makes 14 ms routing possible on a 1 MHz 6510, and it also defines the real boundary of what the model can and cannot do. Our **9-suite `make qc` benchmark** (including 173 strictly held-out blind paraphrases + zero cross-chapter duplicate hygiene) and our **1,573-probe `make audit` answer-derived stress fuzzer** ([audit_fuzzer.py](python/audit_fuzzer.py)) automatically surface blindspots across all 640 topics.

### What It Excels At & 64 KB Limits

- **Built as a Neural Reference Guide:** Excels at direct and paraphrased C64 lookup questions: registers (`which register controls joystick`, `$D020`, `53280`), 6510 opcodes (`what does lda do`), BASIC V2 commands & functions (`for loop in basic`, `what is mid$`), KERNAL entry points (`$FFD2`, `what is chrout`), VIC-II/SID/CIA hardware, 1541 disk commands, and memory-map POKEs.
- **Not a General-Purpose Code Writer or Reasoning Engine:** Because question understanding runs inside a **6.2 KB / 12-neuron hashed bag-of-words router** (unordered word embeddings with shared hash buckets and no multi-step reasoning), it cannot synthesize arbitrary programs or solve open-ended compositional coding prompts (e.g., *"how to print numbers from 1 to 10"* or *"write a fizzbuzz in BASIC"*). In those cases, loose words and digits can collide with unrelated topics or trigger the 2-stage refusal gate (`I don't know that C64 topic.`).
- **Fixed 640-Topic Knowledge Base:** Everything it knows comes from the 640 distilled PRG & User's Guide topics across `E00–E15` (press **`F3`** on the C64 to browse all 16 chapters). Out-of-domain questions are refused in RAM without disk access.

### Other LLMs for the Commodore 64

Several other projects explore running real neural language models on Commodore 64 hardware, each making very different hardware vs. capability trade-offs:

| Project | Hardware Required | Architecture | Speed & Trade-Off |
|---|---|---|---|
| **[C64 PROGRAMMER'S LLM](https://github.com/ediril/c64-llm)** *(this repo)* | **Stock 1 MHz / 64 KB C64** + 1541 floppy (zero REU, zero turbo) | 16-Expert MoE: 6.2 KB hashed BoW Router + 16 on-disk 1.58-bit Ternary BitNets (`L=1, d=32, h=2, d_ff=224`) | **~2–4 s per answer at 1 MHz** (cached chapter), 640/640 factual C64 reference answers + GFX/SID; no word-order/compositional reasoning due to the 6.2 KB BoW router |
| **[ReadyOS C64 LLM (`Tiny 2.1` / `C64PROGINFO`)](https://readyos-c64.github.io/UltimateExperiments/tiny21/)** | **C64 Ultimate @ 64 MHz Turbo + 1–16 MB REU** (or VICE/REU) | Single 4-layer int8 char-level Transformer (`d=96, h=4, d_ff=256`, 97-char vocab, ~390 KB weights + REU KV cache) in 6502 assembly | **~31–32 s per answer at 64 MHz** (~34 min at stock 1 MHz); full 4-layer attention over prompt chars handles word order & richer Q&A, but requires REU + 64 MHz turbo |
| **[Soul Player C64](https://github.com/gizmo64k/soulplayer-c64)** | **Stock 1 MHz / 64 KB C64** + 1541 floppy (no REU) | Single 2-layer int8 decoder-only Transformer (~25K params, `d=32, h=4, d_ff=64`) in 6502 assembly | **~60 s per token at 1 MHz**; authentic end-to-end int8 Transformer on unmodified hardware, with experimental tiny-LM chatbot output rather than factual reference Q&A |
| **[Llama2.c64](https://github.com/ytmytm/llama2.c64)** | C64 + **2 MB REU** (`oscar64` C port; VICE `-warp` or turbo recommended) | Port of Karpathy's `llama2.c` running `stories260K` (260K params) streamed from REU | ~8 min/token at 1 MHz; generates short TinyStories continuations (story completion rather than Q&A/chat), requiring a 2 MB REU |
| **[F# `stories260K` (`zero-csharp`)](https://github.com/OnurGumus/zero-csharp)** | C64 + **2 MB REU** | F# ahead-of-time compiled directly to native 6502 (no .NET runtime) running int8 `stories260K` | ~1 token/min at 1 MHz; faster int8 TinyStories generation than C ports, still requires a 2 MB REU |
| **[`semu-c64`](https://github.com/trholding/semu-c64)** | C64 + **2 MB REU** | Bare-metal RISC-V emulator (`semu`) running single-file `llama2.c` (`L2E`) binaries out of REU | Demonstrates running unmodified RISC-V LLM binaries on a C64 via emulation + REU rather than native 6502 inference |

**How the approaches compare:** Running neural language models on a 1982 8-bit machine forces a sharp three-way trade-off between **stock hardware**, **interactive speed at 1 MHz**, and **full multi-layer attention over the prompt**:
- **REU + Turbo Single Transformers** (*ReadyOS `C64PROGINFO`*, *Llama2.c64*, *zero-csharp*, *semu-c64*) keep a traditional multi-layer Transformer (`260K–390K` params) so the model attends directly across prompt tokens, at the cost of requiring 1–16 MB of REU expansion RAM (and either 64 MHz FPGA turbo or minutes per token at 1 MHz).
- **Stock 64 KB Single Transformer** (*Soul Player C64*) stays strictly on an unmodified 1 MHz / 64 KB C64 with one end-to-end 2-layer int8 Transformer (~25K params), trading interactive speed (~60 s/token) and factual recall for pure single-model attention.
- **Stock 64 KB Distilled BitNet MoE** *(this project)* stays strictly on an unmodified 1 MHz / 64 KB C64 + standard 1541 floppy and achieves **~2–4 s interactive factual answers at 1 MHz** by combining zero-multiply 1.58-bit ternary LUTs with 16 on-disk specialist BitNet experts, trading away compositional word-order reasoning via the 6.2 KB hashed bag-of-words router.

### Stock 64 KB C64 Memory Map (`$01 = $36`, BASIC ROM Banked Out)

| Address Range | Size | Contents |
|---|---:|---|
| `$0002–$0057` | 86 B | Zero-page runtime & BitNet inference pointers (KERNAL `$90–$FF` untouched) |
| `$0400–$07E7` | 1,000 B | VIC-II 40×25 Screen RAM (Rows 0–4 multicolor scroller, Rows 5–24 terminal) |
| `$0801–$3358` | 11,096 B | Main 6502 engine: Core + 2-stage gate, 7-track SID + 5-stage IRQ, UI + History, BitNet, 1541 Loader, Fuzzy Matcher |
| `$3400–$3576` | 375 B | Selective 46-word C64 programming typo dictionary (`FUZZY_WORDS`) |
| `$3580–$37FF` | 640 B | Integer math LUTs (`SQ_DIV64`, `INV_RMS`, `EXP_LUT`, `RECIP_LUT`) |
| `$3800–$3FFF` | 2,048 B | Custom mixed-case charset + EQ bars (`$80–$87`) + 110 GFX scroller tiles + Music Note ON/OFF (`$F6/$F7`) |
| `$4000–$5270` | 4,721 B | 4 KB Bloom Filter (`$4000–$4FFF`) + Stopwords table + Song 6 V1 |
| `$5280–$57F3` | 1,396 B | `tokenizer_d64.asm`, `d64_router.asm`, boot relocator, Song 6 V2 |
| `$5800–$9DFF` | 17,920 B | **Hot-swapped 1541 Specialist Expert slot** (currently loaded `E00`–`E15`) |
| `$9E00–$B6E8` | 6,377 B | **Always-resident 16-Chapter Neural MoE Router** (`1024 → 12 → 17` int4/int8) |
| `$B700–$B9EF` | 752 B | 64-step SID track data + 2-bit packed drums (all 7 songs) |
| `$BA00–$C3FF` | 2,560 B | Transformer KV-cache (`K_CACHE_L0` + `V_CACHE_L0`, 40 tokens × 32 dim) |
| `$C400–$CBFF` | 2,048 B | 81-entry 4-trit LUT, 16-bit accumulators, activations, 2-line 68-char prompt, 6-slot Up/Down history ring buffer (`$C458+`, `$C558+`, `$CB40+`) |
| `$CC00–$CFFF` | 1,024 B | Boot-generated Quarter-Square multiply table (`QSQ_LO`/`QSQ_HI`) |
| `$D000–$DFFF` | 4,096 B | VIC-II, SID 6581, Color RAM, CIA1/CIA2 I/O |
| `$E000–$FFFF` | 8,192 B | Stock KERNAL ROM (1541 IEC `LOAD`, keyboard `GETIN`/`STOP`) |

## Demoscene UI, 5-Row GFX Scroller & 7-Track 6581 SID Engine

- **5-Row (40 px tall) Twin-Interlocking 3D Plasma Sine-Wave GFX Ribbon ([make_demo_scroller.py](python/make_demo_scroller.py), [sid_music.asm](c64/sid_music.asm)):**
  - Smooth `$D016` multicolor scrolling + dual-harmonic 6502 morphing with random direction reversals and zero sprites.
  - Uses VIC-II's per-cell Hi-Res-in-Multicolor mode so custom 8×8 C64 pixel-art motifs (**Commodore `C=` logo, 6510/SID DIP chip, 3-layer neural network, SID synth waveforms, 1541 floppy disk, and circuit chevrons**) reveal smoothly when the ribbon expands open and disappear when it pinches shut.
- **5-State VIC-II Raster-Split Copperbar IRQ (`$2E → $3A → $51 → $59 → $F8`):**
  - Cleanly splits the 40 px multicolor copperbar banner from the razor-sharp 40-column Hi-Res Hacker Terminal, with static neon green/cyan perimeter accents, automatic git-derived version stamp (`v<major>.<day>.<commits>`), and a **music-only Song ID + 5-bar SID equalizer + custom cyan/slashed-red Music Note icon** (`[1.....]♫`).
- **7-Track 50 Hz PWM Chord-Arpeggio SID Engine ([sid_music.asm](c64/sid_music.asm), [sid_songs.inc](c64/sid_songs.inc), [sid_songs_extra.inc](c64/sid_songs_extra.inc)):**
  - **7 dark/techy 64-step compositions** (*1: 1982 Groove*, *2: Silicon Pulse*, *3: Night Grid*, *4: Dark Sector*, *5: Cyber Run*, *6: Starlight Grid*, *7: Root Access*) played via a true **7-song shuffle bag** (zero back-to-back repeats, hardware-timer seeded).
  - Features per-song 6581 waveforms (PWM Pulse, Sawtooth, Triangle, Saw+Pulse combined), per-song filter modes (LP, BP, LP+BP), 50 Hz 3-note chord arpeggios and delayed-vibrato melodic synth leads, per-note *Last Ninja*-style resonant filter cutoff envelopes, 2-bit packed Voice 3 Simmons Kick/Snare/Hi-Hat percussion, and **frame-locked music playback during 1541 disk loads** via a single lightweight bottom-border VIC-II raster IRQ (`$F8` in `sid_load_irq`, keeping exact PAL 50 Hz / NTSC 60 Hz tempo with zero speedup).

## Quality Control & Verification (`make qc` & VICE `x64sc`)

| Metric / QC Suite | Result |
|---|---|
| **Hardware Required** | Stock, unexpanded 64 KB C64 + standard 1541 floppy drive (zero REU!) |
| **Distribution Media** | 1 Double-Sided 1541 Floppy (`c64prg_llm_a.d64` + `c64prg_llm_b.d64` + `c64prg_llm.vfl`) |
| **Knowledge Scope** | **640 topics** across **16 specialist chapters** (`40` topics/expert, `3,856` output vocab slots) |
| **BitNet Pure-Int Exactness** | **`640/640 (100.00%)`** bit-exact PyTorch ↔ 6502 integer match |
| **1. Blind Held-Out Natural Paraphrases (173)** | **`142/173`** answered right, `9` clean refusals (**`86.6%`** precision on answered) |
| **2. Out-of-Domain Refusal (24)** | **`24/24 (100.0%)`** instant in-RAM refusals (0 ms disk access) |
| **3. Full Training Prompts (3,502)** | **`98.54%`** Router / **`98.09%`** Router + Sub-Encoder |
| **4. Programming Typo Recovery (13)** | **`13/13 (100.0%)`** (`memoy`, `regiters`, `sprtes`, `interupts`, `prnit`, ...) |
| **5. Short Casual Queries (30)** | **`26/30 (86.7%)`** |
| **6. Core Single-Concept Lookups (63)** | **`61/63 (96.8%)`** |
| **7. Adversarial Templates & Raw Addresses (51)** | **`46/51 (90.2%)`** |
| **8. Numbered Objects & Sprites `0..7` (33)** | **`31/33 (93.9%)`** |
| **9. Cross-Chapter Duplicate Hygiene** | **`0 conflicts (PASS)`** |
| **Automated 640-Topic Fuzzer (`make audit`, 1,573)** | **`1,178/1,573 (74.9%)`**, `101` clean refusals (**`80.0%`** precision; `97.6%` casual, `96.6%` hex addrs) |
| **VICE `x64sc` Verification** | **PASS** (Side A/B experts, Instant OOD Refusal, Live Disk Swap, Audio & UI) |

## Rebuilding From Scratch

Requires Python 3.10+ (PyTorch & NumPy in `.venv`), `64tass`, and VICE (`x64sc`):

```bash
make scroller   # Generate 5-row (40px) plasma sine wave & pixel-art GFX ribbon tiles
make train      # Train 16-chapter Router + 16 Specialist Sub-Encoders & BitNets (640 topics)
make export     # Export 6502 binary weights/LUTs & build Side A/B .d64 + .vfl fliplist
make d64        # Assemble build/c64prg_d64.prg (auto-versioned via git) & rebuild Side A/B .d64
make qc         # Run the full 9-suite blind, OOD, typo, adversarial & duplicate-hygiene QC
make audit      # Run the 1,573-probe automated 640-topic answer-derived stress fuzzer
make test       # Run automated cycle-exact VICE x64sc + 1541-II Side A/B verification
```

> **Tip:** To retrain only the Router and 16 Sub-Encoders after editing prompts or augmentations (without re-running the 640/640 BitNet decoders), run:
> ```bash
> .venv/bin/python python/train_d64.py --encoders-only && make qc && .venv/bin/python python/export_d64.py && make d64
> ```

## License

Released under the [MIT License](LICENSE). Copyright (c) 2026 Emrah Diril.

