#!/usr/bin/env python3
"""
Toy simulation of AdamW vs AdamC on a scale-invariant layer.
Demonstrates the gradient norm blow-up with cosine LR schedule
and how AdamC (scaling weight decay by lr_t / lr_max) stabilizes it.

Based on Defazio (2025) arXiv:2506.02285
https://arxiv.org/abs/2506.02285
"""

import numpy as np
import json

np.random.seed(42)

# Simulation parameters
T = 2000  # steps
lr_max = 0.01
wd = 0.1  # weight decay
beta1, beta2 = 0.9, 0.999
eps = 1e-8

# Cosine schedule with warmup
def lr_schedule(t, T=T, warmup=100, lr_max=lr_max):
    if t < warmup:
        return lr_max * t / warmup
    progress = (t - warmup) / (T - warmup)
    return lr_max * 0.5 * (1 + np.cos(np.pi * progress))

# Simple scale-invariant "layer": gradient is always orthogonal to weights,
# and ||g|| = kappa / ||w|| for some kappa (here fixed for simplicity, with noise)
def sample_gradient(w, kappa=1.0, noise_scale=0.1):
    # Project random vector orthogonal to w
    g_raw = np.random.randn(*w.shape)
    g_raw -= (g_raw @ w / (w @ w + 1e-12)) * w
    # Scale to have norm kappa / ||w||
    target_norm = kappa / (np.linalg.norm(w) + 1e-12)
    g = g_raw / (np.linalg.norm(g_raw) + 1e-12) * target_norm
    # Add noise
    g += noise_scale * np.random.randn(*w.shape)
    return g

def run_optimizer(use_adamc=False):
    d = 128  # dimension
    w = np.random.randn(d) * 0.1
    m = np.zeros(d)
    v = np.zeros(d)
    grad_norms = []
    weight_norms = []
    losses = []  # proxy: angle to target direction
    
    target = np.random.randn(d)
    target /= np.linalg.norm(target)
    
    for t in range(1, T+1):
        lr = lr_schedule(t)
        # Effective wd for AdamC: scale by lr / lr_max
        eff_wd = wd * (lr / lr_max) if use_adamc else wd
        
        g = sample_gradient(w)
        
        # Adam moments
        m = beta1 * m + (1 - beta1) * g
        v = beta2 * v + (1 - beta2) * (g ** 2)
        m_hat = m / (1 - beta1 ** t)
        v_hat = v / (1 - beta2 ** t)
        u = m_hat / (np.sqrt(v_hat) + eps)
        
        # Update: AdamW-style
        w = w - lr * u - lr * eff_wd * w
        
        grad_norms.append(np.linalg.norm(g))
        weight_norms.append(np.linalg.norm(w))
        # Proxy loss: 1 - cos similarity to target
        cos = np.dot(w / (np.linalg.norm(w)+1e-12), target)
        losses.append(1 - cos)
    
    return {
        "grad_norms": grad_norms,
        "weight_norms": weight_norms,
        "losses": losses,
        "final_grad_norm": float(grad_norms[-1]),
        "final_weight_norm": float(weight_norms[-1]),
        "mean_late_grad": float(np.mean(grad_norms[-200:])),
        "max_grad": float(np.max(grad_norms)),
    }

print("Running AdamW...")
adamw = run_optimizer(use_adamc=False)
print("Running AdamC...")
adamc = run_optimizer(use_adamc=True)

results = {
    "adamw": {
        "final_grad_norm": adamw["final_grad_norm"],
        "final_weight_norm": adamw["final_weight_norm"],
        "mean_late_grad": adamw["mean_late_grad"],
        "max_grad": adamw["max_grad"],
        "final_loss": adamw["losses"][-1],
    },
    "adamc": {
        "final_grad_norm": adamc["final_grad_norm"],
        "final_weight_norm": adamc["final_weight_norm"],
        "mean_late_grad": adamc["mean_late_grad"],
        "max_grad": adamc["max_grad"],
        "final_loss": adamc["losses"][-1],
    },
    "params": {
        "T": T,
        "lr_max": lr_max,
        "wd": wd,
        "source": "https://arxiv.org/abs/2506.02285",
    }
}

# Save subsampled for notes
results["adamw"]["grad_sample"] = adamw["grad_norms"][::50]
results["adamc"]["grad_sample"] = adamc["grad_norms"][::50]

print(json.dumps(results, indent=2))

with open("results.json", "w") as f:
    json.dump(results, f, indent=2)

print("Saved results to results.json")
