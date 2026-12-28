import asyncio
import base64
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List

from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.core.config import settings, PROJECT_ROOT
from app.core.db import (
    init_db, create_job, get_job, list_jobs,
    list_characters, create_character, delete_character, get_character,
    list_backgrounds, create_background, delete_background, get_background,
    create_social_account, get_social_account, list_social_accounts, delete_social_account,
    create_upload_task, update_upload_task_status, list_upload_tasks
)
from app.cutout.library import (
    ensure_library_initialized,
    list_cutout_characters,
    save_cutout_character,
    delete_cutout_character,
    list_cutout_scenes,
    save_cutout_scene,
    delete_cutout_scene,
    save_uploaded_asset_bytes,
    resolve_asset_path,
    LIBRARY_DIR,
    PREVIEW_SCENES_DIR,
)
from app.cutout.scene_generator import (
    generate_vector_blueprint_from_prompt,
    render_scene_preview_png_sync,
    sanitize_blueprint,
    sanitize_effects,
)
from app.cutout.web_fetcher import fetch_web_article_text
from app.uploaders.uploader_factory import get_uploader
from app.adapters import get_visual_adapter
from app.pipeline.orchestrator import (
    run_video_pipeline,
    reroll_pipeline,
    approve_video,
    reject_video,
    delete_video_job,
    cleanup_failed_jobs,
)

app = FastAPI(title="Modular AI Video Automation Pipeline & 2D Cutout Studio")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()
    ensure_library_initialized()
    for p in ["temp_assets", "pending", "ready", "uploaded", "real_clips"]:
        settings.path(p).mkdir(parents=True, exist_ok=True)
    (PROJECT_ROOT / "temp_assets" / "avatars").mkdir(parents=True, exist_ok=True)
    (PROJECT_ROOT / "temp_assets" / "backgrounds").mkdir(parents=True, exist_ok=True)


# ==============================================================================
# Pydantic Schemas
# ==============================================================================
class CreateJobRequest(BaseModel):
    name: str
    feature: Optional[str] = ""
    mode: Optional[str] = "cutout_story"  # "cutout_story" | "dark_fable" | "standard_affiliate"
    story_theme: Optional[str] = ""
    source_url: Optional[str] = ""
    source_notes: Optional[str] = ""
    aspect_ratio: Optional[str] = "16:9"  # "16:9" | "9:16"
    motion_engine: Optional[str] = None
    lead_character_id: Optional[str] = None
    scene_mode: Optional[str] = "auto_prompt"  # "auto_prompt" | "library_only"
    style_preset: Optional[str] = "thai_2d_story"
    save_generated_scenes: Optional[bool] = True
    preferred_scene_ids: Optional[List[str]] = None
    target_audience: Optional[str] = ""
    offer: Optional[str] = ""
    real_clip_filename: Optional[str] = None
    target_platform: Optional[str] = "all"
    character_id: Optional[str] = None
    background_id: Optional[str] = None
    target_duration_sec: Optional[int] = None
    multi_speaker: Optional[bool] = None
    chain_last_frame: Optional[bool] = None
    smooth_transition: Optional[bool] = None


class GeneratePromptSceneRequest(BaseModel):
    name: str
    prompt: str
    style_preset: Optional[str] = "thai_2d_story"
    aspect_ratio: Optional[str] = "16:9"
    default_effects: Optional[List[str]] = None
    provider: Optional[str] = None


class RerollRequest(BaseModel):
    scene_number: int
    asset_type: str  # "image" | "voice" | "both"
    visual_prompt: Optional[str] = None
    narration_text: Optional[str] = None
    cutout_spec: Optional[Dict[str, Any]] = None


class CreateCharacterRequest(BaseModel):
    name: str
    gender: Optional[str] = "female"
    style_prompt: str
    voice_name: Optional[str] = "th-TH-NiwatNeural"


class CreateBackgroundRequest(BaseModel):
    name: str
    setting_prompt: str
    lighting_style: Optional[str] = "Warm Daylight"


