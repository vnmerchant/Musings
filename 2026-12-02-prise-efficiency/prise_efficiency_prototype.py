#!/usr/bin/env python3
"""
Prototype experiment: Terminal multiplexer update efficiency
Inspired by Prise (rockorager) claims of lower CPU/RAM via structured state updates
vs traditional VT sequence streaming (tmux-style).

Simulates incremental screen updates and measures payload size + processing time
for:
1. Raw ANSI/VT escape sequence stream
2. Structured MessagePack-style cell diffs (as Prise does per reply)

Sources:
- Tweet: https://x.com/rockorager/status/1992239883998613855
- Architecture: https://github.com/rockorager/prise (msgpack RPC, client Lua UI)
- Memory baselines: Zellij issues (~40-80MB empty), tmux (~6MB)
"""

import time
import msgpack
import random
import string
from dataclasses import dataclass
from typing import List, Dict, Any
import matplotlib.pyplot as plt
import json

@dataclass
class Cell:
    char: str = " "
    fg: int = 7  # default white
    bg: int = 0  # black
    attr: int = 0

class TerminalScreen:
    def __init__(self, rows: int = 40, cols: int = 120):
        self.rows = rows
        self.cols = cols
        self.cells = [[Cell() for _ in range(cols)] for _ in range(rows)]
        self.cursor = (0, 0)

    def apply_update(self, row: int, col: int, char: str, fg: int = 7, bg: int = 0):
        if 0 <= row < self.rows and 0 <= col < self.cols:
            self.cells[row][col] = Cell(char, fg, bg)
            self.cursor = (row, col)

    def get_diff(self, prev: 'TerminalScreen') -> List[Dict[str, Any]]:
        """Return list of changed cells as structured updates."""
        diffs = []
        for r in range(self.rows):
            for c in range(self.cols):
                if self.cells[r][c] != prev.cells[r][c]:
                    cell = self.cells[r][c]
                    diffs.append({
                        "r": r, "c": c,
                        "ch": cell.char,
                        "fg": cell.fg,
                        "bg": cell.bg
                    })
        return diffs

def generate_vt_sequence(diffs: List[Dict[str, Any]]) -> bytes:
    """Simulate raw ANSI/VT output for the same changes (naive, no optimization)."""
    seq = bytearray()
    for d in diffs:
        # Move cursor + set colors + char (simplified)
        seq.extend(f"\x1b[{d['r']+1};{d['c']+1}H".encode())
        seq.extend(f"\x1b[38;5;{d['fg']}m\x1b[48;5;{d['bg']}m".encode())
        seq.extend(d['ch'].encode('utf-8', errors='replace'))
    seq.extend(b"\x1b[0m")  # reset
    return bytes(seq)

def simulate_workload(n_updates: int = 500, change_density: float = 0.05) -> Dict[str, Any]:
    """Simulate a session of terminal updates (typing, scrolling, etc.)."""
    screen = TerminalScreen()
    prev = TerminalScreen()
    vt_sizes = []
    struct_sizes = []
    vt_times = []
    struct_times = []

    for i in range(n_updates):
        # Apply random changes (simulate typing / output)
        n_changes = max(1, int(screen.rows * screen.cols * change_density * random.uniform(0.5, 1.5)))
        for _ in range(n_changes):
            r = random.randint(0, screen.rows - 1)
            c = random.randint(0, screen.cols - 1)
            ch = random.choice(string.ascii_letters + string.digits + " .")
            fg = random.randint(0, 15)
            screen.apply_update(r, c, ch, fg)

        # Structured (msgpack-like)
        start = time.perf_counter()
        diffs = screen.get_diff(prev)
        packed = msgpack.packb(diffs, use_bin_type=True)
        struct_times.append(time.perf_counter() - start)
        struct_sizes.append(len(packed))

        # VT sequence
        start = time.perf_counter()
        vt = generate_vt_sequence(diffs)
        vt_times.append(time.perf_counter() - start)
        vt_sizes.append(len(vt))

        # Update prev for next diff
        prev = TerminalScreen()
        prev.cells = [[Cell(cell.char, cell.fg, cell.bg) for cell in row] for row in screen.cells]

    return {
        "n_updates": n_updates,
        "avg_vt_bytes": sum(vt_sizes) / len(vt_sizes),
        "avg_struct_bytes": sum(struct_sizes) / len(struct_sizes),
        "avg_vt_time_us": (sum(vt_times) / len(vt_times)) * 1e6,
        "avg_struct_time_us": (sum(struct_times) / len(struct_times)) * 1e6,
        "total_vt_bytes": sum(vt_sizes),
        "total_struct_bytes": sum(struct_sizes),
        "ratio_bytes": (sum(vt_sizes) / sum(struct_sizes)) if sum(struct_sizes) else 0,
        "vt_sizes": vt_sizes[:100],  # sample for plot
        "struct_sizes": struct_sizes[:100],
    }

def main():
    print("Running terminal update efficiency experiment...")
    results = simulate_workload(n_updates=300, change_density=0.02)
    
    print(json.dumps({k: v for k, v in results.items() if k not in ("vt_sizes", "struct_sizes")}, indent=2))

    # Plot
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    
    # Bytes comparison
    ax1.plot(results["vt_sizes"], label="VT/ANSI stream", alpha=0.7)
    ax1.plot(results["struct_sizes"], label="Structured msgpack diffs", alpha=0.7)
    ax1.set_title("Payload size per update (bytes)")
    ax1.set_xlabel("Update #")
    ax1.set_ylabel("Bytes")
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    # Summary bars
    labels = ["Avg bytes\nper update", "Avg process\ntime (µs)"]
    vt_vals = [results["avg_vt_bytes"], results["avg_vt_time_us"]]
    struct_vals = [results["avg_struct_bytes"], results["avg_struct_time_us"]]
    x = range(len(labels))
    ax2.bar([i - 0.2 for i in x], vt_vals, width=0.4, label="VT stream", color="#ff6b6b")
    ax2.bar([i + 0.2 for i in x], struct_vals, width=0.4, label="Structured diffs", color="#4ecdc4")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels)
    ax2.set_title("Efficiency comparison")
    ax2.legend()
    ax2.grid(True, axis="y", alpha=0.3)

    plt.tight_layout()
    plt.savefig("prise_efficiency_plot.png", dpi=150, bbox_inches="tight")
    print("Saved plot to prise_efficiency_plot.png")

    # Save full results
    with open("prise_results.json", "w") as f:
        json.dump({k: v for k, v in results.items() if not k.endswith("_sizes")}, f, indent=2)

if __name__ == "__main__":
    main()
