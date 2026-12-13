# QA Gates, Hard-Won Pitfalls & Benchmark Reference

Every pitfall below was hit and solved in live production (UFACE × La Mer flagship remake). Treat every check as a mandatory gate.

---

## 1. The 5 Mandatory QA Gates

| Gate | Timing | Artifact Inspected | Pass Criteria |
| :--- | :--- | :--- | :--- |
| **Gate 1** | After first-frame relighting (BEFORE Flow video) | First-frame contact sheet + font specimens | Bottle proportions 100% faithful; 0px floating reflection gap; bottle stands ON TOP OF water/table (no fish-tank cross-section); upper 38–42% clear; **user explicitly approves stills** |
| **Gate 2** | After Veo 3.1 1080p downloads | Uniform 12-frame grid per clip + native MP3s | Score `>=8.8/10`; zero ghost letters; rigid unmelted cap; exact artifact-free `[ss..end]` window recorded (cut BEFORE late-clip morphing/hand-smear/mist puffs); reject any audio with synth/piano bleed |
| **Gate 3** | After sub-pixel tracking (if blank-bottle mode) | Start/Mid/End `2×` bottle close-up strip | `deg-3` poly residual `max_dx <= 0.5px`; all text lines razor-sharp, centered, zero drift, natural cap reflection & splash dodging |
| **Gate 3.5** | After Remotion assembly (BEFORE user preview) | Automated assertions + **Full-Act N-Grid** + 4-frame motion strip + `±1` frame cut boundaries + full audio audition | Every clip `avg_fps >= 23.5`, `dur >= slot + 0.12s`, `max_identical_run <= 1`; ALL acts (zero blindspots) `>=8.8/10`; zero black flash at cuts; VO gaps `>=0.35s`; zero prohibited compliance words |
| **Gate 4** | After final 50/60fps MP4 export | Final delivered MP4 | AAC cross-correlation offset **`|delta| <= 2.5ms` (target `+0.00ms`)**; in-MP4 pixel-diff freeze scan `max_identical_50fps_run <= 4`; `ffmpeg -v error -f null` = 0 errors; loudness `mean -14..-17 dB`, `max <= -0.9 dB` |

---

## 2. Hard-Won Technical Pitfalls (NEVER Repeat!)

1. **The `17fps` Stutter + `0.57s` Freeze-Frame Bug**:
   - *Cause*: Using `ffmpeg -ss ... -i src -t 1.35 -vf "setpts=PTS/0.72"` puts `-t` on the **output** (truncating at `1.29s`) AND slows `24fps` down to `17.25fps` without optical-flow interpolation — causing visible stutter followed by a `0.57s` dead freeze frame!
   - *Fix*: Ban uninterpolated slow-mo completely. Use native `1.0×` `24fps` continuous windows (or true per-clip `60fps` interpolation before assembly) and assert `dur >= slot + 0.12s` + `avg_fps >= 23.5` in code.
2. **Integer-Pixel Snapping Text Jitter (`颤抖/蠕动`)**:
   - *Cause*: Tracking at `//2` downscaled integer resolution and compositing text via `tx0 = int(round(...))` + `cv2.resize(..., (tw_cur, th_cur))` snaps fine white text by full `1px` steps every few frames during a dolly-in.
   - *Fix*: Full-resolution 2D parabolic sub-pixel matching + degree-3 smooth polynomial trajectory + floating-point `cv2.warpAffine(..., flags=cv2.INTER_CUBIC)` directly from 4K text plates (`±0.09–0.10px` precision!).
3. **Remotion `+42.67ms` AAC Priming Delay**:
   - *Cause*: Remotion's MP3→AAC final render consistently adds `~42.67ms` audio lag inside the exported MP4.
   - *Fix*: Always run `verify_and_finalize_mp4.py finalize` after every render — copies the video stream losslessly (`-c:v copy`) and muxes 1st-gen AAC 192k directly from the pristine master audio (`+faststart`), achieving verified **`+0.00ms`** offset!
4. **Windows OpenCV Unicode Path Failure**:
   - *Cause*: `cv2.imread()` and `cv2.imwrite()` silently fail on Windows paths containing Chinese characters (`D:\AntigravityProjects\优斐斯_...\`).
   - *Fix*: Always load/save images via `PIL.Image.open()` / `Image.save()` (or `cv2.imencode(...)[1].tofile(...)`), and pass UTF-8 paths cleanly to `ffmpeg`/`ffprobe` subprocesses.
5. **Windows PowerShell 5.1 Shell Rules**:
   - Never use bash `&&` or `||`; use `;` and check `$LASTEXITCODE`. Invoke Remotion CLI via `cmd /c "npx.cmd remotion ..."` with explicit `--browser-executable="C:\Program Files\Google\Chrome\Application\chrome.exe"`.
6. **True `60fps` Interpolation Rule**:
   - Never run optical-flow interpolation on an already-cut multi-shot MP4 (creates 1-frame ghost blurs across hard cuts). Always interpolate each individual `24fps` source clip to `60fps` FIRST, then assemble inside a `60fps` Remotion composition.
7. **Variable Font Weight Reset in Pillow**:
   - Always call `font.set_variation_by_axes([weight, ...])` explicitly whenever loading `NotoSansSC-VF.ttf` / `NotoSerifSC-VF.ttf`, or Pillow silently reverts to weight 100 hairline.

---

## 3. Reference Benchmark Architecture (UFACE × La Mer Flagship V3, `27.90s`)

- **Total Duration**: `27.900s` (`1395 frames @ 50fps`, `1080×1920`, H.264 CRF 16 + AAC 48kHz 194kbps).
- **Hybrid Asset Split**:
  - `U01` (`0.00–2.60s`): Blender 3D clean 50fps opening + Remotion editorial lockup.
  - `U02–U05, U07–U08, U10` (`2.60–22.50s`): Veo 3.1 1080p pure fluid/botanical/burst (`3.40s` unbroken explosion!)/native-24fps Asian model (`3.30s` continuous) + 4K tilted macro bottle glide (`U06`, `2.40s`).
  - `U11` (`22.50–24.70s`): Macro luminous skin still + 3 verified clinical proof lines.
  - `U12` (`24.70–27.90s`): Flow-relit water-surface blank bottle → Veo 3.1 1080p (`9.8/10`) → sub-pixel `±0.10px` 5-line 4K tracking (`9.7/10`).
- **Audio**: *Serene View* (`~95 BPM` ocean pulse landing cleanly at `4.86s`, natural drumless tail crossfaded into `U12` at `24.70s`) + calm `-4%..0%` female VO (`gap >= 0.55s`) + 5 pure audited physical SFX (`+0.00ms` sync).
