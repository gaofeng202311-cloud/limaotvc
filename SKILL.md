---
name: limao-tvc
description: >-
  狸猫TVC：高奢商业大片（TVC）端到端复刻与真 3D 实拍合成全流程导演 Skill，适用于护肤、美妆、香氛、饮品与消费品商业短片。
  集成本地素材体检分流（Blender 3D / 实拍 / 普通底片 AI 融光）、按需无字真瓶与 Google Flow Veo 3.1 1080p 实拍、
  全分辨率亚像素（±0.1px）4K 文字追踪印回、三层广播级混音、Remotion 50/60fps 代码合片、全幕无盲区排错自检与
  0.00ms AAC 同步交付。当用户提到「狸猫TVC / 狸猫tvc / 高奢商业大片 / TVC复刻 / limao-tvc」，或给出对标参考片与产品素材要求复刻商业大片时触发。
  与上游拆片工具 `rea-video` 上下游互补、不重复。
---

# 狸猫TVC（高奢商业大片全流程制片导演）

Turn a benchmark reference commercial + product assets (official packshots, selling-point docs, optional Blender 3D renders, or live-action footage/stills) into a broadcast-ready `1080×1920` `50fps`/`60fps` luxury vertical TVC with zero packaging text distortion, zero 2D cutout feel, zero stutter/freeze frames, and `0.00ms` audio-visual sync.

> **Relationship with `rea-video`**: If the user already ran `rea-video` on the reference video, read its `VIDEO.md` / `video/timeline.md` directly and skip redundant shot-splitting. Otherwise run [decompose_ref_tvc.py](./scripts/decompose_ref_tvc.py) for fast commercial shot & `±3`-frame transition analysis.

---

## Core Non-Negotiable Rules

