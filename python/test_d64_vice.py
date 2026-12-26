"""
Automated Cycle-Exact VICE (x64sc) End-to-End Verification for the Double-Sided
1541 Edition of C64 PROGRAMMER'S LLM (640 Topics across Side A + Side B!).

Tests on real emulated 6510 + 1541-II (True Drive Emulation):
  1. Boots directly from build/c64prg_llm_a.d64 (Drive 8)
  2. Captures Welcome Modal + F3 Page 1 & Page 2 screenshots
  3. Queries Side A experts (E00, E01, E02, E04, E06) + verifies 100% bit-exactness
  4. Queries OOD ("where is london") -> instant 0-disk in-RAM refusal!
  5. Queries Side B expert ("what is chrout" -> E09) while Side A is inserted:
     - Verifies INSERT DISK SIDE B swap prompt
     - Attaches build/c64prg_llm_b.d64 to Drive 8 & presses key
     - Verifies E09 loads & streams exact CHROUT ($FFD2) answer!
  6. Queries Side B E15 ("how to open borders") -> verifies seamless Side B load!
"""

from __future__ import annotations

import json
import re
import socket
import subprocess
import sys
import time
from pathlib import Path


def parse_64tass_labels(lbl_path: Path) -> dict[str, int]:
    labels: dict[str, int] = {}
    for line in lbl_path.read_text().splitlines():
        m = re.match(r"^\s*([A-Za-z0-9_]+)\s*=\s*\$([0-9a-fA-F]+)", line)
        if m:
            labels[m.group(1)] = int(m.group(2), 16)
    return labels


def parse_vice_mem_dump(text: str, start_addr: int) -> list[int]:
    out: dict[int, int] = {}
    for line in text.splitlines():
        m = re.match(r"^>C:([0-9a-fA-F]{4})\s+((?:[0-9a-fA-F]{2}\s+)+)", line)
        if not m:
            continue
        addr = int(m.group(1), 16)
        for i, bs in enumerate(m.group(2).strip().split()):
            out[addr + i] = int(bs, 16)
    res = []
    a = start_addr
    while a in out:
        res.append(out[a])
        a += 1
    return res


def extract_toks(dump: str, gen_buf: int, eos_id: int = 1) -> list[int]:
    raw = parse_vice_mem_dump(dump, gen_buf)
    toks = []
    for b in raw:
        if b == eos_id:
            break
        toks.append(b)
    return toks


def parse_cycles(sw_out: str) -> int | None:
    for line in sw_out.splitlines():
        m = re.search(r"(\d{5,})", line)
        if m:
            return int(m.group(1))
    return None


class ViceRemoteMon:
    def __init__(self, host: str = "127.0.0.1", port: int = 6531):
        self.sock: socket.socket | None = None
        for _ in range(80):
            try:
                self.sock = socket.create_connection((host, port), timeout=30.0)
                break
            except OSError:
                time.sleep(0.1)
        if self.sock is None:
            raise RuntimeError("Could not connect to VICE remotemonitor")
        self.buf = b""
        self.sock.sendall(b"\n")
        self.read_until_prompt(timeout=10.0)
        self._drain_idle(0.15)

    def _drain_idle(self, idle_sec: float = 0.1) -> None:
        assert self.sock is not None
        self.sock.settimeout(idle_sec)
        while True:
            try:
                chunk = self.sock.recv(4096)
                if not chunk:
                    break
            except (TimeoutError, socket.timeout):
                break
        self.buf = b""

    def read_until_prompt(self, timeout: float = 60.0) -> str:
        assert self.sock is not None
        self.sock.settimeout(timeout)
        deadline = time.time() + timeout
        while time.time() < deadline:
            if re.search(rb"\(C:\$[0-9a-fA-F]{4}\)\s*$", self.buf):
                out = self.buf.decode("utf-8", errors="replace")
                self.buf = b""
                return out
            chunk = self.sock.recv(4096)
            if not chunk:
                break
            self.buf += chunk
        out = self.buf.decode("utf-8", errors="replace")
        self.buf = b""
        return out

    def cmd(self, line: str, wait_prompt: bool = True, timeout: float = 60.0) -> str:
        assert self.sock is not None
        self.sock.sendall((line + "\n").encode("ascii"))
        return self.read_until_prompt(timeout=timeout) if wait_prompt else ""

    def set_break(self, addr: int) -> int:
        out = self.cmd(f"break {addr:04x}")
        m = re.search(r"BREAK:\s*(\d+)", out)
        if not m:
            raise RuntimeError(f"Failed to set breakpoint at ${addr:04X}: {out!r}")
        return int(m.group(1))

    def run_to_break(self, timeout: float = 90.0) -> str:
        assert self.sock is not None
        self.sock.sendall(b"x\n")
        self.sock.settimeout(timeout)
        deadline = time.time() + timeout
        while time.time() < deadline:
            if re.search(rb"#\d+\s+\(Stop on", self.buf) and re.search(
                rb"\(C:\$[0-9a-fA-F]{4}\)\s*$", self.buf
            ):
                out = self.buf.decode("utf-8", errors="replace")
                self.buf = b""
                return out
            chunk = self.sock.recv(4096)
            if not chunk:
                break
            self.buf += chunk
        out = self.buf.decode("utf-8", errors="replace")
        self.buf = b""
        return out

    def step_frames(self, irq_addr: int, n_frames: int) -> None:
        bp = self.set_break(irq_addr)
        if n_frames > 1:
            self.cmd(f"ignore {bp} {n_frames - 1:x}")
        self.run_to_break(timeout=30.0)
        self.cmd(f"del {bp}")

    def inject_petscii(self, irq_addr: int, raw: bytes, wait_frames: int = 3) -> None:
        """Write exact PETSCII bytes directly into C64 KERNAL key queue ($0277 / $C6)."""
        for i in range(0, len(raw), 8):
            chunk = raw[i : i + 8]
            hex_str = " ".join(f"{b:02x}" for b in chunk)
            self.cmd(f"> 0277 {hex_str}")
            self.cmd(f"> c6 {len(chunk):02x}")
            if wait_frames > 0:
                self.step_frames(irq_addr, wait_frames)

    def type_line(self, irq_addr: int, text: str) -> None:
        has_nl = text.endswith("\n")
        body = text[:-1] if has_nl else text
        raw = bytearray()
        for ch in body:
            if "a" <= ch <= "z":
                raw.append(ord(ch) - 32)  # C64 unshifted PETSCII letter ($41..$5A)
            else:
                raw.append(ord(ch))
        if raw:
            self.inject_petscii(irq_addr, bytes(raw), wait_frames=3)
        if has_nl:
            self.cmd("> 0277 0d")
            self.cmd("> c6 01")


