#!/usr/bin/env python3
"""
Toy experiment inspired by hunch + EmbeddingGemma 2:
Real-time distillation of a lightweight embedding-based decision head
from a teacher signal, with Matryoshka dimension ablation.

Simulates CPU-friendly low-latency binary decisions (e.g. tool-call success)
by projecting synthetic multimodal embeddings into truncated dims and
learning a linear probe online.
"""

import json
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

np.random.seed(42)
OUT = Path(__file__).parent
OUT.mkdir(exist_ok=True)

# Hyperparameters inspired by real model
DIMS = [128, 256, 512, 768]  # Matryoshka dims from EmbeddingGemma 2
N_SAMPLES = 2000
BATCH = 32
LR = 0.05
TEACHER_NOISE = 0.15  # imperfect teacher

def make_synthetic_data(n, full_dim=768):
    # Two clusters: positive (success) and negative (fail)
    pos = np.random.randn(n // 2, full_dim) + 1.2
    neg = np.random.randn(n // 2, full_dim) - 1.2
    X = np.vstack([pos, neg])
    y = np.array([1] * (n // 2) + [0] * (n // 2))
    # Shuffle
    idx = np.random.permutation(n)
    return X[idx], y[idx]

def online_distill(X, y, dim, steps=N_SAMPLES):
    # Truncate to Matryoshka dim
    Xd = X[:, :dim]
    # Normalize
    Xd = Xd / (np.linalg.norm(Xd, axis=1, keepdims=True) + 1e-8)
    # Linear probe: w · x + b
    w = np.zeros(dim)
    b = 0.0
    accs = []
    losses = []
    correct = 0
    for i in range(steps):
        xi = Xd[i % len(X)]
        yi = y[i % len(y)]
        # Teacher signal (noisy label)
        teacher = yi if np.random.rand() > TEACHER_NOISE else 1 - yi
        logit = np.dot(w, xi) + b
        pred = 1 if logit > 0 else 0
        # Logistic loss gradient
        p = 1 / (1 + np.exp(-logit))
        grad = (p - teacher) * xi
        w -= LR * grad
        b -= LR * (p - teacher)
        correct += int(pred == yi)
        if (i + 1) % 50 == 0:
            accs.append(correct / (i + 1))
            losses.append(-np.log(p if teacher == 1 else 1 - p + 1e-8))
    final_acc = correct / steps
    return final_acc, accs

results = {"dims": DIMS, "final_acc": {}, "curves": {}}
X, y = make_synthetic_data(N_SAMPLES)

for d in DIMS:
    acc, curve = online_distill(X, y, d)
    results["final_acc"][str(d)] = round(float(acc), 4)
    results["curves"][str(d)] = [round(float(a), 4) for a in curve]
    print(f"dim={d}: final online accuracy ≈ {acc:.3f}")

# Latency proxy: assume proportional to dim * ops (toy)
latency_ms = {str(d): round(0.02 * d / 128, 2) for d in DIMS}  # scaled to ~20ms at 128
results["latency_proxy_ms"] = latency_ms

with open(OUT / "results.json", "w") as f:
    json.dump(results, f, indent=2)

# Plot
plt.figure(figsize=(8, 5))
for d in DIMS:
    plt.plot(results["curves"][str(d)], label=f"{d}d (final {results['final_acc'][str(d)]:.2f})")
plt.xlabel("Steps (×50)")
plt.ylabel("Running accuracy")
plt.title("Online distillation accuracy vs Matryoshka dim\n(toy EmbeddingGemma-2 style decision head)")
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(OUT / "accuracy_curves.png", dpi=150)
print("Saved accuracy_curves.png and results.json")
print(json.dumps(results["final_acc"], indent=2))