1. **Workspace & Naming**: Create a dedicated Chinese-named folder under `D:\AntigravityProjects\<品牌_产品_对标TVC>\` (never C: scratch unless user requests otherwise). Never overwrite previously delivered final MP4s on iterative revisions.
2. **Strict Human Approval Gates (NEVER skip)**:
   - **Gate A (Pre-Image / Pre-Style)**: Confirm verified product claims, color palette, typography pairing, and shot replacement plan before generating hero stills.
   - **Gate B (Post-Image / Pre-Video — MANDATORY)**: After ANY AI image generation or optical relighting of first frames, **MUST show all generated first frames to the user and get explicit approval BEFORE spending Google Flow / Veo video credits**.
   - **Gate C (Post-Veo 12-Frame Audit)**: Show uniform 12-frame QA contact sheets and selected zero-artifact trim windows before assembly.
   - **Gate D (Pre-Final-Export Full-Act Preview)**: Show the **full-act N-grid preview** (every act covered, 0 blindspots) + 3-layer audio master and **wait for user sign-off (`导终版`) before full 50/60fps MP4 render**.
3. **Real Verification Only**: Delegate visual inspection of contact sheets/stills to a read-only `research` subagent (text-only report; keep images out of long coding sessions). Personally audition BGM candidates and the final 3-layer audio mix via `read_file`.
4. **Compliance Scrubbing**: Never fabricate clinical `%` numbers. Explicitly confirm and scrub prohibited medical/aesthetic terms (e.g., `光电`, `修护原理`, `医疗`, `根治`) across **all 3 layers**: main titles, left vertical fine-print disclaimers, AND voiceover VO scripts.

---

## 5-Stage Production Pipeline

### Stage 0 — Asset Triage & Duration Strategy
Before generating anything, inventory all user-provided assets and triage them into 4 lanes:
1. **Blender 3D renders / crisp studio footage**: Promote directly to hero product acts (opening/packshot/closeup) — zero AI text distortion, zero Flow credits. Match color grade via FFmpeg.
2. **Clean natural-light live-action footage** (e.g., hand application, skin texture, model): Trim golden window → unify film color grade + vignette → optional per-clip `60fps` interpolation.
3. **Plain/ungraded raw stills or official white-bg packshots**: Use as reference for **AI Optical Relighting** (Nano Banana 3 / Flow Edit) to build cohesive luxury studio lighting, reflections, and water/surface physics — never rely solely on raw 2D paste-on-background for hero Veo start frames.
4. **High-cost micro-fluid spectacles & beauty emotion shots** (pearl burst, ocean wave, oil droplets, glowing model): Assign to **Google Flow Veo 3.1**.

**Duration & Pacing Law (Footage First, Music Second)**:
- Ask whether the user has a hard platform limit (`15s` / `30s`) or prefers **natural footage-driven pacing (Recommended)**:
  - `15–18s` (6–8 acts): High-hook performance ad.
  - `24–28s` (10–12 acts): **Single-SKU luxury flagship sweet spot** (calm breathing room, zero padding).
  - `30s+`: Only when multi-SKU or abundant distinct live-action footage exists.
- Per-shot guardrails:
  - Static-image code-motion acts: **`1.5s–2.4s`** (avoid >2.6s static giveaway).
  - Hero 3D product acts (opening / macro glide / finale): **`2.4s–3.5s`**.
  - Signature physical spectacles & human emotion: **`3.0s–3.6s`** — play complete physical arcs (e.g., sphere hover → rupture → cascade); **never truncate a climax mid-action just to chase a fast drumbeat**.

---

### Stage 1 — Reference Deconstruction, Style Lock & First-Frame Relighting (0 Video Credits)
1. Run [decompose_ref_tvc.py](./scripts/decompose_ref_tvc.py) on the reference video to produce a uniform storyboard sheet + `±3`-frame hard-cut transition zoom sheet. Map each act to **Blender / Live-Action / Veo 3.1 / 4K Code**.
2. Verify authentic product specs, ingredients, official palette, and packaging text (exact upper & lower lines).
3. **Dynamic Blank-Package Decision (Do NOT apply blindly)**:
   - **Fine Chinese / multi-line small English text on package** → Use [blank_package_and_track.py](./scripts/blank_package_and_track.py) `erase` mode to create a clean blank-surface 4K package first (prevents Veo ghost letters), then track & imprint 4K typography back in Stage 3.
   - **Minimal large Logo / clean graphic / no fine text** → Keep original packaging directly through relighting & Veo; only invoke sub-pixel repair if Gate-2 12-frame QA catches warping.
4. **Optical Relighting of Hero First Frames**:
   - Follow [prompts_and_lighting.md](./references/prompts_and_lighting.md): place product **standing firmly ON TOP OF glossy mirror / water surface** (0px reflection gap, crisp downward reflection — NEVER submerged behind a fish-tank cross-section unless intentionally shooting underwater!), keeping upper `38–42%` unobstructed for editorial typography.
   - Run Gate-1 blind QA on all first frames & font specimens.
5. **BGM Audition (3 Curated Candidates)**:
   - Default calm luxury tempo (`~85–112 BPM`, ambient ocean/piano/strings/restrained pulse) — never force fast `128+ BPM` EDM drums unless the brief demands high-energy promo.
   - Personally audition candidates via `read_file`; present top 3 audition clips + relit first frames to user.
   - **STOP at Gate B**: Wait for user to pick BGM and approve all first frames before entering Stage 2.

---

### Stage 2 — Google Flow Veo 3.1 1080p Capture & Gate-2 12-Frame QA
1. Use the `browser` subagent on the user's signed-in Google Flow project (for protected auth domains where automated upload is blocked, give the user the exact local file links to drop into Flow's media dialog, then resume the same browser subagent).
2. Standard capture settings: **Video → Text-to-Video** (pure fluids/models) or **Frames (Start Frame only)** (3D bottles), **Veo 3.1 - Lite** (`10 credits/clip`, upgrade to `Veo 3.1 - Fast` only if extra fluid detail is requested), **Portrait `9:16`**, **`x1`**, **Download → `1080p Upscaled`**.
3. Follow all anti-hallucination prompt rules in [prompts_and_lighting.md](./references/prompts_and_lighting.md) (no brand names, no `#RRGGBB` hex codes, no uppercase negative slogans; constrain splash height below cap & upper 40% sky).
4. Extract uniform 12-frame contact sheets + native audio MP3s. Run Gate-2 blind QA to lock exact zero-artifact windows `[ss .. end]` and reject any clip with morphing/melting/hand-smear. Audition native MP3s to keep ONLY pure zero-music physical SFX.
5. Present 12-frame sheets + trim plan to user (**Gate C**).

---

### Stage 3 — Sub-Pixel Typography Lock, 3-Layer Audio Mix & Remotion Assembly
1. **Sub-Pixel (±0.1px) 4K Typography Imprinting** (only for blank-bottle Veo shots):
   - Run [blank_package_and_track.py](./scripts/blank_package_and_track.py) `track` mode: tracks from frame 0 (`t=0.00s` where ref box matches start frame!) using full-resolution parabolic sub-pixel matching on the rigid cap/neck seam + smooth degree-3 polynomial curve + floating-point `cv2.warpAffine(INTER_CUBIC)` directly from 4K text plates (**ZERO `int(round)` snapping jitter!**), with EMA-smoothed live cap metallic reflection & optional foreground splash luminance dodging.
   - Visually inspect 3-frame close-up tracking strip (Start/Mid/End) via blind QA.
2. **Optional True `60fps` Smoothness Upgrade**:
   - Never interpolate a finished multi-cut MP4 across hard cuts. If targeting true `60fps`, interpolate each `24fps` source clip independently (`minterpolate` or GPU RIFE) into `60fps` BEFORE Remotion `60fps` assembly.