class SaveCutoutCharacterRequest(BaseModel):
    id: Optional[str] = None
    name: str
    role: Optional[str] = "lead"
    gender: Optional[str] = "male"
    voice_name: Optional[str] = "th-TH-NiwatNeural"
    speaker_role: Optional[str] = "character_male"
    description: Optional[str] = ""
    render_type: Optional[str] = "vector"  # "vector" | "png"
    png_path: Optional[str] = None
    sticker_outline: Optional[bool] = True
    appearance: Optional[Dict[str, Any]] = None


class SaveCutoutSceneRequest(BaseModel):
    id: Optional[str] = None
    name: str
    category: Optional[str] = None
    prompt: Optional[str] = ""
    template: Optional[str] = "story_studio"
    render_type: Optional[str] = "vector"  # "vector" | "vector_blueprint" | "png"
    style_preset: Optional[str] = "flat_cutout_2d"
    provider: Optional[str] = None
    bg_png_path: Optional[str] = None
    prop_png_path: Optional[str] = None
    description: Optional[str] = ""
    default_effects: Optional[List[str]] = None
    palette: Optional[Dict[str, Any]] = None
    blueprint: Optional[Dict[str, Any]] = None


class UploadBase64AssetRequest(BaseModel):
    category: str = "character"  # "character" | "scene" | "prop"
    filename: str = "asset.png"
    data_base64: str


class WebFetchRequest(BaseModel):
    url: str


class CreateAccountRequest(BaseModel):
    id: Optional[str] = None
    platform: str
    name: str
    proxy: Optional[str] = None


class UploadVideoRequest(BaseModel):
    account_id: str
    video_filename: str
    caption: str
    hashtags: Optional[List[str]] = None
    job_id: Optional[str] = None


class UpdateConfigRequest(BaseModel):
    gemini_api_key: Optional[str] = None
    cloudflare_account_id: Optional[str] = None
    cloudflare_api_token: Optional[str] = None
    hf_api_token: Optional[str] = None
    scene_gen_provider: Optional[str] = None
    scene_style_preset: Optional[str] = None
    llm_provider: Optional[str] = None
    llm_model: Optional[str] = None
    visual_provider: Optional[str] = None
    visual_model: Optional[str] = None
    motion_engine: Optional[str] = None
    aspect_ratio: Optional[str] = None
    omni_resolution: Optional[str] = None
    voice_name: Optional[str] = None
    content_mode: Optional[str] = None
    target_duration_sec: Optional[int] = None
    multi_speaker: Optional[bool] = None
    chain_last_frame: Optional[bool] = None
    smooth_transition: Optional[bool] = None
    transition_type: Optional[str] = None
    transition_duration_sec: Optional[float] = None


class TestApiKeyRequest(BaseModel):
    gemini_api_key: Optional[str] = None


# ==============================================================================
# UI Routes
# ==============================================================================
@app.get("/", response_class=HTMLResponse)
async def serve_index():
    index_file = PROJECT_ROOT / "app" / "ui" / "templates" / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Index HTML not found")
    return index_file.read_text(encoding="utf-8")


@app.get("/cutout-preview", response_class=HTMLResponse)
async def serve_cutout_preview():
    renderer_file = PROJECT_ROOT / "app" / "cutout" / "renderer.html"
    if not renderer_file.exists():
        raise HTTPException(status_code=404, detail="Cutout renderer not found")
    return renderer_file.read_text(encoding="utf-8")


@app.get("/scenes_pack.js")
async def serve_cutout_scenes_pack_js():
    js_file = PROJECT_ROOT / "app" / "cutout" / "scenes_pack.js"
    if not js_file.exists():
        raise HTTPException(status_code=404, detail="scenes_pack.js not found")
    return FileResponse(js_file, media_type="application/javascript")


