import asyncio
import base64
import logging
import mimetypes
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.adapters.motion.base import BaseMotionAdapter
from app.core.config import PROJECT_ROOT, settings
from app.cutout.audio_envelope import compute_audio_envelope
from app.cutout.library import (
    get_cutout_character,
    get_cutout_scene,
    list_cutout_characters,
    resolve_asset_path,
)

logger = logging.getLogger(__name__)

RENDERER_HTML = PROJECT_ROOT / "app" / "cutout" / "renderer.html"


def get_target_dimensions(aspect_ratio: Optional[str] = None) -> Tuple[int, int]:
    ratio = (aspect_ratio or settings.get("video.aspect_ratio", "16:9") or "16:9").strip()
    if ratio == "9:16":
        return (1080, 1920)
    return (1920, 1080)


def _file_to_data_uri(path: Optional[Path]) -> Optional[str]:
    if not path or not path.exists():
        return None
    mime, _ = mimetypes.guess_type(str(path))
    mime = mime or "image/png"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _build_render_payload(
    cutout_spec: Optional[Dict[str, Any]],
    duration_sec: float,
    width: int,
    height: int,
    scene_number: int = 1,
    lead_character_id: Optional[str] = None,
) -> Dict[str, Any]:
    spec = dict(cutout_spec or {})

    req_scene_id = spec.get("scene_id")
    scene_obj = None
    if req_scene_id:
        scene_obj = get_cutout_scene(req_scene_id) or get_cutout_scene(f"scene_{req_scene_id}")
    if spec.get("blueprint"):
        # On-the-fly or customized editable 2D Flat-Vector Blueprint
        scene_obj = {
            "id": req_scene_id or f"blueprint_scene_{scene_number:02d}",
            "name": spec.get("scene_title") or f"ฉาก {scene_number}",
            "template": "vector_blueprint",
            "render_type": "vector_blueprint",
            "palette": spec.get("palette") or {},
            "blueprint": spec["blueprint"],
            "default_effects": spec.get("effects") or ["paper_grain"],
        }
    elif not scene_obj:
        scene_obj = {
            "id": req_scene_id or f"scene_{scene_number:02d}",
            "template": "story_studio",
            "render_type": "vector",
            "palette": {},
            "default_effects": ["paper_grain"],
        }

    # Resolve backdrop image ONLY for uploaded PNG scenes
    bg_src = None
    if scene_obj.get("render_type") == "png":
        bg_path = resolve_asset_path(spec.get("bg_png_path")) or resolve_asset_path(scene_obj.get("bg_png_path"))
        bg_src = _file_to_data_uri(bg_path)

    prop_path = resolve_asset_path(spec.get("prop_png_path")) or resolve_asset_path(scene_obj.get("prop_png_path"))
    prop_src = _file_to_data_uri(prop_path)

    # Resolve Actors from reusable 10-character library
    all_chars = list_cutout_characters()
    lead_char = (
        get_cutout_character(lead_character_id)
        if lead_character_id
        else (all_chars[0] if all_chars else None)
    )

    shot_type = spec.get("shot_type") or "medium"
    spec_actors = spec.get("actors")
    if spec_actors is None:
        if shot_type == "none" or not lead_char:
            spec_actors = []
        else:
            is_portrait = height > width
            side_x = 0.50 if is_portrait else (0.27 if scene_number % 2 == 1 else 0.73)
            spec_actors = [{
                "character_id": lead_char["id"],
                "x": side_x,
                "shot_type": shot_type,
                "action": "talk",
                "expression": "neutral",
                "facing": "right" if side_x <= 0.5 else "left",
                "speaking": True,
            }]

    resolved_actors: List[Dict[str, Any]] = []
    is_portrait = height > width
    for idx, sa in enumerate(spec_actors):
        cid = sa.get("character_id") or (lead_char["id"] if lead_char else "")
        char_def = get_cutout_character(cid) or lead_char
        if not char_def:
            continue
        merged = dict(char_def)
        actor_shot = sa.get("shot_type") or shot_type
        default_x = (0.27 if idx == 0 else 0.73) if not is_portrait else (0.50 if len(spec_actors) == 1 else (0.32 if idx == 0 else 0.68))

        raw_x = float(sa.get("x", default_x))
        if is_portrait:
            # Keep solo character nicely centered on vertical 9:16 screens; clamp dual actors inside safe margins
            merged["x"] = 0.50 if len(spec_actors) == 1 else max(0.28, min(0.72, raw_x))
        else:
            merged["x"] = raw_x
        if "y" in sa and sa["y"] is not None:
            merged["y"] = float(sa["y"])
        merged["shot_type"] = actor_shot
        merged["scale"] = float(sa.get("scale", 1.0))
        merged["action"] = sa.get("action") or "talk"
        merged["expression"] = sa.get("expression") or "neutral"
        merged["facing"] = sa.get("facing") or ("right" if merged["x"] <= 0.5 else "left")
        merged["speaking"] = sa.get("speaking", idx == 0)

        if merged.get("render_type") == "png" and merged.get("png_path"):
            merged["png_src"] = _file_to_data_uri(resolve_asset_path(merged["png_path"]))
        resolved_actors.append(merged)

    return {
        "width": width,
        "height": height,
        "duration": float(duration_sec),
        "scene": scene_obj,
        "shot_type": shot_type,
        "actors": resolved_actors,
        "camera": spec.get("camera") or ("slow_zoom_in" if scene_number % 2 == 1 else "pan_right"),
        "effects": spec.get("effects") or scene_obj.get("default_effects") or ["paper_grain"],
        "info_card": spec.get("info_card"),
        "hud": spec.get("hud"),
        "sign_text": spec.get("sign_text") or "",
        "boat_name": spec.get("boat_name") or "",
        "bg_image_src": bg_src,
        "prop_image_src": prop_src,
    }


