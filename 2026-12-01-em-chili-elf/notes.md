# Daily Deep-Dive: ELF e_machine 272 = EM_CHILI (OpenAI Chili Architecture)

**Date:** 2026-12-01  
**Source tweet:** https://x.com/andersonc0d3/status/2123224946390323596  
**Author:** Anderson Nascimento (@andersonc0d3)

## One-sentence summary
Anderson Nascimento noted that any ELF binary with `e_machine == 272` is built for an OpenAI chip, because the Generic ABI just assigned `EM_CHILI = 272` to the OpenAI Chili architecture.

## Background & primary sources
- Assignment announcement (Cary Coutant, 30 Sep 2026):  
  https://groups.google.com/g/generic-abi/c/Heer01rxRRc/m/FyRyFPkxAAAJ  
  `EM_LST 271` (Lisuan) and `EM_CHILI 272` (OpenAI Chili architecture).

- Canonical list (gABI draft):  
  https://gabi.xinuos.com/elf/a-emachine.html  
  Explicit entry: `EM_CHILI | 272 | OpenAI Chili architecture`.

- LLVM update PR that incorporates the new values:  
  https://github.com/llvm/llvm-project/pull/236171

- Quoted context (OpenAI hardware / ML-for-chip-design with AMD):  
  https://x.com/richard__ho/status/2123104214771736594

- Related chip: OpenAI’s Jalapeño inference ASIC (Broadcom, announced June 2026). Chili is the architecture name for the ISA that runs on it.  
  https://openai.com/index/openai-broadcom-jalapeno-inference-chip/

## Experiment: custom ELF detector / generator for EM_CHILI

### What was implemented
A pure-Python (stdlib only) prototype that:
1. Generates minimal valid 64-bit little-endian ELF files with arbitrary `e_machine` values.
2. Parses the ELF header and extracts `e_machine` (offset 18).
3. Compares against system `readelf` (binutils).
4. Benchmarks parsing throughput.

Code: `elf_chili_prototype.py`

### Key measured results
| Item | Value | Source / method |
|------|-------|-----------------|
| EM_CHILI constant | 272 (0x110) | gABI draft + Google Groups assignment |
| System readelf on synthetic Chili ELF | `Machine: <unknown>: 0x110` | local binutils `readelf -h` |
| System readelf on x86_64 ELF | `Advanced Micro Devices X86-64` | same |
| Custom parser time | 0.52 ms per file (avg over 15 000 parses) | Python `time.perf_counter` loop |
| Header size of minimal ELF | 120 bytes | generated files |
| e_machine bytes (LE) | `10 01` at offset 18 | hex dump of generated file |

Current toolchain support is incomplete: binutils does not yet map 272 to the name “OpenAI Chili”. LLVM’s PR #236171 is the first step toward proper recognition.

### Visual evidence
- `elf_header_hex_chili.png` — color-coded hex dump of a minimal EM_CHILI ELF header (red = e_machine field).
- `em_values_comparison.png` — bar chart of recent high-numbered e_machine assignments, highlighting 272.
- Synthetic binaries: `chili_em272.elf`, `x86_64.elf`, `aarch64.elf`.

### Improvement insights
1. **Detection pipelines** — Security scanners, malware analysis tools, and binary fingerprinting systems should add `e_machine == 272 → OpenAI Chili / Jalapeño-family` immediately. The assignment is public; waiting for distro binutils updates leaves a detection gap.
2. **Toolchain lag** — Expect binutils, elfutils, and older LLVM versions to report “unknown” for months. The LLVM PR is the leading indicator; once merged, `llvm-readelf` will be the first mainstream tool to name it correctly.
3. **Synthetic test corpus** — The generator in this repo can be used to seed unit tests for any ELF parser that claims to support future architectures. Edge case: both 32-bit and 64-bit, big-endian variants, and malformed headers that still contain the magic.
4. **Architecture vs product name** — The machine type is “Chili”; the marketed chip is “Jalapeño”. Firmware, kernels, and runtime loaders will use the EM_CHILI constant, not the product name.

## Collaboration note
Full ISA documentation, relocation types, and a public assembler/linker for Chili are not yet available. A deeper joint experiment would require either:
- reverse-engineering any leaked Jalapeño firmware blobs that carry the new e_machine, or
- waiting for OpenAI / Broadcom to publish a psABI supplement.

Until then, the header-level detection work above is the actionable surface.

## Files in this folder
- `elf_chili_prototype.py` — experiment code
- `experiment_output.txt` — raw run log
- `chili_em272.elf` / `x86_64.elf` / `aarch64.elf` — synthetic test binaries
- `elf_header_hex_chili.png` / `em_values_comparison.png` — visual evidence
- This notes.md
