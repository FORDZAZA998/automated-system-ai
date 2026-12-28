import asyncio
import json
import logging
import shutil
from pathlib import Path
from typing import Dict, Any, List, Optional
from app.adapters import get_visual_adapter, get_voice_adapter
from app.adapters.voice.edge_tts_adapter import (
    EdgeTTSAdapter,
    format_dialogues_to_text,
    parse_dialogue_lines_from_text,
)
from app.core.config import PROJECT_ROOT, settings
from app.cutout.library import (
    PREVIEW_SCENES_DIR,
    get_cutout_scene,
    resolve_asset_path,
    save_cutout_scene,
)
from app.cutout.scene_generator import (
    generate_vector_blueprint_from_prompt,
    render_scene_preview_png_sync,
)

logger = logging.getLogger(__name__)


def get_asset_paths(clip_id: str, scene_number: int) -> Dict[str, Path]:
    temp_dir = settings.path("temp_assets") / clip_id
    temp_dir.mkdir(parents=True, exist_ok=True)
    num_str = f"{scene_number:02d}"
    return {
        "image": temp_dir / f"scene_{num_str}.png",
        "bg_image": temp_dir / f"scene_{num_str}_bg.png",
        "audio": temp_dir / f"scene_{num_str}.mp3",
        "srt": temp_dir / f"scene_{num_str}.srt",
        "meta": temp_dir / f"scene_{num_str}_meta.json",
    }


async def generate_scene_image(clip_id: str, scene_number: int, prompt: str, aspect_ratio: str = "16:9") -> Path:
    paths = get_asset_paths(clip_id, scene_number)
    adapter = get_visual_adapter()
    logger.info(f"Generating image for {clip_id} scene {scene_number}...")
    await adapter.generate_image(prompt, paths["image"], aspect_ratio=aspect_ratio)
    return paths["image"]