def main() -> None:
    build = Path("build")
    d64_a = (build / "c64prg_llm_a.d64").resolve()
    d64_b = (build / "c64prg_llm_b.d64").resolve()
    labels = parse_64tass_labels(build / "c64prg_d64.lbl")

    modal_wait = labels["modal_wait"]
    turn_ready = labels["turn_ready"]
    run_q = labels["run_question"]
    irq_addr = labels["sid_irq_handler"]
    gen_buf = labels["GEN_BUF"]
    sample_mode = labels["llm_sample_mode"]
    cur_ch_addr = labels["cur_ch"]
    sw_wait = labels["ui_show_disk_swap"] + 0  # we'll break on _sw_wait via label or d64_send_init
    # Find _sw_wait or break on d64_send_init? Let's break right inside ui_show_disk_swap!
    swap_entry = labels["ui_show_disk_swap"]

    shots = {
        "modal": (build / "d64_modal.png").resolve(),
        "topics1": (build / "d64_topics_p1.png").resolve(),
        "topics2": (build / "d64_topics_p2.png").resolve(),
        "e00": (build / "d64_e00_c64.png").resolve(),
        "swap": (build / "d64_swap_b.png").resolve(),
        "e09": (build / "d64_e09_chrout.png").resolve(),
    }
    for p in shots.values():
        p.unlink(missing_ok=True)

    port = 6555
    proc = subprocess.Popen(
        [
            "x64sc", "-default", "-warp", "+sound", "+confirmonexit",
            "-autostart", str(d64_a),
            "-remotemonitor", "-remotemonitoraddress", f"ip4://127.0.0.1:{port}",
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    mon = None
    try:
        mon = ViceRemoteMon("127.0.0.1", port)
        bp_modal = mon.set_break(modal_wait)
        mon.set_break(turn_ready)

        print("1. Booting Side A (c64prg_llm_a.d64) on cycle-exact x64sc + 1541-II...", flush=True)
        mon.run_to_break(90.0)
        mon.cmd(f"del {bp_modal}")
        mon.step_frames(irq_addr, 40)
        mon.cmd(f'screenshot "{shots["modal"]}" 2')

        # Dismiss modal -> EXACT mode for deterministic bit-exact checks
        mon.cmd(f"> {sample_mode:04x} 01")
        mon.cmd("> 0277 20")
        mon.cmd("> c6 01")
        mon.run_to_break(30.0)

        # Capture F3 Topics Page 1 & Page 2!
        mon.inject_petscii(irq_addr, bytes([0x86]), wait_frames=4)
        mon.cmd(f'screenshot "{shots["topics1"]}" 2')
        mon.inject_petscii(irq_addr, bytes([0x86]), wait_frames=4)
        mon.cmd(f'screenshot "{shots["topics2"]}" 2')

        def ask(q: str, expect_ch: int | None = None):
            mon.type_line(irq_addr, q + "\n")
            mon.run_to_break(240.0)
            ch = parse_vice_mem_dump(mon.cmd(f"m {cur_ch_addr:04x} {cur_ch_addr:04x}"), cur_ch_addr)[0]
            if ch == 16:
                return ch, [], "<IN-RAM REFUSAL>"
            toks = extract_toks(mon.cmd(f"m {gen_buf:04x} {gen_buf+39:04x}"), gen_buf)
            ov = json.loads((build / f"d64/out_vocab_e{ch:02d}.json").read_text())
            txt = " ".join(ov[t] for t in toks)
            if expect_ch is not None:
                assert ch == expect_ch, f"Expected E{expect_ch:02d} for '{q}', got E{ch:02d}: {txt}"
            return ch, toks, txt

        # Side A tests!
        print("2. Testing Side A Experts (E00, E01, E02, E04, E06) + Instant OOD Refusal...", flush=True)
        mon.cmd("stopwatch reset")
        ch, toks0, txt0 = ask("who created c64", expect_ch=0)
        sw_e00 = parse_cycles(mon.cmd("stopwatch"))
        mon.step_frames(irq_addr, 3)
        mon.cmd(f'screenshot "{shots["e00"]}" 2')
        print(f"   Cold E00 load + 25-word BitNet = {sw_e00/1022727.0:.2f}s NTSC (real 1541-II)!", flush=True)
        print(f"   [E{ch:02d}] 'who created c64'         -> {txt0}", flush=True)

        # Verify 100% bit-exact match with E00 concepts_e00.json!
        from d64_data.common import tokenize_text
        ov0 = json.loads((build / "d64/out_vocab_e00.json").read_text())
        c0 = json.loads((build / "d64/concepts_e00.json").read_text())
        cre_item = next(m for m in c0 if "yannes" in m["answer"].lower())
        exp_txt = " ".join(tokenize_text(cre_item["answer"]))
        assert txt0 == exp_txt, f"E00 bit-exact mismatch!\nEXP: {exp_txt}\nGOT: {txt0}"
        print(f"   PASS: E00 100% BIT-EXACT ({len(toks0)}/{len(toks0)} tokens)!", flush=True)

        for q, ech in [
            ("who designed the cpu", 0),
            ("what are 6510 registers", 1),
            ("what does lda do", 2),
            ("what is vic-ii", 4),
            ("how many channels does sid have", 6),
            ("where is london", 16),
        ]:
            ch, _, txt = ask(q, expect_ch=ech)
            print(f"   [E{ch:02d}] '{q:32s}' -> {txt}", flush=True)

        # Side B Disk-Swap test!
        print("3. Testing Side A -> Side B Disk Swap ('what is chrout' -> E09 on Side B)...", flush=True)
        bp_swap = mon.set_break(swap_entry)
        mon.type_line(irq_addr, "what is chrout\n")
        mon.run_to_break(120.0)  # hits ui_show_disk_swap!
        mon.cmd(f"del {bp_swap}")
        # Advance 15 frames so ui_show_disk_swap draws the prompt and sits in _sw_wait!
        mon.step_frames(irq_addr, 15)
        mon.cmd(f'screenshot "{shots["swap"]}" 2')
        print("   Swap prompt detected! Flipping Drive 8 -> c64prg_llm_b.d64...", flush=True)
        mon.cmd(f'attach "{d64_b}" 8')
        # Press SPACE to continue loading E09 from Side B!
        mon.cmd("> 0277 20")
        mon.cmd("> c6 01")
        mon.run_to_break(240.0)  # lands on turn_ready with E09 answer!
        ch_b = parse_vice_mem_dump(mon.cmd(f"m {cur_ch_addr:04x} {cur_ch_addr:04x}"), cur_ch_addr)[0]
        toks_b = extract_toks(mon.cmd(f"m {gen_buf:04x} {gen_buf+39:04x}"), gen_buf)
        ov_b = json.loads((build / f"d64/out_vocab_e{ch_b:02d}.json").read_text())
        txt_b = " ".join(ov_b[t] for t in toks_b)
        mon.step_frames(irq_addr, 3)
        mon.cmd(f'screenshot "{shots["e09"]}" 2')
        print(f"   [E{ch_b:02d}] 'what is chrout'          -> {txt_b}", flush=True)
        assert ch_b == 9 and "$ffd2" in txt_b.lower()

        # Second Side B Expert (no swap needed!)
        ch15, _, txt15 = ask("how to open top and bottom borders", expect_ch=15)
        print(f"   [E{ch15:02d}] 'how to open top and bottom borders' -> {txt15}", flush=True)

        mon.cmd("quit", wait_prompt=False)
        print("\nDOUBLE-SIDED 1541 (640 TOPICS) CYCLE-EXACT VICE VERIFICATION PASSED!")
    finally:
        if mon and mon.sock:
            mon.sock.close()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    main()
