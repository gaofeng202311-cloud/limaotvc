#!/usr/bin/env python3
"""
Step 2 & 3 Helper — Blank-Package Eraser & Sub-Pixel (±0.1px) 4K Typography Tracker/Imprinter.
Windows Unicode-path safe (all image I/O via PIL).

Subcommands:
  erase : Erase fine text regions on a 4K RGBA product asset while preserving authentic surface texture.
  track : Full-res 2D parabolic sub-pixel tracking + smooth deg-3 polynomial curve + floating-point
          cv2.warpAffine(INTER_CUBIC) imprinting of a 4K transparent typography plate onto Veo 3.1 video.
"""
import argparse
import os
import subprocess
import cv2
import numpy as np
from PIL import Image


def tight_bbox(rgba_np: np.ndarray, alpha_thresh: int = 12):
    ys, xs = np.where(rgba_np[:, :, 3] > alpha_thresh)
    return int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)


def heal_text_band(rgb: np.ndarray, y0: int, y1: int, x0: int, x1: int, thresh: float = 20.0):
    out = rgb.copy()
    sub = out[y0:y1, x0:x1].astype(np.float32)
    r, g, b = sub[:, :, 0], sub[:, :, 1], sub[:, :, 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    sat = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
    mask = (((r - 0.34 * g) > thresh) | ((lum > 145) & (sat < 85))).astype(np.uint8) * 255

    n_l, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    clean_mask = np.zeros_like(mask)
    for i in range(1, n_l):
        if stats[i, cv2.CC_STAT_AREA] >= 18:
            clean_mask[labels == i] = 255
    mask_dil = cv2.dilate(clean_mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)), iterations=3)

    h_sub = y1 - y0
    pad = min(90, y0, out.shape[0] - y1)
    top_s = out[y0 - pad : y0, x0:x1].astype(np.float32)
    bot_s = out[y1 : y1 + pad, x0:x1].astype(np.float32)
    t = np.linspace(0.0, 1.0, h_sub)[:, None, None]
    grad_ref = np.median(top_s, axis=0)[None, :, :] * (1.0 - t) + np.median(bot_s, axis=0)[None, :, :] * t

    hf_tile = np.vstack([top_s - cv2.GaussianBlur(top_s, (21, 21), 0), bot_s - cv2.GaussianBlur(bot_s, (21, 21), 0)])
    hf_patch = np.tile(hf_tile, (int(np.ceil(h_sub / max(hf_tile.shape[0], 1))), 1, 1))[:h_sub]

    inpainted = cv2.inpaint(out[y0:y1, x0:x1], mask_dil, 9, cv2.INPAINT_TELEA).astype(np.float32)
    m_soft = cv2.GaussianBlur(mask_dil.astype(np.float32) / 255.0, (15, 15), 0)[:, :, None]
    rebuilt = inpainted * 0.45 + grad_ref * 0.55 + hf_patch * 0.85
    out[y0:y1, x0:x1] = np.clip(sub * (1.0 - m_soft) + rebuilt * m_soft, 0, 255).astype(np.uint8)
    return out


def cmd_erase(args):
    im = Image.open(args.bottle).convert("RGBA")
    arr = np.array(im)
    H, W = arr.shape[:2]
    rgb_blank = arr[:, :, :3].copy()
    alpha = arr[:, :, 3].copy()

    # Boxes format: normalized "x0,y0,x1,y1;x0,y0,x1,y1" in [0..1]
    boxes = []
    for spec in args.boxes.split(";"):
        if not spec.strip():
            continue
        x0f, y0f, x1f, y1f = [float(v) for v in spec.split(",")]
        box = (int(round(x0f * W)), int(round(y0f * H)), int(round(x1f * W)), int(round(y1f * H)))
        boxes.append(box)
        rgb_blank = heal_text_band(rgb_blank, box[1], box[3], box[0], box[2], thresh=args.thresh)

    os.makedirs(os.path.dirname(os.path.abspath(args.out_blank)), exist_ok=True)
    Image.fromarray(np.dstack([rgb_blank, alpha]), mode="RGBA").save(args.out_blank, optimize=True)
    print(f"Saved blank-surface 4K product: {args.out_blank}")

    if args.out_text_plate:
        bx0, by0, tw, th = tight_bbox(arr)
        plate = np.zeros((th, tw, 4), dtype=np.uint8)
        for (x0, y0, x1, y1) in boxes:
            orig_b = arr[y0:y1, x0:x1, :3].astype(np.float32)
            blank_b = rgb_blank[y0:y1, x0:x1].astype(np.float32)
            delta = np.linalg.norm(orig_b - blank_b, axis=2)
            a_b = np.clip((delta - 20.0) / 78.0 * 255.0, 0, 255).astype(np.uint8)
            ry0, ry1 = max(0, y0 - by0), min(th, y1 - by0)
            rx0, rx1 = max(0, x0 - bx0), min(tw, x1 - bx0)
            plate[ry0:ry1, rx0:rx1, :3] = arr[ry0 + by0 : ry1 + by0, rx0 + bx0 : rx1 + bx0, :3]
            plate[ry0:ry1, rx0:rx1, 3] = a_b[ry0 + by0 - y0 : ry1 + by0 - y0, rx0 + bx0 - x0 : rx1 + bx0 - x0]
        Image.fromarray(plate, mode="RGBA").save(args.out_text_plate, optimize=True)
        print(f"Saved tight-bbox 4K text overlay plate ({tw}x{th}): {args.out_text_plate}")


