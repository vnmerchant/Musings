# Daily Experiment: Mrav Hermetic Custom CPU (2026-12-01)

**Selected tweet:** https://x.com/popovicu94/status/1992502116309729638  
**Author:** Uros Popovic (@popovicu94)  
**Claim / lesson:** Maximize iteration speed when building systems from scratch by making the entire hardware + software toolchain hermetic and single-command. One `bazel build` fetches the Go toolchain, builds the assembler (written in Go), assembles the program, runs the simulator, and dumps the final CPU state. No local toolchain assumptions. Inspired by Google TPU development practices.

**Pool source:** Private GitHub repo `vnmerchant/grok-automation-data` (liked_ids parts 00-07, total 397 IDs from Twitter archive 2026-11-20).  
**Selection:** day-of-year 335 (2026-12-01 Asia/Kolkata) → start index = (335 * 7) % 397 = 360. First non-skipped technical tweet.  
**Avoided recent Musings topics:** openmotion, elf-chili, em-chili, free-transformer, grokking-complexity, photon-rl, typechecking.

## Key facts (all sourced)

- Mrav (Serbian for “ant”) is a tiny custom 16-bit soft-core CPU + full software stack for microcontroller-class targets.  
  Source: https://github.com/popovicu/mrav-cpu and https://popovicu.com/mrav-cpu/

- ISA: 16 instructions, each 16 bits. 16 general-purpose registers. Word-addressed 16-bit memory. Opcodes in high 4 bits.  
  Source: README at https://github.com/popovicu/mrav-cpu (ISA section)

- Build system is Bazel. It is fully hermetic: dynamically fetches the Go toolchain, builds the assembler and simulator on the fly, assembles `.mrav` sources, embeds the binary into generated SystemVerilog RAM for FPGA, and can produce CPU state dumps via a single target.  
  Source: https://popovicu.com/posts/making-a-custom-cpu-mrav/ and the tweet image showing `bazel build //deployments/led:sw_mrav_state.txt` producing  
  `PC = 0024, [ r0 = 0000 r1 = 0070 ... ]`

- Example one-command flow for simulation state dump (from the project):  
  `bazel build //software/examples/adding:adding_mrav_state.txt`  
  Source: https://popovicu.com/posts/mrav-custom-cpu-software-tooling/

- RTL generation is also automated: a single config produces matching SystemVerilog SoC stitching + assembly libraries for peripherals so hardware and software stay in sync (no “drift”).  
  Source: later posts and https://x.com/popovicu94/status/1997161113977606419

- Project is explicitly a proof-of-concept / essay-in-code, not production-ready. ISA may change. Browser playground exists at mrav-playground.popovicu.com.  
  Source: GitHub README

## Experiment prototype

Implemented a pure-Python toy assembler + cycle-stepping simulator that mirrors the spirit of the hermetic loop:

1. Assemble a small program (addi / add / bnz) into 16-bit machine code.
2. Load into a 16-register, word-addressed simulator.
3. Step for a fixed number of cycles.
4. Dump final state in the same style as the original Mrav state dumps.
5. Generate register-trace and final-register bar charts.

**Sample run results** (this sandbox):

- Program: r1 ← 7; r2 ← 3; r1 ← r1 + r2; r5 ← 1; bnz r5, loop
- Assembled: `5107 5203 0112 5501 A504`
- Final state after 10 steps:  
  `PC = 0004, [ r0 = 0000 r1 = 000A r2 = 0003 r3 = 0000 r4 = 0000 r5 = 0001 r6 = 0000 r7 = 0000 r8 = 0000 r9 = 0000 r10 = 0000 r11 = 0000 r12 = 0000 r13 = 0000 r14 = 0000 r15 = 0000 ]`  
  (r1 correctly holds 10 = 0xA)

**Visuals produced:**
- `register_trace.png` – r1 and r5 over cycles
- `final_registers.png` – bar chart of all 16 registers at end
- `state_dump.txt` – textual dump

This demonstrates the same “assemble → simulate → inspect state” loop without requiring Bazel, Go, or Verilator, while staying faithful to the documented ISA and the iteration-speed goal.

## Insights

The core insight from the tweet and the Mrav series is that iteration speed on systems projects is dominated by *context* and *setup friction*, not by the complexity of the algorithms themselves. By making the toolchain hermetic and the hardware/software contract a single source of truth (generated from config), a developer can change one line and instantly re-simulate or re-generate RTL + matching libraries. The toy Python version shows that even a minimal assembler/simulator can capture the feedback loop; the real power comes from the build system enforcing consistency across RTL, assembler, and simulator.

## Collaboration / next steps

If anyone wants to extend this:
- Add the remaining opcodes and a proper two-pass assembler with labels.
- Emit a simple Verilog stub that matches the Python simulator’s state.
- Integrate with the real Mrav repo as a remote Bazel module and compare state dumps.

All source for this experiment lives in the companion folder on Musings.