# ==============================================================================
# System Config & API Key Endpoints
# ==============================================================================
@app.get("/api/config")
async def get_system_config():
    import os
    key = settings.get_gemini_api_key()
    masked = (key[:6] + "..." + key[-4:]) if len(key) >= 12 else ("***" if key else "")
    ratio = settings.get("video.aspect_ratio", "16:9")
    return {
        "has_api_key": bool(key),
        "api_key_masked": masked,
        "has_cloudflare_token": bool(os.environ.get("CLOUDFLARE_API_TOKEN") or settings.get("scene_gen.cloudflare_api_token")),
        "has_hf_token": bool(os.environ.get("HF_API_TOKEN") or settings.get("scene_gen.hf_api_token")),
        "scene_gen_provider": settings.get("scene_gen.provider", "auto"),
        "scene_style_preset": settings.get("scene_gen.style_preset", "thai_2d_story"),
        "content_mode": settings.get("content_mode", "cutout_story"),
        "llm_provider": settings.get("adapters.llm.provider", "gemini"),
        "llm_model": settings.get("adapters.llm.model", "gemini-3.5-flash-lite"),
        "visual_provider": settings.get("adapters.visual.provider", "pollinations"),
        "visual_model": settings.get("adapters.visual.model", "flux"),
        "voice_provider": settings.get("adapters.voice.provider", "edge_tts"),
        "voice_name": settings.get("adapters.voice.voice", "th-TH-NiwatNeural"),
        "motion_engine": settings.get("video.motion_engine", "cutout_2d"),
        "aspect_ratio": ratio,
        "omni_model": settings.get("video.omni_model", "gemini-omni-1.2-flash"),
        "omni_resolution": settings.get("video.omni_resolution", "720p"),
        "target_duration_sec": settings.get("video.target_duration_sec", 40),
        "multi_speaker": settings.get("audio.multi_speaker", True),
        "chain_last_frame": settings.get("video.chain_last_frame", False),
        "smooth_transition": settings.get("video.smooth_transition", True),
        "transition_type": settings.get("video.transition_type", "fade"),
        "transition_duration_sec": settings.get("video.transition_duration_sec", 0.25),
        "anti_ban_enabled": settings.get("anti_ban.enabled", True),
        "target_resolution": "1920x1080 (16:9)" if ratio == "16:9" else "1080x1920 (9:16)",
    }


@app.post("/api/config")
async def update_system_config(req: UpdateConfigRequest):
    if req.gemini_api_key is not None and req.gemini_api_key.strip():
        settings.save_api_key(req.gemini_api_key.strip())
    if req.cloudflare_account_id and req.cloudflare_account_id.strip():
        settings.save_env_secret("CLOUDFLARE_ACCOUNT_ID", req.cloudflare_account_id)
    if req.cloudflare_api_token and req.cloudflare_api_token.strip():
        settings.save_env_secret("CLOUDFLARE_API_TOKEN", req.cloudflare_api_token)
    if req.hf_api_token and req.hf_api_token.strip():
        settings.save_env_secret("HF_API_TOKEN", req.hf_api_token)

    updates = {
        "content_mode": req.content_mode,
        "scene_gen.provider": req.scene_gen_provider,
        "scene_gen.style_preset": req.scene_style_preset,
        "adapters.llm.provider": req.llm_provider,
        "adapters.llm.model": req.llm_model,
        "adapters.visual.provider": req.visual_provider,
        "adapters.visual.model": req.visual_model,
        "adapters.voice.voice": req.voice_name,
        "video.motion_engine": req.motion_engine,
        "video.aspect_ratio": req.aspect_ratio,
        "video.omni_resolution": req.omni_resolution,
        "video.target_duration_sec": req.target_duration_sec,
        "audio.multi_speaker": req.multi_speaker,
        "video.chain_last_frame": req.chain_last_frame,
        "video.smooth_transition": req.smooth_transition,
        "video.transition_type": req.transition_type,
        "video.transition_duration_sec": req.transition_duration_sec,
    }
    filtered = {k: v for k, v in updates.items() if v is not None}
    if filtered:
        settings.update_config_values(filtered)

    return {"status": "saved", "config": await get_system_config()}


