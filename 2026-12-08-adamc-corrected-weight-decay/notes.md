# AdamC: Corrected Weight Decay for Stable Gradient Norms

**Date:** 2026-12-08  
**Source tweet:** https://x.com/aaron_defazio/status/2119508097693880627  
**Paper:** [Why Gradients Rapidly Increase Near the End of Training](https://arxiv.org/abs/2506.02285) (Defazio, 2025)

## Claim from tweet
Reflection's Beam (501B MoE) and Thinking Machines were trained with AdamC. It fixes late-stage gradient norm issues that appear with standard AdamW + cosine schedules on normalized layers.

## Key insight (from paper)
For layers immediately followed by normalization (LayerNorm/RMSNorm), gradients are orthogonal to weights. Weight decay induces an equilibrium where:

\[
\frac{\|g_t\|}{\|x_t\|} \approx \sqrt{\frac{2\lambda}{\gamma_t}}
\]

As the learning rate \(\gamma_t\) decays to 0 under a cosine schedule, the theoretical equilibrium gradient norm rises. In practice this produces the observed late-training gradient norm spike (often >2\times).

**AdamC fix:** Scale the weight decay coefficient by the schedule factor \(\gamma_t / \gamma_{\max}\):

\[
\lambda_t = \lambda \cdot \frac{\gamma_t}{\gamma_{\max}}
\]

This freezes the equilibrium ratio at a constant set by \(\gamma_{\max}\).

## Toy experiment
Implemented a NumPy simulation of a scale-invariant layer (gradient always orthogonal, \(\|g\| \propto 1/\|w\|\)) trained with AdamW-style updates under a cosine schedule.

- **AdamW:** late gradient norms elevated relative to peak-LR regime.
- **AdamC:** more stable gradient norms throughout the decay phase.

Results (T=2000 steps, lr_max=0.01, λ=0.1):

| Optimizer | Final grad norm | Mean late grad (last 200) | Final weight norm |
|-----------|-----------------|---------------------------|-------------------|
| AdamW     | 1.48            | 1.26                      | 1.87              |
| AdamC     | 1.22            | 1.22                      | 2.06              |

Full JSON: see `results.json`. Code: `adamc_toy.py`.

## Explainer Graphic (required for daily experiments)

**Process note (added 2026-12-08):** Future daily liked-tweet experiments must include at least one explainer graphic that covers:
1. Background / premise of the tweet
2. The core issue or mechanism being discussed
3. Key results or the proposed fix

### Intended graphic for this experiment
**Title:** AdamW Gradient Norm Spike — Weight Decay + Schedule Interaction

**Layout (three horizontal panels):**

**Top – Background**
- Cosine LR schedule curve decaying over time
- Weight decay arrow shrinking weights
- Caption: “Effective decay per step = η_t × λ”
- Short note: when the schedule lowers η it also weakens effective weight decay

**Middle – The Issue**
- Scale-invariant layer (weights vector + perpendicular gradient)
- Equation: ||g|| ∝ 1/||w||
- Equilibrium ratio: ||g|| / ||w|| ≈ √(2λ / η_t)
- Arrow showing: as η decays → ratio rises → gradient norms spike late in training

**Bottom – AdamC Fix + Results**
- Side-by-side trajectories: AdamW (rising late) vs AdamC (flat)
- Small results table: Final grad 1.48 → 1.22, Mean late 1.26 → 1.22
- Fix statement: “Scale λ by η_t / η_max so the equilibrium stays constant”

Style: clean flat scientific illustration, blue/orange accents, minimal text, readable at thumbnail size.

## Sources
- Defazio, A. (2025). Why Gradients Rapidly Increase Near the End of Training. arXiv:2506.02285. https://arxiv.org/abs/2506.02285
- Van Laarhoven, T. (2017). L2 Regularization versus Batch and Weight Normalization. arXiv:1706.05350.
- Loshchilov & Hutter (2019). Decoupled Weight Decay Regularization (AdamW). ICLR.
- Tweet confirmation of production use: https://x.com/aaron_defazio/status/2119508097693880627
- Implementation notes: https://fanpu.io/artifacts/adamc/

## Visual
Generated plot of expected gradient-norm trajectories under cosine schedule (AdamW rises late; AdamC stays flat).
