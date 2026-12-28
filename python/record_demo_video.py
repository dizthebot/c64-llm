"""Record a crisp 1080p 50fps YouTube demo video of C64 PROGRAMMER'S LLM.

Captures 100% frame-accurate PAL video directly from VICE (x64sc) via the
Binary Monitor at the bottom-border 50.125 Hz raster IRQ (sid_irq_handler /
sid_load_irq) paired with cycle-locked 48 kHz reSID 6581 audio, then scales
exact 5x nearest-neighbor (384x216 -> 1920x1080) with ffmpeg.
"""

from __future__ import annotations

import os
import re
import socket
import struct
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from versioning import release_version

PAL_FPS = 985248.0 / (312 * 63)  # 50.124542124542124 Hz

# PETSCII special keys understood by ui_prg.asm (KERNAL GETIN)
KEY_RETURN = 0x0D
KEY_F1 = 0x85
KEY_F3 = 0x86
KEY_F7 = 0x88
KEY_CRSR_UP = 0x91
KEY_CRSR_DN = 0x11
KEY_STOP = 0x03


def parse_labels(lbl_path: Path) -> dict[str, int]:
    labels: dict[str, int] = {}
    for line in lbl_path.read_text().splitlines():
        m = re.match(r"^\s*([A-Za-z0-9_]+)\s*=\s*\$([0-9a-fA-F]+)", line)
        if m:
            labels[m.group(1)] = int(m.group(2), 16)
    return labels


def ascii_to_petscii(ch: str) -> int:
    o = ord(ch)
    if ord("a") <= o <= ord("z"):
        return o - 32  # PETSCII $41..$5A -> lowercase in C64 shifted font
    return o


