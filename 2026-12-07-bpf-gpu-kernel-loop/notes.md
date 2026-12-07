# Daily experiment: Kernel-owned GPU request loop vs native epoll (bpf-gpu-server)

**Date:** 2026-12-07  
**Source tweet:** https://x.com/yunwei37/status/2122011756633665955  
**Claim:** Moving a GPU server's request loop into the Linux kernel (sockmap + BPF-driven io_uring + persistent GPU kernel) does not save CPU vs a tuned epoll server. Same 11,645 tok/s, same P99, CPU within 2%. The TCP stack sets the cost floor.  
**Pool:** private GitHub repo vnmerchant/grok-automation-data (liked/liked_ids_part_*.json, 397 IDs)  
**Avoided recent Musings topics:** openmotion*, elf-chili, em-chili, free-transformer, grokking-complexity, photon-rl*, typechecking, virtual-width-networks, bm25-ranking, tmux-llm-sessions, dep-context-refactor, prise-efficiency, mrav-cpu-hermetic, etc.

## Key measured results (sourced)

From the blog post [Does moving a GPU server's request loop into the kernel save CPU?](https://eunomia.dev/blog/2026/10/17/bpf-gpu-server/) and associated repo [bpf-gpu-server](https://github.com/yunwei37/bpf-gpu-server):

- LLM (Qwen2.5-0.5B, 192 req/s): both paths delivered **11,645 tokens/s**. Completion P99: kernel 3,304 ms vs native 3,314 ms (CI crosses zero). CPU per request: kernel 0.835 ms vs native 0.812 ms.
- Small-request FFT @ 1,000 req/s (per request, µs):

  | Path          | User | System | Total  |
  |---------------|------|--------|--------|
  | Native epoll  | 11.3 | 26.2   | 37.56  |
  | Kernel-owned  | 2.8  | 35.2   | 37.96  |

  User time cut ~75%, but system time rose; total differed by ~1%.
- Capacity dominated latency: at 192 req/s, 16 GPU slots → P99 ~3,337 ms; 32 slots → 217 ms (native path).
- TCP_NODELAY eliminated ~40 ms gaps on small streamed replies, raising throughput from 8,842 to 11,260 tok/s in one case.
- Testbed: Intel Core Ultra 9 285K (24 logical CPUs), RTX 5090, Linux 7.3-rc3.

## Prototype / simulation

`simulate_bpf_gpu.py` loads the measured costs and implements a simple queue-growth model illustrating that GPU slot capacity has far larger effect on latency than transport placement. Output in `results.json`.

Visual: `cost_breakdown.png` — stacked bar chart of user vs system time for the two paths (data from the blog table). Generated locally; see experiment artifacts.

## Insights

1. The TCP/IP stack (interrupts, softirq, socket buffers, state machine, ACKs) is the dominant per-request cost after framing. Sockmap runs *after* TCP reassembly, so both designs pay it. Relocating the loop only removes the syscall boundary and one copy — a small slice of ~38 µs.
2. The coordination loop moves rather than disappears (BPF map ops + io_uring submissions charged as system time). Epoll benefits from batching.
3. Practical levers that *did* move numbers (capacity, TCP_NODELAY, connection reclaim, packing prefill+decode) apply to both transports. Kernel-owned path did not unlock new savings on stock Linux TCP.
4. Large speedups from eBPF historically come from intercepting *before* the expensive layer (XDP for networking, etc.). Keeping ordinary TCP for compatibility sets the floor.

## Limits of the original measurement

Single host, one remote client, small models, fixed-shape binary protocol, no TLS. CPU accounting excludes some softirq charged elsewhere. A design that bypasses the host stack (AF_XDP into GPU memory, GPUNetIO, RDMA) could differ.

## Files

- `simulate_bpf_gpu.py` — prototype simulation
- `results.json` — measured + simulated numbers
- `notes.md` — this file

All quantitative claims above are taken from the linked blog post. Simulation is illustrative only.
