import json
import shutil
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List
from app.core.config import settings
from app.core.db import update_job_status, update_job_script, get_job, list_jobs, delete_job
from app.cutout.library import get_cutout_character
from app.cutout.web_fetcher import fetch_web_article_text
from app.pipeline.script_generator import generate_and_save_script
from app.pipeline.asset_generator import (
    generate_all_scene_assets,
    generate_scene_image,
    reroll_scene_asset,
    get_asset_paths,
)
from app.pipeline.composer import (
    compose_scene_video,
    prepare_real_clip,
    assemble_full_video,
    extract_last_frame,
)

logger = logging.getLogger(__name__)


def _collect_anchor_references(
    char_obj: Optional[Dict[str, Any]],
    bg_obj: Optional[Dict[str, Any]],
    first_scene_img: Optional[Path] = None,
) -> List[Path]:
    refs: List[Path] = []
    if first_scene_img and first_scene_img.exists():
        refs.append(first_scene_img)
    if char_obj and char_obj.get("avatar_path"):
        p = Path(char_obj["avatar_path"])
        if p.exists():
            refs.append(p)
    if bg_obj and bg_obj.get("preview_path"):
        p = Path(bg_obj["preview_path"])
        if p.exists():
            refs.append(p)
    return refs


async def run_video_pipeline(
    job_id: str,
    product_info: Dict[str, Any],
    real_clip_filename: Optional[str] = None,
) -> Dict[str, Any]:
    try:
        update_job_status(job_id, "processing")
        temp_dir = settings.path("temp_assets") / job_id
        temp_dir.mkdir(parents=True, exist_ok=True)

        # Load legacy character/background or Cutout Studio lead character
        from app.core.db import get_character, get_background
        job_info = get_job(job_id) or {}
        char_id = product_info.get("lead_character_id") or job_info.get("character_id")
        bg_id = job_info.get("background_id")

        cutout_lead = get_cutout_character(char_id) if char_id else None
        char_obj = get_character(char_id) if (char_id and not cutout_lead) else None
        bg_obj = get_background(bg_id) if bg_id else None
        if char_obj:
            product_info["character"] = char_obj
        if bg_obj:
            product_info["background"] = bg_obj

        mode = product_info.get("mode") or settings.get("content_mode", "cutout_story")
        motion_engine = (
            product_info.get("motion_engine")
            or ("cutout_2d" if mode == "cutout_story" else settings.get("video.motion_engine", "cutout_2d"))
        )
        aspect_ratio = product_info.get("aspect_ratio") or settings.get("video.aspect_ratio", "16:9")
        product_info["motion_engine"] = motion_engine
        product_info["aspect_ratio"] = aspect_ratio

        # Fetch web article text automatically if source_url is provided
        source_url = (product_info.get("source_url") or "").strip()
        if source_url and not product_info.get("source_notes"):
            try:
                logger.info(f"[{job_id}] Fetching online reference from {source_url}...")
                article = await fetch_web_article_text(source_url)
                fetched_text = f"Title: {article.get('title', '')}\nSummary: {article.get('description', '')}\nContent: {article.get('content', '')}"
                product_info["source_notes"] = fetched_text
            except Exception as web_err:
                logger.warning(f"[{job_id}] Could not fetch source_url ({web_err}); continuing with prompt text.")

        voice_override = (
            cutout_lead.get("voice_name")
            if cutout_lead
            else (char_obj.get("voice_name") if char_obj else None)
        )
        chain_last_frame = (
            bool(product_info["chain_last_frame"])
            if "chain_last_frame" in product_info and product_info["chain_last_frame"] is not None
            else bool(settings.get("video.chain_last_frame", False))
        )
        smooth_transition = (
            bool(product_info["smooth_transition"])
            if "smooth_transition" in product_info and product_info["smooth_transition"] is not None
            else bool(settings.get("video.smooth_transition", True))
        )

        # 1. Generate Script
        logger.info(f"[{job_id}] Generating {mode} script (engine={motion_engine}, ratio={aspect_ratio})...")
        scenes = await generate_and_save_script(job_id, product_info)
        update_job_script(job_id, {"scenes": scenes, "product": product_info})

        # 2. Generate Scene Assets (Voices + Prompt-to-Scene illustrated backdrops)
        logger.info(f"[{job_id}] Generating scene assets & multi-speaker TTS narration...")
        scene_assets = await generate_all_scene_assets(
            job_id,
            scenes,
            voice_name=voice_override,
            chain_last_frame=chain_last_frame,
            motion_engine=motion_engine,
            aspect_ratio=aspect_ratio,
            style_preset=product_info.get("style_preset") or settings.get("scene_gen.style_preset", "thai_2d_story"),
            scene_mode=product_info.get("scene_mode") or "auto_prompt",
            save_generated_scenes=bool(product_info.get("save_generated_scenes", False)),
        )

        script_file = temp_dir / "script.json"
        with open(script_file, "w", encoding="utf-8") as sf:
            json.dump({"clip_id": job_id, "product": product_info, "scenes": scenes}, sf, ensure_ascii=False, indent=2)
        update_job_script(job_id, {"scenes": scenes, "product": product_info})

        # 3. Render Each Scene Video
        logger.info(f"[{job_id}] Rendering {len(scene_assets)} scene MP4s with {motion_engine} ({aspect_ratio})...")
        scene_video_paths: List[Path] = []
        prev_clean_video: Optional[Path] = None
        first_scene_img: Optional[Path] = None

        for asset in scene_assets:
            s_num = asset["scene_number"]
            s_img = Path(asset["image_path"])
            s_out = temp_dir / f"scene_{s_num:02d}_rendered.mp4"
            s_raw_omni = temp_dir / f"scene_{s_num:02d}_omni_raw.mp4"
            srt_p = Path(asset["srt_path"]) if asset.get("srt_path") else None
            should_chain = bool(asset.get("chain_from_previous", False))

            if motion_engine != "cutout_2d":
                if should_chain and prev_clean_video and prev_clean_video.exists():
                    logger.info(f"[{job_id}] Chaining Scene {s_num} start frame from {prev_clean_video.name}...")
                    extract_last_frame(prev_clean_video, s_img)
                elif not s_img.exists():
                    await generate_scene_image(job_id, s_num, asset.get("visual_prompt") or "", aspect_ratio=aspect_ratio)

            if s_num == 1 and s_img.exists():
                first_scene_img = s_img

            ref_images = (
                _collect_anchor_references(char_obj, bg_obj, first_scene_img if should_chain else None)
                if (motion_engine != "cutout_2d" and (should_chain or char_obj or bg_obj))
                else None
            )

            await compose_scene_video(
                image_path=s_img,
                audio_path=Path(asset["audio_path"]),
                output_video_path=s_out,
                srt_path=srt_p,
                scene_number=s_num,
                prompt=asset.get("visual_prompt"),
                reference_images=ref_images,
                cutout_spec=asset.get("cutout_spec"),
                aspect_ratio=aspect_ratio,
                lead_character_id=char_id,
                motion_engine_override=motion_engine,
            )
            scene_video_paths.append(s_out)

            if s_raw_omni.exists():
                prev_clean_video = s_raw_omni
            else:
                prev_clean_video = s_out

        # 4. Process Real Product Clip (if provided)
        real_clip_prepared = None
        if real_clip_filename:
            raw_real_clip = settings.path("real_clips") / real_clip_filename
            if raw_real_clip.exists():
                logger.info(f"[{job_id}] Preparing real clip: {real_clip_filename}")
                real_clip_prepared = temp_dir / "real_clip_prepared.mp4"
                await prepare_real_clip(raw_real_clip, real_clip_prepared, max_duration=4.0, aspect_ratio=aspect_ratio)
            else:
                logger.warning(f"Real clip file not found at {raw_real_clip}")

        # 5. Assemble Full Video (xfade + acrossfade + BGM + Anti-Ban)
        logger.info(f"[{job_id}] Assembling full video ({aspect_ratio}, smooth_transition={smooth_transition})...")
        final_video = await assemble_full_video(
            clip_id=job_id,
            scene_videos=scene_video_paths,
            real_clip_path=real_clip_prepared,
            apply_anti_ban=settings.get("anti_ban.enabled", True),
            smooth_transition=smooth_transition,
            aspect_ratio=aspect_ratio,
        )

        update_job_status(job_id, "pending", preview_path=str(final_video))
        logger.info(f"[{job_id}] Pipeline completed successfully. Status: PENDING QC")

        return {
            "status": "success",
            "job_id": job_id,
            "preview_video": str(final_video),
            "scenes": scenes,
        }

    except Exception as e:
        logger.error(f"[{job_id}] Pipeline failed: {e}", exc_info=True)
        update_job_status(job_id, "failed", error=str(e))
        raise