@app.post("/api/config/test-key")
async def test_gemini_api_key(req: TestApiKeyRequest):
    key = (req.gemini_api_key or "").strip() or settings.get_gemini_api_key()
    if not key:
        raise HTTPException(status_code=400, detail="ยังไม่ได้กรอก GEMINI_API_KEY")

    def _ping_sync(api_key: str) -> str:
        from google import genai
        client = genai.Client(api_key=api_key)
        models = [m.name.replace("models/", "") for m in client.models.list()]
        has_lite = any("3.5-flash-lite" in m for m in models)
        return f"พบ {len(models)} โมเดล (Flash-Lite: {'พร้อม' if has_lite else 'ไม่พบ'})"

    try:
        reply = await asyncio.to_thread(_ping_sync, key)
        return {"ok": True, "message": f"เชื่อมต่อ Gemini API สำเร็จ ({reply})"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"เชื่อมต่อไม่สำเร็จ: {str(e)[:200]}")


# ==============================================================================
# Hybrid 2D Cutout Reusable Library & Web Fetch Endpoints
# ==============================================================================
@app.get("/api/cutout/characters")
async def api_list_cutout_characters():
    return list_cutout_characters()


@app.post("/api/cutout/characters")
async def api_save_cutout_character(req: SaveCutoutCharacterRequest):
    return save_cutout_character(req.model_dump())


