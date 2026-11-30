#!/usr/bin/env python3
"""
Discrete-event simulation of RL rollout generation under different inference strategies.
Models the claim of 2x faster rollouts from a specialized inference engine (e.g. Photon/Kestrel)
vs baseline, and the additional headroom from continuous batching.
"""

import random
import heapq
import statistics
from collections import defaultdict
import json

# ---------- Simulation parameters ----------
NUM_ROLLOUTS = 128          # number of trajectories to complete
MAX_BATCH = 32              # max concurrent sequences
MEAN_LEN = 256              # mean tokens per rollout (reasoning chain)
LEN_STD = 80
BASE_TOKEN_TIME = 0.012     # seconds per token on baseline engine (approx 83 tok/s)
CUSTOM_TOKEN_TIME = 0.007   # specialized engine ~1.7x faster kernels / less overhead
OVERHEAD_PER_BATCH = 0.008  # CPU/GPU launch + scheduling overhead per step
CUSTOM_OVERHEAD = 0.002     # megakernel / compiled path reduces chatter
SPEC_ACCEPT = 0.65          # speculative decoding acceptance rate (draft model)
SPEC_DRAFT_LEN = 4          # tokens speculated

random.seed(42)

def sample_length():
    return max(32, int(random.gauss(MEAN_LEN, LEN_STD)))

# ---------- Event-driven continuous batching simulator ----------
class ContinuousBatchingSim:
    def __init__(self, token_time, overhead, max_batch=MAX_BATCH, use_spec=False):
        self.token_time = token_time
        self.overhead = overhead
        self.max_batch = max_batch
        self.use_spec = use_spec
        self.time = 0.0
        self.completed = []
        self.active = []  # list of remaining tokens for each active sequence
        self.pending = [] # remaining rollouts to start
        self.history = [] # (time, active_count, completed_count)

    def run(self, lengths):
        self.pending = list(lengths)
        self.active = []
        self.completed = []
        self.time = 0.0
        self.history = []

        while self.pending or self.active:
            # Fill batch
            while self.pending and len(self.active) < self.max_batch:
                self.active.append(self.pending.pop())

            if not self.active:
                break

            # Advance one generation step for the whole batch
            step_tokens = 1
            if self.use_spec:
                # Approximate: with probability accept, advance by draft_len, else 1
                # Effective speedup ~ 1 + (accept*(draft-1))
                effective = 1 + SPEC_ACCEPT * (SPEC_DRAFT_LEN - 1)
                step_tokens = effective  # fractional ok for sim

            # Cost of one parallel step
            cost = self.overhead + self.token_time * step_tokens
            self.time += cost

            # Decrement remaining
            new_active = []
            for rem in self.active:
                rem -= step_tokens
                if rem <= 0:
                    self.completed.append(self.time)
                else:
                    new_active.append(rem)
            self.active = new_active

            self.history.append((self.time, len(self.active), len(self.completed)))

        return self.time, len(self.completed)

# ---------- Static batching (wait for full batch, then generate all) ----------
def static_batching(lengths, token_time, overhead, batch_size=MAX_BATCH):
    t = 0.0
    completed = 0
    i = 0
    while i < len(lengths):
        batch = lengths[i:i+batch_size]
        i += len(batch)
        # Time for the longest in batch (all start together)
        max_len = max(batch)
        # Approximate continuous steps but fixed membership
        cost = overhead * max_len + token_time * max_len   # naive: no continuous fill
        t += cost
        completed += len(batch)
    return t, completed

# ---------- Sequential ----------
def sequential(lengths, token_time, overhead):
    t = 0.0
    for L in lengths:
        t += overhead * L + token_time * L   # overhead every token for simplicity, or once
        # better: overhead once + token*L
        # redo
    t = 0.0
    for L in lengths:
        t += overhead + token_time * L
    return t, len(lengths)

