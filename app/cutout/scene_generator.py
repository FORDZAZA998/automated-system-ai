import asyncio
import json
import logging
import re
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from google import genai
from google.genai import types

from app.core.config import PROJECT_ROOT, settings

logger = logging.getLogger(__name__)

VALID_CELESTIALS = {"none", "moon", "sun", "ringed_planet", "twin_planets", "nebula"}
VALID_HORIZONS = {
    "mountains",
    "rolling_hills",
    "forest_silhouette",
    "city_skyline",
    "dunes",
    "craters",
    "temple_roofs",
    "ocean_waves",
}
VALID_GROUNDS = {
    "grass",
    "road",
    "dirt_path",
    "tile_floor",
    "sand",
    "alien_rock",
    "water",
    "wood_floor",
    "snow",
}
VALID_ELEMENTS = {
    "pine_tree",
    "broad_tree",
    "palm_tree",
    "mushroom",
    "bush",
    "rock",
    "crystal",
    "striped_tent",
    "market_stall",
    "shophouse",
    "house",
    "pagoda",
    "castle",
    "lamp_post",
    "lantern_string",
    "signpost",
    "billboard",
    "cloud",
    "ufo",
    "rocket",
    "planet_small",
    "boat",
    "car",
    "campfire",
    "pot_steam",
    "table",
    "bookshelf",
    "window_frame",
    "bench",
    "flower",
    "cactus",
    "coral",
    "iceberg",
    "alien_plant",
}
VALID_ANIMS = {"none", "sway", "bob", "pulse", "drift", "spin"}
VALID_LIGHTING = {"none", "warm_glow", "moonlight", "neon_purple", "sunset"}
VALID_EFFECTS = {"fog", "fireflies", "sparkles", "stars", "rain", "steam", "snow", "spotlight", "paper_grain"}

HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def _safe_hex(val: Any, default: str) -> str:
    s = str(val or "").strip()
    return s if HEX_RE.match(s) else default


def _clamp(val: Any, lo: float, hi: float, default: float) -> float:
    try:
        return max(lo, min(hi, float(val)))
    except Exception:
        return default


