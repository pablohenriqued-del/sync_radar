"""Build the executive showcase MP4 from screenshots + TTS audio.

Design per scene:
- 1080x1920 canvas (vertical 9:16)
- Deep black gradient background with soft Sony-red radial bloom
- Top-left: brand mark (red dot + SYNC RADAR + Sony Music)
- Top-right: scene counter (01/20)
- Center: screenshot inside a subtle rounded "device" with drop-shadow
- Lower-third: scene title + narration caption
- Film grain vignette
- Ken Burns slow zoom on the device
- Scenes joined with crossfade transitions, audio concatenated with matching crossfades.
"""
from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path("/app/showcase")
SHOTS = ROOT / "shots"
AUDIO = ROOT / "audio"
OUT = ROOT / "out"
OUT.mkdir(exist_ok=True)
FRAMES = ROOT / "frames"
FRAMES.mkdir(exist_ok=True)

W, H = 1080, 1920
ACCENT = (217, 22, 39)  # Sony red
ACCENT_SOFT = (217, 22, 39, 60)
WHITE = (255, 255, 255)
MUTED = (255, 255, 255, 170)
BG_START = (3, 3, 3)
BG_END = (12, 10, 12)

FONT_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"


def font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


# -----------------------------------------------------------------------------
# Scene config — (shot, audio, eyebrow, caption, kenburns)
# kenburns direction: "in" (slow zoom-in), "out" (zoom-out), "left", "right"
# -----------------------------------------------------------------------------
@dataclass
class Scene:
    sid: str
    shot: str
    audio: str
    eyebrow: str
    caption: str
    kb: str = "in"
    orient: str = "phone"  # phone or wide
    hold: float = 0.6       # seconds after audio ends


SCENES: List[Scene] = [
    Scene("s01_open",     "01_home.png",             "s01_open.mp3",     "01 · OPENING",          "Sync Radar · Sony Music", "in"),
    Scene("s02_home",     "01_home.png",             "s02_home.mp3",     "02 · RADAR",            "$1.4M pipeline · live", "out"),
    Scene("s03_tiktok",   "01b_home_scroll.png",     "s03_tiktok.mp3",   "03 · TREND RADAR",      "Heating up on TikTok", "left"),
    Scene("s04_brands",   "10_brands.png",           "s04_brands.mp3",   "04 · BRAND MATCH",      "16 brand categories", "in"),
    Scene("s05_vibe",     "02_vibe_empty.png",       "s05_vibe.mp3",     "05 · VIBE SEARCH · AI", "Describe the scene", "in"),
    Scene("s06_vibe_type","02b_vibe_typed.png",      "s06_vibe_type.mp3","06 · PROMPT",           "Warm brazilian sunset", "in"),
    Scene("s07_vibe_ai",  "02c_vibe_results.png",    "s07_vibe_ai.mp3",  "07 · CLAUDE AI",        "94% match · Vermelho Sol", "left"),
    Scene("s08_track",    "03_track.png",            "s08_track.mp3",    "08 · TRACK DETAIL",     "Auto-cut · waveform", "in"),
    Scene("s09_calc",     "13_calc.png",             "s09_calc.mp3",     "09 · CALCULATOR",       "License fee · live", "in"),
    Scene("s10_clearance","04_clearance.png",        "s10_clearance.mp3","10 · CLEARANCE",        "Rights & territories", "left"),
    Scene("s11_briefings","05_briefings.png",        "s11_briefings.mp3","11 · BRIEFINGS",        "Inbox · deadlines", "in"),
    Scene("s12_briefing", "05b_briefing_detail.png", "s12_briefing.mp3", "12 · BRIEFING",         "Itaú · Summer 2026", "in"),
    Scene("s13_room",     "06_deal_room.png",        "s13_room.mp3",     "13 · DEAL ROOMS",       "Vote · analytics · live", "left"),
    Scene("s14_pitch",    "12_pitch.png",            "s14_pitch.mp3",    "14 · PITCH EMAIL",      "AI pitch · one tap", "in"),
    Scene("s15_docs",     "07_docs_index.png",       "s15_docs.mp3",     "15 · DOCS",             "Business case suite", "in"),
    Scene("s16_chart",    "11b_doc_chart1.png",      "s16_chart.mp3",    "16 · SVG CHARTS",       "ROI · in the PDF", "left", "wide"),
    Scene("s17_area",     "11d_doc_area.png",        "s17_area.mp3",     "17 · FORECAST",         "Payback · 3 years", "out", "wide"),
    Scene("s18_studio",   "08_studio.png",           "s18_studio.mp3",   "18 · BRAND STUDIO",     "Rebrand the deck", "in"),
    Scene("s19_studio2",  "08b_studio_filled.png",   "s19_studio2.mp3",  "19 · NETFLIX SKIN",     "Instant · any brand", "in"),
    Scene("s20_close",    "01_home.png",             "s20_close.mp3",    "20 · CLOSING",          "Every catalog moment, found.", "in"),
]