async def reroll_pipeline(
    job_id: str,
    scene_number: int,
    asset_type: str,
    new_prompt: Optional[str] = None,
    new_text: Optional[str] = None,
    new_cutout_spec: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    try:
        update_job_status(job_id, "processing")
        temp_dir = settings.path("temp_assets") / job_id

        logger.info(f"[{job_id}] Partial Re-roll: Scene {scene_number} ({asset_type})")
        await reroll_scene_asset(
            job_id, scene_number, asset_type, new_prompt, new_text, new_cutout_spec=new_cutout_spec
        )

        script_file = temp_dir / "script.json"
        updated_script: Dict[str, Any] = {}
        if script_file.exists():
            with open(script_file, "r", encoding="utf-8") as sf:
                updated_script = json.load(sf)
            update_job_script(job_id, updated_script)

        prod = updated_script.get("product") or {}
        scenes = updated_script.get("scenes", [])
        target_scene = next((s for s in scenes if s["scene_number"] == scene_number), {})

        motion_engine = prod.get("motion_engine") or settings.get("video.motion_engine", "cutout_2d")
        aspect_ratio = prod.get("aspect_ratio") or settings.get("video.aspect_ratio", "16:9")
        lead_char_id = prod.get("lead_character_id") or prod.get("character_id")

        paths = get_asset_paths(job_id, scene_number)
        s_out = temp_dir / f"scene_{scene_number:02d}_rendered.mp4"
        first_scene_img = temp_dir / "scene_01.png"
        ref_images = (
            _collect_anchor_references(prod.get("character"), prod.get("background"), first_scene_img if scene_number > 1 else None)
            if motion_engine != "cutout_2d"
            else None
        )

        await compose_scene_video(
            image_path=paths["image"],
            audio_path=paths["audio"],
            output_video_path=s_out,
            srt_path=paths["srt"] if paths["srt"].exists() else None,
            scene_number=scene_number,
            prompt=new_prompt or target_scene.get("visual_prompt"),
            reference_images=ref_images,
            cutout_spec=target_scene.get("cutout_spec"),
            aspect_ratio=aspect_ratio,
            lead_character_id=lead_char_id,
            motion_engine_override=motion_engine,
        )

        scene_video_paths: List[Path] = []
        for s in scenes:
            s_num = s["scene_number"]
            s_file = temp_dir / f"scene_{s_num:02d}_rendered.mp4"
            if s_file.exists():
                scene_video_paths.append(s_file)

        real_clip_prepared = temp_dir / "real_clip_prepared.mp4"
        real_clip_path = real_clip_prepared if real_clip_prepared.exists() else None

        final_video = await assemble_full_video(
            clip_id=job_id,
            scene_videos=scene_video_paths,
            real_clip_path=real_clip_path,
            apply_anti_ban=settings.get("anti_ban.enabled", True),
            aspect_ratio=aspect_ratio,
        )

        update_job_status(job_id, "pending", preview_path=str(final_video))
        return {"status": "success", "job_id": job_id, "preview_video": str(final_video)}

    except Exception as e:
        logger.error(f"[{job_id}] Re-roll failed: {e}", exc_info=True)
        update_job_status(job_id, "pending", error=f"Re-roll error: {str(e)}")
        raise


def approve_video(job_id: str) -> Dict[str, Any]:
    pending_file = settings.path("pending") / f"{job_id}.mp4"
    ready_dir = settings.path("ready")
    ready_dir.mkdir(parents=True, exist_ok=True)
    ready_target = ready_dir / f"{job_id}.mp4"

    if not pending_file.exists():
        temp_preview = settings.path("temp_assets") / job_id / "final_preview.mp4"
        if temp_preview.exists():
            shutil.copy2(temp_preview, ready_target)
        else:
            raise FileNotFoundError(f"Pending video for {job_id} not found.")
    else:
        shutil.move(pending_file, ready_target)

    update_job_status(job_id, "approved", preview_path=str(ready_target))
    return {"status": "approved", "file": str(ready_target)}


def _safe_unlink(path: Path) -> None:
    if not path.exists():
        return
    import time
    for _ in range(4):
        try:
            path.unlink()
            return
        except PermissionError:
            time.sleep(0.15)
        except Exception as e:
            logger.warning(f"Could not unlink {path}: {e}")
            return
    logger.warning(f"File still locked by OS/browser stream, skipped immediate unlink: {path}")


def reject_video(job_id: str) -> Dict[str, Any]:
    _safe_unlink(settings.path("pending") / f"{job_id}.mp4")

    temp_dir = settings.path("temp_assets") / job_id
    if temp_dir.exists():
        shutil.rmtree(temp_dir, ignore_errors=True)

    update_job_status(job_id, "rejected")
    return {"status": "rejected", "job_id": job_id}


def delete_video_job(job_id: str, include_ready: bool = False) -> Dict[str, Any]:
    """Permanently delete a job record from SQLite and remove its pending/temp video files."""
    # Delete DB row first so UI list updates reliably even if browser still holds a streaming file handle
    delete_job(job_id)

    _safe_unlink(settings.path("pending") / f"{job_id}.mp4")

    if include_ready:
        _safe_unlink(settings.path("ready") / f"{job_id}.mp4")

    temp_dir = settings.path("temp_assets") / job_id
    if temp_dir.exists():
        shutil.rmtree(temp_dir, ignore_errors=True)

    return {"status": "deleted", "job_id": job_id}


def cleanup_failed_jobs() -> Dict[str, Any]:
    """Permanently remove all failed and rejected jobs plus their leftover files."""
    all_jobs = list_jobs(limit=500)
    targets = [j for j in all_jobs if j.get("status") in ("failed", "rejected")]
    deleted_ids: List[str] = []
    for job in targets:
        jid = job["id"]
        delete_video_job(jid, include_ready=False)
        deleted_ids.append(jid)
    return {"status": "cleaned", "deleted_count": len(deleted_ids), "deleted_ids": deleted_ids}
