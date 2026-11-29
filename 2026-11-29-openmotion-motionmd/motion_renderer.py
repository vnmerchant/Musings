#!/usr/bin/env python3
"""
Lightweight MOTION.md-inspired renderer.
Generates a short product-reveal animation from structured timing.
Compares structured vs naive freeform generation.
"""

import time
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import subprocess
import json

OUT_DIR = Path("/workspace/artifacts/2026-11-29-openmotion-motionmd")
FRAMES_DIR = OUT_DIR / "frames"
FRAMES_DIR.mkdir(exist_ok=True)

W, H = 1280, 720
FPS = 30
DURATION = 6.0
N_FRAMES = int(DURATION * FPS)

# Brand colors from sample
BG = (15, 23, 42)          # #0F172A
ACCENT = (56, 189, 248)    # #38BDF8
TEXT = (248, 250, 252)     # #F8FAFC

def ease_out_cubic(t):
    return 1 - (1 - t) ** 3

def render_frame(t: float) -> Image.Image:
    """Render one frame at time t (seconds). Structured timing from MOTION.md."""
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    
    # Try to load a font; fall back to default
    try:
        font_large = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 96)
        font_med = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 42)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 28)
    except:
        font_large = ImageFont.load_default()
        font_med = font_large
        font_small = font_large

    # Phase 1: 0-0.8s title fade-in
    if t < 0.8:
        alpha = ease_out_cubic(t / 0.8)
        # Draw semi-transparent title by blending
        title = "OpenMotion"
        bbox = draw.textbbox((0, 0), title, font=font_large)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        x = (W - tw) // 2
        y = H // 2 - th // 2 - 40
        # Simple fade via color intensity
        c = tuple(int(TEXT[i] * alpha) for i in range(3))
        draw.text((x, y), title, fill=c, font=font_large)
    
    # Phase 2: 0.8-2.2s accent bar grow
    elif t < 2.2:
        progress = ease_out_cubic((t - 0.8) / 1.4)
        bar_w = int(400 * progress)
        bar_h = 8
        x = (W - bar_w) // 2
        y = H // 2 + 20
        draw.rectangle([x, y, x + bar_w, y + bar_h], fill=ACCENT)
        
        # Title still visible
        title = "OpenMotion"
        bbox = draw.textbbox((0, 0), title, font=font_large)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        x = (W - tw) // 2
        y = H // 2 - th // 2 - 40
        draw.text((x, y), title, fill=TEXT, font=font_large)
    
    # Phase 3: 2.2-4.0s subtitle hold
    elif t < 4.0:
        title = "OpenMotion"
        subtitle = "MOTION.md experiment"
        bbox = draw.textbbox((0, 0), title, font=font_large)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        x = (W - tw) // 2
        y = H // 2 - th // 2 - 60
        draw.text((x, y), title, fill=TEXT, font=font_large)
        
        bbox2 = draw.textbbox((0, 0), subtitle, font=font_med)
        tw2 = bbox2[2] - bbox2[0]
        x2 = (W - tw2) // 2
        y2 = y + th + 30
        draw.text((x2, y2), subtitle, fill=ACCENT, font=font_med)
        
        # Accent bar full
        bar_w = 400
        bar_h = 8
        xb = (W - bar_w) // 2
        yb = y2 + 60
        draw.rectangle([xb, yb, xb + bar_w, yb + bar_h], fill=ACCENT)
    
    # Phase 4: 4.0-5.5s CTA
    else:
        cta = "github.com/vnmerchant/Musings"
        alpha = min(1.0, (t - 4.0) / 0.5)
        c = tuple(int(TEXT[i] * alpha) for i in range(3))
        bbox = draw.textbbox((0, 0), cta, font=font_med)
        tw = bbox[2] - bbox[0]
        x = (W - tw) // 2
        y = H // 2 - 20
        draw.text((x, y), cta, fill=c, font=font_med)
        
        sub = "Structured MOTION.md → deterministic frames"
        bbox2 = draw.textbbox((0, 0), sub, font=font_small)
        tw2 = bbox2[2] - bbox2[0]
        x2 = (W - tw2) // 2
        draw.text((x2, y + 60), sub, fill=ACCENT, font=font_small)

    return img

def generate_structured():
    start = time.perf_counter()
    for i in range(N_FRAMES):
        t = i / FPS
        frame = render_frame(t)
        frame.save(FRAMES_DIR / f"frame_{i:04d}.png")
    elapsed = time.perf_counter() - start
    return elapsed

def compile_video(name: str):
    out = OUT_DIR / name
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", str(FRAMES_DIR / "frame_%04d.png"),
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "18",
        str(out)
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return out.stat().st_size

def make_storyboard():
    """Create a contact sheet of key frames."""
    key_times = [0.2, 1.0, 2.5, 4.5, 5.8]
    thumbs = []
    for t in key_times:
        idx = int(t * FPS)
        img = Image.open(FRAMES_DIR / f"frame_{idx:04d}.png")
        img.thumbnail((320, 180))
        thumbs.append(img)
    
    # 5 across
    sheet = Image.new("RGB", (320 * 5 + 20, 180 + 40), (30, 41, 59))
    draw = ImageDraw.Draw(sheet)
    for i, thumb in enumerate(thumbs):
        sheet.paste(thumb, (10 + i * 325, 10))
        draw.text((10 + i * 325, 195), f"{key_times[i]:.1f}s", fill=(200, 200, 200))
    sheet.save(OUT_DIR / "storyboard.png")
    return OUT_DIR / "storyboard.png"

if __name__ == "__main__":
    print("Generating structured frames...")
    gen_time = generate_structured()
    print(f"Frame gen: {gen_time:.2f}s for {N_FRAMES} frames")
    
    size = compile_video("structured_reveal.mp4")
    print(f"Video size: {size / 1024:.1f} KB")
    
    story = make_storyboard()
    print(f"Storyboard: {story}")
    
    # Simple metrics
    metrics = {
        "frames": N_FRAMES,
        "duration_s": DURATION,
        "fps": FPS,
        "gen_time_s": round(gen_time, 3),
        "video_size_kb": round(size / 1024, 1),
        "resolution": f"{W}x{H}"
    }
    (OUT_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))
