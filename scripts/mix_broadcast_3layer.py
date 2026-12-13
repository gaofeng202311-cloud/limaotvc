#!/usr/bin/env python3
"""
Step 3 Helper — Pluggable 3-Layer Broadcast Audio Engine & BGM Phrase Analyzer.

Subcommands:
  analyze-bgm : Print low-band pulse onsets & tail RMS decay of any candidate BGM track.
  mix         : Build broadcast-grade 3-layer master from a JSON manifest:
                - Pluggable VO (edge-tts OR user-supplied local .wav/.mp3 files) + hard zero-overlap gap check
                - BGM with optional seamless natural-tail acrossfade + sidechain ducking under VO
                - Audited pure physical SFX list -> alimiter + loudnorm (I=-14.5, TP=-1.2)
"""
import argparse
import asyncio
import json
import os
import subprocess
import tempfile
import numpy as np


def cmd_analyze_bgm(args):
    sr = 48000
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", args.bgm, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"])
    x = np.frombuffer(raw, dtype=np.float32)
    dur = len(x) / sr
    print(f"Track: {args.bgm} | duration={dur:.2f}s")

    n = len(x)
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    low = np.fft.irfft(np.fft.rfft(x) * ((freqs >= 38) & (freqs <= 145)), n)
    hop, win = sr // 100, sr // 20
    csum = np.concatenate([[0.0], np.cumsum(low * low)])
    rms = np.sqrt(np.maximum(0.0, (csum[win:] - csum[:-win]) / win))[::hop]
    flux = np.maximum(0.0, rms[4:] - rms[:-4])

    lo_i, hi_i = int(args.scan_start * 100), min(len(flux), int(args.scan_end * 100))
    thr = np.percentile(flux[lo_i:hi_i], 92)
    peaks, i = [], lo_i
    while i < hi_i:
        if flux[i] > thr:
            j = i + int(np.argmax(flux[i : min(hi_i, i + 35)]))
            peaks.append(j * 0.01)
            i = j + 45
        else:
            i += 1
    print(f"Detected low-band pulse onsets ({args.scan_start}s..{args.scan_end}s):")
    for k, t in enumerate(peaks[:24]):
        dt = t - peaks[k - 1] if k > 0 else 0.0
        print(f"  #{k+1:2d}: {t:6.2f}s (dt={dt:4.2f}s)")

    print("Tail energy profile (last 24s):")
    t0 = max(0, int(dur) - 24)
    for s in range(t0, int(dur), 2):
        r = float(np.sqrt(np.mean(x[s * sr : min(len(x), (s + 2) * sr)] ** 2)))
        print(f"  {s:3d}s | {r:.4f} | {'#' * int(min(36, r * 150))}")


async def prepare_vo_lines(vo_cfg: list, tmpdir: str, total_s: float, min_gap_s: float):
    import edge_tts

    prepared = []
    for idx, item in enumerate(vo_cfg):
        tag = item.get("id", f"v{idx+1}")
        start_s = float(item["start_s"])
        raw_p = item.get("file")
        if not raw_p:
            raw_p = os.path.join(tmpdir, f"{tag}_raw.mp3")
            comm = edge_tts.Communicate(
                item["text"],
                voice=item.get("voice", "zh-CN-XiaoxiaoNeural"),
                rate=item.get("rate", "-2%"),
                pitch=item.get("pitch", "-6Hz"),
            )
            await comm.save(raw_p)
        eq_p = os.path.join(tmpdir, f"{tag}_eq.wav")
        subprocess.run([
            "ffmpeg", "-y", "-i", raw_p,
            "-af", (
                "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-42dB,"
                "areverse,silenceremove=start_periods=1:start_silence=0.05:start_threshold=-42dB,areverse,"
                "highpass=f=90,equalizer=f=175:t=q:w=1.2:g=2.8,equalizer=f=5200:t=q:w=1.4:g=2.0,"
                "acompressor=threshold=-18dB:ratio=2.4:attack=8:release=110,volume=1.16"
            ),
            "-ar", "48000", "-ac", "2", eq_p, "-loglevel", "error"
        ], check=True)
        dur = float(subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", eq_p], text=True
        ).strip())
        if prepared:
            gap = start_s - (prepared[-1][1] + prepared[-1][2])
            print(f"  VO {tag} @ {start_s:5.2f}s -> {start_s+dur:5.2f}s ({dur:.2f}s, gap={gap:+.2f}s)")
            assert gap >= min_gap_s, f"VO overlap/tight gap on {tag}: {gap:.2f}s < {min_gap_s:.2f}s"
        else:
            print(f"  VO {tag} @ {start_s:5.2f}s -> {start_s+dur:5.2f}s ({dur:.2f}s)")
        assert start_s + dur <= total_s - 0.15, f"VO {tag} overflows total duration {total_s:.2f}s"
        prepared.append((tag, start_s, dur, eq_p))
    return prepared


