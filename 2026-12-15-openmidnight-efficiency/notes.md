# OpenMidnight: Data-Efficient Pathology Foundation Models

**Date:** 2026-12-15  
**Selected tweet:** https://x.com/iScienceLuvr/status/1989390268316221861  
**Pool:** private GitHub repo vnmerchant/grok-automation-data (397 IDs)  
**Avoided recent Musings topics:** openmotion, grokking-complexity, free-transformer, elf-chili, em-chili, photon-rl, prise-efficiency, dep-context-refactor, tmux-llm-sessions, bm25-ranking, virtual-width-networks, bpf-gpu-kernel-loop, adamc-corrected-weight-decay, agent-log-event-sourcing, aic-adaptive-compression, hunch-embedding-distill, postgres-index-usage, agent-secrets-proxy, url-shortener-cache-ablation

## Claim from tweet
Sophont/MedARC released OpenMidnight: a pathology foundation model that reaches SOTA average performance on eva+HEST benchmarks despite being trained on only ~12k public TCGA whole-slide images for roughly $1.6k of compute (8×H100, ~83 wall-clock hours).

## Key facts (sourced)
- OpenMidnight is an open replication/refinement of Kaiko.ai’s Midnight model. It initializes a 1.1B-parameter ViT-G/14 from pretrained DINOv2 weights, uses KDE regularizer (instead of KoLeo), pathology-specific (HED) augmentations, tissue filtering, and trains on TCGA only.  
  Source: https://sophont.med/blog/openmidnight  
  Source: https://github.com/MedARC-AI/OpenMidnight

- Training details (original blog release): batch size 384, 250k steps, LR 2e-4, AdamW, ~96M patches seen / 29M unique, ~667 GPU-hours, estimated cost $1.6k at $2.5/H100/hr.  
  Source: https://sophont.med/blog/openmidnight

- Average score 0.775 on the eva+HEST suite (balanced accuracy / Dice / Pearson), topping the table that includes Midnight (0.774 on 92k slides), UNI-2 (0.773 on 350k), Virchow2 (0.766 on 3.1M).  
  Source: table in https://sophont.med/blog/openmidnight (scores for priors from Karasikov et al. 2025)

- Later OpenMidnight 1.1 (arXiv:2611.00064): corrected sign of the KDE term, shorter 137.5k-step schedule → ~320 H100 GPU-hours (~$800), highest mean segmentation Dice (69.7) on THUNDER, ranks 4th overall among 14 models.  
  Source: https://arxiv.org/abs/2611.00064  
  Source: https://sophont.med/papers/openmidnight-1.1/

- Midnight paper itself showed that a model trained only on 12k TCGA slides can match or beat models trained on orders of magnitude more data.  
  Source: https://arxiv.org/abs/2504.05186

- Performance does not scale cleanly with #WSIs or compute; careful recipe (init, regularizer, augs, filtering) matters more than raw scale.  
  Source: Figure 5 discussion in Sophont blog; THUNDER results in 1.1 paper.

## Experiment
1. **Visual:** Scatter of reported average benchmark score vs log(#WSIs). OpenMidnight sits at the top-left.  
   File: `perf_vs_data.png`

2. **Toy ablation:** Linear projection + linear probe on synthetic 4-cluster “tissue” data, comparing no regularizer, approximate KoLeo-style spreading, and approximate KDE-style spreading.  
   Results in `toy_results.json`. Note: gradients are simplified approximations; real DINOv2/KDE implementations (and the sign of the regularizer) are critical—OpenMidnight 1.1 fixed a sign error present in the first release.

## Insights
- Public TCGA + strong DINOv2 initialization + domain-specific regularizer/augs is sufficient for competitive pathology representations. Massive proprietary slide collections are not a strict prerequisite.
- The community should prioritize better, more clinically relevant benchmarks (THUNDER, improved HEST-style, etc.) over pure scale.
- Open training code and weights (MedARC/Sophont) lower the barrier for further ablations on data composition, model size, and tissue filtering.

## Files
- `perf_vs_data.png` — visual of scale vs performance
- `toy_regularizer_ablation.py` — toy code
- `toy_results.json` — toy numbers
- This notes.md

All numbers trace to the cited URLs.