def sanitize_blueprint(raw: Any) -> Dict[str, Any]:
    bp = raw if isinstance(raw, dict) else {}

    sky_in = bp.get("sky") if isinstance(bp.get("sky"), dict) else {}
    sky = {
        "top": _safe_hex(sky_in.get("top"), "#1f2e4d"),
        "bottom": _safe_hex(sky_in.get("bottom"), "#3e5884"),
    }

    cel_in = bp.get("celestial") if isinstance(bp.get("celestial"), dict) else {}
    cel_type = str(cel_in.get("type") or "none").strip()
    if cel_type not in VALID_CELESTIALS:
        cel_type = "none"
    celestial = {
        "type": cel_type,
        "x": round(_clamp(cel_in.get("x"), 0.08, 0.92, 0.78), 3),
        "y": round(_clamp(cel_in.get("y"), 0.08, 0.45, 0.22), 3),
        "size": round(_clamp(cel_in.get("size"), 0.5, 1.8, 1.0), 2),
        "color": _safe_hex(cel_in.get("color"), "#fef08a"),
        "ring_color": _safe_hex(cel_in.get("ring_color"), "#f472b6"),
    }

    hills_out: List[Dict[str, Any]] = []
    for h in (bp.get("backdrop_hills") or [])[:3]:
        if not isinstance(h, dict):
            continue
        htype = str(h.get("type") or "rolling_hills").strip()
        if htype not in VALID_HORIZONS:
            htype = "rolling_hills"
        hills_out.append({
            "type": htype,
            "y": round(_clamp(h.get("y"), 0.42, 0.80, 0.66), 3),
            "height": round(_clamp(h.get("height"), 0.08, 0.36, 0.18), 3),
            "color": _safe_hex(h.get("color"), "#2a3c59"),
            "count": int(_clamp(h.get("count"), 3, 12, 5)),
        })

    gnd_in = bp.get("ground") if isinstance(bp.get("ground"), dict) else {}
    gtype = str(gnd_in.get("type") or "grass").strip()
    if gtype not in VALID_GROUNDS:
        gtype = "grass"
    ground = {
        "type": gtype,
        "y": round(_clamp(gnd_in.get("y"), 0.58, 0.85, 0.72), 3),
        "color": _safe_hex(gnd_in.get("color"), "#3a5a40"),
        "accent_color": _safe_hex(gnd_in.get("accent_color"), "#588157"),
    }

    elements_out: List[Dict[str, Any]] = []
    for idx, el in enumerate((bp.get("elements") or [])[:16]):
        if not isinstance(el, dict):
            continue
        etype = str(el.get("type") or "").strip()
        if etype not in VALID_ELEMENTS:
            continue
        anim = str(el.get("anim") or "none").strip()
        if anim not in VALID_ANIMS:
            anim = "none"
        elements_out.append({
            "id": str(el.get("id") or f"el_{idx + 1}_{uuid.uuid4().hex[:4]}"),
            "type": etype,
            "x": round(_clamp(el.get("x"), 0.04, 0.96, 0.5), 3),
            "y": round(_clamp(el.get("y"), 0.10, 0.95, 0.75), 3),
            "scale": round(_clamp(el.get("scale"), 0.4, 2.0, 1.0), 2),
            "color": _safe_hex(el.get("color"), "#3b82f6"),
            "accent": _safe_hex(el.get("accent"), "#f59e0b"),
            "label": str(el.get("label") or "").strip()[:18],
            "flip": bool(el.get("flip", False)),
            "anim": anim,
        })

    light_in = bp.get("lighting") if isinstance(bp.get("lighting"), dict) else {}
    tint = str(light_in.get("tint") or "none").strip()
    if tint not in VALID_LIGHTING:
        tint = "none"

    return {
        "sky": sky,
        "celestial": celestial,
        "backdrop_hills": hills_out,
        "ground": ground,
        "elements": elements_out,
        "lighting": {"tint": tint},
    }


def sanitize_effects(raw_effects: Any) -> List[str]:
    if not isinstance(raw_effects, list):
        return ["paper_grain"]
    out = [str(e).strip() for e in raw_effects if str(e).strip() in VALID_EFFECTS]
    if "paper_grain" not in out:
        out.append("paper_grain")
    return out


