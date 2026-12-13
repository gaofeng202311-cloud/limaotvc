#!/usr/bin/env python3
"""
Stage 3.5 & 4 Helper — Hard Pre-Audit, AAC 0.00ms Sync Finalizer & Non-Overwriting Partial Splicer.

Subcommands:
  precheck : Enforce >=23.5fps, dur >= slot+0.12s, and max_identical_run <= 1 on every clip.
  finalize : Compensate Remotion's ~+42.67ms AAC delay via lossless -c:v copy + 1st-gen AAC from
             pristine master audio (+faststart), run full decode integrity, loudness & in-MP4 freeze scan.
  splice   : Concat frame-exact partial render segments + 1st-gen AAC 0.00ms mux without overwriting old MP4.
"""
import argparse
import json
import os
import shutil
import subprocess
import tempfile
import cv2
import numpy as np

SR = 48000


def decode_mono_pcm(path: str, sr: int = SR) -> np.ndarray:
    out = subprocess.check_output(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"])
    return np.frombuffer(out, dtype=np.float32)


def measure_xcorr_delay_ms(ref_pcm: np.ndarray, test_pcm: np.ndarray, sr: int = SR) -> float:
    n = min(len(ref_pcm), len(test_pcm), sr * 22)
    a = ref_pcm[:n].astype(np.float64); a -= a.mean()
    b = test_pcm[:n].astype(np.float64); b -= b.mean()
    ml = int(sr * 0.12)
    fl = 1 << (n + ml * 2).bit_length()
    cc = np.fft.irfft(np.fft.rfft(b, fl) * np.conj(np.fft.rfft(a, fl)), fl)
    lags = np.concatenate([np.arange(-ml, 0), np.arange(0, ml + 1)])
    vals = np.concatenate([cc[-ml:], cc[: ml + 1]])
    return float((lags[int(np.argmax(vals))] / sr) * 1000.0)


def scan_freeze(mp4_path: str, f_start: int = 0, f_end: int = -1, diff_thresh: float = 0.08) -> tuple:
    cap = cv2.VideoCapture(mp4_path)
    if f_start > 0:
        cap.set(cv2.CAP_PROP_POS_FRAMES, f_start)
    prev, run, max_run, n = None, 0, 0, 0
    while True:
        if f_end > 0 and (f_start + n) >= f_end:
            break
        ok, fr = cap.read()
        if not ok:
            break
        n += 1
        sm = cv2.resize(fr, (180, 320))
        if prev is not None:
            if float(np.mean(np.abs(sm.astype(np.float32) - prev.astype(np.float32)))) < diff_thresh:
                run += 1
                max_run = max(max_run, run)
            else:
                run = 0
        prev = sm
    cap.release()
    return n, max_run


def probe_video(path: str) -> dict:
    info = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", path
    ]).decode("utf-8"))
    vs = next(s for s in info["streams"] if s["codec_type"] == "video")
    aus = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    num, den = map(int, vs["avg_frame_rate"].split("/"))
    return {
        "width": int(vs["width"]), "height": int(vs["height"]),
        "r_fps": vs["r_frame_rate"], "avg_fps": num / max(den, 1),
        "nb_frames": int(vs.get("nb_frames", 0)), "duration": float(info["format"]["duration"]),
        "audio_sr": aus["sample_rate"] if aus else None,
        "audio_br_k": int(aus.get("bit_rate", 0)) // 1000 if aus else 0,
    }


def cmd_precheck(args):
    with open(args.slots_json, "r", encoding="utf-8") as f:
        slots = json.load(f)
    for fname, slot_s in slots.items():
        p = os.path.join(args.videos_dir, fname)
        assert os.path.exists(p), f"Missing clip: {p}"
        m = probe_video(p)
        nf, mrun = scan_freeze(p)
        margin = m["duration"] - float(slot_s)
        print(f"  {fname:26s} | {m['width']}x{m['height']} | fps={m['avg_fps']:5.2f} | dur={m['duration']:5.2f}s (margin={margin:+.2f}s) | max_stuck={mrun}")
        assert m["avg_fps"] >= 23.5, f"LOW FPS JUDDER in {fname}: {m['avg_fps']:.2f}fps"
        assert margin >= 0.12, f"FREEZE RISK in {fname}: margin={margin:+.2f}s < +0.12s"
        assert mrun <= 1, f"STUCK FRAMES in {fname}: max_stuck={mrun}"
    print("PRECHECK_ALL_PASSED")


