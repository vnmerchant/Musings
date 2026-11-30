#!/usr/bin/env python3
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

with open("results.json") as f:
    data = json.load(f)

results = data["results"]
labels = list(results.keys())
speedups = [results[k]["speedup_vs_seq_base"] for k in labels]
throughputs = [results[k]["throughput_rollouts_s"] for k in labels]
times = [results[k]["time"] for k in labels]

# Pretty names
pretty = {
    "sequential_baseline": "Seq baseline",
    "cont_batch_baseline": "Cont. batch\n(vLLM-like)",
    "cont_batch_custom": "Cont. + custom\nengine",
    "seq_custom": "Seq + custom\nengine (tweet)",
    "cont_custom_spec": "Cont + custom\n+ speculative"
}

# 1. Speedup bar chart
fig, ax = plt.subplots(figsize=(9, 5))
colors = ['#888888', '#4C78A8', '#F58518', '#54A24B', '#E45756']
bars = ax.bar([pretty[k] for k in labels], speedups, color=colors)
ax.set_ylabel("Speedup vs sequential baseline")
ax.set_title("RL Rollout Generation Speedup\n(128 trajectories, mean ~261 tokens)")
ax.axhline(2.0, color='red', linestyle='--', alpha=0.7, label='Tweet claim ~2x')
for bar, s in zip(bars, speedups):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3, f'{s:.1f}x',
            ha='center', va='bottom', fontsize=10)
ax.legend()
ax.set_ylim(0, max(speedups)*1.15)
plt.tight_layout()
plt.savefig("speedup_bars.png", dpi=150)
print("Wrote speedup_bars.png")

# 2. Throughput comparison
fig, ax = plt.subplots(figsize=(9, 5))
bars = ax.bar([pretty[k] for k in labels], throughputs, color=colors)
ax.set_ylabel("Rollouts / second")
ax.set_title("Effective Rollout Throughput")
for bar, t in zip(bars, throughputs):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.2, f'{t:.1f}',
            ha='center', va='bottom', fontsize=10)
plt.tight_layout()
plt.savefig("throughput_bars.png", dpi=150)
print("Wrote throughput_bars.png")

# 3. Simple ablation: engine vs batching contribution
# Under sequential: custom gives 1.72x
# Cont batching on baseline: 17x
# Together: 38x (superlinear because overhead also reduced)

fig, ax = plt.subplots(figsize=(7, 5))
categories = ['Engine only\n(seq)', 'Batching only\n(cont)', 'Engine + Batching', ' + Speculative']
vals = [
    results["seq_custom"]["speedup_vs_seq_base"],
    results["cont_batch_baseline"]["speedup_vs_seq_base"],
    results["cont_batch_custom"]["speedup_vs_seq_base"],
    results["cont_custom_spec"]["speedup_vs_seq_base"]
]
bars = ax.bar(categories, vals, color=['#54A24B', '#4C78A8', '#F58518', '#E45756'])
ax.set_ylabel("Speedup")
ax.set_title("Ablation: where the gains come from")
for bar, v in zip(bars, vals):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5, f'{v:.1f}x',
            ha='center', va='bottom')
plt.tight_layout()
plt.savefig("ablation.png", dpi=150)
print("Wrote ablation.png")

# 4. Parameter sensitivity: how speedup changes with mean length
# Quick re-sim for illustration (simplified)
def rough_cont_time(n, mean_L, tok_t, oh, B=32):
    # Approx: number of steps ~ mean_L, each step costs oh + tok_t, parallelism min(n,B)
    steps = mean_L
    return steps * (oh + tok_t) * (n / min(n, B))  # rough

means = [64, 128, 256, 512, 1024]
engine_only = []
batch_only = []
both = []
for m in means:
    # sequential base ~ n * (oh + tok * m)
    base = 128 * (0.008 + 0.012 * m)
    seq_c = 128 * (0.002 + 0.007 * m)
    engine_only.append(base / seq_c)
    # cont approx
    cont_b = rough_cont_time(128, m, 0.012, 0.008)
    batch_only.append(base / cont_b)
    cont_c = rough_cont_time(128, m, 0.007, 0.002)
    both.append(base / cont_c)

fig, ax = plt.subplots(figsize=(8, 5))
ax.plot(means, engine_only, 'o-', label='Engine only (seq)', color='#54A24B')
ax.plot(means, batch_only, 's-', label='Batching only', color='#4C78A8')
ax.plot(means, both, '^-', label='Engine + Batching', color='#F58518')
ax.set_xlabel("Mean tokens per rollout")
ax.set_ylabel("Approx speedup vs seq baseline")
ax.set_title("Sensitivity to sequence length")
ax.legend()
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig("sensitivity_length.png", dpi=150)
print("Wrote sensitivity_length.png")

print("All plots done")