def _launch_chromium(playwright):
    for channel in ("chrome", "msedge", None):
        try:
            kwargs = {
                "headless": True,
                "args": [
                    "--disable-gpu-sandbox",
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--autoplay-policy=no-user-gesture-required",
                ],
            }
            if channel:
                kwargs["channel"] = channel
            return playwright.chromium.launch(**kwargs)
        except Exception as e:
            logger.debug(f"Playwright launch channel={channel} failed: {e}")
    raise RuntimeError("Could not launch Chrome/Edge/Chromium via Playwright for 2D Cutout rendering.")


class Cutout2DMotionAdapter(BaseMotionAdapter):
    """
    Hybrid AI-Prompt Backdrop + 2D Paper-Cutout Motion Engine powered by Playwright + FFmpeg pipe.
    """

    def _render_scene_sync(
        self,
        image_path: Path,
        audio_path: Path,
        output_video_path: Path,
        duration_sec: float,
        scene_number: int,
        ass_subtitle_path: Optional[Path],
        cutout_spec: Optional[Dict[str, Any]],
        aspect_ratio: str,
        lead_character_id: Optional[str],
    ) -> Path:
        from playwright.sync_api import sync_playwright
        from app.pipeline.composer import find_ffmpeg

        target_w, target_h = get_target_dimensions(aspect_ratio)
        render_w, render_h = (1280, 720) if target_w >= target_h else (720, 1280)

        fps = int(settings.get("video.cutout_fps", 24) or 24)
        total_frames = max(fps, int(round(duration_sec * fps)))

        envelope = compute_audio_envelope(audio_path, fps=fps)
        payload = _build_render_payload(
            cutout_spec=cutout_spec,
            duration_sec=duration_sec,
            width=render_w,
            height=render_h,
            scene_number=scene_number,
            lead_character_id=lead_character_id,
        )

        ffmpeg_bin = find_ffmpeg()
        output_video_path.parent.mkdir(parents=True, exist_ok=True)
        image_path.parent.mkdir(parents=True, exist_ok=True)

        vf_parts = [f"scale={target_w}:{target_h}:flags=lanczos", "setsar=1"]
        if ass_subtitle_path and ass_subtitle_path.exists() and settings.get("subtitles.enabled", True):
            escaped_ass = str(ass_subtitle_path).replace("\\", "/").replace(":", "\\:")
            vf_parts.append(f"subtitles='{escaped_ass}'")
        vf_str = ",".join(vf_parts)

        ffmpeg_cmd = [
            ffmpeg_bin, "-y",
            "-v", "error",
            "-f", "image2pipe",
            "-vcodec", "mjpeg",
            "-framerate", str(fps),
            "-i", "pipe:0",
            "-i", str(audio_path),
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-vf", vf_str,
            "-r", "30",
            "-c:v", "libx264", "-preset", "fast", "-crf", "19",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
            "-pix_fmt", "yuv420p",
            "-shortest",
            str(output_video_path),
        ]

        logger.info(
            f"[Cutout2D] Rendering scene {scene_number} (has_ai_bg={bool(payload.get('bg_image_src'))}, "
            f"shot={payload.get('shot_type')}, {target_w}x{target_h}, {duration_sec:.1f}s, {total_frames} frames)..."
        )

        thumb_frame_idx = min(total_frames - 1, max(1, int(fps * 1.4)))
        ffmpeg_err_log = output_video_path.with_suffix(".ffmpeg.log")

        with sync_playwright() as p:
            browser = _launch_chromium(p)
            try:
                page = browser.new_page(viewport={"width": render_w, "height": render_h})
                page.goto(RENDERER_HTML.as_uri(), wait_until="load")
                page.evaluate("async (pl) => await window.initScene(pl)", payload)

                with open(ffmpeg_err_log, "wb") as err_f:
                    ff_proc = subprocess.Popen(
                        ffmpeg_cmd,
                        stdin=subprocess.PIPE,
                        stdout=subprocess.DEVNULL,
                        stderr=err_f,
                    )

                    assert ff_proc.stdin is not None
                    try:
                        for frame_idx in range(total_frames):
                            t_sec = frame_idx / float(fps)
                            amp = envelope[frame_idx] if frame_idx < len(envelope) else 0.0
                            data_url = page.evaluate(
                                "([t, a]) => window.renderFrameJpeg(t, a, 0.90)",
                                [t_sec, amp],
                            )
                            jpeg_bytes = base64.b64decode(data_url.split(",", 1)[1])
                            ff_proc.stdin.write(jpeg_bytes)

                            if frame_idx == thumb_frame_idx:
                                png_url = page.evaluate("() => document.getElementById('stage').toDataURL('image/png')")
                                image_path.write_bytes(base64.b64decode(png_url.split(",", 1)[1]))
                    finally:
                        try:
                            ff_proc.stdin.close()
                        except Exception:
                            pass

                    ret = ff_proc.wait()

                if ret != 0:
                    err_txt = ffmpeg_err_log.read_text(encoding="utf-8", errors="replace") if ffmpeg_err_log.exists() else ""
                    raise RuntimeError(f"FFmpeg Cutout2D pipe failed (code={ret}): {err_txt[-600:]}")
                try:
                    ffmpeg_err_log.unlink(missing_ok=True)
                except Exception:
                    pass
            finally:
                browser.close()

        logger.info(f"[Cutout2D] Scene {scene_number} rendered -> {output_video_path.name}")
        return output_video_path

    async def create_motion_clip(
        self,
        image_path: Path,
        audio_path: Path,
        output_video_path: Path,
        duration_sec: float,
        scene_number: int = 1,
        prompt: Optional[str] = None,
        ass_subtitle_path: Optional[Path] = None,
        reference_images: Optional[List[Path]] = None,
        cutout_spec: Optional[Dict[str, Any]] = None,
        aspect_ratio: str = "16:9",
        lead_character_id: Optional[str] = None,
    ) -> Path:
        return await asyncio.to_thread(
            self._render_scene_sync,
            image_path,
            audio_path,
            output_video_path,
            duration_sec,
            scene_number,
            ass_subtitle_path,
            cutout_spec,
            aspect_ratio,
            lead_character_id,
        )
