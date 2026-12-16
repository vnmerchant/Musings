#!/usr/bin/env python3
"""
Toy experiment: Muon optimizer (Newton-Schulz orthogonalization of momentum)
vs plain momentum SGD vs elementwise Adam on a simple matrix regression task.

Sources:
- Keller Jordan, "Muon: An optimizer for hidden layers in neural networks"
  https://kellerjordan.github.io/posts/muon/ (Dec 8, 2024)
- NS coefficients (a,b,c) = (3.4445, -4.7750, 2.0315) from the same post
- Empirical claims: 1.35x speedup on NanoGPT speedrun, CIFAR-10 3.3→2.6 A100-s
"""

import numpy as np
import json
from pathlib import Path

np.random.seed(42)

def newtonschulz5(G, steps=5, eps=1e-7):
    """Newton-Schulz iteration for approximate orthogonalization.
    From Keller Jordan's Muon blog post.
    """
    assert G.ndim == 2
    a, b, c = 3.4445, -4.7750, 2.0315
    X = G.astype(np.float64)
    X = X / (np.linalg.norm(X) + eps)
    transposed = False
    if G.shape[0] > G.shape[1]:
        X = X.T
        transposed = True
    for _ in range(steps):
        A = X @ X.T
        B = b * A + c * (A @ A)
        X = a * X + B @ X
    if transposed:
        X = X.T
    return X

def muon_update(grad, momentum, beta=0.95, ns_steps=5, nesterov=True):
    """One Muon step: Nesterov momentum then NS orthogonalization.
    Scaled by sqrt(max(1, rows/cols)) as in official impl.
    """
    momentum[:] = beta * momentum + (1 - beta) * grad
    update = (1 - beta) * grad + beta * momentum if nesterov else momentum.copy()
    if update.ndim == 2:
        update = newtonschulz5(update, steps=ns_steps)
        scale = np.sqrt(max(1.0, update.shape[0] / update.shape[1]))
        update *= scale
    return update

def adam_update(grad, m, v, t, beta1=0.9, beta2=0.999, eps=1e-8):
    m[:] = beta1 * m + (1 - beta1) * grad
    v[:] = beta2 * v + (1 - beta2) * (grad ** 2)
    m_hat = m / (1 - beta1 ** t)
    v_hat = v / (1 - beta2 ** t)
    return m_hat / (np.sqrt(v_hat) + eps)

def run_experiment(n_steps=200, dim=32, rank=8, noise=0.1):
    """Matrix regression: recover low-rank W from noisy observations of W @ X.
    Compare Muon, Momentum-SGD, Adam on the 2D weight.
    """
    # Ground truth low-rank matrix
    U = np.random.randn(dim, rank)
    V = np.random.randn(rank, dim)
    W_true = U @ V
    W_true /= np.linalg.norm(W_true)

    # Data
    X = np.random.randn(dim, 64)
    Y = W_true @ X + noise * np.random.randn(dim, 64)

    # Initialize three copies of W
    W_muon = np.random.randn(dim, dim) * 0.01
    W_mom = W_muon.copy()
    W_adam = W_muon.copy()

    # Buffers
    mom_muon = np.zeros_like(W_muon)
    mom_sgd = np.zeros_like(W_mom)
    m_adam = np.zeros_like(W_adam)
    v_adam = np.zeros_like(W_adam)

    lr_muon = 0.02
    lr_mom = 0.01
    lr_adam = 0.001
    beta = 0.95

    losses = {"muon": [], "momentum": [], "adam": []}
    # Track singular value condition of updates for Muon vs momentum
    cond_before = []
    cond_after = []

    for t in range(1, n_steps + 1):
        # Shared gradient of ||W X - Y||^2
        def compute_grad(W):
            resid = W @ X - Y
            return 2 * resid @ X.T / X.shape[1]

        # Muon
        g = compute_grad(W_muon)
        upd = muon_update(g, mom_muon, beta=beta)
        W_muon -= lr_muon * upd
        losses["muon"].append(np.mean((W_muon @ X - Y) ** 2))

        # Momentum SGD
        g = compute_grad(W_mom)
        mom_sgd[:] = beta * mom_sgd + (1 - beta) * g
        W_mom -= lr_mom * mom_sgd
        losses["momentum"].append(np.mean((W_mom @ X - Y) ** 2))

        # Adam
        g = compute_grad(W_adam)
        upd = adam_update(g, m_adam, v_adam, t)
        W_adam -= lr_adam * upd
        losses["adam"].append(np.mean((W_adam @ X - Y) ** 2))

        # Spectrum of momentum before/after NS (every 20 steps)
        if t % 20 == 0:
            s_before = np.linalg.svd(mom_muon, compute_uv=False)
            s_after = np.linalg.svd(newtonschulz5(mom_muon), compute_uv=False)
            cond_before.append(float(s_before[0] / (s_before[-1] + 1e-12)))
            cond_after.append(float(s_after[0] / (s_after[-1] + 1e-12)))

    return {
        "losses": losses,
        "final_loss": {k: float(v[-1]) for k, v in losses.items()},
        "cond_before": cond_before,
        "cond_after": cond_after,
        "steps": n_steps,
        "dim": dim,
        "rank": rank,
    }

if __name__ == "__main__":
    results = run_experiment()
    out = Path("/workspace/artifacts")
    out.mkdir(exist_ok=True)
    with open(out / "muon_toy_results.json", "w") as f:
        json.dump(results, f, indent=2)
    print("Final losses:")
    for k, v in results["final_loss"].items():
        print(f"  {k}: {v:.6f}")
    print("Condition numbers (before → after NS):")
    for b, a in zip(results["cond_before"], results["cond_after"]):
        print(f"  {b:.1f} → {a:.2f}")
    print("Saved results to", out / "muon_toy_results.json")
