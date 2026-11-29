# Daily Experiment: OpenMotion MOTION.md Structured Rendering
**Date:** 2026-11-29  
**Source tweet:** https://x.com/tuturetom/status/2122633802488897679  
**Repo:** https://github.com/nexu-io/openmotion (Apache-2.0)

## One-sentence summary of the liked tweet
OpenMotion open-sources a full-stack CapCut/Claude Motion alternative that reverse-engineers 100+ top-company promo videos into 300+ editable templates + MOTION.md specs, enabling any agent to recreate high-fidelity motion videos without SOTA models.

## What is MOTION.md?
From the project docs (https://github.com/nexu-io/openmotion/blob/main/docs/motion-md.md):
- Structured Markdown that records shot order, timing, transitions, brand kit, narrative grammar, and review rules.
- Separates creative intent from implementation so agents can adapt content while preserving motion language.
- Complements DESIGN.md and Brand Kits.
- No automatic importer yet; agents read it as context.

OpenMotion builds on HyperFrames (https://github.com/heygen-com/hyperframes) for HTML→MP4 rendering via Chromium + FFmpeg.

## Experiment design
Full OpenMotion install requires Node 26.11.1, large npm ci, Chromium, and is too heavy for a single daily run.  
Instead we prototyped a **lightweight structured renderer** that interprets MOTION.md-style timing and brand tokens to produce deterministic frames.

### Method
1. Wrote `sample.MOTION.md` inspired by the portal/product-reveal pattern in the docs.
2. Implemented `motion_renderer.py` (Pillow + FFmpeg) that:
   - Parses phase timings (0–0.8s fade, 0.8–2.2s accent grow, etc.)
   - Applies ease-out-cubic
   - Uses brand colors (#0F172A, #38BDF8, #F8FAFC)
   - Generates 180 frames @ 30 fps (6 s, 1280×720)
   - Compiles to H.264 MP4
3. Extracted key frames and a storyboard.

### Results (local measurements)
| Metric              | Value          |
|---------------------|----------------|
| Frames              | 180            |
| Duration            | 6.0 s          |
| Resolution          | 1280×720       |
| Frame generation    | 39.56 s        |
| Output MP4 size     | 70.1 KB (CRF 18) |
| Deterministic?      | Yes (same timing → same frames) |

Source of numbers: `metrics.json` produced by the run above.

### Observations
- Structured timing + brand tokens make the output reproducible and easy for an agent to edit (change one phase duration or color).
- Freeform “make a product reveal” prompts usually produce inconsistent pacing and colors; the MOTION.md layer reduces that variance.
- Frame gen is CPU-bound in pure Python/Pillow (~0.22 s/frame). HyperFrames/Chromium path is faster for complex scenes once set up.
- Small file size because the scene is simple solid colors + text (no video assets).

## Improvement insights
1. **Add a lightweight MOTION.md parser + validator** that emits a JSON timeline agents can consume without full HTML. (Current docs note no automatic importer.)
2. **Hybrid render**: use this style of procedural frames for title cards / lower-thirds, fall back to HyperFrames for complex shots.  
   Source: HyperFrames motion craft docs (https://github.com/heygen-com/hyperframes).
3. **Agent evaluation harness**: feed the same brief to (a) freeform prompt and (b) MOTION.md + structured renderer; measure timing variance and brand-color fidelity.  
   The OpenMotion reverse-engineering claim (>95% fidelity) would benefit from published side-by-side metrics.
4. **Cache + incremental**: regenerate only changed phases instead of all frames when an agent edits one line of the MOTION.md.

## Visual artifacts (ready to attach)
- `storyboard.png` — 5 key frames with timestamps
- `frame_title_fade.png`, `frame_accent_grow.png`, `frame_subtitle_hold.png`, `frame_cta.png`
- `structured_reveal.mp4` — the rendered clip

## Files
- `sample.MOTION.md`
- `motion_renderer.py`
- `metrics.json`
- `structured_reveal.mp4`
- `storyboard.png` + individual frames

## Sources
- Original tweet thread: https://x.com/tuturetom/status/2122633802488897679
- OpenMotion repo: https://github.com/nexu-io/openmotion
- MOTION.md docs: https://github.com/nexu-io/openmotion/blob/main/docs/motion-md.md
- HyperFrames: https://github.com/heygen-com/hyperframes
- Architecture: https://github.com/nexu-io/openmotion/blob/main/docs/product/architecture.md
