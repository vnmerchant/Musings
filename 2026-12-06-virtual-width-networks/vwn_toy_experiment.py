#!/usr/bin/env python3
"""
Toy prototype of Virtual Width Networks (VWN) idea from arXiv:2511.11238.
Decouples embedding/over-width representation from backbone width using
lightweight mixing (simplified Generalized Hyper-Connections).
Compares standard residual MLP vs VWN-style on a simple next-token prediction task
with synthetic sequences. Uses analytical gradients for speed.
"""

import numpy as np
import json
from pathlib import Path

np.random.seed(42)

VOCAB = 16
SEQ_LEN = 8
D = 32
R = 4
N_TRAIN = 2000
N_STEPS = 300
LR = 0.05
BATCH = 64

def make_data(n):
    xs = np.random.randint(0, VOCAB, size=(n, SEQ_LEN))
    ys = (xs + 1) % VOCAB
    return xs, ys

def softmax(x, axis=-1):
    e = np.exp(x - x.max(axis=axis, keepdims=True))
    return e / e.sum(axis=axis, keepdims=True)

class StandardModel:
    def __init__(self):
        self.E = np.random.randn(VOCAB, D) * 0.05
        self.W1 = np.random.randn(D, D) * 0.05
        self.W2 = np.random.randn(D, D) * 0.05
        self.Wout = np.random.randn(D, VOCAB) * 0.05

    def forward_and_loss(self, x, y):
        h = self.E[x]  # B,S,D
        residual = h
        h1 = np.tanh(h @ self.W1)
        h2 = h1 @ self.W2
        h = h2 + residual
        logits = h @ self.Wout  # B,S,V
        probs = softmax(logits)
        B, S, V = logits.shape
        loss = -np.mean(np.log(probs[np.arange(B)[:,None], np.arange(S), y] + 1e-8))
        # grads
        dlogits = probs.copy()
        dlogits[np.arange(B)[:,None], np.arange(S), y] -= 1
        dlogits /= (B * S)
        dWout = h.reshape(-1, D).T @ dlogits.reshape(-1, V)
        dh = dlogits @ self.Wout.T
        dh2 = dh
        dW2 = h1.reshape(-1, D).T @ dh2.reshape(-1, D)
        dh1 = dh2 @ self.W2.T
        dh_pre = dh1 * (1 - h1**2)
        dW1 = h.reshape(-1, D).T @ dh_pre.reshape(-1, D)
        dh_emb = dh + dh_pre @ self.W1.T
        dE = np.zeros_like(self.E)
        for b in range(B):
            for s in range(S):
                dE[x[b,s]] += dh_emb[b,s]
        return loss, {"E": dE, "W1": dW1, "W2": dW2, "Wout": dWout}

    def step(self, grads):
        self.E -= LR * grads["E"]
        self.W1 -= LR * grads["W1"]
        self.W2 -= LR * grads["W2"]
        self.Wout -= LR * grads["Wout"]

class VWNModel:
    def __init__(self):
        self.E = np.random.randn(VOCAB, D * R) * 0.05
        self.A = np.random.randn(D * R, D) * 0.05  # compress
        self.B = np.random.randn(D, D * R) * 0.05  # expand
        self.W1 = np.random.randn(D, D) * 0.05
        self.W2 = np.random.randn(D, D) * 0.05
        self.Wout = np.random.randn(D * R, VOCAB) * 0.05

    def forward_and_loss(self, x, y):
        h_wide = self.E[x]  # B,S,D*R
        h = h_wide @ self.A  # B,S,D
        residual = h
        h1 = np.tanh(h @ self.W1)
        h2 = h1 @ self.W2
        h = h2 + residual
        h_wide2 = h @ self.B  # B,S,D*R
        logits = h_wide2 @ self.Wout
        probs = softmax(logits)
        B, S, V = logits.shape
        loss = -np.mean(np.log(probs[np.arange(B)[:,None], np.arange(S), y] + 1e-8))
        # grads
        dlogits = probs.copy()
        dlogits[np.arange(B)[:,None], np.arange(S), y] -= 1
        dlogits /= (B * S)
        dWout = h_wide2.reshape(-1, D*R).T @ dlogits.reshape(-1, V)
        dh_wide2 = dlogits @ self.Wout.T
        dB = h.reshape(-1, D).T @ dh_wide2.reshape(-1, D*R)
        dh = dh_wide2 @ self.B.T
        # residual path
        dh2 = dh
        dW2 = h1.reshape(-1, D).T @ dh2.reshape(-1, D)
        dh1 = dh2 @ self.W2.T
        dh_pre = dh1 * (1 - h1**2)
        dW1 = h.reshape(-1, D).T @ dh_pre.reshape(-1, D)
        dh_backbone = dh + dh_pre @ self.W1.T
        dA = h_wide.reshape(-1, D*R).T @ dh_backbone.reshape(-1, D)
        dh_wide = dh_backbone @ self.A.T
        dE = np.zeros_like(self.E)
        for b in range(B):
            for s in range(S):
                dE[x[b,s]] += dh_wide[b,s]
        return loss, {"E": dE, "A": dA, "B": dB, "W1": dW1, "W2": dW2, "Wout": dWout}

    def step(self, grads):
        for name in grads:
            getattr(self, name)  # ensure exists
        self.E -= LR * grads["E"]
        self.A -= LR * grads["A"]
        self.B -= LR * grads["B"]
        self.W1 -= LR * grads["W1"]
        self.W2 -= LR * grads["W2"]
        self.Wout -= LR * grads["Wout"]

def train(model, xs, ys, steps=N_STEPS):
    losses = []
    for step in range(steps):
        idx = np.random.randint(0, len(xs), BATCH)
        xb, yb = xs[idx], ys[idx]
        loss, grads = model.forward_and_loss(xb, yb)
        model.step(grads)
        losses.append(float(loss))
        if step % 50 == 0:
            print(f"step {step}: loss {loss:.4f}")
    return losses

def main():
    xs, ys = make_data(N_TRAIN)
    print("Training Standard...")
    std = StandardModel()
    std_losses = train(std, xs, ys)
    print("Training VWN...")
    vwn = VWNModel()
    vwn_losses = train(vwn, xs, ys)

    results = {
        "standard_final_loss": float(std_losses[-1]),
        "vwn_final_loss": float(vwn_losses[-1]),
        "standard_losses_sample": [round(x, 4) for x in std_losses[::20]],
        "vwn_losses_sample": [round(x, 4) for x in vwn_losses[::20]],
        "backbone_width": D,
        "virtual_factor": R,
        "source_paper": "https://arxiv.org/abs/2511.11238",
        "note": "Toy residual MLP next-token on synthetic modular sequences. VWN expands embedding width via mix-down/mix-up."
    }
    Path("/workspace/artifacts/vwn_results.json").write_text(json.dumps(results, indent=2))
    print(json.dumps(results, indent=2))

    import matplotlib.pyplot as plt
    plt.figure(figsize=(8, 5))
    plt.plot(std_losses, label="Standard residual (width D=32)", alpha=0.8)
    plt.plot(vwn_losses, label="VWN-style (virtual 4x, backbone D=32)", alpha=0.8)
    plt.xlabel("Training step")
    plt.ylabel("Cross-entropy loss")
    plt.title("Toy Virtual Width Networks vs Standard\n(synthetic next-token, arXiv:2511.11238 inspiration)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig("/workspace/artifacts/vwn_loss_curves.png", dpi=150)
    print("Saved plot to /workspace/artifacts/vwn_loss_curves.png")

if __name__ == "__main__":
    main()
