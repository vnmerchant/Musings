# Functions are Vectors — Daily Experiment

**Source tweet:** https://x.com/alec_helbling/status/1989333310963699946  
**Blog:** https://thenumb.at/Functions-are-Vectors/ by Max Slater (July 29, 2023)

## Claim
Conceptualizing functions as infinite-dimensional vectors lets us apply the tools of linear algebra (inner products, projections, bases, linear operators) to problems in image/geometry processing, curve fitting, and machine learning.

## Pool & Selection
- Likes pool: private GitHub repo `vnmerchant/grok-automation-data` (liked/liked_ids_part_*.json), 397 IDs from Twitter archive 2026-11-20.
- Day-of-year 351 (Asia/Kolkata, 2026-12-17), start index = (351 * 7) % 397 = 75.
- Selected ID: 1989333310963699946 (first non-overlapping technical angle after skips).
- Avoided recent Musings topics: openmotion, elf-chili, em-chili, free-transformer, grokking-complexity, photon-rl, prise-efficiency, dep-context-refactor, tmux-llm-sessions, bm25-ranking, virtual-width-networks, bpf-gpu-kernel-loop, adamc-corrected-weight-decay, agent-log-event-sourcing, aic-adaptive-compression, hunch-embedding-distill, postgres-index-usage, and others.

## Experiment
Discretized toy of L²[0, 2π] function space:

- Grid: N=512 points, Δx ≈ 0.01227
- f(x) = sin(x) + 0.3 sin(3x) + 0.1 cos(5x)
- g(x) = cos(2x)

### Results (all computed in experiment.py)
- ⟨f, g⟩ ≈ -4.36e-17 (near-orthogonal, as expected for distinct Fourier modes)
- ||f|| ≈ 1.859
- ||g|| ≈ 1.772
- Projection of f onto g: coefficient ≈ 0, residual norm = ||f|| (full residual)
- Projection onto Fourier basis {1, sin(k), cos(k)} for k=1..5:
  - Residual norm ≈ 1.16e-15 (machine precision)
  - Recovered coefficients exactly match the analytic components: coeff_sin1=1, coeff_sin3=0.3, coeff_cos5=0.1 (others ~0)

This demonstrates that the finite-dimensional discrete vector space approximates the continuous function space well enough for exact recovery of band-limited signals via least-squares projection (discrete analog of the L² inner product ⟨f,g⟩ = ∫ f g dx).

## Insights
- Function spaces are vector spaces under pointwise addition and scalar multiplication; the standard basis becomes Dirac deltas in the continuous limit.
- Inner products turn into integrals; discrete sums with Δx recover them.
- Orthogonal bases (Fourier) make projections trivial and exact for signals in the span.
- Practical payoff: image processing (functions on grids), geometry (surface functions), ML (kernel methods, functional gradient descent) all rely on this view.
- Caveat from functional analysis: infinite-dimensional spaces lose some finite-dim guarantees (e.g., closed bounded sets need not be compact).

## Visual
![Fourier projection](fourier_projection.png)

## Sources
- Blog post: https://thenumb.at/Functions-are-Vectors/
- Tweet: https://x.com/alec_helbling/status/1989333310963699946
- Background: functional analysis / Hilbert spaces (L² spaces)

## Ready-to-post thread draft (Unicode math only)
Functions are vectors.

Viewing f:ℝ→ℝ as an infinite-dimensional vector lets us port linear algebra tools — inner products, projections, bases — into function space.

Discrete toy on L²[0,2π]:
N=512 grid, Δx≈0.0123
f = sin + 0.3 sin(3·) + 0.1 cos(5·)
⟨f, cos(2·)⟩ ≈ 0 (orthogonal modes)
Fourier ≤5 projection residual ≈ 10⁻¹⁵ — exact recovery of the coefficients.

The same idea powers Fourier analysis, kernel methods, and geometry processing.

Full notes + code: [link]

Source: https://thenumb.at/Functions-are-Vectors/ (via https://x.com/alec_helbling/status/1989333310963699946)
