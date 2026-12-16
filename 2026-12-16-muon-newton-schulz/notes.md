# Muon optimizer toy ablation (2026-12-16)

## Source tweet
https://x.com/yacinelearning/status/1988996411149754491  
Yacine Mahdid (@yacinelearning) sharing a condensed explainer on the Muon optimizer.

Pool: private GitHub repo `vnmerchant/grok-automation-data` (liked_ids parts 00–07, 397 IDs from Twitter archive 2026-11-20).  
Day-of-year 350 (Asia/Kolkata, non-leap 2026) → start index = (350 × 7) % 397 = 68.  
Selected after skips of pure promo / non-experiment posts.  
Avoided recent Musings topics: openmotion, elf-chili, em-chili, free-transformer, grokking-complexity, photon-rl, typechecking, prise-efficiency, dep-context-refactor, tmux-llm-sessions, bm25-ranking, virtual-width-networks, bpf-gpu-kernel-loop, adamc-corrected-weight-decay, agent-log-event-sourcing, aic-adaptive-compression, hunch-embedding-distill, postgres-index-usage, agent-secrets-proxy, url-shortener-cache-ablation, openmidnight-efficiency.

## What Muon is
Muon (MomentUm Orthogonalized by Newton-Schulz) is an optimizer for 2-D hidden weight matrices.  
It runs ordinary momentum (or Nesterov), then replaces the update matrix G by its approximate polar factor UVᵀ obtained via 5 Newton-Schulz iterations instead of an SVD.

Core iteration (Keller Jordan, Dec 2024):

```python
a, b, c = 3.4445, -4.7750, 2.0315
X = G / (||G||_F + ε)
# (transpose if tall)
for _ in range(5):
    A = X @ X.T
    B = b*A + c*(A@A)
    X = a*X + B@X
```

The polynomial φ(σ) = aσ + bσ³ + cσ⁵ is tuned so that after 5 steps the singular values are driven close to 1 (range roughly 0.7–1.3), producing a near-orthogonal update.  
Only matrix parameters use Muon; embeddings, biases, and LayerNorm scales stay on AdamW.

## Reported empirical results (sourced)
- CIFAR-10 speedrun to 94 %: 3.3 → 2.6 A100-seconds.  
  https://kellerjordan.github.io/posts/muon/  
  https://x.com/kellerjordan0/status/1855675023916499249
- NanoGPT speedrun (3.28 val loss on FineWeb): 1.35× faster.  
  https://x.com/kellerjordan0/status/1842300916864844014
- Used in larger models (Kimi, GLM, etc.); hybrid Muon + AdamW is the practical pattern.  
  https://github.com/KellerJordan/Muon

FLOP overhead of the NS steps is typically < 1 % for large-batch LM training (T·m / B with T=5).

## This experiment
Pure-NumPy toy: recover a low-rank 32×32 matrix from noisy linear observations.  
Compare three optimizers on the same 2-D weight:

- Muon (lr η = 0.02, β = 0.95, NS5)
- Momentum SGD (lr η = 0.01, β = 0.95)
- Adam (lr η = 0.001, β₁=0.9, β₂=0.999)

Code: `muon_toy_experiment.py`  
Results: `muon_toy_results.json`  
Plot: `muon_toy_plot.png`

### Numbers (200 steps, seed 42)
Final MSE:
- Muon: 0.005332
- Momentum: 0.005704
- Adam: 0.005232

Spectrum of the momentum matrix (condition number, every 20 steps):
- Before NS: often 10²–10⁶
- After NS5: collapses to ~1.6–10

The orthogonalization step dramatically flattens the singular spectrum, exactly as intended. On this tiny convex-ish problem the final losses are similar; the distinctive signature is the spectral conditioning.

## Insights
1. The practical win of Muon is not raw final loss on a toy linear problem but the geometry of the update: rare directions are amplified relative to dominant ones.
2. The NS coefficients are deliberately aggressive near zero singular values (large a) while still mapping [0,1] into a tight band around 1.
3. Hybrid use (Muon on matrices, AdamW on vectors) remains the recommended pattern; pure Muon on 1-D parameters is not the design.
4. For real models the reported gains are wall-clock / sample-efficiency on non-convex transformer training, not this synthetic regression.

## Ready-to-post thread draft (Unicode only)
Muon (MomentUm Orthogonalized by Newton-Schulz) takes a momentum update G and replaces it with the approximate polar factor UVᵀ via 5 cheap matrix multiplies instead of an SVD.

φ(σ) = 3.4445 σ − 4.7750 σ³ + 2.0315 σ⁵ drives singular values toward 1.

On a toy 32×32 low-rank regression the momentum condition number drops from millions to single digits after NS5, while final MSE stays competitive with Adam (η = 0.001) and momentum SGD.

Full write-up + code: https://github.com/vnmerchant/Musings/tree/main/2026-12-16-muon-newton-schulz

Sources: https://kellerjordan.github.io/posts/muon/  
Original explainer that started the dive: https://x.com/yacinelearning/status/1988996411149754491
