# Daily Deep-Dive: OpenMotion (2026-11-30)

## Source Tweet
https://x.com/tuturetom/status/2122633802488897679  
Author: Tom Huang (@tuturetom)  
Summary: Announces the open-source release of OpenMotion — a full-stack Claude Motion & CapCut (剪映) alternative that reverse-engineers top product promo videos into editable HTML/GSAP projects with Motion.md specs, supporting 20+ agents, 300+ templates, and local MP4 export.

## What OpenMotion Is
OpenMotion is an agentic video studio that turns a reference video (or social link) into an editable HTML/CSS/JS composition using GSAP (or similar). Agents break the reference down into a **Motion.md** (shot order, timings, transitions, brand kit), rebuild the scenes, allow visual editing in Studio, and render to MP4 via headless Chromium + FFmpeg.  
- Repo: https://github.com/nexu-io/openmotion (Apache-2.0, ~17.6k stars as of late Nov 2026)  
- Core claim: “Code video with HTML.” Same project source is both the editable timeline and the render target.  
- Motion.md spec: https://github.com/nexu-io/openmotion/blob/main/docs/motion-md.md  
- Example: Stripe study Motion.md + HTML: https://github.com/nexu-io/openmotion/tree/main/examples/brand-studies/stripe  

## Experiment: Minimal HTML/GSAP Timeline Renderer
**Goal**: Prototype the core “code video with HTML + GSAP timeline, seek + capture frames” path that OpenMotion uses, without the full Studio/MCP stack.

**What was built**:
- Self-contained HTML + GSAP timeline (logo scale-in, subtitle fade, 3D card flip, progress bar) representing a product-reveal beat sequence.
- Timeline duration measured: **3.7 s**.
- Captured 6 key frames at progress 0.00, 0.18, 0.36, 0.55, 0.73, 1.00 using Chromium CDP screenshot via the browser runtime.
- Assembled a storyboard PNG and a short preview MP4 (ffmpeg, 1280×720).

**Results (measured)**:
- Frame capture via CDP: successful for static seeks on a paused GSAP timeline.
- Early frames ~3–36 KB (mostly background), later frames ~93 KB once elements are visible.
- Storyboard: 224 KB PNG.
- Preview MP4: ~63 KB (6 frames @ low fps for inspection).
- Full automated frame dump with puppeteer-core was blocked by incomplete npm install in the sandbox (node_modules incomplete), but the same approach works with system Chromium + CDP.

**Key insight**: The OpenMotion architecture (HTML composition + GSAP timeline + headless browser frame capture + FFmpeg mux) is lightweight enough that a minimal renderer can be implemented in <100 lines. The heavy lifting is the agent’s ability to emit correct Motion.md → HTML and the asset generation pipeline, not the renderer itself.

## Improvement Insights
1. **Deterministic seeking**: Always pause the timeline and set `.progress()` rather than relying on real-time playback for export. This matches OpenMotion’s export path and avoids timing jitter.  
2. **Asset isolation**: Vendor GSAP (or load from CDN only for prototypes). Relative script paths break under `setContent` / data-URLs — inline or use a local static server.  
3. **Frame budget**: At 30 fps a 15 s promo is 450 frames. CDP screenshot of 1920×1080 PNG is ~100–300 KB each → ~50–100 MB raw. Use JPEG or lower-res intermediate for speed, or capture via page.screenshot with quality.  
4. **Motion.md as the contract**: A thin parser that turns a markdown table of “time | element | animation” into a GSAP timeline would let agents emit pure Motion.md and have a deterministic renderer. This is the highest-leverage addition.  
5. **BYOK media**: The real product value is the agent + brand-kit + generated assets layer. The renderer is commodity once the HTML is correct.

## Sources
- Original tweet thread: https://x.com/tuturetom/status/2122633802488897679  
- GitHub repo: https://github.com/nexu-io/openmotion  
- Motion.md docs: https://github.com/nexu-io/openmotion/blob/main/docs/motion-md.md  
- Reverse-engineering README: https://github.com/nexu-io/openmotion/blob/main/README.REVERSE-ENGINEERING.md  
- Product-promo template (GSAP): https://github.com/nexu-io/openmotion/tree/main/template-library/product-promo  
- GSAP used in templates: vendored 3.14.2  

## Visuals produced
- media/storyboard.png — 6-frame contact sheet  
- media/prototype_preview.mp4 — short seek preview  
- media/om_frame_*.png — individual key frames  

All local paths under `/workspace/artifacts/2026-11-30-openmotion-prototype/`.
