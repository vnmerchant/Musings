# Daily experiment: hunch-style real-time embedding distillation (2026-12-11)

## Source
Liked tweet by @mmastrac (ID 2115100634986975298, Oct 27 2026):  
"It's been a while since I showed any Jev stuff but I've been cooking on a way to use @GoogleDeepMind's EmbeddingGemma2 as an insanely fast real-time /v1/systemone endpoint (20ms on text, 100ms on images).  
It's trainable in real-time, can distill an upstream teacher model, and is multi-modal by default."

Project open-sourced as [hunch](https://github.com/undrgrnd-labs/hunch) — CPU System-One decisions learning live from a teacher.

## Facts (sourced)
- EmbeddingGemma 2 (Google DeepMind, released ~6 Oct 2026): 740M total params (270M text/code backbone + 170M vision + 300M audio). Maps text, images, video, audio into unified 768-dim space. Matryoshka Representation Learning supports truncation to 512/256/128d. Apache 2.0.  
  Sources: [model card](https://ai.google.dev/gemma/docs/embeddinggemma/model_card_2), [blog](https://blog.google/innovation-and-ai/technology/developers-tools/embeddinggemma-2/), [arXiv 2610.37364](https://arxiv.org/abs/2610.37364)
- On-device: ~191 MB active RAM text-only (quantized) on Pixel 11 Pro; full multimodal ~567 MB.  
  Source: Google blog / model card.
- hunch performance: text decisions in ~22 ms p50 on Apple M5 Pro (CPU, ~190 tokens); concurrent 86 req/s.  
  Source: [hunch README](https://github.com/undrgrnd-labs/hunch)
- Training: distillation matching embeddings to a larger teacher (Gemini Embedding 2 style), then contrastive.  
  Source: technical report.

## Experiment
Toy NumPy online distillation of a linear decision head on synthetic well-separated clusters, ablating Matryoshka dimensions.  
Simulates the real-time learning loop claimed by hunch: each step a noisy teacher label updates a probe; we track running accuracy.

### Results
| Dim | Final online acc | Latency proxy (ms) |
|-----|------------------|--------------------|
| 128 | 0.9975           | 0.02               |
| 256 | 0.9990           | 0.04               |
| 512 | 0.9990           | 0.08               |
| 768 | 0.9960           | 0.12               |

(Proxy scaled so 128d ≈ 20 ms claim; actual latency is model-forward dominated.)

Even the smallest truncation reaches near-perfect separation on this toy task within ~2k steps. Real EmbeddingGemma 2 quality is far higher and multimodal; this only shows the probe can learn fast when the embedding space is already good.

## Insights
- Matryoshka truncation is almost free for simple binary decisions once the space is well-structured — storage and compute drop 6× at 128d with negligible toy accuracy loss.
- Online distillation works with a noisy teacher; the probe tracks the true labels quickly.
- The real win of hunch is the combination of a strong small multimodal embedder + CPU-optimized forward + continuous teacher distillation, enabling System-One reflexes that stay current without GPU.

## Visuals
- accuracy_curves.png (generated locally)
- diagram of multimodal inputs → EmbeddingGemma → Matryoshka truncation → binary decision + teacher distillation

## Avoided recent Musings topics
openmotion, elf-chili, em-chili, free-transformer, grokking-complexity, photon-rl, typechecking, prise, dep-context, tmux-llm, bm25, virtual-width, bpf-gpu, adamc, agent-log, aic-adaptive, mrav-cpu.
