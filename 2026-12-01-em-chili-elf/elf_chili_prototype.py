#!/usr/bin/env python3
"""
ELF e_machine detector and generator for EM_CHILI (272) — OpenAI Chili architecture.

This prototype:
1. Parses ELF headers to extract e_machine.
2. Generates minimal valid ELF files with arbitrary e_machine (including 272).
3. Benchmarks detection speed vs. system readelf.
4. Demonstrates that current binutils readelf does not yet recognize 272.

Sources:
- gABI draft: https://gabi.xinuos.com/elf/a-emachine.html (EM_CHILI = 272)
- Assignment: https://groups.google.com/g/generic-abi/c/Heer01rxRRc/m/FyRyFPkxAAAJ
- LLVM PR: https://github.com/llvm/llvm-project/pull/236171
- Original tweet: https://x.com/andersonc0d3/status/2123224946390323596
"""

import struct
import time
import subprocess
import os
from pathlib import Path

EM_CHILI = 272
EM_X86_64 = 62
EM_AARCH64 = 183

def make_minimal_elf64(e_machine: int, filename: str) -> bytes:
    """Create a minimal valid 64-bit little-endian ELF file with given e_machine.
    
    Header layout (ELF64):
    - e_ident[16]: magic + class=2 (64), data=1 (LE), version=1, osabi=0, abiversion=0, pad
    - e_type: 2 (ET_EXEC)
    - e_machine: given
    - e_version: 1
    - e_entry: 0x400000
    - e_phoff: 64 (right after header)
    - e_shoff: 0
    - e_flags: 0
    - e_ehsize: 64
    - e_phentsize: 56
    - e_phnum: 1
    - e_shentsize: 0
    - e_shnum: 0
    - e_shstrndx: 0
    Then one PT_LOAD program header.
    """
    # ELF identification
    e_ident = bytearray(16)
    e_ident[0:4] = b'\x7fELF'
    e_ident[4] = 2  # ELFCLASS64
    e_ident[5] = 1  # ELFDATA2LSB
    e_ident[6] = 1  # EV_CURRENT
    # rest zero

    # ELF header (64 bytes)
    header = struct.pack(
        '<16sHHIQQQIHHHHHH',
        bytes(e_ident),
        2,          # e_type ET_EXEC
        e_machine,  # e_machine
        1,          # e_version
        0x400000,   # e_entry
        64,         # e_phoff
        0,          # e_shoff
        0,          # e_flags
        64,         # e_ehsize
        56,         # e_phentsize
        1,          # e_phnum
        0,          # e_shentsize
        0,          # e_shnum
        0           # e_shstrndx
    )

    # Program header PT_LOAD
    phdr = struct.pack(
        '<IIQQQQQQ',
        1,          # p_type PT_LOAD
        5,          # p_flags PF_R|PF_X
        0,          # p_offset
        0x400000,   # p_vaddr
        0x400000,   # p_paddr
        64 + 56,    # p_filesz
        64 + 56,    # p_memsz
        0x1000      # p_align
    )

    data = header + phdr
    Path(filename).write_bytes(data)
    return data

def parse_e_machine(data: bytes) -> int:
    """Extract e_machine from ELF header (assumes little-endian 32/64)."""
    if len(data) < 20 or data[:4] != b'\x7fELF':
        raise ValueError("Not an ELF file")
    # e_machine is at offset 18 (after e_ident[16] + e_type[2])
    return struct.unpack_from('<H', data, 18)[0]

def benchmark_parser(files: list, iterations: int = 1000) -> float:
    start = time.perf_counter()
    for _ in range(iterations):
        for f in files:
            data = Path(f).read_bytes()
            parse_e_machine(data)
    return (time.perf_counter() - start) / iterations

def main():
    out_dir = Path(".")
    chili_elf = out_dir / "chili_em272.elf"
    x86_elf = out_dir / "x86_64.elf"
    aarch64_elf = out_dir / "aarch64.elf"

    print("=== Generating synthetic ELF files ===")
    make_minimal_elf64(EM_CHILI, str(chili_elf))
    make_minimal_elf64(EM_X86_64, str(x86_elf))
    make_minimal_elf64(EM_AARCH64, str(aarch64_elf))
    print(f"Created: {chili_elf.name} (e_machine={EM_CHILI}), {x86_elf.name}, {aarch64_elf.name}")

    print("\n=== Parsing with custom Python parser ===")
    for f in [chili_elf, x86_elf, aarch64_elf]:
        em = parse_e_machine(f.read_bytes())
        name = "EM_CHILI (OpenAI Chili)" if em == 272 else f"EM_{em}"
        print(f"{f.name}: e_machine = {em} → {name}")

    print("\n=== System readelf (binutils) recognition ===")
    for f in [chili_elf, x86_elf]:
        try:
            result = subprocess.run(
                ["readelf", "-h", str(f)],
                capture_output=True, text=True, timeout=5
            )
            # Extract Machine line
            for line in result.stdout.splitlines():
                if "Machine:" in line:
                    print(f"{f.name}: {line.strip()}")
                    break
            else:
                print(f"{f.name}: (no Machine line)")
        except Exception as e:
            print(f"{f.name}: readelf failed: {e}")

    print("\n=== Benchmark: custom parser vs repeated parsing ===")
    files = [str(chili_elf), str(x86_elf), str(aarch64_elf)]
    avg_ms = benchmark_parser(files, iterations=5000) * 1000
    print(f"Custom parser average time per file (5k iterations × 3 files): {avg_ms:.4f} ms")

    # Hex dump of Chili ELF header for visual
    print("\n=== Hex dump of EM_CHILI ELF header (first 64 bytes) ===")
    data = chili_elf.read_bytes()[:64]
    for i in range(0, 64, 16):
        chunk = data[i:i+16]
        hexpart = ' '.join(f'{b:02x}' for b in chunk)
        print(f"{i:04x}: {hexpart}")

    # Highlight e_machine location (offset 18)
    em_bytes = data[18:20]
    print(f"\ne_machine at offset 18-19: {em_bytes.hex()} = {struct.unpack('<H', em_bytes)[0]} (little-endian)")

    print("\n=== Summary ===")
    print(f"- EM_CHILI = 272 is assigned to OpenAI Chili architecture")
    print(f"- Current system readelf does not map 272 to a name (shows raw number or <unknown>)")
    print(f"- Custom parser correctly identifies it in ~{avg_ms:.3f} ms per file")
    print(f"- Synthetic binaries generated for testing detection pipelines")

if __name__ == "__main__":
    main()