class ViceBinaryMon:
    def __init__(self, host: str = "127.0.0.1", port: int = 6550):
        self.sock: socket.socket | None = None
        for _ in range(80):
            try:
                self.sock = socket.create_connection((host, port), timeout=20.0)
                break
            except OSError:
                time.sleep(0.1)
        if self.sock is None:
            raise RuntimeError("Could not connect to VICE binary monitor")
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.req_id = 0

    def _recv_exact(self, n: int) -> bytes:
        assert self.sock is not None
        chunks = []
        rem = n
        while rem > 0:
            c = self.sock.recv(rem)
            if not c:
                raise EOFError("VICE binary monitor disconnected")
            chunks.append(c)
            rem -= len(c)
        return b"".join(chunks)

    def recv_msg(self) -> tuple[int, int, int, bytes]:
        hdr = self._recv_exact(12)
        _stx, _api, blen, rtype, err, rid = struct.unpack("<BBIBBI", hdr)
        body = self._recv_exact(blen) if blen else b""
        return rtype, err, rid, body

    def call(self, cmd_id: int, body: bytes = b"") -> tuple[int, int, bytes]:
        assert self.sock is not None
        self.req_id += 1
        rid = self.req_id
        self.sock.sendall(
            struct.pack("<BBII", 0x02, 0x02, len(body), rid) + bytes([cmd_id]) + body
        )
        while True:
            rt, err, r, b = self.recv_msg()
            if r == rid:
                return rt, err, b

    def wait_stopped(self) -> None:
        while True:
            rt, _err, _rid, _body = self.recv_msg()
            if rt == 0x62:  # STOPPED
                return

    def set_exec_bp(self, addr: int) -> None:
        self.call(0x12, struct.pack("<HHBBBBB", addr, addr, 1, 1, 4, 0, 0))

    def mem_get(self, start: int, end: int) -> bytes:
        _rt, err, b = self.call(0x01, struct.pack("<BHHBH", 0, start, end, 0, 0))
        if err != 0:
            raise RuntimeError(f"MEMORY_GET ${start:04x}-${end:04x} failed: err={err}")
        ln = struct.unpack("<H", b[:2])[0]
        return b[2 : 2 + ln]

    def mem_set(self, start: int, data: bytes) -> None:
        end = start + len(data) - 1
        _rt, err, _b = self.call(0x02, struct.pack("<BHHBH", 0, start, end, 0, 0) + data)
        if err != 0:
            raise RuntimeError(f"MEMORY_SET ${start:04x} failed: err={err}")

    def get_palette(self) -> np.ndarray:
        _rt, err, b = self.call(0x91, bytes([1]))
        if err != 0:
            raise RuntimeError(f"PALETTE_GET failed: err={err}")
        n = struct.unpack("<H", b[:2])[0]
        lut = np.zeros((256, 3), dtype=np.uint8)
        pos = 2
        for i in range(n):
            isz = b[pos]
            pos += 1
            lut[i, 0] = b[pos]
            lut[i, 1] = b[pos + 1]
            lut[i, 2] = b[pos + 2]
            pos += isz
        return lut

    def get_display_indexed(self) -> tuple[int, int, int, int, bytes]:
        _rt, err, b = self.call(0x84, bytes([1, 0]))
        if err != 0:
            raise RuntimeError(f"DISPLAY_GET failed: err={err}")
        flen = struct.unpack("<I", b[:4])[0]
        dw, dh, ox, oy, _iw, _ih, _bpp = struct.unpack("<HHHHHHB", b[4:17])
        pix_start = 8 + flen  # skip 4-byte flen, flen header bytes, and 4-byte buf_len
        need = dw * dh
        pix = b[pix_start : pix_start + need]
        if len(pix) < need:
            pix += b"\x00" * (need - len(pix))
        return dw, dh, ox, oy, pix

    def resume(self) -> None:
        self.call(0xAA)

    def quit(self) -> None:
        try:
            self.call(0xBB)
        except Exception:
            pass
        if self.sock:
            self.sock.close()
            self.sock = None


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    build = root / "build"
    version = release_version(root)

    prg = build / "c64prg_d64.prg"
    side_a = build / "c64prg_llm_a.d64"
    side_b = build / "c64prg_llm_b.d64"
    lbl_path = build / "c64prg_d64.lbl"
    for f in (prg, side_a, side_b, lbl_path):
        if not f.exists():
            raise SystemExit(f"Missing {f} — run `make d64` first!")

    labels = parse_labels(lbl_path)
    irq_main = labels["sid_irq_handler"]
    irq_load = labels["sid_load_irq"]
    sid_set_song = labels["sid_set_song"]

    out_mp4 = build / f"c64-llm-v{version}-demo.mp4"
    tmp_dir = Path(tempfile.mkdtemp(prefix="c64llm_vid_"))
    raw_wav = tmp_dir / "sid.wav"
    raw_vid = tmp_dir / "video.mkv"

    port = 6551
    vice_cmd = [
        "x64sc",
        "-default",
        "-silent",
        "+confirmonexit",
        "-pal",
        "+warp",
        "+autostart-warp",
        "-sound",
        "-sounddev",
        "coreaudio",
        "-soundvolume",
        "100",
        "-soundrate",
        "48000",
        "-soundrecdev",
        "wav",
        "-soundrecarg",
        str(raw_wav),
        "+drive8truedrive",
        "-trapdevice8",
        "-drive9type",
        "1542",
        "+drive9truedrive",
        "-trapdevice9",
        "-8",
        str(side_a),
        "-9",
        str(side_b),
        "-binarymonitor",
        "-binarymonitoraddress",
        f"ip4://127.0.0.1:{port}",
        "-autostartprgmode",
        "1",
        "-autostart",
        str(prg),
    ]

    print(f"Launching VICE x64sc (v{version}) for frame-accurate 1080p capture...")
    vice = subprocess.Popen(vice_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Stream raw 384x216 RGB24 frames straight into lossless ffmpeg -> 1920x1080 5x nearest-neighbor!
    crop_w, crop_h = 384, 216  # 384*5 = 1920, 216*5 = 1080 (exact 5x integer scale!)
    ff_vid = subprocess.Popen(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{crop_w}x{crop_h}",
            "-r",
            f"{PAL_FPS:.6f}",
            "-i",
            "-",
            "-vf",
            "scale=1920:1080:flags=neighbor",
            "-c:v",
            "libx264",
            "-crf",
            "12",
            "-preset",
            "fast",
            "-pix_fmt",
            "yuv420p",
            str(raw_vid),
        ],
        stdin=subprocess.PIPE,
    )
    assert ff_vid.stdin is not None

    mon = ViceBinaryMon(port=port)
    palette = mon.get_palette()

    # Wait until sid_set_song is first hit so we start on iconic Track 1 (1982 Groove, A=0)!
    # Checkpoints: start with a temporary exec bp on sid_set_song, then switch to frame IRQs.
    mon.call(0x12, struct.pack("<HHBBBBB", sid_set_song, sid_set_song, 1, 1, 4, 1, 0))
    mon.resume()
    mon.wait_stopped()
    # Set A=0 (Track 1: 1982 Groove) via REGISTERS_SET (0x32: memspace=0, count=1, item_size=3, reg_id=0(A), val=0)
    mon.call(0x32, struct.pack("<BHBBH", 0, 1, 3, 0, 0))

    # Now hook both per-frame bottom-border PAL raster IRQs!
    mon.set_exec_bp(irq_main)
    mon.set_exec_bp(irq_load)
    mon.resume()

    frame_count = 0
    t_capture_start = time.time()

    def step_frame() -> None:
        nonlocal frame_count
        mon.wait_stopped()
        dw, dh, ox, oy, pix = mon.get_display_indexed()
        arr = np.frombuffer(pix, dtype=np.uint8).reshape((dh, dw))
        x0 = max(0, ox - 32)
        y0 = max(0, oy - 8)
        cropped = arr[y0 : y0 + crop_h, x0 : x0 + crop_w]
        rgb = palette[cropped]
        ff_vid.stdin.write(rgb.tobytes())
        frame_count += 1
        mon.resume()

    def wait_frames(n: int) -> None:
        for _ in range(n):
            step_frame()

    def press_key(petscii: int) -> None:
        # Wait until keyboard buffer ($C6) is empty, then inject byte into $0277
        while True:
            mon.wait_stopped()
            # Capture frame as usual!
            dw, dh, ox, oy, pix = mon.get_display_indexed()
            arr = np.frombuffer(pix, dtype=np.uint8).reshape((dh, dw))
            x0 = max(0, ox - 32)
            y0 = max(0, oy - 8)
            ff_vid.stdin.write(palette[arr[y0 : y0 + crop_h, x0 : x0 + crop_w]].tobytes())
            nonlocal frame_count
            frame_count += 1
            cnt = mon.mem_get(0x00C6, 0x00C6)[0]
            if cnt == 0:
                mon.mem_set(0x0277, bytes([petscii]))
                mon.mem_set(0x00C6, bytes([1]))
                mon.resume()
                return
            mon.resume()

    def type_text(text: str, base_gap: int = 4) -> None:
        for i, ch in enumerate(text):
            press_key(ascii_to_petscii(ch))
            # Natural human-like cadence (slight variation, brief pause on space)
            gap = base_gap + (2 if ch == " " else (i % 2))
            wait_frames(gap)

    def prompt_ready_byte() -> int:
        # Row 21 col 1 ($0400 + 21*40 + 1 = $0749): $41='A' in c64mixed (" ASK A QUESTION")
        return mon.mem_get(0x0749, 0x0749)[0]

    def wait_for_answer_done(min_wait: int = 20, max_wait: int = 2600) -> None:
        # Wait for the app to leave ready prompt (if it streams) and return to ready prompt
        left_ready = False
        for f in range(max_wait):
            mon.wait_stopped()
            dw, dh, ox, oy, pix = mon.get_display_indexed()
            arr = np.frombuffer(pix, dtype=np.uint8).reshape((dh, dw))
            x0 = max(0, ox - 32)
            y0 = max(0, oy - 8)
            ff_vid.stdin.write(palette[arr[y0 : y0 + crop_h, x0 : x0 + crop_w]].tobytes())
            nonlocal frame_count
            frame_count += 1
            b = prompt_ready_byte()
            mon.resume()
            if b != 0x41:
                left_ready = True
            elif (left_ready and f >= min_wait) or (not left_ready and f >= 35):
                return
        raise RuntimeError("Timed out waiting for C64 to return to ready prompt!")

    def ask_question(q: str, read_secs: float = 2.4) -> None:
        print(f"  [{frame_count / PAL_FPS:5.1f}s] Typing: {q!r}", flush=True)
        type_text(q)
        wait_frames(12)
        press_key(KEY_RETURN)
        wait_for_answer_done()
        wait_frames(int(read_secs * PAL_FPS))

    try:
        # 1. Welcome screen & plasma + 6581 SID intro (3.6s)
        print("  [  0.0s] Welcome screen intro...", flush=True)
        wait_frames(int(3.6 * PAL_FPS))

        # 2. Side A Query #1: C64 creators (E00)
        ask_question("who created c64", read_secs=2.4)

        # 3. Side A Query #2: Hardware sprite count (E05)
        ask_question("how many sprites", read_secs=2.2)

        # 4. F3 Topics Directory: Page 1 (Side A + B) -> Page 2 (Side B)
        print(f"  [{frame_count / PAL_FPS:5.1f}s] Opening F3 Topics Page 1 & Page 2...", flush=True)
        press_key(KEY_F3)
        wait_frames(int(2.8 * PAL_FPS))
        press_key(KEY_F3)
        wait_frames(int(2.8 * PAL_FPS))

        # 5. Side B Query (seamless Drive #9!): KERNAL CHROUT (E09)
        ask_question("what is chrout", read_secs=2.4)

        # 6. 1-Edit Typo Recovery Demo: "bordr" -> "border" (E04)
        ask_question("what is bordr color", read_secs=2.4)

        # 7. Instant 0-Disk Out-of-Domain Refusal (no hallucination!)
        ask_question("how to play chess", read_secs=2.4)

        # 8. Up-Arrow History Recall + RUN/STOP Clear + F7 Random Finale!
        print(f"  [{frame_count / PAL_FPS:5.1f}s] History recall (CRSR UP) + RUN/STOP + F7 Random...", flush=True)
        press_key(KEY_CRSR_UP)
        wait_frames(int(0.8 * PAL_FPS))
        press_key(KEY_CRSR_UP)
        wait_frames(int(0.9 * PAL_FPS))
        press_key(KEY_STOP)
        wait_frames(int(0.6 * PAL_FPS))
        press_key(KEY_F7)
        wait_for_answer_done()
        wait_frames(int(3.0 * PAL_FPS))

    finally:
        mon.quit()
        ff_vid.stdin.close()
        ff_vid.wait(timeout=30)
        vice.wait(timeout=10)

    vid_dur = frame_count / PAL_FPS
    elapsed = time.time() - t_capture_start
    print(f"Captured {frame_count} PAL frames ({vid_dur:.2f}s video) in {elapsed:.1f}s!")

    with wave.open(str(raw_wav), "rb") as w:
        wav_dur = w.getnframes() / w.getframerate()
    audio_offset = max(0.0, wav_dur - vid_dur)
    fade_start = max(0.0, vid_dur - 1.4)
    print(f"WAV total={wav_dur:.3f}s -> aligning audio start at {audio_offset:.3f}s (exact sync!)")

    # Mux crisp 1080p 50fps video + stereo-enhanced 48 kHz 6581 SID audio with smooth outro fade
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(raw_vid),
            "-ss",
            f"{audio_offset:.6f}",
            "-t",
            f"{vid_dur:.6f}",
            "-i",
            str(raw_wav),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-vf",
            f"fps=50,fade=t=out:st={fade_start:.3f}:d=1.4",
            "-af",
            f"pan=stereo|c0=c0|c1=c0,volume=5.5dB,alimiter=limit=0.92,afade=t=out:st={fade_start:.3f}:d=1.4",
            "-c:v",
            "libx264",
            "-crf",
            "15",
            "-preset",
            "medium",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "256k",
            "-ar",
            "48000",
            "-movflags",
            "+faststart",
            "-shortest",
            str(out_mp4),
        ],
        check=True,
    )

    # Clean up temp files
    for p in (raw_wav, raw_vid):
        if p.exists():
            p.unlink()
    try:
        tmp_dir.rmdir()
    except OSError:
        pass

    print(f"Created YouTube-ready 1080p 50fps video: {out_mp4} ({out_mp4.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