def verify_delivered_mp4(mp4_path: str, master_audio: str, freeze_ranges: list):
    ref_pcm = decode_mono_pcm(master_audio)
    delay_ms = measure_xcorr_delay_ms(ref_pcm, decode_mono_pcm(mp4_path))
    subprocess.check_call(["ffmpeg", "-v", "error", "-i", mp4_path, "-f", "null", "NUL" if os.name == "nt" else "/dev/null"])
    vd = subprocess.run(["ffmpeg", "-i", mp4_path, "-af", "volumedetect", "-f", "null", "NUL" if os.name == "nt" else "/dev/null"], capture_output=True, text=True)
    mean_v = next((l.split("mean_volume:")[1].strip() for l in vd.stderr.splitlines() if "mean_volume:" in l), "N/A")
    max_v = next((l.split("max_volume:")[1].strip() for l in vd.stderr.splitlines() if "max_volume:" in l), "N/A")
    m = probe_video(mp4_path)
    for rng in freeze_ranges:
        a, b = [int(v) for v in rng.split("-")]
        _, mrun = scan_freeze(mp4_path, a, b)
        print(f"  Freeze scan f={a}..{b}: max_identical_run={mrun} (normal <= 4)")
        assert mrun <= 4, f"Freeze detected in f={a}..{b}: max_run={mrun}"
    size_mb = os.path.getsize(mp4_path) / (1024 * 1024)
    print(f"FINAL MP4: {mp4_path} ({size_mb:.2f} MB) | {m['width']}x{m['height']} @ {m['r_fps']} ({m['nb_frames']}f, {m['duration']:.3f}s)")
    print(f"Audio: {m['audio_sr']}Hz {m['audio_br_k']}kbps | Loudness: mean={mean_v} max={max_v} | Sync: {delay_ms:+.2f}ms | Decode: 0 errors")
    assert abs(delay_ms) <= 2.5, f"AAC sync residual too high: {delay_ms:+.2f}ms"
    print("FINAL_VERIFY_ALL_PASSED")


def cmd_finalize(args):
    ref_pcm = decode_mono_pcm(args.master_audio)
    raw_d = measure_xcorr_delay_ms(ref_pcm, decode_mono_pcm(args.raw_mp4))
    print(f"[RAW] xcorr audio delay vs master: {raw_d:+.2f} ms")
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        c1 = os.path.join(tmp, "c1.mp4")
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error", "-i", args.raw_mp4, "-i", args.master_audio,
            "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-shortest", "-movflags", "+faststart", c1
        ])
        d1 = measure_xcorr_delay_ms(ref_pcm, decode_mono_pcm(c1))
        print(f"[PASS 1 Direct 1st-gen AAC] xcorr delay: {d1:+.2f} ms")
        if abs(d1) > 2.5:
            af = f"atrim=start={d1/1000.0:.6f},asetpts=PTS-STARTPTS" if d1 > 0 else f"adelay={abs(d1):.2f}|{abs(d1):.2f}"
            subprocess.check_call([
                "ffmpeg", "-y", "-v", "error", "-i", args.raw_mp4, "-i", args.master_audio,
                "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-af", af, "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-shortest", "-movflags", "+faststart", args.out
            ])
        else:
            shutil.copy2(c1, args.out)
    ranges = [x.strip() for x in args.freeze_ranges.split(",") if x.strip()]
    verify_delivered_mp4(args.out, args.master_audio, ranges)
    if args.delete_raw and os.path.abspath(args.raw_mp4) != os.path.abspath(args.out):
        os.remove(args.raw_mp4)


def cmd_splice(args):
    segs = args.segments
    assert len(segs) >= 2
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for s in segs:
        cmd += ["-i", s]
    cmd += ["-i", args.master_audio]
    a_idx = len(segs)
    v_in = "".join(f"[{i}:v]" for i in range(len(segs)))
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    subprocess.check_call(cmd + [
        "-filter_complex", f"{v_in}concat=n={len(segs)}:v=1:a=0,format=yuv420p[vout]",
        "-map", "[vout]", "-map", f"{a_idx}:a:0",
        "-r", str(args.fps), "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", args.out
    ])
    ranges = [x.strip() for x in args.freeze_ranges.split(",") if x.strip()]
    verify_delivered_mp4(args.out, args.master_audio, ranges)


def main():
    ap = argparse.ArgumentParser(description="Stage 3.5/4 pre-audit, AAC 0.00ms finalizer & partial splicer.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("precheck", help="Hard FPS/margin/freeze audit on trimmed clips")
    p.add_argument("--videos-dir", required=True)
    p.add_argument("--slots-json", required=True, help="JSON mapping filename -> timeline slot seconds")

    f = sub.add_parser("finalize", help="Lossless video copy + 0.00ms 1st-gen AAC sync & full verification")
    f.add_argument("--raw-mp4", required=True)
    f.add_argument("--master-audio", required=True)
    f.add_argument("--out", required=True)
    f.add_argument("--freeze-ranges", default="", help="Optional comma-separated frame ranges e.g. '790-960,960-1125'")
    f.add_argument("--delete-raw", action="store_true")

    s = sub.add_parser("splice", help="Frame-exact concat of partial segments + 0.00ms 1st-gen AAC mux")
    s.add_argument("--segments", nargs="+", required=True)
    s.add_argument("--master-audio", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--fps", type=int, default=50)
    s.add_argument("--freeze-ranges", default="")

    args = ap.parse_args()
    if args.cmd == "precheck":
        cmd_precheck(args)
    elif args.cmd == "finalize":
        cmd_finalize(args)
    else:
        cmd_splice(args)


if __name__ == "__main__":
    main()