def _build_keyword_fallback_blueprint(prompt: str) -> Dict[str, Any]:
    """Instant offline fallback so Prompt-to-Blueprint NEVER fails even if LLM is unavailable."""
    p = (prompt or "").lower()
    if any(k in p for k in ["ดาว", "อวกาศ", "planet", "space", "mars", "galaxy", "ufo", "จักรวาล"]):
        return {
            "suggested_name": "ดาวเคราะห์ในอวกาศ",
            "description": prompt,
            "default_effects": ["stars", "sparkles", "paper_grain"],
            "blueprint": sanitize_blueprint({
                "sky": {"top": "#161133", "bottom": "#3b1d60"},
                "celestial": {"type": "ringed_planet", "x": 0.76, "y": 0.24, "size": 1.35, "color": "#f97316", "ring_color": "#fde047"},
                "backdrop_hills": [
                    {"type": "craters", "y": 0.62, "height": 0.22, "color": "#581c87", "count": 6},
                    {"type": "mountains", "y": 0.72, "height": 0.16, "color": "#7e22ce", "count": 5},
                ],
                "ground": {"type": "alien_rock", "y": 0.73, "color": "#9333ea", "accent_color": "#c084fc"},
                "elements": [
                    {"type": "planet_small", "x": 0.18, "y": 0.20, "scale": 0.85, "color": "#38bdf8", "accent": "#e0f2fe", "anim": "bob"},
                    {"type": "ufo", "x": 0.45, "y": 0.26, "scale": 0.9, "color": "#cbd5e1", "accent": "#22d3ee", "anim": "bob"},
                    {"type": "crystal", "x": 0.14, "y": 0.78, "scale": 1.2, "color": "#22d3ee", "accent": "#67e8f9", "anim": "pulse"},
                    {"type": "crystal", "x": 0.86, "y": 0.82, "scale": 1.35, "color": "#f472b6", "accent": "#fbcfe8", "anim": "pulse"},
                    {"type": "rocket", "x": 0.70, "y": 0.73, "scale": 1.1, "color": "#f8fafc", "accent": "#ef4444", "anim": "none"},
                    {"type": "alien_plant", "x": 0.32, "y": 0.77, "scale": 0.95, "color": "#a855f7", "accent": "#2dd4bf", "anim": "sway"},
                    {"type": "rock", "x": 0.56, "y": 0.84, "scale": 0.85, "color": "#6b21a8", "accent": "#a855f7", "anim": "none"},
                ],
                "lighting": {"tint": "neon_purple"},
            }),
        }

    if any(k in p for k in ["ตลาด", "market", "สตรีทฟู้ด", "อาหาร", "street", "ร้านค้า", "แผง"]):
        return {
            "suggested_name": "ตลาดนัดไทยตอนเย็น",
            "description": prompt,
            "default_effects": ["steam", "paper_grain"],
            "blueprint": sanitize_blueprint({
                "sky": {"top": "#232a4f", "bottom": "#8c4a5c"},
                "celestial": {"type": "moon", "x": 0.85, "y": 0.16, "size": 0.75, "color": "#fef3c7", "ring_color": "#fde047"},
                "backdrop_hills": [
                    {"type": "city_skyline", "y": 0.68, "height": 0.28, "color": "#2b3252", "count": 6},
                ],
                "ground": {"type": "road", "y": 0.73, "color": "#475569", "accent_color": "#facc15"},
                "elements": [
                    {"type": "lantern_string", "x": 0.28, "y": 0.16, "scale": 1.05, "color": "#f97316", "accent": "#facc15", "anim": "sway"},
                    {"type": "lantern_string", "x": 0.74, "y": 0.16, "scale": 1.05, "color": "#fb7185", "accent": "#38bdf8", "anim": "sway"},
                    {"type": "striped_tent", "x": 0.19, "y": 0.75, "scale": 1.15, "color": "#dc2626", "accent": "#fef3c7", "label": "ตลาดนัดไทย", "anim": "none"},
                    {"type": "market_stall", "x": 0.52, "y": 0.77, "scale": 1.15, "color": "#0d9488", "accent": "#fff7ed", "label": "ผัดไทย 50.-", "anim": "none"},
                    {"type": "striped_tent", "x": 0.84, "y": 0.76, "scale": 1.1, "color": "#f59e0b", "accent": "#fef9c3", "label": "ผลไม้สด", "anim": "none"},
                    {"type": "lamp_post", "x": 0.36, "y": 0.74, "scale": 1.0, "color": "#334155", "accent": "#fef08a", "anim": "none"},
                    {"type": "pot_steam", "x": 0.65, "y": 0.79, "scale": 0.8, "color": "#94a3b8", "accent": "#e2e8f0", "anim": "none"},
                ],
                "lighting": {"tint": "warm_glow"},
            }),
        }

    if any(k in p for k in ["ทะเล", "หาด", "beach", "island", "เกาะ", "ocean", "sea"]):
        return {
            "suggested_name": "ชายหาดทะเลสดใส",
            "description": prompt,
            "default_effects": ["paper_grain"],
            "blueprint": sanitize_blueprint({
                "sky": {"top": "#0284c7", "bottom": "#7dd3fc"},
                "celestial": {"type": "sun", "x": 0.80, "y": 0.20, "size": 1.0, "color": "#fde047", "ring_color": "#fb923c"},
                "backdrop_hills": [
                    {"type": "ocean_waves", "y": 0.62, "height": 0.14, "color": "#0369a1", "count": 6},
                    {"type": "ocean_waves", "y": 0.69, "height": 0.12, "color": "#0ea5e9", "count": 5},
                ],
                "ground": {"type": "sand", "y": 0.73, "color": "#f3d59b", "accent_color": "#d9b36c"},
                "elements": [
                    {"type": "cloud", "x": 0.22, "y": 0.18, "scale": 1.0, "color": "#ffffff", "accent": "#e2e8f0", "anim": "drift"},
                    {"type": "cloud", "x": 0.56, "y": 0.14, "scale": 0.85, "color": "#ffffff", "accent": "#e2e8f0", "anim": "drift"},
                    {"type": "boat", "x": 0.58, "y": 0.64, "scale": 0.85, "color": "#f8fafc", "accent": "#2563eb", "anim": "bob"},
                    {"type": "palm_tree", "x": 0.14, "y": 0.78, "scale": 1.2, "color": "#16a34a", "accent": "#84cc16", "anim": "sway"},
                    {"type": "palm_tree", "x": 0.88, "y": 0.80, "scale": 1.15, "color": "#15803d", "accent": "#4ade80", "flip": True, "anim": "sway"},
                    {"type": "striped_tent", "x": 0.74, "y": 0.78, "scale": 0.85, "color": "#f97316", "accent": "#fff7ed", "label": "น้ำมะพร้าว", "anim": "none"},
                ],
                "lighting": {"tint": "none"},
            }),
        }

    # Default lush 2D storybook forest
    return {
        "suggested_name": "ป่าลึกลับยามค่ำคืน",
        "description": prompt,
        "default_effects": ["fog", "fireflies", "paper_grain"],
        "blueprint": sanitize_blueprint({
            "sky": {"top": "#16263b", "bottom": "#2a475e"},
            "celestial": {"type": "moon", "x": 0.77, "y": 0.20, "size": 1.05, "color": "#fef9c3", "ring_color": "#fde047"},
            "backdrop_hills": [
                {"type": "mountains", "y": 0.60, "height": 0.20, "color": "#1f3547", "count": 5},
                {"type": "forest_silhouette", "y": 0.69, "height": 0.18, "color": "#1b3b36", "count": 7},
            ],
            "ground": {"type": "dirt_path", "y": 0.72, "color": "#2d5a3c", "accent_color": "#8c6d4f"},
            "elements": [
                {"type": "pine_tree", "x": 0.10, "y": 0.76, "scale": 1.35, "color": "#1f5940", "accent": "#34d399", "anim": "sway"},
                {"type": "broad_tree", "x": 0.24, "y": 0.74, "scale": 1.15, "color": "#2a6f4e", "accent": "#4ade80", "anim": "sway"},
                {"type": "pine_tree", "x": 0.89, "y": 0.78, "scale": 1.4, "color": "#1c4d38", "accent": "#34d399", "anim": "sway"},
                {"type": "broad_tree", "x": 0.74, "y": 0.73, "scale": 1.1, "color": "#266346", "accent": "#4ade80", "anim": "sway"},
                {"type": "signpost", "x": 0.62, "y": 0.76, "scale": 0.85, "color": "#fef3c7", "accent": "#78350f", "label": "ป่าโบราณ", "anim": "none"},
                {"type": "campfire", "x": 0.44, "y": 0.83, "scale": 0.85, "color": "#f97316", "accent": "#fef08a", "anim": "none"},
                {"type": "mushroom", "x": 0.17, "y": 0.84, "scale": 0.75, "color": "#ef4444", "accent": "#fef9c3", "anim": "none"},
                {"type": "bush", "x": 0.82, "y": 0.85, "scale": 1.0, "color": "#15803d", "accent": "#f43f5e", "anim": "sway"},
            ],
            "lighting": {"tint": "moonlight"},
        }),
    }


