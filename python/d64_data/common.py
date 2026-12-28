"""
C64 PROGRAMMER'S LLM — Double-Sided 1541 Edition (16 Specialist Experts = 640 Topics)
Shared schema, chapter definitions, 768-word neural tokenizer & per-expert vocab builders.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Token ID Layout for 1541 Double-Sided Specialist Experts
#   Decoder vocab (256 slots per expert):
#     0       = <PAD>
#     1       = <EOS>
#     2..9    = <G0>..<G7>  (8 topic groups, pos=0)
#     10..14  = <I0>..<I4>  (5 items/group -> 8*5 = 40 topics/expert!, pos=1)
#     15..255 = 241 chapter-specialized output words!
# ---------------------------------------------------------------------------
DEC_PAD = 0
DEC_EOS = 1
DEC_GRP_BASE = 2
DEC_ITEM_BASE = 10
DEC_WORD_START = 15
MAX_EXP_WORDS = 256 - DEC_WORD_START  # 241 words per expert!

IN_PAD = 0
IN_EOS = 1
IN_SEP = 2
IN_UNK = 3
IN_WORD_START = 4
ROUTER_VOCAB = 1024         # 10-bit 2-Hash Neural Embedding space for Top-Level Router (2x fewer collisions!)
SUB_VOCAB = 512             # 9-bit 2-Hash Neural Embedding space for 16 on-disk Sub-Encoders
MAX_IN_VOCAB = SUB_VOCAB    # legacy alias (512)
ROUTER_DH = 12              # 1024x12 int4 -> 6,144 B + 12 + 204 + 17 = 6,377 B ($9E00-$B6E8!)
ROUTER_MIN_CONF = 18        # 6502 confidence gate: refuse weak hash-collision guesses
ROUTER_MIN_MARGIN = 0       # keep 0 so valid cross-chapter C64 ties (e.g. VIC vs MEM) still answer!
MAX_PROMPT_TOKS = 16        # up to 8 words x 2 hashes each
MAX_SEQ_LEN = 40
BLOOM_BYTES = 4096          # 32,768-bit 6-probe Bloom Filter ($4000-$4FFF -> 100% recall, ~0.5% OOD FP!)
BLOOM_PROBES = 6
NUM_EXPERTS = 16
TOPICS_PER_EXPERT = 40
REFUSAL_CLASS = NUM_EXPERTS  # class 16 in Top-Level Router (instant in-RAM refusal!)

# (expert_id, disk_side: 0=SideA 1=SideB, short_11char_title, filename_on_1541, f3_summary)
CHAPTERS_16: List[Tuple[int, int, str, str, str]] = [
    (0,  0, "C64 ARCH   ", "E00", "ARCH : creators, specs, NTSC/PAL, bus"),
    (1,  0, "MOS 6510   ", "E01", "6510 : regs, flags, ZP, stack, $0001 "),
    (2,  0, "6510 OP A-L", "E02", "OP1  : ADC/AND/ASL/BCC/CMP/JMP/LDA.. "),
    (3,  0, "6510 OP N-Z", "E03", "OP2  : NOP/ORA/PHA/ROL/SBC/STA/TXA.. "),
    (4,  0, "VIC-II GFX ", "E04", "VIC  : 16 colors, bitmap, $D018, IRQ "),
    (5,  0, "SPRITES    ", "E05", "SPR  : 8 MOBs, $D015, move, hits, MUX"),
    (6,  0, "SID 6581   ", "E06", "SID  : 3 voices, ADSR, filter, music "),
    (7,  1, "BASIC CMDS ", "E07", "BAS1 : PRINT, FOR/NEXT, POKE, LOAD   "),
    (8,  1, "BASIC FUNC ", "E08", "BAS2 : CHR$, MID$, RND, SIN, TI$, FRE"),
    (9,  1, "KERNAL ROM ", "E09", "KERN : CHROUT, GETIN, LOAD, PLOT, I/O"),
    (10, 1, "CIA & IO   ", "E10", "CIA  : timers, TOD, keys, joy, RS232 "),
    (11, 1, "1541 & TAPE", "E11", "1541 : tracks, BAM, DOS, fastload    "),
    (12, 1, "ZP & LOWRAM", "E12", "ZP   : $00-$03FF ptrs, vectors, keys "),
    (13, 1, "MEM & POKES", "E13", "MEM  : $0400-$FFFF map, famous POKEs "),
    (14, 1, "PORTS & HW ", "E14", "HW   : DIN pinouts, PSU, PLA, chips  "),
    (15, 1, "GAME & DEMO", "E15", "DEMO : scroll, raster, borders, math "),
]

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "am", "to", "of",
    "in", "on", "at", "with", "by", "from", "as", "it", "its", "this",
    "that", "my", "me", "you", "your", "i", "we", "they", "do", "does", "did",
    "has", "have", "had", "can", "could", "would", "should", "will", "about",
    "what", "how", "which", "please", "tell", "explain", "describe", "give",
    "gives", "show", "shows", "help", "find", "lets", "controls", "handles",
    "cause", "causes", "define", "take", "takes", "allow", "allows", "also", "like",
    "into", "some", "any", "there", "their", "so", "or", "and", "but", "all",
    "s", "t", "use", "used", "using", "supported", "support", "available",
    "possible", "exist", "exists", "work", "works", "working", "mean",
    "means", "meaning", "need", "want", "know", "kind", "kinds", "type",
    "types", "stand", "thing", "things", "different", "actually", "just",
    "really", "called",
}

PROPER_CASE: Dict[str, str] = {
    "c64": "C64", "commodore": "Commodore", "mos": "MOS", "vic": "VIC",
    "vicii": "VIC-II", "sid": "SID", "cia": "CIA", "cia1": "CIA1", "cia2": "CIA2",
    "basic": "BASIC", "kernal": "KERNAL", "petscii": "PETSCII", "ascii": "ASCII",
    "ram": "RAM", "rom": "ROM", "cpu": "CPU", "io": "I/O", "dram": "DRAM",
    "kb": "KB", "mb": "MB", "mhz": "MHz", "hz": "Hz", "khz": "kHz", "ms": "ms",
    "us": "us", "ntsc": "NTSC", "pal": "PAL", "adsr": "ADSR", "irq": "IRQ",
    "nmi": "NMI", "dma": "DMA", "reu": "REU", "iec": "IEC", "rs232": "RS-232",
    "datasette": "Datasette", "v2": "V2", "gcr": "GCR", "bam": "BAM",
    "din": "DIN", "psu": "PSU", "rf": "RF", "dc": "DC", "ac": "AC",
    "poke": "POKE", "pokes": "POKEs", "peek": "PEEK", "sys": "SYS",
    "print": "PRINT", "list": "LIST", "run": "RUN", "new": "NEW", "clr": "CLR",
    "end": "END", "stop": "STOP", "cont": "CONT", "goto": "GOTO", "gosub": "GOSUB",
    "return": "RETURN", "for": "FOR", "next": "NEXT", "step": "STEP",
    "if": "IF", "then": "THEN", "input": "INPUT", "get": "GET", "data": "DATA",
    "read": "READ", "restore": "RESTORE", "dim": "DIM", "let": "LET", "rem": "REM",
    "def": "DEF", "fn": "FN", "wait": "WAIT", "usr": "USR", "load": "LOAD",
    "save": "SAVE", "verify": "VERIFY", "open": "OPEN", "close": "CLOSE",
    "cmd": "CMD", "tab": "TAB", "spc": "SPC", "chr$": "CHR$", "asc": "ASC",
    "len": "LEN", "left$": "LEFT$", "right$": "RIGHT$", "mid$": "MID$",
    "str$": "STR$", "val": "VAL", "fre": "FRE", "rnd": "RND", "int": "INT",
    "abs": "ABS", "sgn": "SGN", "sqr": "SQR", "sin": "SIN", "cos": "COS",
    "tan": "TAN", "atn": "ATN", "log": "LOG", "exp": "EXP", "ti": "TI",
    "ti$": "TI$", "st": "ST", "pos": "POS", "pi": "PI", "not": "NOT",
    "lda": "LDA", "ldx": "LDX", "ldy": "LDY", "sta": "STA", "stx": "STX", "sty": "STY",
    "tax": "TAX", "tay": "TAY", "tsx": "TSX", "txa": "TXA", "txs": "TXS", "tya": "TYA",
    "pha": "PHA", "php": "PHP", "pla": "PLA", "plp": "PLP",
    "adc": "ADC", "sbc": "SBC", "inc": "INC", "inx": "INX", "iny": "INY",
    "dec": "DEC", "dex": "DEX", "dey": "DEY", "and": "AND", "ora": "ORA", "eor": "EOR",
    "asl": "ASL", "lsr": "LSR", "rol": "ROL", "ror": "ROR", "bit": "BIT",
    "cmp": "CMP", "cpx": "CPX", "cpy": "CPY",
    "bcc": "BCC", "bcs": "BCS", "beq": "BEQ", "bmi": "BMI", "bne": "BNE",
    "bpl": "BPL", "bvc": "BVC", "bvs": "BVS", "jmp": "JMP", "jsr": "JSR",
    "rts": "RTS", "rti": "RTI", "brk": "BRK", "nop": "NOP",
    "clc": "CLC", "cld": "CLD", "cli": "CLI", "clv": "CLV",
    "sec": "SEC", "sed": "SED", "sei": "SEI",
    "cint": "CINT", "ioinit": "IOINIT", "ramtas": "RAMTAS", "restor": "RESTOR",
    "vector": "VECTOR", "setmsg": "SETMSG", "second": "SECOND", "tksa": "TKSA",
    "memtop": "MEMTOP", "membot": "MEMBOT", "scnkey": "SCNKEY", "settmo": "SETTMO",
    "acptr": "ACPTR", "ciout": "CIOUT", "untlk": "UNTLK", "unlsn": "UNLSN",
    "listen": "LISTEN", "talk": "TALK", "readst": "READST", "setlfs": "SETLFS",
    "setnam": "SETNAM", "chkin": "CHKIN", "chkout": "CHKOUT", "clrchn": "CLRCHN",
    "chrin": "CHRIN", "chrout": "CHROUT", "settim": "SETTIM", "rdtim": "RDTIM",
    "getin": "GETIN", "clall": "CLALL", "udtim": "UDTIM", "screen": "SCREEN",
    "plot": "PLOT", "iobase": "IOBASE",
    "runstop": "RUN/STOP", "ctrl": "CTRL", "shift": "SHIFT", "cbm": "C=",
    "f1": "F1", "f3": "F3", "f5": "F5", "f7": "F7",
    "c64c": "C64C", "sx64": "SX-64", "c128": "C128", "z80": "Z-80", "cpm": "CP/M",
    "tramiel": "Tramiel", "jack": "Jack", "hubbard": "Hubbard", "rob": "Rob",
    "galway": "Galway", "martin": "Martin", "yannes": "Yannes", "bob": "Bob",
    "charpentier": "Charpentier", "al": "Al", "peddle": "Peddle", "chuck": "Chuck",
    "breadbin": "Breadbin", "tv": "TV", "crt": "CRT", "led": "LED", "pwm": "PWM",
    "koala": "Koala", "atari": "Atari", "ecm": "ECM", "tod": "TOD", "bcd": "BCD",
    "vblank": "VBlank", "lfo": "LFO", "rng": "RNG", "epyx": "Epyx",
    "jiffydos": "JiffyDOS", "dos": "DOS", "prg": "PRG", "seq": "SEQ", "rel": "REL",
    "hires": "Hi-Res", "lowpass": "Low-Pass", "bandpass": "Band-Pass",
    "highpass": "High-Pass", "ringmod": "Ring-Mod", "fld": "FLD", "fli": "FLI",
    "sdr": "SDR", "icr": "ICR", "atn": "ATN", "clk": "CLK", "srq": "SRQ",
    "phi2": "PHI2", "exrom": "EXROM", "game": "GAME", "roml": "ROML", "romh": "ROMH",
    "ddr": "DDR", "txttab": "TXTTAB", "vartab": "VARTAB", "arytab": "ARYTAB",
    "strend": "STREND", "fretop": "FRETOP", "memsiz": "MEMSIZ",
    "loram": "LORAM", "hiram": "HIRAM", "charen": "CHAREN", "cbm80": "CBM80",
    "potx": "POTX", "poty": "POTY", "mob": "MOB", "mobs": "MOBs", "msb": "MSB",
    "lsb": "LSB", "i": "I", "a": "A", "x": "X", "y": "Y", "sp": "SP", "pc": "PC",
    "sr": "SR", "n": "N", "v": "V", "z": "Z", "c": "C", "b": "B", "d": "D",
    "bitnet": "BitNet", "llm": "LLM", "lut": "LUT", "irq/nmi": "IRQ/NMI",
    "s-video": "S-Video", "gnd": "GND", "ba": "BA", "aec": "AEC", "r/w": "R/W",
    "5v": "5V", "9vac": "9VAC", "1541": "1541", "1530": "1530", "1571": "1571",
}


@dataclass
class QAItem:
    ch: int               # 0..15 expert ID
    name: str
    prompts: List[str]
    answer: str


def tokenize_text(text: str) -> List[str]:
    raw = re.findall(r"\$[0-9a-fA-F]+|\d+\.\d+|[A-Za-z0-9_]+[$%]?|[.,!?:;()\"/=+*#-]", text)
    return [t.lower() for t in raw]


def tokenize_prompt_words(text: str) -> List[str]:
    raw = re.findall(r"\$[0-9a-fA-F]+|[A-Za-z0-9_$%-]+", text.lower())
    out = [w for w in raw if w not in STOPWORDS and len(w) <= 15]
    return out[:MAX_PROMPT_TOKS]


def format_token_display(tok: str) -> str:
    if tok.startswith("$"):
        return tok.upper()
    if tok in PROPER_CASE:
        return PROPER_CASE[tok]
    return tok


def word_to_scrcodes(word: str) -> bytes:
    """Convert lowercase prompt word to exact C64 mixed-case screen codes (matching INPUT_BUF!)."""
    out = bytearray()
    for ch in word.lower():
        o = ord(ch)
        if 97 <= o <= 122:        # 'a'..'z' -> $01..$1A
            out.append(o - 96)
        elif 32 <= o <= 63:       # space, '$', '%', '-', '0'..'9', etc. -> identical!
            out.append(o)
        elif ch == "_":
            out.append(0x64)
        else:
            out.append(o & 0x3F)
    return bytes(out)


def hash16_scrcode(sc: bytes, seed: int, shift_k: int) -> int:
    """6502-exact 16-bit hash: h = ((h << shift_k) + h) ^ byte."""
    h = seed & 0xFFFF
    for b in sc:
        h = (((h << shift_k) + h) ^ b) & 0xFFFF
    return h


def bloom_bit_indices(word: str) -> List[int]:
    sc = word_to_scrcodes(word)
    h1 = hash16_scrcode(sc, 0x1505, 5)
    h2 = hash16_scrcode(sc, 0x9E37, 3)
    return [(h1 + i * h2) & 0x7FFF for i in range(BLOOM_PROBES)]


# Domain-level C64 synonym groups used for training-time data augmentation & Bloom Filter
# coverage across ALL 640 topics (purely linguistic equivalents, zero topic hardcoding!).
SYNONYM_GROUPS: List[Tuple[str, ...]] = [
    ("char", "character", "charset", "font"),
    ("ram", "memory"),
    ("rom", "memory"),
    ("video", "graphics", "gfx", "display"),
    ("sound", "audio", "synth", "beep", "tone"),
    ("music", "song", "tune", "melody", "bass"),
    ("volume", "loud", "quiet"),
    ("disk", "floppy", "drive"),
    ("directory", "catalog", "folder"),
    ("cpu", "processor"),
    ("assembly", "assembler"),
    ("addr", "address", "location"),
    ("reg", "register"),
    ("cmd", "command", "statement"),
    ("col", "color", "colour"),
    ("spr", "sprite", "mob"),
    ("joy", "joystick"),
    ("key", "keyboard"),
    ("tape", "cassette", "datasette"),
    ("vicii", "vic-ii", "vic"),
    ("made", "created", "create", "designed", "built", "build", "invented", "creator", "inventor"),
    ("switch", "switches", "change", "changes"),
    ("launch", "release", "released", "come", "came"),
    ("speed", "fast", "clock"),
    ("cost", "price"),
    ("delete", "scratch"),
    ("clear", "wipe"),
    ("enable", "turn"),
    ("expand", "stretch"),
    ("position", "move"),
    ("multiplexing", "multiplex"),
    ("size", "dimensions", "big"),
    ("kb", "kilobyte"),
    ("cartridge", "cart"),
    ("voltage", "volt"),
    ("wait", "delay", "pause", "sleep"),
    ("freeze", "crash", "hang"),
    ("many", "much", "count", "number", "total"),
    ("where", "located", "stored"),
]

SYNONYM_MAP: Dict[str, Tuple[str, ...]] = {}
for _grp in SYNONYM_GROUPS:
    for _w in _grp:
        _alts = tuple(x for x in _grp if x != _w)
        SYNONYM_MAP[_w] = tuple(dict.fromkeys(SYNONYM_MAP.get(_w, ()) + _alts))


def build_bloom_filter(all_items: List[QAItem]) -> Tuple[bytes, List[str]]:
    """Build 4 KB (32,768-bit) Bloom Filter covering 100% of C64 prompt words + synonyms!
    Excludes regular plural duplicates (w ending in 's', len>=4, whose singular w[:-1]
    is already in word_set) so both Python & 6502 unify singular/plural buckets automatically!"""
    word_set = {w for it in all_items for p in it.prompts for w in tokenize_prompt_words(p) if w != "<unk>"}
    for grp in SYNONYM_GROUPS:
        if any(w in word_set for w in grp):
            word_set.update(grp)
    # Drop redundant plurals whose singular exists (keeps non-plurals like jiffydos/ramtas/setlfs/yannes!)
    excluded_plurals = {
        w for w in word_set
        if len(w) >= 4 and w.endswith("s") and w[-2] not in "sui" and not w.startswith("$") and w[:-1] in word_set
    }
    word_set -= excluded_plurals
    words = sorted(word_set)
    bf = bytearray(BLOOM_BYTES)
    for w in words:
        for bit in bloom_bit_indices(w):
            bf[bit >> 3] |= 1 << (bit & 7)
    bf_bytes = bytes(bf)
    # Verify zero Bloom false positives among the excluded plurals so 6502 always stems them!
    fp_plurals = [w for w in sorted(excluded_plurals) if bloom_contains(bf_bytes, w)]
    if fp_plurals:
        print(f"  [note] {len(fp_plurals)} excluded plurals hit Bloom FP: {fp_plurals}")
    return bf_bytes, words


def bloom_contains(bf: bytes, word: str) -> bool:
    for bit in bloom_bit_indices(word):
        if not ((bf[bit >> 3] >> (bit & 7)) & 1):
            return False
    return True


def word_to_2hash_ids(word: str) -> Tuple[int, int]:
    """Emit dual-compatible 10-bit hash IDs (0..1023 for Router, & 0x1FF -> 0..511 for Sub-Enc)."""
    sc = word_to_scrcodes(word)
    t1 = hash16_scrcode(sc, 0x1505, 5) & 0x3FF
    t2 = hash16_scrcode(sc, 0x9E37, 3) & 0x3FF
    if (t1 & 0x1FF) < IN_WORD_START:
        t1 += IN_WORD_START
    if (t2 & 0x1FF) < IN_WORD_START:
        t2 += IN_WORD_START
    return t1, t2


# Selective 46-word core C64 programming dictionary for 1-edit typo recovery
# (len >= 5, pure letters ONLY -> never touches hex $D018, POKE numbers, or short opcodes!)
FUZZY_PROG_WORDS: Tuple[str, ...] = (
    # Memory & CPU
    "memory", "address", "register", "pointer", "vector", "stack",
    "accumulator", "assembly", "instruction", "opcode", "subroutine",
    "interrupt", "banking", "processor",
    # Graphics / VIC-II / Sprites
    "screen", "border", "background", "color", "character", "charset",
    "bitmap", "sprite", "collision", "raster", "scroll", "multicolor",
    # Sound / SID
    "channel", "voice", "volume", "filter", "waveform", "envelope", "frequency",
    # BASIC / KERNAL / Disk I/O
    "basic", "kernal", "print", "input", "variable", "string", "array",
    "function", "command", "random", "cursor", "directory", "program",
)


def _fuzzy_scan_exact(word: str) -> str | None:
    L = len(word)
    if L < 5 or not word.isalpha():
        return None
    for d in FUZZY_PROG_WORDS:
        M = len(d)
        if L == M:
            diffs = [i for i in range(L) if word[i] != d[i]]
            if len(diffs) == 1:
                return d
            if (
                len(diffs) == 2
                and diffs[1] == diffs[0] + 1
                and word[diffs[0]] == d[diffs[1]]
                and word[diffs[1]] == d[diffs[0]]
            ):
                return d
        elif L + 1 == M:  # missing 1 char (e.g. memoy -> memory)
            i = j = skips = 0
            while i < L and j < M:
                if word[i] == d[j]:
                    i += 1
                    j += 1
                else:
                    skips += 1
                    j += 1
                    if skips > 1:
                        break
            if skips <= 1:
                return d
        elif L == M + 1:  # extra 1 char (e.g. memmory -> memory)
            i = j = skips = 0
            while i < L and j < M:
                if word[i] == d[j]:
                    i += 1
                    j += 1
                else:
                    skips += 1
                    i += 1
                    if skips > 1:
                        break
            if skips <= 1:
                return d
    return None


def fuzzy_match_prog_word(word: str) -> str | None:
    """Exact mirror of 6502 tk_fuzzy_match: 1-edit match (+ trailing-'s' plural typo retry)."""
    hit = _fuzzy_scan_exact(word)
    if hit is not None:
        return hit
    if len(word) >= 6 and word.endswith("s"):
        return _fuzzy_scan_exact(word[:-1])
    return None


def encode_prompt_2hash(prompt: str, bf: bytes) -> List[int]:
    """Exact mirror of 6502 tokenizer_d64.asm: Stopwords -> Bloom -> Stem -> Fuzzy -> 2-Hash!"""
    if prompt.strip() == "<UNK>":
        return [IN_UNK]
    toks: List[int] = []
    for w in tokenize_prompt_words(prompt):
        if w == "<unk>":
            toks.append(IN_UNK)
        elif bloom_contains(bf, w):
            t1, t2 = word_to_2hash_ids(w)
            toks.extend((t1, t2))
        elif len(w) >= 4 and w.endswith("s") and bloom_contains(bf, w[:-1]):
            t1, t2 = word_to_2hash_ids(w[:-1])
            toks.extend((t1, t2))
        else:
            fixed = fuzzy_match_prog_word(w)
            if fixed is not None:
                t1, t2 = word_to_2hash_ids(fixed)
                toks.extend((t1, t2))
            else:
                toks.append(IN_UNK)
        if len(toks) >= MAX_PROMPT_TOKS:
            break
    if not toks:
        toks = [IN_UNK]
    return toks[:MAX_PROMPT_TOKS]


def build_shared_in_vocab(all_items: List[QAItem]) -> Tuple[List[str], Dict[str, int]]:
    """Legacy summary helper (counts unique prompt words)."""
    cnt = Counter()
    for it in all_items:
        for p in it.prompts:
            for w in tokenize_prompt_words(p):
                if w != "<unk>":
                    cnt[w] += 1
    words = sorted(cnt.keys())
    return ["<PAD>", "<EOS>", "<SEP>", "<UNK>"] + words, {w: i + 4 for i, w in enumerate(words)}


def encode_prompt(prompt: str, in_tok2id: Dict[str, int]) -> List[int]:
    return [IN_UNK, IN_SEP]


def build_expert_out_vocab(answers: List[str]) -> Tuple[List[str], Dict[str, int]]:
    """Build 256-slot chapter-specialized decoder vocabulary (<=241 words)."""
    cnt = Counter(w for ans in answers for w in tokenize_text(ans))
    words = sorted(cnt.keys())
    if len(words) > MAX_EXP_WORDS:
        raise ValueError(f"Expert output vocab overflow: {len(words)} > {MAX_EXP_WORDS}")
    ctrl = (
        ["<PAD>", "<EOS>"]
        + [f"<G{i}>" for i in range(8)]
        + [f"<I{i}>" for i in range(5)]
    )
    vocab = ctrl + words
    while len(vocab) < 256:
        vocab.append(f"<U{len(vocab)}>")
    return vocab, {w: i for i, w in enumerate(vocab)}