async def generate_scene_voice(
    clip_id: str,
    scene_number: int,
    text: str,
    voice_name: Optional[str] = None,
    dialogues: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    paths = get_asset_paths(clip_id, scene_number)
    adapter = get_voice_adapter(override_voice=voice_name)

    if dialogues and isinstance(adapter, EdgeTTSAdapter):
        logger.info(
            f"Generating multi-speaker voice for {clip_id} scene {scene_number} ({len(dialogues)} lines)..."
        )
        voice_res = await adapter.generate_dialogue_speech(dialogues, paths["audio"], paths["srt"])
    else:
        logger.info(
            f"Generating voice for {clip_id} scene {scene_number} (voice: {voice_name or 'default'})..."
        )
        voice_res = await adapter.generate_speech(text, paths["audio"], paths["srt"])

    meta = {
        "scene_number": scene_number,
        "text": text,
        "dialogues": dialogues or [],
        "duration_sec": voice_res["duration_sec"],
        "voice_name": voice_name,
    }
    with open(paths["meta"], "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    return voice_res


async def _ensure_cutout_scene_backdrop(
    clip_id: str,
    scene: Dict[str, Any],
    aspect_ratio: str,
    style_preset: str,
    scene_mode: str,
    save_to_library: bool = False,
    force_regenerate: bool = False,
) -> None:
    """
    Resolve or freshly generate the illustrated AI background for a Cutout2D scene.
    Supports BOTH pre-built library scenes AND on-the-fly Prompt-to-Scene generation.
    """
    scene_num = scene["scene_number"]
    spec = scene.get("cutout_spec") or {}
    if not isinstance(spec, dict):
        spec = {}
    scene["cutout_spec"] = spec

    # 1. If not forced to regenerate, check if a valid blueprint or saved library scene is already referenced
    if not force_regenerate:
        if spec.get("blueprint"):
            return
        sid = spec.get("scene_id")
        if sid:
            lib_scene = get_cutout_scene(sid)
            if lib_scene:
                if lib_scene.get("blueprint"):
                    spec["blueprint"] = lib_scene["blueprint"]
                if lib_scene.get("render_type") == "png" and resolve_asset_path(lib_scene.get("bg_png_path")):
                    spec["bg_png_path"] = lib_scene["bg_png_path"]
                if not spec.get("effects") and lib_scene.get("default_effects"):
                    spec["effects"] = lib_scene["default_effects"]
                logger.info(f"[{clip_id}] Scene {scene_num} using library 2D vector scene: {lib_scene['name']}")
                return

    # 2. Generate a fresh, 100% editable 2D Flat-Vector Blueprint from Prompt (~2-3s, FREE, no watermarks!)
    prompt = (
        spec.get("scene_prompt")
        or scene.get("visual_prompt")
        or "ฉากการ์ตูน 2D วิวธรรมชาติสวยงาม"
    )
    gen_res = await generate_vector_blueprint_from_prompt(
        prompt=prompt,
        name=spec.get("scene_title") or None,
        style_mood=spec.get("style_preset") or style_preset,
        default_effects_override=spec.get("effects") or None,
    )
    spec["blueprint"] = gen_res["blueprint"]
    spec["provider"] = gen_res.get("provider", "gemini_vector")
    if not spec.get("effects"):
        spec["effects"] = gen_res.get("default_effects", ["paper_grain"])

    # 3. Optionally save freshly generated editable vector blueprint into permanent reusable Scene Library
    if save_to_library:
        saved_rec = save_cutout_scene({
            "name": spec.get("scene_title") or gen_res.get("name") or f"ฉาก {scene_num}",
            "category": "blueprint",
            "prompt": prompt,
            "description": gen_res.get("description") or prompt,
            "style_preset": "flat_cutout_2d",
            "aspect_ratio": aspect_ratio,
            "provider": gen_res.get("provider", "gemini_vector"),
            "template": "vector_blueprint",
            "render_type": "vector_blueprint",
            "default_effects": spec.get("effects") or ["paper_grain"],
            "blueprint": gen_res["blueprint"],
        })
        spec["scene_id"] = saved_rec["id"]
        try:
            await asyncio.to_thread(
                render_scene_preview_png_sync,
                saved_rec,
                PREVIEW_SCENES_DIR / f"{saved_rec['id']}.png",
            )
        except Exception as e:
            logger.warning(f"Thumbnail render skipped for {saved_rec['id']}: {e}")


async def generate_all_scene_assets(
    clip_id: str,
    scenes: List[Dict[str, Any]],
    voice_name: Optional[str] = None,
    chain_last_frame: bool = False,
    motion_engine: Optional[str] = None,
    aspect_ratio: str = "16:9",
    style_preset: str = "thai_2d_story",
    scene_mode: str = "auto_prompt",
    save_generated_scenes: bool = False,
) -> List[Dict[str, Any]]:
    results = []
    engine = motion_engine or settings.get("video.motion_engine", "cutout_2d")
    use_chaining = chain_last_frame and engine == "gemini_omni"
    is_cutout = engine == "cutout_2d"

    for scene in scenes:
        scene_num = scene["scene_number"]
        v_prompt = scene.get("visual_prompt", "")
        dialogues = scene.get("dialogues") or None
        n_text = scene.get("narration_text") or (
            format_dialogues_to_text(dialogues) if dialogues else ""
        )
        if dialogues and not scene.get("narration_text"):
            scene["narration_text"] = n_text

        scene_chains = use_chaining and bool(scene.get("chain_from_previous", scene_num > 1))
        paths = get_asset_paths(clip_id, scene_num)

        # Generate TTS voice first (naturally fills cooldown time between AI image requests!)
        voice_res = await generate_scene_voice(
            clip_id,
            scene_num,
            n_text,
            voice_name=voice_name,
            dialogues=dialogues,
        )
        scene["duration_sec"] = round(float(voice_res["duration_sec"]), 2)

        if is_cutout:
            await _ensure_cutout_scene_backdrop(
                clip_id=clip_id,
                scene=scene,
                aspect_ratio=aspect_ratio,
                style_preset=style_preset,
                scene_mode=scene_mode,
                save_to_library=save_generated_scenes,
                force_regenerate=False,
            )
            img_path = paths["image"]
        elif scene_chains:
            img_path = paths["image"]
        else:
            img_path = await generate_scene_image(clip_id, scene_num, v_prompt, aspect_ratio=aspect_ratio)

        results.append({
            "scene_number": scene_num,
            "image_path": str(img_path),
            "audio_path": str(voice_res["audio_path"]),
            "srt_path": str(voice_res["srt_path"]) if voice_res.get("srt_path") else None,
            "duration_sec": voice_res["duration_sec"],
            "visual_prompt": v_prompt,
            "narration_text": n_text,
            "dialogues": dialogues,
            "cutout_spec": scene.get("cutout_spec"),
            "chain_from_previous": scene_chains,
        })
        await asyncio.sleep(0.15)
    return results


async def reroll_scene_asset(
    clip_id: str,
    scene_number: int,
    asset_type: str,
    new_prompt: Optional[str] = None,
    new_text: Optional[str] = None,
    voice_name: Optional[str] = None,
    new_cutout_spec: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    temp_dir = settings.path("temp_assets") / clip_id
    script_file = temp_dir / "script.json"
    if not script_file.exists():
        raise FileNotFoundError(f"Script file for {clip_id} not found.")

    with open(script_file, "r", encoding="utf-8") as f:
        script_data = json.load(f)

    scenes = script_data.get("scenes", [])
    target_scene = next((s for s in scenes if s["scene_number"] == scene_number), None)
    if not target_scene:
        raise ValueError(f"Scene {scene_number} not found in script for {clip_id}")

    prompt_changed = False
    if new_prompt is not None and new_prompt.strip() != (target_scene.get("visual_prompt") or "").strip():
        target_scene["visual_prompt"] = new_prompt.strip()
        prompt_changed = True

    scene_id_changed = False
    if new_cutout_spec is not None:
        old_spec = target_scene.get("cutout_spec") or {}
        old_prompt = old_spec.get("scene_prompt", "")
        new_sp = new_cutout_spec.get("scene_prompt", "")
        if new_sp and new_sp.strip() != old_prompt.strip():
            prompt_changed = True
            new_cutout_spec["scene_id"] = None
            new_cutout_spec["bg_png_path"] = None
            new_cutout_spec["blueprint"] = None
        elif (new_cutout_spec.get("scene_id") or "") != (old_spec.get("scene_id") or ""):
            scene_id_changed = True
            new_cutout_spec["bg_png_path"] = None
            new_cutout_spec["blueprint"] = None
        target_scene["cutout_spec"] = new_cutout_spec

    if new_text:
        target_scene["narration_text"] = new_text
        parsed = parse_dialogue_lines_from_text(new_text)
        if len(parsed) > 1 or (len(parsed) == 1 and parsed[0].get("speaker") != "narrator"):
            target_scene["dialogues"] = parsed
        else:
            target_scene["dialogues"] = []

    prod = script_data.get("product") or {}
    engine = prod.get("motion_engine") or settings.get("video.motion_engine", "cutout_2d")
    ratio = prod.get("aspect_ratio") or settings.get("video.aspect_ratio", "16:9")
    style_preset = prod.get("style_preset") or settings.get("scene_gen.style_preset", "thai_2d_story")

    paths = get_asset_paths(clip_id, scene_number)

    if asset_type in ("image", "both"):
        if engine == "cutout_2d":
            spec = target_scene.get("cutout_spec") or {}
            if new_prompt and not spec.get("scene_prompt"):
                spec["scene_prompt"] = new_prompt
            # If user changed prompt (or no library bg selected), regenerate fresh backdrop from prompt
            await _ensure_cutout_scene_backdrop(
                clip_id=clip_id,
                scene=target_scene,
                aspect_ratio=ratio,
                style_preset=style_preset,
                scene_mode="auto_prompt",
                save_to_library=False,
                force_regenerate=prompt_changed or (not spec.get("scene_id")),
            )
        else:
            await generate_scene_image(clip_id, scene_number, target_scene["visual_prompt"], aspect_ratio=ratio)

    if asset_type in ("voice", "both"):
        v_name = voice_name or prod.get("character", {}).get("voice_name")
        voice_res = await generate_scene_voice(
            clip_id,
            scene_number,
            target_scene["narration_text"],
            voice_name=v_name,
            dialogues=target_scene.get("dialogues") or None,
        )
        target_scene["duration_sec"] = round(float(voice_res["duration_sec"]), 2)

    with open(script_file, "w", encoding="utf-8") as f:
        json.dump(script_data, f, ensure_ascii=False, indent=2)

    return {
        "status": "success",
        "clip_id": clip_id,
        "scene_number": scene_number,
        "rerolled": asset_type,
        "paths": {k: str(v) for k, v in paths.items()},
    }
