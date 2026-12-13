#!/usr/bin/env python3
"""
Step 1 Helper — Reference TVC Decomposer & Transition Frame Zoomer.
Probes any reference video, renders a uniform storyboard contact sheet, and optionally
zooms +-N frames around detected/specified hard-cut transition timestamps.
"""
import argparse
import json
import os
import re
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont

DEFAULT_FONT = r"C:\Windows\Fonts\NotoSansSC-VF.ttf"


def load_font(size: int):
    try:
        return ImageFont.truetype(DEFAULT_FONT, size)
    except Exception:
        return ImageFont.load_default()


def ffprobe_video(path: str) -> dict:
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", path
    ]).decode("utf-8")
    info = json.loads(raw)
    vs = next(s for s in info["streams"] if s["codec_type"] == "video")
    num, den = map(int, vs["r_frame_rate"].split("/"))
    return {
        "width": int(vs["width"]),
        "height": int(vs["height"]),
        "fps": num / max(den, 1),
        "r_frame_rate": vs["r_frame_rate"],
        "duration": float(info["format"]["duration"]),
        "has_audio": any(s["codec_type"] == "audio" for s in info["streams"]),
    }


def detect_scene_cuts(path: str, threshold: float = 0.28) -> list:
    cmd = ["ffmpeg", "-i", path, "-filter:v", f"select='gt(scene,{threshold})',showinfo", "-f", "null", "NUL" if os.name == "nt" else "/dev/null"]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    times = []
    for line in proc.stderr.splitlines():
        m = re.search(r"pts_time:([0-9.]+)", line)
        if m:
            t = float(m.group(1))
            if not times or t - times[-1] >= 0.25:
                times.append(round(t, 3))
    return times


def extract_frame(video_path: str, t_sec: float, tmp_dir: str, tag: str) -> Image.Image:
    out_p = os.path.join(tmp_dir, f"{tag}.jpg")
    subprocess.run(
        ["ffmpeg", "-y", "-ss", f"{max(0.0, t_sec):.3f}", "-i", video_path, "-frames:v", "1", "-q:v", "2", out_p, "-loglevel", "error"],
        check=True,
    )
    return Image.open(out_p).convert("RGB")


def build_storyboard(video_path: str, out_jpg: str, count: int = 24, cols: int = 6):
    meta = ffprobe_video(video_path)
    dur = meta["duration"]
    rows = (count + cols - 1) // cols
    tw = 270
    th = int(round(tw * meta["height"] / max(meta["width"], 1)))
    pad = 10
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * pad, 56 + rows * th + (rows + 1) * pad), (10, 14, 18))
    dr = ImageDraw.Draw(sheet)
    f_hdr, f_ts = load_font(26), load_font(18)
    dr.text(
        (pad, 14),
        f"Storyboard ({os.path.basename(video_path)}) | {meta['width']}x{meta['height']} @ {meta['fps']:.2f}fps | {dur:.2f}s",
        font=f_hdr,
        fill=(235, 248, 255),
    )
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(count):
            t = dur * (i + 0.35) / count
            im = extract_frame(video_path, t, tmp, f"sb_{i}").resize((tw, th), Image.Resampling.LANCZOS)
            r, c = divmod(i, cols)
            x, y = pad + c * (tw + pad), 56 + pad + r * (th + pad)
            sheet.paste(im, (x, y))
            dr.rectangle([x, y, x + 118, y + 26], fill=(0, 0, 0))
            dr.text((x + 6, y + 3), f"#{i+1:02d} {t:.2f}s", font=f_ts, fill=(250, 232, 165))
    os.makedirs(os.path.dirname(os.path.abspath(out_jpg)), exist_ok=True)
    sheet.save(out_jpg, quality=93)
    print(f"Saved storyboard ({count} frames): {out_jpg}")
    return meta


def build_transition_zoom(video_path: str, out_jpg: str, cut_times: list, radius: int = 3):
    meta = ffprobe_video(video_path)
    dt = 1.0 / meta["fps"]
    cols = radius * 2 + 1
    tw = 210
    th = int(round(tw * meta["height"] / max(meta["width"], 1)))
    pad = 8
    rows = len(cut_times)
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * pad, 54 + rows * (th + 30) + pad), (10, 14, 18))
    dr = ImageDraw.Draw(sheet)
    f_hdr, f_ts = load_font(24), load_font(16)
    dr.text((pad, 14), f"Transition +- {radius} Frame Forensic Zoom (dt={dt*1000:.1f}ms)", font=f_hdr, fill=(235, 248, 255))
    with tempfile.TemporaryDirectory() as tmp:
        for r, tc in enumerate(cut_times):
            y0 = 54 + r * (th + 30)
            dr.text((pad, y0 + 2), f"Cut #{r+1} @ {tc:.3f}s", font=f_ts, fill=(165, 240, 250))
            for k, off in enumerate(range(-radius, radius + 1)):
                t = max(0.0, min(meta["duration"] - dt, tc + off * dt))
                im = extract_frame(video_path, t, tmp, f"tr_{r}_{k}").resize((tw, th), Image.Resampling.LANCZOS)
                x = pad + k * (tw + pad)
                y = y0 + 24
                sheet.paste(im, (x, y))
                lbl = f"{off:+d}f ({t:.2f}s)"
                dr.rectangle([x, y, x + 112, y + 22], fill=(0, 0, 0))
                dr.text((x + 4, y + 2), lbl, font=f_ts, fill=(255, 220, 120) if off == 0 else (220, 235, 240))
    os.makedirs(os.path.dirname(os.path.abspath(out_jpg)), exist_ok=True)
    sheet.save(out_jpg, quality=93)
    print(f"Saved transition zoom ({len(cut_times)} cuts): {out_jpg}")


def main():
    ap = argparse.ArgumentParser(description="Decompose reference TVC into storyboard and transition zoom sheets.")
    ap.add_argument("--input", required=True, help="Path to reference video MP4")
    ap.add_argument("--out-dir", required=True, help="Output directory for breakdown images")
    ap.add_argument("--frames", type=int, default=24, help="Number of storyboard frames (default 24; use 12 for clip QA)")
    ap.add_argument("--cols", type=int, default=6, help="Grid columns (default 6)")
    ap.add_argument("--cuts", default="", help="Optional comma-separated cut timestamps in seconds; if omitted, auto-detects")
    ap.add_argument("--max-cuts", type=int, default=8, help="Max auto-detected cuts to zoom (default 8)")
    ap.add_argument("--no-transitions", action="store_true", help="Skip transition zoom sheet (e.g. for 12-frame clip QA)")
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    meta = build_storyboard(args.input, os.path.join(args.out_dir, "01_storyboard_overview.jpg"), args.frames, args.cols)
    print("Probe metadata:", json.dumps(meta, ensure_ascii=False))

    if not args.no_transitions:
        if args.cuts.strip():
            cuts = [float(x.strip()) for x in args.cuts.split(",") if x.strip()]
        else:
            cuts = detect_scene_cuts(args.input)[: args.max_cuts]
        print("Detected/Selected cuts (s):", cuts)
        if cuts:
            build_transition_zoom(args.input, os.path.join(args.out_dir, "02_transition_zoom.jpg"), cuts)


if __name__ == "__main__":
    main()