def _build_blueprint_llm_prompt() -> str:
    return f"""You are a 2D Paper-Cutout Vector Scene Designer creating editable flat-vector cartoon scene blueprints matching clean Thai 2D animated storytelling style (bold ink outlines, cohesive flat pastel/storybook colors, ZERO photorealism).

Given a user's scene prompt (Thai or English), design a RICH, VISUALLY DISTINCT, BALANCED 2D scene JSON using ONLY the exact allowed component types below:

ALLOWED `celestial.type`: {sorted(VALID_CELESTIALS)}
ALLOWED `backdrop_hills[].type`: {sorted(VALID_HORIZONS)}
ALLOWED `ground.type`: {sorted(VALID_GROUNDS)}
ALLOWED `elements[].type`: {sorted(VALID_ELEMENTS)}
ALLOWED `elements[].anim`: {sorted(VALID_ANIMS)}
ALLOWED `lighting.tint`: {sorted(VALID_LIGHTING)}
ALLOWED `default_effects`: {sorted(VALID_EFFECTS)}

COMPOSITION RULES (CRITICAL!):
1. Pick a harmonious, vibrant 2D storybook color palette (hex #RRGGBB) matching the prompt's time of day and world (e.g., forest greens/teals, warm orange Thai market, cosmic purple/magenta alien planet, bright turquoise beach, snowy icy blue, golden temple dusk).
2. Include 1-2 `backdrop_hills` layers for depth (`y` between 0.56 and 0.72).
3. Place 7-11 well-spaced `elements` across `x` (0.08 to 0.92):
   - Keep the center lower-third (`x` 0.25-0.35 or 0.65-0.75) clean enough for a 2D character to stand in front!
   - Grounded props (`pine_tree`, `broad_tree`, `striped_tent`, `market_stall`, `shophouse`, `house`, `pagoda`, `castle`, `crystal`, `rock`, `bush`, `mushroom`, `campfire`, `signpost`, `lamp_post`, `bench`, `car`, `palm_tree`, `cactus`) should sit near ground `y` (0.72 to 0.88).
   - Sky props (`cloud`, `ufo`, `planet_small`, `lantern_string`) go high (`y` 0.14 to 0.34).
   - Add relevant Thai `label` (max 14 chars) on `signpost`, `billboard`, `market_stall`, `striped_tent`, or `shophouse` when appropriate!
   - Give trees/plants `anim: "sway"`, clouds `anim: "drift"`, UFOs/boats/planets `anim: "bob"`, crystals `anim: "pulse"`.

Return STRICT valid JSON object ONLY:
{{
  "suggested_name": "ชื่อฉากสั้นภาษาไทย",
  "description": "คำอธิบายฉากสั้นๆ ภาษาไทย",
  "default_effects": ["fog", "fireflies", "paper_grain"],
  "blueprint": {{
    "sky": {{"top": "#16263b", "bottom": "#2e4c6b"}},
    "celestial": {{"type": "moon", "x": 0.78, "y": 0.20, "size": 1.0, "color": "#fef9c3", "ring_color": "#fde047"}},
    "backdrop_hills": [
      {{"type": "mountains", "y": 0.60, "height": 0.20, "color": "#1e354d", "count": 5}}
    ],
    "ground": {{"type": "grass", "y": 0.72, "color": "#2f5e41", "accent_color": "#45855c"}},
    "elements": [
      {{"type": "pine_tree", "x": 0.12, "y": 0.76, "scale": 1.3, "color": "#1f5940", "accent": "#34d399", "label": "", "flip": false, "anim": "sway"}}
    ],
    "lighting": {{"tint": "moonlight"}}
  }}
}}"""


