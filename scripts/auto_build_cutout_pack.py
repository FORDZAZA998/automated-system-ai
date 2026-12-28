import base64
import logging
import sys
import time
from pathlib import Path
from typing import Dict, Any, List

from PIL import Image, ImageDraw, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.adapters.motion.cutout_2d_adapter import RENDERER_HTML, _launch_chromium, _file_to_data_uri
from app.cutout.library import (
    PREVIEW_CHARS_DIR,
    PREVIEW_SCENES_DIR,
    PREVIEWS_DIR,
    clear_legacy_vector_scenes,
    list_cutout_characters,
    list_cutout_scenes,
    resolve_asset_path,
    sync_starter_characters,
)

logger = logging.getLogger(__name__)


def _load_thai_font(size: int = 20):
    candidates = [
        r"C:\Windows\Fonts\leelawdb.ttf",
        r"C:\Windows\Fonts\leelawui.ttf",
        r"C:\Windows\Fonts\tahomabd.ttf",
        r"C:\Windows\Fonts\tahoma.ttf",
    ]
    for fp in candidates:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _build_contact_sheet(
    items: List[Dict[str, Any]],
    img_dir: Path,
    out_path: Path,
    cols: int,
    cell_w: int,
    cell_h: int,
    is_char: bool = True,
) -> Path:
    rows = max(1, (len(items) + cols - 1) // cols)
    pad = 16
    label_h = 34
    sheet_w = pad + cols * (cell_w + pad)
    sheet_h = pad + rows * (cell_h + label_h + pad)

    sheet = Image.new("RGB", (sheet_w, sheet_h), (15, 23, 42))
    draw = ImageDraw.Draw(sheet)
    font = _load_thai_font(18)

    for idx, item in enumerate(items):
        r = idx // cols
        c = idx % cols
        x = pad + c * (cell_w + pad)
        y = pad + r * (cell_h + label_h + pad)
        img_file = img_dir / f"{item['id']}.png"
        if img_file.exists():
            with Image.open(img_file) as im:
                thumb = im.convert("RGB").resize((cell_w, cell_h), Image.Resampling.LANCZOS)
                sheet.paste(thumb, (x, y))
        draw.rectangle([x, y, x + cell_w - 1, y + cell_h - 1], outline=(71, 85, 105), width=2)
        if is_char:
            g_lbl = "ชาย" if item.get("gender") == "male" else "หญิง"
            tag = f"[{g_lbl}] {idx + 1}. {item.get('name', item['id'])}"
        else:
            tag = f"{idx + 1}. {item.get('name', item['id'])}"
        draw.text((x + 4, y + cell_h + 6), tag[:36], fill=(241, 245, 249), font=font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="PNG")
    return out_path


def run_auto_build_pack(overwrite_defaults: bool = True) -> Dict[str, Any]:
    """
    Sync 10 distinct characters (5M/5F) AND 8 crisp 2D Flat-Vector starter scenes
    (5 classic reference scenes + 3 editable blueprint worlds: Forest, Thai Market, Alien Planet),
    remove old dark photorealistic ai_prompt scenes, and render crisp PNG thumbnails for all.
    """
    t0 = time.time()
    removed_ai_photos = clear_legacy_vector_scenes()
    sync_starter_characters(overwrite_defaults=overwrite_defaults, remove_ai_photo_scenes=True)
    characters = list_cutout_characters()
    scenes = list_cutout_scenes()

    PREVIEW_CHARS_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_SCENES_DIR.mkdir(parents=True, exist_ok=True)
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = _launch_chromium(p)
        try:
            # 1. Render all Character portraits
            char_page = browser.new_page(viewport={"width": 480, "height": 520})
            char_page.goto(RENDERER_HTML.as_uri(), wait_until="load")

            for ch in characters:
                actor = dict(ch)
                actor.update({
                    "x": 0.50,
                    "y": 0.56,
                    "shot_type": "wide",
                    "scale": 1.40,
                    "action": "talk",
                    "expression": "happy",
                    "facing": "right",
                    "speaking": True,
                })
                if actor.get("render_type") == "png" and actor.get("png_path"):
                    actor["png_src"] = _file_to_data_uri(resolve_asset_path(actor["png_path"]))

                is_male = ch.get("gender") == "male"
                payload = {
                    "width": 480,
                    "height": 520,
                    "duration": 5.0,
                    "scene": {
                        "id": "portrait_stage",
                        "template": "portrait_card",
                        "render_type": "vector",
                        "palette": {
                            "wall_top": "#172542" if is_male else "#331b3d",
                            "wall_bottom": "#0b1222" if is_male else "#160d20",
                            "halo": "rgba(56, 189, 248, 0.34)" if is_male else "rgba(244, 114, 182, 0.34)",
                        },
                        "default_effects": ["paper_grain"],
                    },
                    "actors": [actor],
                    "camera": "static",
                    "effects": ["paper_grain"],
                    "info_card": None,
                }
                char_page.evaluate("async (pl) => await window.initScene(pl)", payload)
                char_page.evaluate("() => window.renderFrame(1.1, 0.18)")
                png_url = char_page.evaluate("() => document.getElementById('stage').toDataURL('image/png')")
                out_file = PREVIEW_CHARS_DIR / f"{ch['id']}.png"
                out_file.write_bytes(base64.b64decode(png_url.split(",", 1)[1]))

            # 2. Render all 2D Vector & Blueprint Scene thumbnails (640x360)
            scene_page = browser.new_page(viewport={"width": 640, "height": 360})
            scene_page.goto(RENDERER_HTML.as_uri(), wait_until="load")

            for sc in scenes:
                if sc.get("render_type") == "png" and resolve_asset_path(sc.get("bg_png_path")):
                    continue
                payload = {
                    "width": 640,
                    "height": 360,
                    "duration": 10.0,
                    "scene": sc,
                    "actors": [],
                    "camera": "static",
                    "effects": sc.get("default_effects") or ["paper_grain"],
                    "info_card": None,
                }
                scene_page.evaluate("async (pl) => await window.initScene(pl)", payload)
                scene_page.evaluate("() => window.renderFrame(1.4, 0.0)")
                png_url = scene_page.evaluate("() => document.getElementById('stage').toDataURL('image/png')")
                out_file = PREVIEW_SCENES_DIR / f"{sc['id']}.png"
                out_file.write_bytes(base64.b64decode(png_url.split(",", 1)[1]))
        finally:
            browser.close()

    char_sheet = _build_contact_sheet(
        characters[:10], PREVIEW_CHARS_DIR, PREVIEWS_DIR / "contact_sheet_characters_10.png",
        cols=5, cell_w=240, cell_h=260, is_char=True,
    )
    scene_sheet = _build_contact_sheet(
        scenes[:8], PREVIEW_SCENES_DIR, PREVIEWS_DIR / "contact_sheet_scenes_vector.png",
        cols=4, cell_w=320, cell_h=180, is_char=False,
    )

    elapsed = round(time.time() - t0, 2)
    return {
        "status": "ok",
        "removed_ai_photos": removed_ai_photos,
        "characters_count": len(characters),
        "male_count": sum(1 for c in characters if c.get("gender") == "male"),
        "female_count": sum(1 for c in characters if c.get("gender") == "female"),
        "scenes_count": len(scenes),
        "elapsed_sec": elapsed,
        "char_contact_sheet": str(char_sheet),
        "scene_contact_sheet": str(scene_sheet),
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    res = run_auto_build_pack(overwrite_defaults=True)
    print(f"DONE in {res['elapsed_sec']}s | Chars={res['characters_count']} | VectorScenes={res['scenes_count']} | RemovedOldAI={res['removed_ai_photos']}", flush=True)