@app.delete("/api/cutout/characters/{char_id}")
async def api_delete_cutout_character(char_id: str):
    ok = delete_cutout_character(char_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Character not found")
    return {"status": "deleted", "id": char_id}


@app.get("/api/cutout/scenes")
async def api_list_cutout_scenes():
    return list_cutout_scenes()


@app.post("/api/cutout/scenes")
async def api_save_cutout_scene(req: SaveCutoutSceneRequest):
    payload = req.model_dump()
    if payload.get("blueprint") is not None:
        payload["blueprint"] = sanitize_blueprint(payload["blueprint"])
        payload["template"] = "vector_blueprint"
        payload["render_type"] = "vector_blueprint"
    if payload.get("default_effects") is not None:
        payload["default_effects"] = sanitize_effects(payload["default_effects"])

    rec = save_cutout_scene(payload)
    if rec.get("render_type") in ("vector", "vector_blueprint"):
        try:
            await asyncio.to_thread(
                render_scene_preview_png_sync,
                rec,
                PREVIEW_SCENES_DIR / f"{rec['id']}.png",
            )
            rec["preview_url"] = f"/api/cutout/preview-img/scenes/{rec['id']}.png"
        except Exception as e:
            pass
    return rec


@app.put("/api/cutout/scenes/{scene_id}")
async def api_update_cutout_scene(scene_id: str, req: SaveCutoutSceneRequest):
    payload = req.model_dump()
    payload["id"] = scene_id
    if payload.get("blueprint") is not None:
        payload["blueprint"] = sanitize_blueprint(payload["blueprint"])
        payload["template"] = "vector_blueprint"
        payload["render_type"] = "vector_blueprint"
    if payload.get("default_effects") is not None:
        payload["default_effects"] = sanitize_effects(payload["default_effects"])

    rec = save_cutout_scene(payload)
    if rec.get("render_type") in ("vector", "vector_blueprint"):
        try:
            await asyncio.to_thread(
                render_scene_preview_png_sync,
                rec,
                PREVIEW_SCENES_DIR / f"{rec['id']}.png",
            )
            rec["preview_url"] = f"/api/cutout/preview-img/scenes/{rec['id']}.png"
        except Exception:
            pass
    return rec


@app.post("/api/cutout/scenes/generate-from-prompt")
async def api_generate_cutout_scene_from_prompt(req: GeneratePromptSceneRequest):
    """
    Generate an editable 2D Flat-Vector Paper-Cutout scene blueprint from ANY Thai/English prompt
    in ~2-3 seconds (FREE, zero watermarks, zero cooldown, editable colors/labels/props).
    """
    ensure_library_initialized()
    scene_id = f"scene_{uuid.uuid4().hex[:6]}"
    try:
        gen = await generate_vector_blueprint_from_prompt(
            prompt=req.prompt,
            name=req.name,
            style_mood=req.style_preset,
            default_effects_override=req.default_effects,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"สร้างฉาก 2D จาก Prompt ไม่สำเร็จ: {str(e)[:220]}")

    record = save_cutout_scene({
        "id": scene_id,
        "name": gen["name"],
        "category": "blueprint",
        "prompt": req.prompt.strip(),
        "description": gen.get("description") or req.prompt.strip(),
        "style_preset": req.style_preset or "flat_cutout_2d",
        "aspect_ratio": req.aspect_ratio or "16:9",
        "provider": gen.get("provider", "gemini_vector"),
        "template": "vector_blueprint",
        "render_type": "vector_blueprint",
        "default_effects": gen.get("default_effects") or ["paper_grain"],
        "blueprint": gen["blueprint"],
    })
    try:
        await asyncio.to_thread(
            render_scene_preview_png_sync,
            record,
            PREVIEW_SCENES_DIR / f"{scene_id}.png",
        )
        record["preview_url"] = f"/api/cutout/preview-img/scenes/{scene_id}.png"
    except Exception:
        pass
    return record


@app.delete("/api/cutout/scenes/{scene_id}")
async def api_delete_cutout_scene(scene_id: str):
    ok = delete_cutout_scene(scene_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Scene not found")
    return {"status": "deleted", "id": scene_id}


@app.post("/api/cutout/upload")
async def api_upload_cutout_asset(req: UploadBase64AssetRequest):
    raw = req.data_base64 or ""
    if "," in raw:
        raw = raw.split(",", 1)[1]
    try:
        content = base64.b64decode(raw)
    except Exception:
        raise HTTPException(status_code=400, detail="รูปแบบไฟล์ Base64 ไม่ถูกต้อง")
    if len(content) > 12 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="ขนาดไฟล์ต้องไม่เกิน 12 MB")
    rel_path = save_uploaded_asset_bytes(req.category, req.filename, content)
    return {"status": "uploaded", "path": rel_path, "url": f"/api/cutout/asset?path={rel_path}"}


@app.get("/api/cutout/asset")
async def api_get_cutout_asset(path: str):
    resolved = resolve_asset_path(path)
    if not resolved:
        raise HTTPException(status_code=404, detail="Asset not found")
    # Restrict strictly inside LIBRARY_DIR
    try:
        resolved.resolve().relative_to(LIBRARY_DIR.resolve())
    except ValueError:
        raise HTTPException(status_code=403, detail="Access denied")
    return FileResponse(resolved)


@app.get("/api/cutout/preview-img/{kind}/{filename}")
async def api_get_cutout_preview_img(kind: str, filename: str):
    if kind not in ("characters", "scenes"):
        raise HTTPException(status_code=400, detail="Invalid preview category")
    safe_name = Path(filename).name
    target = (LIBRARY_DIR / "previews" / kind / safe_name).resolve()
    if not target.exists():
        raise HTTPException(status_code=404, detail="Preview image not found")
    return FileResponse(target, media_type="image/png")


@app.post("/api/cutout/auto-generate-pack")
async def api_auto_generate_cutout_pack():
    from scripts.auto_build_cutout_pack import run_auto_build_pack
    try:
        result = await asyncio.to_thread(run_auto_build_pack, True)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Auto-build pack failed: {str(e)[:250]}")


@app.post("/api/web/fetch")
async def api_fetch_web_article(req: WebFetchRequest):
    try:
        data = await fetch_web_article_text(req.url)
        return {"ok": True, **data}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"ดึงข้อมูลจากลิงก์ไม่สำเร็จ: {str(e)[:200]}")


# ==============================================================================
# Jobs & Pipeline Endpoints
# ==============================================================================
@app.get("/api/jobs")
async def get_all_jobs(status: Optional[str] = None):
    return list_jobs(status=status)