def auto_detect_ref_box(f0_bgr: np.ndarray, ref_bottle_rgba: np.ndarray):
    bx0, by0, tw0, th0 = tight_bbox(ref_bottle_rgba)
    tight = ref_bottle_rgba[by0 : by0 + th0, bx0 : bx0 + tw0]
    cap_tpl = cv2.cvtColor(tight[: int(th0 * 0.42), :, :3], cv2.COLOR_RGB2GRAY)
    f0_g = cv2.cvtColor(f0_bgr, cv2.COLOR_BGR2GRAY)
    H, W = f0_g.shape
    best = (-1.0, 0, 0, 0, 0)
    for bh in range(int(H * 0.34), int(H * 0.66), 6):
        bw = int(round(bh * (tw0 / th0)))
        ch = int(round(bh * 0.42))
        roi = f0_g[int(H * 0.12) : int(H * 0.72), int(W * 0.14) : int(W * 0.86)]
        if ch >= roi.shape[0] or bw >= roi.shape[1]:
            continue
        res = cv2.matchTemplate(roi, cv2.resize(cap_tpl, (bw, ch), interpolation=cv2.INTER_AREA), cv2.TM_CCOEFF_NORMED)
        _, mx, _, loc = cv2.minMaxLoc(res)
        if mx > best[0]:
            best = (mx, int(W * 0.14) + loc[0], int(H * 0.12) + loc[1], bw, bh)
    print(f"Auto-detected frame-0 ref_box (score={best[0]:.4f}): {best[1:]}")
    return best[1:]