def cmd_mix(args):
    with open(args.manifest, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    total_s = float(cfg["total_duration_s"])
    min_gap = float(cfg.get("min_vo_gap_s", 0.30))

    with tempfile.TemporaryDirectory() as tmp:
        vo_items = asyncio.run(prepare_vo_lines(cfg.get("vo", []), tmp, total_s, min_gap))
        vo_bus = os.path.join(tmp, "vo_bus.wav")
        vcmd = ["ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo:d={total_s:.3f}"]
        vfc, vlbl = [], ["[0:a]"]
        for k, (_, st, _, p) in enumerate(vo_items, 1):
            vcmd += ["-i", p]
            ms = int(round(st * 1000))
            vfc.append(f"[{k}:a]adelay={ms}|{ms}[v{k}]")
            vlbl.append(f"[v{k}]")
        vfc.append(f"{''.join(vlbl)}amix=inputs={len(vlbl)}:duration=first:normalize=0[vout]")
        subprocess.run(vcmd + ["-filter_complex", ";".join(vfc), "-map", "[vout]", "-ar", "48000", vo_bus, "-loglevel", "error"], check=True)

        bgm = cfg["bgm"]
        cmd = ["ffmpeg", "-y", "-i", bgm["file"], "-i", vo_bus]
        fc_parts = []
        if bgm.get("tail_start_s") is not None:
            cf = float(bgm.get("tail_crossfade_s", 1.30))
            tdur = float(bgm.get("tail_duration_s", 3.70))
            mdur = total_s - tdur + cf
            fc_parts.append(
                f"[0:a]asplit=2[bm0][bt0];"
                f"[bm0]atrim=start={bgm['start_s']:.3f}:duration={mdur:.3f},asetpts=PTS-STARTPTS[bm];"
                f"[bt0]atrim=start={bgm['tail_start_s']:.3f}:duration={tdur:.3f},asetpts=PTS-STARTPTS[bt];"
                f"[bm][bt]acrossfade=d={cf:.2f}:c1=tri:c2=tri,atrim=start=0:duration={total_s:.3f},asetpts=PTS-STARTPTS,"
                f"volume={bgm.get('volume', 0.80)},afade=t=in:st=0:d=0.35,afade=t=out:st={total_s-1.40:.2f}:d=1.40[bgm_raw]"
            )
        else:
            fc_parts.append(
                f"[0:a]atrim=start={bgm['start_s']:.3f}:duration={total_s:.3f},asetpts=PTS-STARTPTS,"
                f"volume={bgm.get('volume', 0.80)},afade=t=in:st=0:d=0.35,afade=t=out:st={total_s-1.40:.2f}:d=1.40[bgm_raw]"
            )

        fc_parts.append("[1:a]asplit=2[vo_sc][vo_mix]")
        fc_parts.append("[bgm_raw][vo_sc]sidechaincompress=threshold=0.03:ratio=2.6:attack=30:release=280:makeup=1.0[bgm_duck]")
        mix_inputs = ["[bgm_duck]", "[vo_mix]"]

        for idx, sfx in enumerate(cfg.get("sfx", []), start=2):
            cmd += ["-i", sfx["file"]]
            ms = int(round(float(sfx["at_s"]) * 1000))
            dur = float(sfx["dur_s"])
            fo = min(0.35, dur * 0.25)
            fc_parts.append(
                f"[{idx}:a]atrim=start={float(sfx.get('trim_s', 0)):.3f}:duration={dur:.3f},asetpts=PTS-STARTPTS,"
                f"highpass=f={int(sfx.get('hp_hz', 150))},volume={float(sfx.get('volume', 0.48))},"
                f"afade=t=in:st=0:d=0.06,afade=t=out:st={max(0.0, dur-fo):.3f}:d={fo:.3f},adelay={ms}|{ms}[sfx{idx}]"
            )
            mix_inputs.append(f"[sfx{idx}]")

        fc_parts.append(
            f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=first:normalize=0,"
            f"alimiter=limit=0.92:level=disabled,loudnorm=I=-14.5:TP=-1.2:LRA=8[out]"
        )
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        subprocess.run(
            cmd + ["-filter_complex", ";".join(fc_parts), "-map", "[out]", "-c:a", "libmp3lame", "-b:a", "192k", "-ar", "48000", args.out, "-loglevel", "error"],
            check=True,
        )
        print(f"Saved 3-layer broadcast master ({total_s:.2f}s): {args.out}")


def main():
    ap = argparse.ArgumentParser(description="Pluggable 3-layer broadcast audio mixer & BGM phrase analyzer.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("analyze-bgm", help="Inspect pulse onsets and tail decay of a BGM track")
    a.add_argument("--bgm", required=True)
    a.add_argument("--scan-start", type=float, default=8.0)
    a.add_argument("--scan-end", type=float, default=55.0)
    m = sub.add_parser("mix", help="Mix VO + BGM + SFX from JSON manifest")
    m.add_argument("--manifest", required=True, help="JSON manifest describing total_duration_s, bgm, vo[], sfx[]")
    m.add_argument("--out", required=True, help="Output master MP3 path")
    args = ap.parse_args()
    if args.cmd == "analyze-bgm":
        cmd_analyze_bgm(args)
    else:
        cmd_mix(args)


if __name__ == "__main__":
    main()