def _generate_blueprint_sync(prompt: str, style_mood: Optional[str] = None) -> Dict[str, Any]:
    api_key = settings.get_gemini_api_key()
    if not api_key:
        return _build_keyword_fallback_blueprint(prompt)

    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=30_000))
    primary = settings.get("adapters.llm.model", "gemini-3.5-flash-lite")
    models = [primary]
    for fb in ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemma-4-26b-a4b-it"):
        if fb not in models:
            models.append(fb)

    sys_inst = _build_blueprint_llm_prompt()
    user_in = f"Scene prompt: {prompt.strip()}"
    if style_mood:
        user_in += f"\nPreferred mood/style: {style_mood}"

    for m in models:
        try:
            kwargs: Dict[str, Any] = {
                "model": m,
                "system_instruction": sys_inst,
                "input": user_in,
                "generation_config": {"temperature": 0.75},
            }
            if not m.startswith("gemma-"):
                kwargs["response_format"] = {"type": "text", "mime_type": "application/json"}
            res = client.interactions.create(**kwargs)
            raw = (res.output_text or "").strip()
            if raw.startswith("```"):
                lines = raw.splitlines()
                if lines and lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].strip() == "```":
                    lines = lines[:-1]
                raw = "\n".join(lines).strip()
            if not raw.startswith("{") and "{" in raw and "}" in raw:
                raw = raw[raw.find("{") : raw.rfind("}") + 1]
            parsed = json.loads(raw)
            bp = sanitize_blueprint(parsed.get("blueprint") or parsed)
            if len(bp.get("elements") or []) < 2:
                raise ValueError("Blueprint returned too few elements")
            return {
                "suggested_name": str(parsed.get("suggested_name") or prompt[:28]).strip(),
                "description": str(parsed.get("description") or prompt).strip(),
                "default_effects": sanitize_effects(parsed.get("default_effects")),
                "blueprint": bp,
                "provider": f"gemini_vector ({m})",
            }
        except Exception as e:
            logger.warning(f"[VectorBlueprint] Model '{m}' failed ({str(e)[:120]}), trying next...")

    fb_res = _build_keyword_fallback_blueprint(prompt)
    fb_res["provider"] = "vector_fallback"
    return fb_res