def track_subpixel_poly(frames_bgr: list, ref_box: tuple, anchor_y0: float = 0.02, anchor_y1: float = 0.34):
    x0, y0, bw, bh = ref_box
    H, W = frames_bgr[0].shape[:2]
    ty0, ty1 = max(0, y0 + int(bh * anchor_y0)), min(H, y0 + int(bh * anchor_y1))
    tx0, tx1 = max(0, x0 + int(bw * 0.02)), min(W, x0 + int(bw * 0.98))
    tpl0 = cv2.cvtColor(frames_bgr[0][ty0:ty1, tx0:tx1], cv2.COLOR_BGR2GRAY)
    th, tw = tpl0.shape
    cx_orig, cy_orig = (tx0 + tx1) / 2.0, (ty0 + ty1) / 2.0
    prev_sc, prev_cx, prev_cy = 1.0, cx_orig, cy_orig
    raw_cx, raw_cy, raw_sc = [], [], []

    for fr in frames_bgr:
        margin = 64
        hw, hh = int(round(tw * prev_sc / 2.0)) + margin, int(round(th * prev_sc / 2.0)) + margin
        sx0, sy0 = max(0, int(round(prev_cx)) - hw), max(0, int(round(prev_cy)) - hh)
        sx1, sy1 = min(W, int(round(prev_cx)) + hw), min(H, int(round(prev_cy)) + hh)
        roi_g = cv2.cvtColor(fr[sy0:sy1, sx0:sx1], cv2.COLOR_BGR2GRAY)

        sc_cands = np.linspace(max(0.92, prev_sc - 0.018), min(1.48, prev_sc + 0.024), 22)
        best_val, best_sc, best_cx, best_cy = -1.0, prev_sc, prev_cx, prev_cy
        sc_scores = []
        for sc in sc_cands:
            rw, rh = max(12, int(round(tw * sc))), max(12, int(round(th * sc)))
            if rw >= roi_g.shape[1] - 2 or rh >= roi_g.shape[0] - 2:
                sc_scores.append(-1.0)
                continue
            res = cv2.matchTemplate(roi_g, cv2.resize(tpl0, (rw, rh), interpolation=cv2.INTER_AREA), cv2.TM_CCOEFF_NORMED)
            _, mx, _, loc = cv2.minMaxLoc(res)
            sc_scores.append(mx)
            if mx > best_val:
                lx, ly = loc
                sub_x = sub_y = 0.0
                if 1 <= lx < res.shape[1] - 1:
                    d = float(res[ly, lx - 1]) - 2.0 * float(res[ly, lx]) + float(res[ly, lx + 1])
                    if abs(d) > 1e-7:
                        sub_x = float(np.clip(0.5 * (float(res[ly, lx - 1]) - float(res[ly, lx + 1])) / d, -0.5, 0.5))
                if 1 <= ly < res.shape[0] - 1:
                    d = float(res[ly - 1, lx]) - 2.0 * float(res[ly, lx]) + float(res[ly + 1, lx])
                    if abs(d) > 1e-7:
                        sub_y = float(np.clip(0.5 * (float(res[ly - 1, lx]) - float(res[ly + 1, lx])) / d, -0.5, 0.5))
                best_val, best_sc = mx, sc
                best_cx, best_cy = sx0 + (lx + sub_x) + rw / 2.0, sy0 + (ly + sub_y) + rh / 2.0

        k_best = int(np.argmax(sc_scores))
        if 1 <= k_best < len(sc_cands) - 1:
            s0, s1, s2 = sc_scores[k_best - 1], sc_scores[k_best], sc_scores[k_best + 1]
            d = s0 - 2.0 * s1 + s2
            if abs(d) > 1e-7:
                best_sc = float(sc_cands[k_best] + np.clip(0.5 * (s0 - s2) / d, -0.5, 0.5) * (sc_cands[1] - sc_cands[0]))

        prev_sc, prev_cx, prev_cy = best_sc, best_cx, best_cy
        raw_cx.append(best_cx); raw_cy.append(best_cy); raw_sc.append(best_sc)

    t = np.arange(len(frames_bgr), dtype=np.float64)
    deg = min(3, max(1, len(t) // 25))
    fit_cx = np.polyval(np.polyfit(t, raw_cx, deg), t)
    fit_cy = np.polyval(np.polyfit(t, raw_cy, deg), t)
    fit_sc = np.polyval(np.polyfit(t, raw_sc, deg), t)
    ex, ey = float(np.max(np.abs(fit_cx - raw_cx))), float(np.max(np.abs(fit_cy - raw_cy)))
    print(f"Sub-pixel deg-{deg} poly residuals: max_dx={ex:.2f}px, max_dy={ey:.2f}px")
    if max(ex, ey) > 2.5 and len(t) >= 30:
        fit_cx = np.polyval(np.polyfit(t, raw_cx, 5), t)
        fit_cy = np.polyval(np.polyfit(t, raw_cy, 5), t)
        fit_sc = np.polyval(np.polyfit(t, raw_sc, 5), t)
    return fit_cx - cx_orig, fit_cy - cy_orig, fit_sc, (cx_orig, cy_orig)


def cmd_track(args):
    plate_rgba = np.array(Image.open(args.text_plate).convert("RGBA"))
    th4k, tw4k = plate_rgba.shape[:2]
    plate_bgr = plate_rgba[:, :, [2, 1, 0]].astype(np.float32)
    plate_a = cv2.GaussianBlur(plate_rgba[:, :, 3].astype(np.float32) / 255.0, (0, 0), 0.9)
    plate_sh = np.roll(cv2.GaussianBlur(plate_a, (0, 0), 2.5), 3, axis=0)
    plate_sh[:3, :] = 0.0

    tmp_trim = args.out.replace(".mp4", "_tmp_src.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-i", args.video, "-t", f"{args.ss + args.dur + 0.08:.3f}",
        "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", "-an", tmp_trim, "-loglevel", "error"
    ], check=True)
    cap = cv2.VideoCapture(tmp_trim)
    fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    frames = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        frames.append(fr)
    cap.release()
    os.remove(tmp_trim)

    if args.ref_box:
        ref_box = tuple(int(v) for v in args.ref_box.split(","))
    else:
        assert args.ref_bottle, "Provide either --ref-box x0,y0,bw,bh or --ref-bottle path"
        ref_box = auto_detect_ref_box(frames[0], np.array(Image.open(args.ref_bottle).convert("RGBA")))

    start_idx = max(0, int(round(args.ss * fps)))
    end_idx = min(len(frames), start_idx + int(round(args.dur * fps)))
    x0, y0, bw, bh = ref_box
    dx_arr, dy_arr, sc_arr, (cx_a, cy_a) = track_subpixel_poly(frames[:end_idx], ref_box)

    H, W = frames[0].shape[:2]
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    proc = subprocess.Popen([
        "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
        "-s", f"{W}x{H}", "-r", f"{fps:.6f}", "-i", "-",
        "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", "-an", args.out, "-loglevel", "error"
    ], stdin=subprocess.PIPE)

    qc_frames = {}
    qc_picks = {start_idx, (start_idx + end_idx) // 2, end_idx - 1}
    sh_bgr = np.array([34.0, 28.0, 4.0], dtype=np.float32)

    for i in range(start_idx, end_idx):
        fr = frames[i].astype(np.float32)
        sc, dx, dy = float(sc_arr[i]), float(dx_arr[i]), float(dy_arr[i])
        cur_x0 = cx_a + dx + (x0 - cx_a) * sc
        cur_y0 = cy_a + dy + (y0 - cy_a) * sc
        M = np.array([[bw * sc / tw4k, 0.0, cur_x0], [0.0, bh * sc / th4k, cur_y0]], dtype=np.float32)

        a_w = np.clip(cv2.warpAffine(plate_a, M, (W, H), flags=cv2.INTER_CUBIC, borderValue=0.0), 0.0, 1.0)
        sh_w = np.clip(cv2.warpAffine(plate_sh, M, (W, H), flags=cv2.INTER_CUBIC, borderValue=0.0), 0.0, 1.0)
        rgb_w = np.clip(cv2.warpAffine(plate_bgr, M, (W, H), flags=cv2.INTER_CUBIC, borderValue=0.0), 0.0, 255.0)

        dodge = 1.0
        if args.splash_dodge:
            bright = (fr[:, :, 2] > 215) & (fr[:, :, 1] > 225) & (fr[:, :, 0] > 230)
            dodge = np.clip(1.0 - 0.62 * cv2.GaussianBlur(bright.astype(np.float32), (7, 7), 0), 0.38, 1.0)

        a_eff, sh_eff = a_w * dodge, sh_w * 0.40 * dodge
        for c in range(3):
            fr[:, :, c] = fr[:, :, c] * (1.0 - sh_eff) + sh_bgr[c] * sh_eff
            fr[:, :, c] = fr[:, :, c] * (1.0 - a_eff) + rgb_w[:, :, c] * a_eff

        u8 = np.clip(fr, 0, 255).astype(np.uint8)
        proc.stdin.write(u8.tobytes())
        if i in qc_picks:
            qc_frames[i] = u8

    proc.stdin.close()
    proc.wait()
    assert proc.returncode == 0
    print(f"Saved sub-pixel tracked video: {args.out}")

    if args.qc_strip:
        cw, ch = 540, 1220
        cx, cy = W // 2, int(y0 + bh * 0.5)
        xa, ya = max(0, cx - cw // 2), max(0, min(H - ch, cy - ch // 2))
        crops = [qc_frames[k][ya : ya + ch, xa : xa + cw] for k in sorted(qc_frames)]
        strip = np.hstack(crops)
        Image.fromarray(cv2.cvtColor(strip, cv2.COLOR_BGR2RGB)).save(args.qc_strip, quality=94)
        print(f"Saved 3-frame close-up QC strip: {args.qc_strip}")


def main():
    ap = argparse.ArgumentParser(description="Blank-package eraser & sub-pixel (±0.1px) 4K text tracker.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    e = sub.add_parser("erase", help="Erase fine text boxes from 4K RGBA product packshot")
    e.add_argument("--bottle", required=True, help="4K RGBA product PNG")
    e.add_argument("--boxes", required=True, help="Normalized boxes 'x0,y0,x1,y1;...' in [0..1]")
    e.add_argument("--out-blank", required=True, help="Output blank-surface PNG")
    e.add_argument("--out-text-plate", default="", help="Optional tight-bbox 4K text-delta overlay PNG")
    e.add_argument("--thresh", type=float, default=20.0)

    t = sub.add_parser("track", help="Sub-pixel track & imprint 4K transparent text plate onto Veo clip")
    t.add_argument("--video", required=True, help="Raw Veo 3.1 1080p MP4")
    t.add_argument("--text-plate", required=True, help="Tight-bbox 4K RGBA typography overlay PNG")
    t.add_argument("--out", required=True, help="Output tracked MP4")
    t.add_argument("--ss", type=float, default=0.0, help="Golden window start (seconds)")
    t.add_argument("--dur", type=float, required=True, help="Golden window duration (seconds)")
    t.add_argument("--ref-box", default="", help="Frame-0 bottle box x0,y0,bw,bh (or omit & pass --ref-bottle)")
    t.add_argument("--ref-bottle", default="", help="Blank 4K bottle PNG for automatic frame-0 box detection")
    t.add_argument("--splash-dodge", action="store_true", help="Let bright foreground splash foam pass over text")
    t.add_argument("--qc-strip", default="", help="Optional 3-frame close-up verification JPG path")

    args = ap.parse_args()
    if args.cmd == "erase":
        cmd_erase(args)
    else:
        cmd_track(args)


if __name__ == "__main__":
    main()
