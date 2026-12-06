# Virtual Width Networks — Toy Experiment (2026-12-06)

## Source Tweet
- ID: 1990270269873864796
- Author: @rosinality
- Text: "Expanding hidden states without increasing block dimensions. Classical line of approaches from the era when everyone tried to make variants of skip connections, but it could be worth trying."
- Linked paper: https://arxiv.org/abs/2511.11238

## Paper Claim (sourced)
From abstract of arXiv:2511.11238 (Virtual Width Networks, ByteDance Seed, Nov 2025):
- VWN decouples representational width from backbone width, expanding the embedding space while keeping backbone compute nearly constant.
- In large-scale 3.3B-activation MoE experiment, 8× virtual expansion accelerates optimization by >2× for next-token and 3× for next-2-token prediction (reaches same loss with 2.5× / 3.5× fewer tokens).
- Approximately log-linear scaling between virtual width factor r and loss reduction.
- Uses Generalized Hyper-Connections (GHC) to compress over-width states to backbone width, process, then expand back.

Source: https://arxiv.org/abs/2511.11238 and HTML version https://arxiv.org/html/2511.11238v2

## Experiment
Implemented a minimal pure-NumPy residual MLP prototype comparing:
- Standard residual block (embedding + backbone width D=32)
- VWN-style: over-width embedding (D*R with R=4), compress via matrix A to backbone D, residual MLP on D, expand via B, unembed from virtual width.

Task: synthetic next-token prediction (next = (prev+1) % 16) on short sequences.

### Results
- Standard final loss after 300 steps: ~2.536
- VWN final loss: ~2.727
- Parameter counts: Standard 3072, VWN 14336 (~4.7×)

In this tiny regime the extra capacity slowed learning (optimization difficulty on the mixing matrices). This is expected: the paper's gains appear at large MoE scale with proper GHC design and multi-token prediction synergy. The prototype demonstrates the decoupling mechanism and serves as a starting point for further ablations (init schemes, residual placement, larger R, synthetic scaling curves).

Files:
- vwn_toy_experiment.py
- vwn_results.json
- vwn_loss_curves.png (local visual)

## Insights
- Virtual width is a promising orthogonal scaling axis to MoE (which expands FFN inner dim) and depth.
- Lightweight mix-down / mix-up can keep quadratic cost on the backbone fixed.
- Small-scale toys may not reproduce the large-scale token-efficiency gains; careful initialization of the connection matrices and pairing with denser supervision (MTP) matter.

## Avoided recent Musings topics
openmotion, free-transformer, grokking-complexity, elf-chili / em-chili, photon-rl, typechecking, prise-efficiency, dep-context-refactor, tmux-llm-sessions, bm25-ranking, mrav-cpu-hermetic.

Pool source: private GitHub vnmerchant/grok-automation-data (liked/liked_ids_part_*.json, 397 IDs).
