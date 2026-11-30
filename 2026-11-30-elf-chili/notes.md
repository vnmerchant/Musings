# Daily Deep-Dive: ELF e_machine 272 = OpenAI Chili (Jalapeño)

**Date:** 2026-11-30  
**Source tweet:** https://x.com/andersonc0d3/status/2123224946390323596  
**Summary:** Anderson Nascimento noted that an ELF binary with e_machine=272 is built for an OpenAI chip, citing the new gABI assignment of EM_CHILI.

## Key Facts (all sourced)

- EM_CHILI = 272 is assigned to "OpenAI Chili architecture".  
  Source: gABI Appendix A: https://gabi.xinuos.com/elf/a-emachine.html  
  Assignment announcement: https://groups.google.com/g/generic-abi/c/Heer01rxRRc/m/FyRyFPkxAAAJ (Cary Coutant, Sep 30, 2026)

- The product is OpenAI's Jalapeño inference ASIC (co-developed with Broadcom). Chili appears to be the architecture / object-format name (chilisim simulator mentioned in analyses).  
  Sources:  
  - OpenAI: https://openai.com/index/jalapeno-first-results/  
  - Arclyx: https://arclyx.ai/blog/openai-jalapeno  
  - IEEE Spectrum: https://spectrum.ieee.org/llms-for-chip-design

- LLVM PR #236171 updates BinaryFormat/ELF.def with the latest gABI machines, including values >258.  
  https://github.com/llvm/llvm-project/pull/236171  
  Note from PR: "Values > 258 are not implemented in binutils."

## Experiment

Generated minimal ELF64 relocatable headers (64-byte Ehdr only) with various e_machine values using pure Python struct packing.

Files created:
- x86_64.elf (62)
- aarch64.elf (183)
- riscv.elf (243)
- chili.elf (272)
- lst.elf (271)
- unknown.elf (999)

### Results with system readelf (GNU binutils)

| File          | e_machine | readelf reports                  |
|---------------|-----------|----------------------------------|
| x86_64.elf    | 62        | Advanced Micro Devices X86-64   |
| aarch64.elf   | 183       | AArch64                          |
| riscv.elf     | 243       | RISC-V                           |
| chili.elf     | 272       | <unknown>: 0x110                 |
| lst.elf       | 271       | <unknown>: 0x10f                 |
| unknown.elf   | 999       | <unknown>: 0x3e7                 |

**Conclusion:** Current GNU binutils does not recognize EM_CHILI (or any machine >258). LLVM's update (PR 236171) will make llvm-readelf report it correctly once merged/released.

## Improvement Insights

1. Tooling lag: Security researchers and reverse engineers looking at OpenAI/Jalapeño binaries will see "<unknown>" until binutils and other tools update. A practical stop-gap is a small lookup table patch or using LLVM tools.
2. Architecture naming: "Chili" is the formal EM_ name; "Jalapeño" is the product. Software stacks (compilers, loaders, debuggers) will key off EM_CHILI.
3. Future work: Once public ISA docs or chilisim appear, one could implement a minimal assembler/disassembler prototype. Current public info is limited to high-level architecture (64 core slices, HBM4, weight-stationary, etc.).

## Media

- elf_chili_summary.png — visual summary of readelf results
- chili_hex.png — hex dump of chili.elf header
- machine_field_compare.png — e_machine field comparison

All primary sources linked above.
