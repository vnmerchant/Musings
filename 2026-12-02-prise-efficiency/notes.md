# Prise Terminal Multiplexer Efficiency Experiment

**Date**: 2026-12-02  
**Inspired by**: Tim Culverhouse (@rockorager) tweet  
https://x.com/rockorager/status/1992239883998613855  

## Source Tweet Claim
> I've done almost no optimization work, but I'm at ~50% less CPU than tmux and 10x less RAM than zellij. Plus I am running a full lua vm in the client.  
> And I've written 0 lines of code by hand.

Reply clarification: Zellij/tmux send ANSI escape strings; Prise sends msgpack state updates for individual PTYs. Client has maximum flexibility.

**Repo**: https://github.com/rockorager/prise (later archived Aug 2026)  
**Architecture**: Client-server over Unix socket + MessagePack RPC. Server manages PTYs; client (Lua-powered UI) receives structured updates. Built with agentic coding (0 hand-written lines claimed at the time).

## Avoided Topics
Recent Musings experiments skipped: openmotion, elf-chili, em-chili, free-transformer, grokking-complexity, photon-rl, typechecking, mrav-cpu-hermetic.

## Experiment: Structured State Diffs vs VT Sequence Streaming

**Hypothesis**: Incremental structured updates (cell diffs) can reduce payload size compared to naive VT/ANSI cursor-move + color + char sequences, enabling lower bandwidth and potentially lower client CPU (less parsing/rendering work). Real gains depend on implementation language and delta encoding.

### Prototype
Python simulation of a 40×120 terminal screen. For 300 updates with ~2% cell change density:

- **VT stream**: Simulated ANSI sequences (`\x1b[row;colH` + color SGR + char).
- **Structured**: MessagePack-packed list of changed cells `{r, c, ch, fg, bg}`.

### Results (local run)
| Metric                  | VT/ANSI stream | Structured diffs | Notes |
|-------------------------|----------------|------------------|-------|
| Avg bytes / update      | ~2592          | ~1902            | ~27% smaller |
| Avg process time (µs)   | ~112           | ~2986            | Python overhead; real Zig/C faster |
| Total bytes (300 upd.)  | 777547         | 570700           | Ratio ~1.36× |

**Sources for baselines**:
- Empty session memory: tmux ~6 MB, Zellij ~40–80 MB (multiple GitHub issues: zellij-org/zellij#3594, #3646; community reports).
- Prise claim of 10× less than Zellij is directionally consistent with a lightweight Zig server + client-side rendering.
- Architecture details: https://github.com/rockorager/prise/blob/main/ARCHITECTURE.md and DeepWiki.

### Insights
1. **Payload advantage is real** for sparse updates. Structured diffs avoid redundant cursor addressing and escape overhead when many cells change.
2. **CPU tradeoff is implementation-dependent**. In pure Python, packing is slower; a native binary (Zig, as Prise) with zero-copy or pre-allocated buffers can invert this. The tweet’s “50% less CPU” likely comes from reduced client-side VT parsing + rendering work, not just serialization.
3. **Flexibility win**: Client owns rendering (Lua VM). Different clients can present different UIs without server changes — the core design goal.
4. **AI-assisted development**: The “0 lines by hand” claim highlights agentic coding experiments. Prise was explicitly positioned as a high-performance agentic development testbed.
5. **Later context**: Prise was archived in Aug 2026; author moved on. Mitchell Hashimoto’s Superlogical multiplexer explored similar state-transfer ideas at larger scale.

### Limitations
- Simulation is simplified (no scrollback, no optimized VT delta encoding like tmux uses, no real PTY I/O).
- Timing numbers are Python-specific and not comparable to production multiplexers.
- Real memory/CPU requires instrumenting the actual binaries.

### Visual
See `prise_efficiency_plot.png` — payload size over updates + summary bars. (Generated locally; image not committed as binary in this push.)

### How to reproduce
```bash
python3 prise_efficiency_prototype.py
```

Requires: `matplotlib`, `msgpack`.

---

*Public notes only. Likes pool not included.*