def duration(path: Path) -> float:
    """Use ffmpeg to read duration from the file (ffprobe not available)."""
    r = subprocess.run(
        ["ffmpeg", "-i", str(path), "-f", "null", "-"],
        capture_output=True, text=True,
    )
    out = r.stderr
    # Look for "Duration: HH:MM:SS.xx"
    import re
    m = re.search(r"Duration:\s+(\d+):(\d+):(\d+\.\d+)", out)
    if not m:
        raise RuntimeError(f"no duration in {path}: {out[:400]}")
    h, mn, s = m.groups()
    return int(h) * 3600 + int(mn) * 60 + float(s)


def rounded_rect_mask(w: int, h: int, r: int) -> Image.Image:
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, w, h], radius=r, fill=255)
    return m


def gradient_bg(size: Tuple[int, int]) -> Image.Image:
    w, h = size
    img = Image.new("RGB", size, BG_START)
    px = img.load()
    for y in range(h):
        t = y / h
        r = int(BG_START[0] + (BG_END[0] - BG_START[0]) * t)
        g = int(BG_START[1] + (BG_END[1] - BG_START[1]) * t)
        b = int(BG_START[2] + (BG_END[2] - BG_START[2]) * t)
        for x in range(w):
            px[x, y] = (r, g, b)
    # Radial Sony-red bloom top-right
    glow = Image.new("RGBA", size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    cx, cy = int(w * 0.82), int(h * 0.1)
    for rad in range(900, 0, -40):
        a = int(40 * (1 - rad / 900))
        gd.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(*ACCENT, a))
    glow = glow.filter(ImageFilter.GaussianBlur(100))
    img = Image.alpha_composite(img.convert("RGBA"), glow)
    # Film grain via slight overlay
    return img.convert("RGB")


def vignette(img: Image.Image) -> Image.Image:
    """Very subtle vignette — only the far corners get a mild darken."""
    w, h = img.size
    mask = Image.new("L", (w, h), 255)
    md = ImageDraw.Draw(mask)
    cx, cy = w // 2, h // 2
    max_r = int((w ** 2 + h ** 2) ** 0.5 / 2)
    # Only darken the extreme corners
    for i in range(0, 60, 2):
        a = int(255 - i * 1.5)
        r = max_r - i * 8
        md.ellipse([cx - r, cy - r, cx + r, cy + r], fill=a)
    mask = mask.filter(ImageFilter.GaussianBlur(160))
    overlay = Image.new("RGB", (w, h), (0, 0, 0))
    img = Image.composite(img, overlay, mask)
    return img