async def generate_vector_blueprint_from_prompt(
    prompt: str,
    name: Optional[str] = None,
    style_mood: Optional[str] = None,
    default_effects_override: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Generate a rich, 100% editable 2D Flat-Vector Paper-Cutout scene blueprint from ANY Thai/English prompt
    in ~2-3 seconds (FREE, zero watermarks, zero cooldown, matches 2D characters seamlessly).
    """
    res = await asyncio.to_thread(_generate_blueprint_sync, prompt, style_mood)
    final_name = (name or "").strip() or res.get("suggested_name") or prompt.strip()[:28]
    effects = sanitize_effects(default_effects_override) if default_effects_override else res.get("default_effects", ["paper_grain"])
    return {
        "name": final_name,
        "description": res.get("description") or prompt.strip(),
        "prompt": prompt.strip(),
        "template": "vector_blueprint",
        "render_type": "vector_blueprint",
        "style_preset": style_mood or "flat_cutout_2d",
        "provider": res.get("provider", "gemini_vector"),
        "default_effects": effects,
        "blueprint": res["blueprint"],
    }


def render_scene_preview_png_sync(scene_record: Dict[str, Any], out_path: Path, width: int = 640, height: int = 360) -> Path:
    """Render a crisp 16:9 PNG thumbnail of a classic or editable vector_blueprint scene using headless Chrome."""
    from playwright.sync_api import sync_playwright

    renderer_path = PROJECT_ROOT / "app" / "cutout" / "renderer.html"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = None
        for ch in ("chrome", "msedge", None):
            try:
                browser = p.chromium.launch(headless=True, channel=ch) if ch else p.chromium.launch(headless=True)
                break
            except Exception:
                continue
        if not browser:
            raise RuntimeError("No Chromium/Chrome/Edge found for preview rendering.")

        page = browser.new_page(viewport={"width": width, "height": height})
        page.goto(renderer_path.as_uri(), wait_until="load")
        page.evaluate(
            """async (payload) => {
                await window.initScene(payload);
                window.renderFrame(1.4, 0.0);
            }""",
            {
                "width": width,
                "height": height,
                "duration": 10.0,
                "scene": scene_record,
                "actors": [],
                "effects": scene_record.get("default_effects") or ["paper_grain"],
                "camera": "static",
            },
        )
        page.screenshot(path=str(out_path))
        browser.close()
    return out_path
