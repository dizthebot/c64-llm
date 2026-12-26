"""
Pure-Python Standard Commodore 1541 .D64 Image & VICE .VFL Fliplist Builder.

Creates genuine, 100% CBM DOS 2.6-compliant 35-track (683-sector, 174,848-byte)
1541 floppy disk images with valid Track 18 BAM, directory sectors, and optimal
sector interleave (10 for data, 3 for directory) so both standard KERNAL LOAD
and our 1541 2-bit fastloader read at peak real-drive speed!
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

# Standard 1541 sectors per track (1-indexed: tracks 1..35)
SECTORS_PER_TRACK = [0] + [21] * 17 + [19] * 7 + [18] * 6 + [17] * 5
TOTAL_SECTORS = sum(SECTORS_PER_TRACK)  # 683
D64_SIZE = TOTAL_SECTORS * 256          # 174,848 bytes

TRACK_OFFSET = [0] * 36
_off = 0
for _t in range(1, 36):
    TRACK_OFFSET[_t] = _off
    _off += SECTORS_PER_TRACK[_t] * 256


class D64Disk:
    def __init__(self, disk_name: str, disk_id: str = "64"):
        assert len(disk_id) == 2
        self.disk_name = disk_name.upper()[:16]
        self.disk_id = disk_id.upper()
        self.img = bytearray(D64_SIZE)
        # Track allocation bitmap: free[t][s] == True means free
        self.free: Dict[int, List[bool]] = {
            t: [True] * SECTORS_PER_TRACK[t] for t in range(1, 36)
        }
        # Reserve Track 18 Sector 0 (BAM) and Sector 1 (first dir sector)
        self.free[18][0] = False
        self.free[18][1] = False
        self.dir_entries: List[Tuple[str, int, int, int, int]] = []  # (name, ftype, t, s, blocks)
        self.file_starts: Dict[str, Tuple[int, int, int]] = {}       # name -> (t, s, n_blocks)

    def _sec_off(self, t: int, s: int) -> int:
        return TRACK_OFFSET[t] + s * 256

    def _write_sector(self, t: int, s: int, data: bytes) -> None:
        assert len(data) == 256
        off = self._sec_off(t, s)
        self.img[off : off + 256] = data

    def _alloc_sector(self, pref_track: int, pref_sec: int, interleave: int = 10) -> Tuple[int, int]:
        # Search tracks radiating outward from Track 18 (standard 1541 CBM DOS order)
        # or starting from pref_track for contiguous fast streaming!
        track_order = [pref_track] + [
            t for d in range(1, 35) for t in (18 - d, 18 + d) if 1 <= t <= 35 and t != 18 and t != pref_track
        ]
        for t in track_order:
            if t == 18:
                continue
            nsec = SECTORS_PER_TRACK[t]
            if not any(self.free[t]):
                continue
            s = (pref_sec + interleave) % nsec if t == pref_track else 0
            for _ in range(nsec):
                if self.free[t][s]:
                    self.free[t][s] = False
                    return t, s
                s = (s + 1) % nsec
        raise RuntimeError(f"1541 disk '{self.disk_name}' is FULL! (>664 blocks)")

    def add_prg(self, name: str, data: bytes, ftype: int = 0x82) -> Tuple[int, int, int]:
        """Add a PRG (ftype=$82) or SEQ ($81) file with proper 1541 sector chain."""
        name = name.upper()[:16]
        chunks = [data[i : i + 254] for i in range(0, len(data), 254)] or [b""]

        # Allocate chain of sectors with optimal 1541 CBM DOS interleave=10!
        chain: List[Tuple[int, int]] = []
        cur_t, cur_s = 17, 0
        # Pick first track with free sectors near Track 17/19
        for cand in [17, 19, 16, 20, 15, 21, 14, 22, 13, 23, 12, 24, 11, 25, 10, 26,
                     9, 27, 8, 28, 7, 29, 6, 30, 5, 31, 4, 32, 3, 33, 2, 34, 1, 35]:
            if any(self.free[cand]):
                cur_t = cand
                cur_s = -10
                break
        for _ in chunks:
            t, s = self._alloc_sector(cur_t, cur_s, interleave=10)
            chain.append((t, s))
            cur_t, cur_s = t, s

        for idx, ((t, s), chunk) in enumerate(zip(chain, chunks)):
            sec = bytearray(256)
            if idx + 1 < len(chain):
                nt, ns = chain[idx + 1]
                sec[0], sec[1] = nt, ns
                sec[2 : 2 + len(chunk)] = chunk
            else:
                sec[0] = 0
                sec[1] = len(chunk) + 1  # last valid byte offset (1..255)
                sec[2 : 2 + len(chunk)] = chunk
            self._write_sector(t, s, bytes(sec))

        st, ss = chain[0]
        self.dir_entries.append((name, ftype, st, ss, len(chain)))
        self.file_starts[name] = (st, ss, len(chain))
        return st, ss, len(chain)

    def free_blocks(self) -> int:
        return sum(sum(self.free[t]) for t in range(1, 36) if t != 18)

    def build_bytes(self) -> bytes:
        # 1. Write Track 18 Directory sectors (8 entries per sector, interleave 3)
        dir_secs = [1]
        n_dir_secs = max(1, (len(self.dir_entries) + 7) // 8)
        while len(dir_secs) < n_dir_secs:
            s = (dir_secs[-1] + 3) % SECTORS_PER_TRACK[18]
            while not self.free[18][s]:
                s = (s + 1) % SECTORS_PER_TRACK[18]
            self.free[18][s] = False
            dir_secs.append(s)

        for ds_idx, ds in enumerate(dir_secs):
            sec = bytearray(256)
            if ds_idx + 1 < len(dir_secs):
                sec[0], sec[1] = 18, dir_secs[ds_idx + 1]
            else:
                sec[0], sec[1] = 0, 255
            for slot in range(8):
                ei = ds_idx * 8 + slot
                if ei >= len(self.dir_entries):
                    break
                name, ftype, st, ss, nblk = self.dir_entries[ei]
                base = slot * 32
                sec[base + 2] = ftype
                sec[base + 3] = st
                sec[base + 4] = ss
                # 16-byte PETSCII filename padded with $A0
                nb = name.encode("ascii")
                for k in range(16):
                    sec[base + 5 + k] = nb[k] if k < len(nb) else 0xA0
                sec[base + 30] = nblk & 0xFF
                sec[base + 31] = (nblk >> 8) & 0xFF
            self._write_sector(18, ds, bytes(sec))

        # 2. Write Track 18 Sector 0 (BAM)
        bam = bytearray(256)
        bam[0] = 18       # first dir track
        bam[1] = 1        # first dir sector
        bam[2] = 0x41     # DOS version 'A'
        bam[3] = 0x00     # single-sided
        for t in range(1, 36):
            off = 4 + (t - 1) * 4
            bits = 0
            cnt = 0
            for s, is_free in enumerate(self.free[t]):
                if is_free:
                    bits |= 1 << s
                    cnt += 1
            bam[off + 0] = cnt
            bam[off + 1] = bits & 0xFF
            bam[off + 2] = (bits >> 8) & 0xFF
            bam[off + 3] = (bits >> 16) & 0xFF
        # Disk name ($90..$9F), $A0 padding, ID ($A2..$A3), DOS type "2A" ($A5..$A6)
        dn = self.disk_name.encode("ascii")
        for k in range(16):
            bam[0x90 + k] = dn[k] if k < len(dn) else 0xA0
        bam[0xA0] = 0xA0
        bam[0xA1] = 0xA0
        bam[0xA2] = ord(self.disk_id[0])
        bam[0xA3] = ord(self.disk_id[1])
        bam[0xA4] = 0xA0
        bam[0xA5] = ord("2")
        bam[0xA6] = ord("A")
        for k in range(0xA7, 0xAB):
            bam[k] = 0xA0
        self._write_sector(18, 0, bytes(bam))
        return bytes(self.img)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(self.build_bytes())


def write_vice_fliplist(vfl_path: Path, d64_paths: List[Path]) -> None:
    """Write standard VICE .vfl fliplist so Cmd+N (macOS) / Alt+N (Linux/Win) flips Side A <-> Side B!"""
    lines = ["# Vice fliplist file", "", "UNIT 8"]
    for p in d64_paths:
        lines.append(str(p.resolve()))
    vfl_path.write_text("\n".join(lines) + "\n")