3. **3-Layer Broadcast Audio Mix** ([mix_broadcast_3layer.py](./scripts/mix_broadcast_3layer.py)):
   - Pluggable VO (`edge-tts` `zh-CN-XiaoxiaoNeural`, `pitch="-6Hz"`, `rate="-4%~0%"` OR user-provided voice WAV/MP3) + broadcast EQ (`90Hz` HPF, `175Hz/5200Hz` presence, `acompressor`) + hard assertion `gap >= 0.35s` (zero overlap!).
   - BGM aligned by FFT phrase/pulse analysis + seamless `acrossfade` into the track's natural drumless ending tail for the closing packshot, sidechain-ducked smoothly under VO (`sidechaincompress`).
   - Audited pure physical SFX timed to visual impacts → `alimiter` + `loudnorm (I=-14.5, TP=-1.2)`.
   - **Personally audition the complete mixed MP3 via `read_file`**.
4. **Remotion Code Compositing (`1080×1920`, `50fps` or `60fps`)**:
   - 100% crisp 1-frame hard cuts; feathered radial/linear scrims behind all text (never harsh unblurred `+2px` solid drop shadows); pixel-locked persistent titles across fast montages; left-margin vertical fine-print disclaimers clear of faces/meniscus/splashes.

---

### Stage 3.5 — Full-Film Zero-Blindspot Self-Audit Gate (MANDATORY)
Before showing the final preview to the user, run ALL checks in [qa_gates_and_pitfalls.md](./references/qa_gates_and_pitfalls.md):
1. **Hard Clip Assertions** via [verify_and_finalize_mp4.py](./scripts/verify_and_finalize_mp4.py) `precheck`:
   - Every clip `width==1080, height==1920`, native `avg_fps >= 23.5` (ZERO uninterpolated `17fps` slow-mo!).
   - Every clip `duration >= slot_duration + 0.12s` (ZERO tail freeze frames!).
   - Frame-by-frame pixel-diff scan: `max_identical_run <= 1`.
2. **Full-Act N-Grid + Motion & Cut Boundary Blind Audit**:
   - Render **every single act** into an N-grid (e.g., 12-act `4×3` grid — zero blindspots!) PLUS 4-frame motion progression on human/burst acts PLUS `±1` frame hard-cut boundary pairs.
   - Send to blind QA subagent; fix every panel scoring `<8.8/10` and re-verify before presenting.
3. **STOP at Gate D**: Present the N-grid preview + close-up tracking strips + 3-layer audio MP3 link and wait for user **`导终版`**.

---

### Stage 4 — Final Export, `0.00ms` AAC Sync Compensation & Fast Partial Revisions
1. Render full composition (`--codec=h264 --crf=16 --pixel-format=yuv420p --audio-codec=aac --audio-bitrate=192k --concurrency=6 --browser-executable="C:\Program Files\Google\Chrome\Application\chrome.exe"`).
2. Run [verify_and_finalize_mp4.py](./scripts/verify_and_finalize_mp4.py) `finalize`:
   - Compensates Remotion's uniform `+42.67ms` MP3→AAC priming delay via lossless `-c:v copy` + direct 1st-gen AAC mux from the pristine master audio (`+faststart`), asserting FFT cross-correlation offset **`|delta| <= 2.5ms` (target `+0.00ms`)**.
   - Runs full-file `ffmpeg -v error -i out.mp4 -f null NUL` decode integrity (`0` errors), `ffprobe` spec verification, `volumedetect` loudness check, and direct in-MP4 pixel-diff freeze scan on critical segments.
3. **Fast Non-Overwriting Partial Revisions**:
   - When tweaking only specific acts (e.g., U01 opening, U10/U11 copy, or U12 finale), render ONLY changed `--frames=start-end` slices, frame-accurately slice untouched segments from the previous verified MP4 (`trim=start_frame=A:end_frame=B,setpts=PTS-STARTPTS`), concat + re-mux 1st-gen AAC (`0.00ms`), and write a **new versioned filename** (never overwriting previous deliverables).

---

## Reference Docs & Reusable Scripts
- Prompting, Optical Relighting & Typography Spec: [prompts_and_lighting.md](./references/prompts_and_lighting.md)
- QA Gates, Pitfall Prevention & Benchmark Case Study: [qa_gates_and_pitfalls.md](./references/qa_gates_and_pitfalls.md)
- Reference TVC Decomposer: [decompose_ref_tvc.py](./scripts/decompose_ref_tvc.py)
- Blank-Package Eraser & Sub-Pixel (±0.1px) Tracker/Imprinter: [blank_package_and_track.py](./scripts/blank_package_and_track.py)
- Pluggable 3-Layer Broadcast Audio Mixer: [mix_broadcast_3layer.py](./scripts/mix_broadcast_3layer.py)
- Pre-Audit, AAC `0.00ms` Finalizer & Partial Splice Utility: [verify_and_finalize_mp4.py](./scripts/verify_and_finalize_mp4.py)
