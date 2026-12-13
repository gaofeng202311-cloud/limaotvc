# Prompts, Optical Relighting & Editorial Typography Guide

## 1. AI Optical Relighting (Start-Frame Generation for Hero Products)

Never feed a raw "2D PNG pasted onto a flat photo" straight into Veo 3.1 for luxury hero shots. Use a 2-step approach:
1. Build a clean layout guide (exact bottle scale ~48–52% frame height, centered, upright, top `38–42%` unobstructed sky/void).
2. Run **AI Optical Relighting** (Nano Banana 3 `image-generator` or Google Flow Edit) using the clean product photo (blank if small text; original if minimal logo) as reference so glass refraction, cap reflections, tabletop/water ripples, and splash wrap render as one unified studio photograph.

### Template A — Dark Black-Gold Obsidian Mirror Stage (Opening Hero)
> `Ultra-luxury skincare commercial packshot photograph. Place the exact upright cylindrical product bottle (preserve exact proportions, cap material, and translucent liquid color; pure clean unprinted glass surface if blank mode) standing firmly ON TOP OF a glossy black obsidian mirror tabletop. Show the complete bottom rim resting flush on the mirror surface with a tight contact shadow and immediate crisp vertical reflection fading downward (zero floating gap). Diagonal warm champagne-gold volumetric light shafts pass gracefully behind the bottle, casting soft warm rim reflections along the curved glass and chrome cap. Keep the upper 38% pitch-black studio void completely clean and uncluttered for editorial typography, 8K luxury commercial studio photography.`

### Template B — Bright Glacial Mirror Water Surface Stage (Closing Hero)
> `Edit/generate a bright luxury skincare commercial packshot where the exact upright product bottle stands firmly ON TOP OF a vast, calm, glossy mirror-like glacial water surface from a gentle eye-level studio angle (~6 deg). Do NOT submerge the bottle below a fish-tank cross-section waterline. Show the complete bottom rim resting cleanly on the water surface with delicate concentric ripples and a crisp vertical reflection extending downward. Symmetrical crystal-clear emerald-turquoise water splash wings rise gracefully FROM the water surface behind and around the lower sides of the bottle, staying strictly below cap/shoulder height. Keep the upper 40% vast bright pale icy-blue studio sky completely clear and unobstructed, 8K luxury daylight commercial photography.`

---

## 2. Google Flow Veo 3.1 Anti-Hallucination Prompt Rules

- **NEVER include**:
  - Competitor or brand names (e.g., `"La Mer"`, `"UFACE"`) — causes random text/logo leaks!
  - Hex color codes (`#05303E`) — Veo can render literal hex strings in corners!
  - Uppercase negative slogans (`"NO TEXT"`, `"ZERO WATERMARK"`) — often triggers the exact artifact you forbade! Describe the clean physical material instead (`"pure clean unprinted frosted turquoise glass"`).
- **Keep Bottle Tracking Friendly**:
  - Specify `"stands completely upright, steady, and centered"` + `"smooth, steady, slow cinematic dolly-in"`.
  - Explicitly keep water/splash below shoulder/cap height so the rigid cap + neck seam stays 100% dry and unobstructed for OpenCV sub-pixel tracking (`±0.1px`).
  - For splash packshots, request `"1000fps ultra-slow-motion gentle outward expansion settling into calm concentric ripples"` to prevent Veo from erupting violent X-shaped water jets that melt the cap.
- **Standard Flow Settings**:
  - Mode: `Video → Frames` (Start Frame only, End Frame empty) for product shots; `Video → Text` for pure fluids/botanicals/models.
  - Model: `Veo 3.1 - Lite` (`10 credits/clip`, `9:16`, `x1`) → always click **Download → `1080p Upscaled`**.

---

## 3. Editorial Luxury Typography & Scrim Rules (Remotion)

1. **Font Hierarchy (Luxury Skincare Default)**:
   - Chinese Display / Headlines: `NotoSerifSC-VF` (Light 300 / Regular 400), generous letter-spacing (`0.08em–0.14em`).
   - Hero Numbers (`80,000+`, `3`): `Georgia Italic` (`georgiai.ttf`), warm champagne gold (`#F6E0A8`).
   - English / Fine Print / Specs: `NotoSansSC-VF` (Regular 400 on bright footage, Light 300 only on deep dark voids).
2. **Contrast & Scrims (ZERO Hard Drop Shadows)**:
   - Never use harsh unblurred `+2px` solid black shadows on luxury typography.
   - Over bright specular ribbons/waves: use wide feathered radial dark veil (`radial-gradient(ellipse 90% 30% at 50% 50%, rgba(2,10,16,0.84) 0%, rgba(2,10,16,0.52) 48%, rgba(2,10,16,0) 84%)`).
   - Over erupting burst plumes: shift footage downward (`translateY(145px) scale(1.06)`, `transformOrigin: "center top"`) + feathered obsidian top scrim (`height: 540`) + symmetrical top-center lockup.
   - Over bright daylight sky: add subtle airy radial halo behind deep ocean-teal (`#05303E`) serif text so side splashes never eat characters.
3. **Left-Margin Vertical Disclaimers**:
   - Place at `left: 32`, `fontSize: 15`, `lineHeight: 1.08`, dynamically shifted in `top` per act (`top: 520` dark opening, `top: 760` below water meniscus, `top: 1340` dark neck shadow off model's cheek, `top: 860` below upper splash wings).
4. **Compliance Scrubbing**:
   - Always grep ALL `.tsx` files AND VO script files before final render to verify **zero matches** on prohibited claims (e.g. `光电|修护原理|POST-PROCEDURE|医疗|根治`).