@app.get("/api/jobs/{job_id}")
async def get_job_detail(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@app.post("/api/jobs")
async def create_new_job(req: CreateJobRequest, bg_tasks: BackgroundTasks):
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    short_uuid = uuid.uuid4().hex[:4]
    job_id = f"clip_{timestamp_str}_{short_uuid}"

    mode = req.mode or settings.get("content_mode", "cutout_story")
    lead_id = req.lead_character_id or req.character_id
    motion_engine = req.motion_engine or ("cutout_2d" if mode == "cutout_story" else settings.get("video.motion_engine", "cutout_2d"))
    aspect_ratio = req.aspect_ratio or settings.get("video.aspect_ratio", "16:9")

    product_info = {
        "name": req.name,
        "feature": req.feature,
        "mode": mode,
        "story_theme": req.story_theme or req.name,
        "source_url": req.source_url or "",
        "source_notes": req.source_notes or "",
        "aspect_ratio": aspect_ratio,
        "motion_engine": motion_engine,
        "lead_character_id": lead_id,
        "scene_mode": req.scene_mode or "auto_prompt",
        "style_preset": req.style_preset or settings.get("scene_gen.style_preset", "thai_2d_story"),
        "save_generated_scenes": bool(req.save_generated_scenes) if req.save_generated_scenes is not None else True,
        "preferred_scene_ids": req.preferred_scene_ids or [],
        "target_audience": req.target_audience,
        "offer": req.offer,
        "platform": req.target_platform,
        "target_duration_sec": req.target_duration_sec or settings.get("video.target_duration_sec", 40),
        "multi_speaker": req.multi_speaker if req.multi_speaker is not None else settings.get("audio.multi_speaker", True),
        "chain_last_frame": req.chain_last_frame if req.chain_last_frame is not None else settings.get("video.chain_last_frame", False),
        "smooth_transition": req.smooth_transition if req.smooth_transition is not None else settings.get("video.smooth_transition", True),
    }

    job = create_job(
        job_id=job_id,
        product_id=short_uuid,
        product_name=req.name,
        real_clip_filename=req.real_clip_filename,
        target_platform=req.target_platform,
        character_id=lead_id,
        background_id=req.background_id,
    )

    bg_tasks.add_task(run_video_pipeline, job_id, product_info, req.real_clip_filename)
    return {"message": "Job queued successfully", "job": job}


@app.get("/api/jobs/{job_id}/video")
async def stream_job_video(job_id: str):
    ready_file = settings.path("ready") / f"{job_id}.mp4"
    if ready_file.exists():
        return FileResponse(ready_file, media_type="video/mp4")

    pending_file = settings.path("pending") / f"{job_id}.mp4"
    if pending_file.exists():
        return FileResponse(pending_file, media_type="video/mp4")

    temp_file = settings.path("temp_assets") / job_id / "final_preview.mp4"
    if temp_file.exists():
        return FileResponse(temp_file, media_type="video/mp4")

    raise HTTPException(status_code=404, detail="Video file not ready yet")


@app.get("/api/jobs/{job_id}/scene/{scene_number}/image")
async def get_scene_image(job_id: str, scene_number: int):
    img_path = settings.path("temp_assets") / job_id / f"scene_{scene_number:02d}.png"
    if not img_path.exists():
        raise HTTPException(status_code=404, detail="Scene image not found")
    return FileResponse(img_path, media_type="image/png")


@app.get("/api/jobs/{job_id}/scene/{scene_number}/audio")
async def get_scene_audio(job_id: str, scene_number: int):
    audio_path = settings.path("temp_assets") / job_id / f"scene_{scene_number:02d}.mp3"
    if not audio_path.exists():
        raise HTTPException(status_code=404, detail="Scene audio not found")
    return FileResponse(audio_path, media_type="audio/mpeg")


@app.post("/api/jobs/{job_id}/reroll")
async def reroll_job_scene(job_id: str, req: RerollRequest, bg_tasks: BackgroundTasks):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    bg_tasks.add_task(
        reroll_pipeline,
        job_id=job_id,
        scene_number=req.scene_number,
        asset_type=req.asset_type,
        new_prompt=req.visual_prompt,
        new_text=req.narration_text,
        new_cutout_spec=req.cutout_spec,
    )
    return {"message": "Re-roll started", "job_id": job_id, "scene": req.scene_number}


@app.post("/api/jobs/cleanup-failed")
async def cleanup_failed_jobs_endpoint():
    try:
        return cleanup_failed_jobs()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/jobs/{job_id}")
async def delete_job_endpoint(job_id: str, include_ready: bool = False):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    try:
        return delete_video_job(job_id, include_ready=include_ready)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/jobs/{job_id}/approve")
async def approve_job_endpoint(job_id: str):
    try:
        return approve_video(job_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/jobs/{job_id}/reject")
async def reject_job_endpoint(job_id: str):
    try:
        return reject_video(job_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/real-clips")
async def list_available_real_clips() -> List[str]:
    clips_dir = settings.path("real_clips")
    if not clips_dir.exists():
        return []
    valid_exts = {".mp4", ".mov", ".mkv", ".webm"}
    return [f.name for f in clips_dir.iterdir() if f.suffix.lower() in valid_exts]


STORY_TOPICS = [
    "คืนพายุกลางอ่าวไทย: นาทีชีวิตเรือโดยสารฝ่าคลื่นสูง 3 เมตร และบทเรียนที่รอดมาได้",
    "เรื่องเล่าตึกแถวเก่า: ทำไมร้านเล็กๆ ในซอยถึงขายดีกว่าห้างใหญ่ในปี 2026",
    "ไขปริศนาข่าวไวรัล: อาหารไทยเมนูบ้านๆ ที่ชาวต่างชาติยกให้เป็นอันดับ 1 ของโลก",
    "เบื้องหลังศึกแห่งศักดิ์ศรี: 3 เทคนิคการตั้งสติในวินาทีที่ทุกคนคิดว่าแพ้แล้ว",
    "สูตรลับคุณยายในครัว: ความจริงทางวิทยาศาสตร์เบื้องหลังเคล็ดลับทำอาหารโบราณ",
]


@app.get("/api/fables/random-topic")
async def get_random_fable_topic():
    import random
    return {"topic": random.choice(STORY_TOPICS)}


# ==============================================================================
# Legacy Asset Studio (kept for backward compatibility)
# ==============================================================================
@app.get("/api/characters")
async def get_characters_endpoint():
    return list_characters()


@app.post("/api/characters")
async def create_character_endpoint(req: CreateCharacterRequest):
    char_id = f"char_{uuid.uuid4().hex[:6]}"
    avatar_path = PROJECT_ROOT / "temp_assets" / "avatars" / f"{char_id}.png"
    visual = get_visual_adapter()
    prompt = f"Portrait shot of {req.style_prompt}, natural lighting, clean studio background, 8k"
    try:
        await visual.generate_image(prompt, avatar_path, aspect_ratio="9:16")
    except Exception:
        pass
    return create_character(
        char_id=char_id,
        name=req.name,
        gender=req.gender or "female",
        style_prompt=req.style_prompt,
        voice_name=req.voice_name or "th-TH-NiwatNeural",
        avatar_path=str(avatar_path) if avatar_path.exists() else None,
    )


@app.delete("/api/characters/{char_id}")
async def delete_character_endpoint(char_id: str):
    delete_character(char_id)
    return {"message": "Character deleted", "id": char_id}


@app.get("/api/characters/{char_id}/avatar")
async def get_character_avatar(char_id: str):
    char = get_character(char_id)
    if not char:
        raise HTTPException(status_code=404, detail="Character not found")
    avatar_path = Path(char["avatar_path"]) if char.get("avatar_path") else PROJECT_ROOT / "temp_assets" / "avatars" / f"{char_id}.png"
    if avatar_path.exists():
        return FileResponse(avatar_path, media_type="image/png")
    raise HTTPException(status_code=404, detail="Avatar not generated yet")


@app.get("/api/backgrounds")
async def get_backgrounds_endpoint():
    return list_backgrounds()


@app.post("/api/backgrounds")
async def create_background_endpoint(req: CreateBackgroundRequest):
    bg_id = f"bg_{uuid.uuid4().hex[:6]}"
    preview_path = PROJECT_ROOT / "temp_assets" / "backgrounds" / f"{bg_id}.png"
    return create_background(
        bg_id=bg_id,
        name=req.name,
        setting_prompt=req.setting_prompt,
        lighting_style=req.lighting_style or "Warm Daylight",
        preview_path=str(preview_path) if preview_path.exists() else None,
    )


@app.delete("/api/backgrounds/{bg_id}")
async def delete_background_endpoint(bg_id: str):
    delete_background(bg_id)
    return {"message": "Background deleted", "id": bg_id}


@app.get("/api/backgrounds/{bg_id}/preview")
async def get_background_preview(bg_id: str):
    bg = get_background(bg_id)
    if not bg:
        raise HTTPException(status_code=404, detail="Background not found")
    preview_path = Path(bg["preview_path"]) if bg.get("preview_path") else PROJECT_ROOT / "temp_assets" / "backgrounds" / f"{bg_id}.png"
    if preview_path.exists():
        return FileResponse(preview_path, media_type="image/png")
    raise HTTPException(status_code=404, detail="Preview not generated yet")


# ==============================================================================
# Layer 5: Distribution & Multi-Platform Uploader Endpoints
# ==============================================================================
async def perform_upload(task_id: str, account_id: str, video_path: str, caption: str, hashtags: Optional[List[str]] = None):
    try:
        account = get_social_account(account_id)
        if not account:
            update_upload_task_status(task_id, "failed", "Account not found")
            return
        update_upload_task_status(task_id, "uploading")
        uploader = get_uploader(account["platform"])
        result = await uploader.upload_video(account, video_path, caption, hashtags)
        if result.get("success"):
            update_upload_task_status(task_id, "success")
        else:
            update_upload_task_status(task_id, "failed", result.get("error", "Upload failed"))
    except Exception as e:
        update_upload_task_status(task_id, "failed", str(e))


@app.get("/api/accounts")
async def get_accounts_endpoint(platform: Optional[str] = None):
    return list_social_accounts(platform)


@app.post("/api/accounts")
async def create_account_endpoint(req: CreateAccountRequest):
    acc_id = req.id.strip() if req.id else f"acc_{req.platform}_{uuid.uuid4().hex[:4]}"
    return create_social_account(acc_id, req.platform, req.name, req.proxy)


@app.delete("/api/accounts/{acc_id}")
async def delete_account_endpoint(acc_id: str):
    delete_social_account(acc_id)
    return {"message": "Account deleted", "id": acc_id}


@app.post("/api/accounts/{acc_id}/login")
async def trigger_account_login(acc_id: str, bg_tasks: BackgroundTasks):
    account = get_social_account(acc_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    uploader = get_uploader(account["platform"])
    bg_tasks.add_task(uploader.open_login_window, account)
    return {"message": f"Opened login browser for {account['name']}", "account_id": acc_id}


@app.get("/api/accounts/{acc_id}/check")
async def check_account_status(acc_id: str):
    account = get_social_account(acc_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    uploader = get_uploader(account["platform"])
    is_ready = await uploader.check_login_status(account)
    return {"account_id": acc_id, "is_ready": is_ready}


@app.get("/api/ready-videos")
async def list_ready_videos():
    ready_dir = settings.path("ready")
    if not ready_dir.exists():
        return []
    videos = []
    for f in ready_dir.glob("*.mp4"):
        stat = f.stat()
        videos.append({
            "filename": f.name,
            "path": str(f.resolve()),
            "size_mb": round(stat.st_size / (1024 * 1024), 2),
            "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat(),
        })
    return sorted(videos, key=lambda x: x["created_at"], reverse=True)


@app.post("/api/upload")
async def trigger_video_upload(req: UploadVideoRequest, bg_tasks: BackgroundTasks):
    ready_file = settings.path("ready") / req.video_filename
    if not ready_file.exists():
        raise HTTPException(status_code=404, detail="Video file not found in 02_ready")
    account = get_social_account(req.account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Social account not found")
    task_id = f"up_{uuid.uuid4().hex[:8]}"
    task = create_upload_task(
        task_id=task_id,
        job_id=req.job_id,
        account_id=req.account_id,
        platform=account["platform"],
        video_path=str(ready_file),
        caption=req.caption,
    )
    bg_tasks.add_task(
        perform_upload,
        task_id=task_id,
        account_id=req.account_id,
        video_path=str(ready_file),
        caption=req.caption,
        hashtags=req.hashtags,
    )
    return {"message": "Upload queued", "task": task}


@app.get("/api/upload-tasks")
async def list_upload_tasks_endpoint():
    return list_upload_tasks()