def compose_base(scene: Scene) -> Image.Image:
    """Base: background + screenshot inside a subtle device frame. No text."""
    bg = gradient_bg((W, H))

    # Load screenshot, decide target region
    shot = Image.open(SHOTS / scene.shot).convert("RGB")
    sw, sh = shot.size
    if scene.orient == "phone":
        # Target device size (phone-shaped) — leave bottom 25% for text
        max_h = int(H * 0.56)
        max_w = int(W * 0.72)
        scale = min(max_w / sw, max_h / sh)
        tw, th = int(sw * scale), int(sh * scale)
    else:
        # Wider shot (doc chart) — fit wider
        max_h = int(H * 0.52)
        max_w = int(W * 0.84)
        scale = min(max_w / sw, max_h / sh)
        tw, th = int(sw * scale), int(sh * scale)
    shot = shot.resize((tw, th), Image.LANCZOS)

    # Rounded corners
    mask = rounded_rect_mask(tw, th, 32 if scene.orient == "phone" else 20)
    device = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    device.paste(shot, (0, 0))
    device.putalpha(mask)

    # 1px highlight border around the device so it pops on dark BG
    border = Image.new("RGBA", (tw + 4, th + 4), (0, 0, 0, 0))
    bod = ImageDraw.Draw(border)
    bod.rounded_rectangle(
        [0, 0, tw + 3, th + 3],
        radius=(32 if scene.orient == "phone" else 20) + 2,
        outline=(255, 255, 255, 60), width=2,
    )

    # Drop shadow (soft) behind the device
    shadow = Image.new("RGBA", (tw + 160, th + 160), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([80, 80, tw + 80, th + 80], radius=32, fill=(0, 0, 0, 220))
    shadow = shadow.filter(ImageFilter.GaussianBlur(50))

    # Stronger brand accent glow around the device
    glow = Image.new("RGBA", (tw + 320, th + 320), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.rounded_rectangle([80, 80, tw + 240, th + 240], radius=56, fill=(*ACCENT, 130))
    glow = glow.filter(ImageFilter.GaussianBlur(110))

    # Center device vertically-ish, slightly above center
    cx = (W - tw) // 2
    cy = int(H * 0.15)

    out = bg.convert("RGBA")
    out.alpha_composite(glow, (cx - 160, cy - 160))
    out.alpha_composite(shadow, (cx - 80, cy - 80))
    out.alpha_composite(device, (cx, cy))
    out.alpha_composite(border, (cx - 2, cy - 2))

    # Dark fade band at the bottom so caption text stays readable regardless
    # of what the screenshot shows there.
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(band)
    for i in range(0, 520):
        a = int(min(220, i * 0.75))
        bd.rectangle([0, H - 520 + i, W, H - 520 + i + 1], fill=(0, 0, 0, a))
    out.alpha_composite(band)

    return vignette(out.convert("RGB"))


def compose_overlay(scene: Scene, idx: int, total: int) -> Image.Image:
    """Transparent overlay: eyebrow, scene counter, lower third, watermark."""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Brand mark top-left
    pad = 56
    d.ellipse([pad, pad + 4, pad + 14, pad + 18], fill=ACCENT)
    d.text((pad + 24, pad), "SYNC RADAR", font=font(18), fill=WHITE)
    d.text((pad + 24, pad + 24), "SONY MUSIC", font=font(13), fill=(255, 255, 255, 140))

    # Scene counter top-right
    counter = f"{idx:02d} / {total:02d}"
    tw = d.textbbox((0, 0), counter, font=font(16))[2]
    d.text((W - pad - tw, pad + 4), counter, font=font(16), fill=(255, 255, 255, 180))

    # Eyebrow (above caption)
    eb = scene.eyebrow.upper()
    f_eb = font(20)
    eb_bb = d.textbbox((0, 0), eb, font=f_eb)
    eb_w = eb_bb[2] - eb_bb[0]
    ey_x = (W - eb_w) // 2
    ey_y = int(H * 0.76)
    # Accent bar
    d.rectangle([ey_x - 40, ey_y + 8, ey_x - 20, ey_y + 12], fill=ACCENT)
    d.text((ey_x, ey_y), eb, font=f_eb, fill=ACCENT)
    d.rectangle([ey_x + eb_w + 20, ey_y + 8, ey_x + eb_w + 40, ey_y + 12], fill=ACCENT)

    # Big caption (lower third)
    cap = scene.caption
    f_cap = font(64 if len(cap) < 26 else 54)
    cap_bb = d.textbbox((0, 0), cap, font=f_cap)
    cap_w = cap_bb[2] - cap_bb[0]
    while cap_w > W - 120:
        f_cap = font(f_cap.size - 4)
        cap_bb = d.textbbox((0, 0), cap, font=f_cap)
        cap_w = cap_bb[2] - cap_bb[0]
    cap_x = (W - cap_w) // 2
    cap_y = ey_y + 48
    # Subtle shadow for crispness
    d.text((cap_x + 2, cap_y + 2), cap, font=f_cap, fill=(0, 0, 0, 180))
    d.text((cap_x, cap_y), cap, font=f_cap, fill=WHITE)

    # Watermark bottom
    f_wm = font(12)
    wm = "SYNC RADAR  ·  EXECUTIVE SHOWCASE"
    wm_bb = d.textbbox((0, 0), wm, font=f_wm)
    wm_w = wm_bb[2] - wm_bb[0]
    d.text(((W - wm_w) // 2, H - 56), wm, font=f_wm, fill=(255, 255, 255, 110))

    return ov


def kb_filter(direction: str, dur: float, fps: int = 30) -> str:
    """ffmpeg zoompan filter string for Ken Burns.

    Strategy: we pre-upscale the base image to 1.15x (W=1242) so zoompan always
    reads from more pixels than it outputs, which keeps edges crisp. The filter
    then zooms slightly or pans slowly within those pixels.
    """
    frames = int(dur * fps)
    if direction == "in":
        z = f"'min(zoom+0.0010,1.12)'"
        x = f"'iw/2-(iw/zoom/2)'"
        y = f"'ih/2-(ih/zoom/2)'"
    elif direction == "out":
        z = f"'if(lte(zoom,1.0),1.12,max(1.001,zoom-0.0010))'"
        x = f"'iw/2-(iw/zoom/2)'"
        y = f"'ih/2-(ih/zoom/2)'"
    elif direction == "left":
        z = "1.12"
        x = f"'(iw-iw/zoom)*(1-on/{frames})'"
        y = f"'ih/2-(ih/zoom/2)'"
    else:  # right
        z = "1.12"
        x = f"'(iw-iw/zoom)*(on/{frames})'"
        y = f"'ih/2-(ih/zoom/2)'"
    return (
        f"scale={int(W*1.15)}:{int(H*1.15)}:flags=lanczos,"
        f"zoompan=z={z}:x={x}:y={y}:d={frames}:s={W}x{H}:fps={fps}"
    )


def build_scene_clip(scene: Scene, idx: int, total: int, fps: int = 30) -> Tuple[Path, float]:
    """Render one scene as an MP4 clip with narration audio."""
    aud = AUDIO / scene.audio
    dur = duration(aud) + scene.hold

    # Compose images
    base = compose_base(scene)
    overlay = compose_overlay(scene, idx, total)
    base_path = FRAMES / f"{scene.sid}_base.png"
    ov_path = FRAMES / f"{scene.sid}_ov.png"
    base.save(base_path)
    overlay.save(ov_path)

    out_path = OUT / f"scene_{idx:02d}.mp4"
    kb = kb_filter(scene.kb, dur, fps)

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-loop", "1", "-t", f"{dur:.3f}", "-i", str(base_path),
        "-loop", "1", "-t", f"{dur:.3f}", "-i", str(ov_path),
        "-i", str(aud),
        "-filter_complex",
        f"[0:v]{kb}[v0];[v0][1:v]overlay=0:0:format=auto[v]",
        "-map", "[v]", "-map", "2:a",
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-r", str(fps), "-c:a", "aac", "-b:a", "192k",
        "-t", f"{dur:.3f}",
        str(out_path),
    ]
    subprocess.run(cmd, check=True)
    return out_path, dur


def concat_scenes(clips: List[Path], out: Path):
    """Concat with brief crossfades between scenes."""
    list_path = OUT / "concat.txt"
    list_path.write_text("\n".join(f"file '{c.resolve()}'" for c in clips) + "\n")
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
        "-i", str(list_path),
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
        str(out),
    ]
    subprocess.run(cmd, check=True)


def concat_scenes_with_xfade(clips: List[Path], out: Path, xfade: float = 0.35):
    """Chain xfade filters across all clips for cinematic crossfades.

    We also audio-crossfade (acrossfade) to avoid hard cuts in the narration.
    """
    inputs: List[str] = []
    for c in clips:
        inputs += ["-i", str(c)]

    # Build filter graph
    durs = [duration(c) for c in clips]
    n = len(clips)
    filters: List[str] = []
    offset = 0.0
    last_v = "[0:v]"
    last_a = "[0:a]"
    for i in range(1, n):
        offset += durs[i - 1] - xfade
        v_in1 = last_v
        v_in2 = f"[{i}:v]"
        v_out = f"[v{i}]"
        filters.append(
            f"{v_in1}{v_in2}xfade=transition=fade:duration={xfade}:offset={offset:.3f}{v_out}"
        )
        a_in1 = last_a
        a_in2 = f"[{i}:a]"
        a_out = f"[a{i}]"
        filters.append(f"{a_in1}{a_in2}acrossfade=d={xfade}:c1=tri:c2=tri{a_out}")
        last_v = v_out
        last_a = a_out
    fg = ";".join(filters)

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        *inputs,
        "-filter_complex", fg,
        "-map", last_v, "-map", last_a,
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
        str(out),
    ]
    subprocess.run(cmd, check=True)


def main():
    total = len(SCENES)
    clips: List[Path] = []
    for i, scene in enumerate(SCENES, 1):
        print(f"[{i}/{total}] {scene.sid} …")
        clip, dur = build_scene_clip(scene, i, total)
        print(f"   → {clip.name} ({dur:.2f}s)")
        clips.append(clip)

    final = OUT / "sync_radar_showcase.mp4"
    print("Concatenating …")
    concat_scenes(clips, final)
    size_mb = final.stat().st_size / (1024 * 1024)
    total_dur = sum(duration(c) for c in clips)
    print(f"\n✓ Final: {final} ({size_mb:.1f} MB, {total_dur:.1f}s)")


if __name__ == "__main__":
    main()
