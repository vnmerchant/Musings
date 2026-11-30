# Daily deep-dive: Photon/Kestrel inference engine + RL rollouts (2026-11-30)

## Source tweet
- https://x.com/vikhyatk/status/1990026002106581235
- @vikhyatk (Moondream AI): "integrated the new inference engine into our RL framework, rollouts are generating 2x faster now. and i don't even have continuous batching set up here yet"
- Date: 2025-11-16. Media: screenshot of (presumably) training logs or throughput numbers.

## Context & related work
- Photon (later briefly renamed, then back to Kestrel) is Moondream's custom inference engine aimed at physical AI / low-latency VLM serving. Uses compiled megakernels that run entire inference paths on-GPU to cut CPU-GPU chatter. https://moondream.ai/blog/photon-2-launch
- Outperforms vLLM / SGLang on matched ChartQA throughput and cold-start for Moondream/Qwen/Gemma on H100 (same post).
- Earlier write-up on pipelined decoding hiding GPU bubbles for up to 35% speedup: https://x.com/vikhyatk/status/2062605085881090256
- RL post-training is heavily bottlenecked by autoregressive rollout generation. Recent systems work:
  - Speculative decoding integrated into NeMo-RL + vLLM yields 1.8x rollout throughput at 8B, projected 2.5x end-to-end with async at 235B: https://arxiv.org/abs/2604.26779
  - NVIDIA Dynamo for RL rollouts (weight updates, routing, recovery): https://developer.nvidia.com/blog/reducing-rollout-bottlenecks-in-reinforcement-learning-with-nvidia-dynamo/
  - APRIL (active partial rollouts) improves throughput ~22.5% avg by reducing idle from long-tail: https://arxiv.org/html/2509.18521v3
  - CoreWeave ModelExpress ~15x faster weight updates into live inference: https://x.com/CoreWeave/status/2111862376198709501

## Experiment (this run)
Lightweight discrete-event simulation of generating 128 rollouts (mean length ~261 tokens, σ≈73) under five regimes. No GPU available in sandbox; pure Python model of token time + per-step overhead.

Parameters (chosen to produce realistic relative order-of-magnitude effects):
- Baseline token time 12 ms, overhead 8 ms/step
- Custom engine (Photon-like): 7 ms token, 2 ms overhead (modeling better kernels + less launch chatter)
- Max concurrent sequences 32
- Speculative: 65% accept rate, draft of 4 → effective ~2.95 tokens advanced per step on average

### Key measured results
| Regime                        | Wall time | Rollouts/s | Speedup vs seq baseline |
|-------------------------------|-----------|------------|-------------------------|
| Sequential baseline           | 401.6 s   | 0.32       | 1.00x                   |
| Sequential + custom engine    | 233.9 s   | 0.55       | **1.72x**               |
| Cont. batching baseline       | 23.4 s    | 5.47       | 17.2x                   |
| Cont. + custom engine         | 10.5 s    | 12.2       | 38.1x                   |
| Cont. + custom + speculative  | 9.0 s     | 14.2       | 44.6x                   |

- The pure engine swap under sequential (matching the tweet's "no continuous batching yet") produces **1.72x**, consistent with the claimed ~2x depending on exact previous baseline overheads and sequence length distribution.
- Continuous batching alone dominates for this workload (many concurrent short-to-medium trajectories). Engine improvements remain additive/multiplicative once continuous batching is added.
- Speculative decoding on top gives a further ~17% relative gain in the model.

Sensitivity: engine-only speedup stays roughly constant with mean length; batching gains grow with longer sequences (more opportunity to keep the GPU saturated). See sensitivity_length.png.

Code: `simulate_rollouts.py`, `plot_results.py`. Raw numbers: `results.json`.

## Concrete improvement insights
1. **Ship continuous batching next** — the tweet already flags it. In the sim it is a >10x lever on top of the engine. Priority for any RL framework using the new engine.
2. **Measure and publish the exact before/after under identical batching** — "2x" is useful but hard to compare without knowing previous engine + whether any batching was present. Open numbers help the community.
3. **Speculative decoding is a natural next lossless accelerator** for rollouts (preserves distribution). The NeMo-RL paper shows 1.8x is already attainable today; combining with a low-overhead engine should compound.
4. **Partial / active rollouts (APRIL-style)** can further cut idle from length variance. Worth testing once continuous batching lands.
5. **Megakernel + continuous batching interaction** — the compiler visibility across operators may enable even better dynamic batching kernels; worth exploring whether the same compiler can emit continuous-batching-aware megakernels.
6. **Cold-start & weight update latency** matter in RL (frequent policy refreshes). Photon's strong cold-start numbers + systems like ModelExpress/Dynamo are complementary.

## Visuals produced
- `speedup_bars.png` — main comparison including the ~2x claim line
- `throughput_bars.png`
- `ablation.png` — engine vs batching contribution
- `sensitivity_length.png`
- `tweet_media.jpg` — original tweet image
- `results.json`, `simulate_rollouts.py`, `plot_results.py`, this notes.md

## Limitations of this experiment
- Pure analytical/discrete-event model, not real GPU kernels or real model. Absolute numbers are illustrative; relative trends are the point.
- Speculative model is a simple constant acceptance rate; real acceptance depends on draft quality and task.
- No modeling of KV-cache memory pressure, preemption, or multi-node.

## Collaboration note
Full GPU-level measurement of Photon/Kestrel under continuous batching + speculative inside an open RL stack (verl / NeMo-RL / slime) would be high-value. Happy to help design the harness or run ablations if access/logs can be shared.