# ---------- Run experiments ----------
def main():
    lengths = [sample_length() for _ in range(NUM_ROLLOUTS)]
    print(f"Sampled {NUM_ROLLOUTS} rollout lengths: mean={statistics.mean(lengths):.1f}, "
          f"std={statistics.stdev(lengths):.1f}, min={min(lengths)}, max={max(lengths)}")

    results = {}

    # 1. Sequential baseline
    t, n = sequential(lengths, BASE_TOKEN_TIME, OVERHEAD_PER_BATCH)
    results["sequential_baseline"] = {"time": t, "throughput_rollouts_s": n / t, "tok_s": sum(lengths)/t}
    print(f"Sequential baseline: {t:.2f}s, {n/t:.2f} rollouts/s")

    # 2. Continuous batching baseline (vLLM-like)
    sim = ContinuousBatchingSim(BASE_TOKEN_TIME, OVERHEAD_PER_BATCH, use_spec=False)
    t, n = sim.run(lengths[:])
    results["cont_batch_baseline"] = {"time": t, "throughput_rollouts_s": n / t, "tok_s": sum(lengths)/t}
    print(f"Cont. batching baseline: {t:.2f}s, {n/t:.2f} rollouts/s")

    # 3. Continuous + specialized engine (Photon-like, no cont batch claimed yet, but we model both)
    sim = ContinuousBatchingSim(CUSTOM_TOKEN_TIME, CUSTOM_OVERHEAD, use_spec=False)
    t, n = sim.run(lengths[:])
    results["cont_batch_custom"] = {"time": t, "throughput_rollouts_s": n / t, "tok_s": sum(lengths)/t}
    print(f"Cont. batching + custom engine: {t:.2f}s, {n/t:.2f} rollouts/s")

    # 4. Custom engine but sequential (matching the tweet: "don't even have continuous batching set up")
    t, n = sequential(lengths, CUSTOM_TOKEN_TIME, CUSTOM_OVERHEAD)
    results["seq_custom"] = {"time": t, "throughput_rollouts_s": n / t, "tok_s": sum(lengths)/t}
    print(f"Sequential + custom engine: {t:.2f}s, {n/t:.2f} rollouts/s")

    # 5. Cont batch + custom + speculative
    sim = ContinuousBatchingSim(CUSTOM_TOKEN_TIME, CUSTOM_OVERHEAD, use_spec=True)
    t, n = sim.run(lengths[:])
    results["cont_custom_spec"] = {"time": t, "throughput_rollouts_s": n / t, "tok_s": sum(lengths)/t}
    print(f"Cont + custom + spec: {t:.2f}s, {n/t:.2f} rollouts/s")

    # Speedups relative to sequential baseline
    base_t = results["sequential_baseline"]["time"]
    for k, v in results.items():
        v["speedup_vs_seq_base"] = base_t / v["time"]
        print(f"  {k}: {v['speedup_vs_seq_base']:.2f}x")

    # The tweet claim: 2x from the new engine (presumably vs their previous engine, under similar batching)
    # We model the pure engine improvement under sequential as ~1.7x from token time, more from overhead.

    with open("results.json", "w") as f:
        json.dump({"lengths_stats": {
            "mean": statistics.mean(lengths),
            "std": statistics.stdev(lengths),
            "n": NUM_ROLLOUTS
        }, "results": results, "params": {
            "BASE_TOKEN_TIME": BASE_TOKEN_TIME,
            "CUSTOM_TOKEN_TIME": CUSTOM_TOKEN_TIME,
            "OVERHEAD_PER_BATCH": OVERHEAD_PER_BATCH,
            "CUSTOM_OVERHEAD": CUSTOM_OVERHEAD,
            "MAX_BATCH": MAX_BATCH,
            "SPEC_ACCEPT": SPEC_ACCEPT
        }}, f, indent=2)

    print("Wrote results.json")
    return results

if __name__ == "__main__":
    main()
