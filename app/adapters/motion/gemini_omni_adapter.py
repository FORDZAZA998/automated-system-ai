import asyncio
import logging
import math
import subprocess
import time
from pathlib import Path
from typing import Optional, List
from google import genai
from google.genai import types
from app.adapters.motion.base import BaseMotionAdapter
from app.adapters.motion.ken_burns import KenBurnsMotionAdapter
from app.core.config import settings

logger = logging.getLogger(__name__)

DEFAULT_OMNI_MODEL = "gemini-omni-1.2-flash"
MAX_OMNI_CHUNK_SEC = 15


def _plan_chunk_durations(total_sec: float, max_chunk: int = MAX_OMNI_CHUNK_SEC) -> List[int]:
    """
    Split a scene duration into balanced integer Gemini Omni chunk durations (each 3s..15s).
    Example: 22s -> [11, 11], 14.2s -> [15], 28s -> [14, 14].
    """
    needed = max(3, int(math.ceil(total_sec)))
    if needed <= max_chunk:
        return [needed]
    num_chunks = int(math.ceil(needed / max_chunk))
    base = needed // num_chunks
    rem = needed % num_chunks
    chunks = [max(3, min(max_chunk, base + (1 if i < rem else 0))) for i in range(num_chunks)]
    return chunks


class GeminiOmniMotionAdapter(BaseMotionAdapter):
    """
    Full AI Video Motion Engine powered by Gemini Omni 1.2 Flash (gemini-omni-1.2-flash)
    via the official google-genai SDK (Interactions API + Files API).

    Supports:
    - First-frame-to-video (3s-15s per chunk)
    - Reference Image Lock (natural-language binding for consistent characters & lighting)
    - Automatic Last-Frame Chaining across sub-chunks when a scene exceeds 15s
    - Clean subtitle-free raw video output (`scene_XX_omni_raw.mp4`) for scene-to-scene Last-Frame Chaining
    - Graceful fallback to KenBurnsMotionAdapter on API failure
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        resolution: Optional[str] = None,
    ):
        self.api_key = api_key or settings.get_gemini_api_key()
        self.model = model or settings.get("video.omni_model", DEFAULT_OMNI_MODEL)
        self.resolution = (resolution or settings.get("video.omni_resolution", "720p")).lower()

    def _upload_and_wait(self, client: genai.Client, file_path: Path):
        uploaded = client.files.upload(file=str(file_path))
        file_name = uploaded.name
        deadline = time.time() + 120
        while time.time() < deadline:
            meta = client.files.get(name=file_name)
            state_val = str(getattr(meta.state, "name", meta.state) or "").upper()
            if "ACTIVE" in state_val:
                return meta
            if "FAILED" in state_val:
                raise RuntimeError(f"Uploaded file {file_name} entered FAILED state.")
            time.sleep(2)
        return uploaded

    def _generate_single_chunk_sync(
        self,
        client: genai.Client,
        start_frame_path: Path,
        output_chunk_path: Path,
        duration_int_sec: int,
        prompt: str,
        reference_images: Optional[List[Path]] = None,
    ) -> Path:
        clamped_sec = max(3, min(MAX_OMNI_CHUNK_SEC, int(duration_int_sec)))
        duration_str = f"{clamped_sec}s"

        uploaded_names: List[str] = []
        input_parts: List[dict] = []

        try:
            # 1. Upload starting frame (always first in input)
            logger.info(f"[Gemini Omni] Uploading starting frame {start_frame_path.name}...")
            start_meta = self._upload_and_wait(client, start_frame_path)
            uploaded_names.append(start_meta.name)
            input_parts.append({
                "type": "image",
                "uri": start_meta.uri,
                "mime_type": getattr(start_meta, "mime_type", None) or "image/png",
            })

            # 2. Upload optional reference images (up to 3 unique existing files distinct from start_frame)
            valid_refs: List[Path] = []
            seen_resolved = {start_frame_path.resolve()}
            for ref_p in (reference_images or []):
                if ref_p and ref_p.exists():
                    r = ref_p.resolve()
                    if r not in seen_resolved:
                        seen_resolved.add(r)
                        valid_refs.append(ref_p)
                if len(valid_refs) >= 3:
                    break

            for ref_p in valid_refs:
                logger.info(f"[Gemini Omni] Uploading reference image {ref_p.name} for consistency lock...")
                ref_meta = self._upload_and_wait(client, ref_p)
                uploaded_names.append(ref_meta.name)
                input_parts.append({
                    "type": "image",
                    "uri": ref_meta.uri,
                    "mime_type": getattr(ref_meta, "mime_type", None) or "image/png",
                })

            # 3. Natural-language binding (no deprecated tags)
            if valid_refs:
                motion_text = (
                    f"Use the first image as the exact starting frame. "
                    f"Use the remaining reference image(s) only to maintain consistent character appearance, wardrobe, color grading, and environment lighting rather than as literal starting frames. "
                    f"{prompt.strip()}. "
                    f"Single continuous unbroken shot, smooth natural cinematic camera motion that settles calmly in the final second for seamless continuity. No scene cuts, no dialogue, no on-screen text."
                )
            else:
                motion_text = (
                    f"Use this image as the exact starting frame. "
                    f"{prompt.strip()}. "
                    f"Single continuous unbroken shot, smooth natural cinematic camera motion that settles calmly in the final second for seamless continuity. No scene cuts, no dialogue, no on-screen text."
                )

            input_parts.append({"type": "text", "text": motion_text})

            video_format = {
                "type": "video",
                "delivery": "uri",
                "aspect_ratio": "9:16",
                "duration": duration_str,
                "resolution": self.resolution if self.resolution in ("360p", "720p", "1080p", "4k") else "720p",
            }

            candidate_models = [self.model]
            for fb_model in ("gemini-omni-1.2-flash", "gemini-omni-flash-preview"):
                if fb_model not in candidate_models:
                    candidate_models.append(fb_model)

            interaction = None
            last_err = None
            for omni_model in candidate_models:
                try:
                    logger.info(
                        f"[Gemini Omni] Generating AI video ({omni_model}, 9:16, {video_format['resolution']}, {duration_str}, refs={len(valid_refs)})..."
                    )
                    interaction = client.interactions.create(
                        model=omni_model,
                        input=input_parts,
                        response_format=video_format,
                    )
                    break
                except Exception as e:
                    last_err = e
                    err_low = str(e).lower()
                    if any(k in err_low for k in ("404", "not found", "503", "high demand", "unavailable")):
                        logger.warning(f"[Gemini Omni] Model '{omni_model}' unavailable ({str(e)[:120]}), trying fallback...")
                        continue
                    raise
            if interaction is None:
                raise last_err or RuntimeError("Gemini Omni generation failed on all candidate models.")

            output_video = interaction.output_video
            if not output_video or not getattr(output_video, "uri", None):
                raise RuntimeError("Gemini Omni returned no output_video URI.")

            logger.info(f"[Gemini Omni] Downloading generated AI video -> {output_chunk_path.name}...")
            video_bytes = client.files.download(file=output_video.uri)
            output_chunk_path.parent.mkdir(parents=True, exist_ok=True)
            output_chunk_path.write_bytes(video_bytes)
            return output_chunk_path
        finally:
            for fname in uploaded_names:
                try:
                    client.files.delete(name=fname)
                except Exception:
                    pass

    def _generate_raw_ai_video_sync(
        self,
        image_path: Path,
        raw_video_path: Path,
        duration_sec: float,
        prompt: str,
        reference_images: Optional[List[Path]] = None,
    ) -> Path:
        from app.pipeline.composer import extract_last_frame, stitch_video_only_xfade

        chunk_durations = _plan_chunk_durations(duration_sec)
        client = genai.Client(
            api_key=self.api_key,
            http_options=types.HttpOptions(timeout=600_000),
        )

        # Single chunk (<= 15s)
        if len(chunk_durations) == 1:
            return self._generate_single_chunk_sync(
                client=client,
                start_frame_path=image_path,
                output_chunk_path=raw_video_path,
                duration_int_sec=chunk_durations[0],
                prompt=prompt,
                reference_images=reference_images,
            )

        # Multi-chunk within one long scene (>15s): chain exact last frame from chunk K -> chunk K+1
        logger.info(
            f"[Gemini Omni] Long scene ({duration_sec:.1f}s) split into {len(chunk_durations)} chained sub-chunks: {chunk_durations}s"
        )
        chunk_paths: List[Path] = []
        current_start_frame = image_path
        chained_refs = list(reference_images or [])
        if image_path not in chained_refs:
            chained_refs.insert(0, image_path)

        for idx, dur_s in enumerate(chunk_durations):
            chunk_out = raw_video_path.with_name(f"{raw_video_path.stem}_part{idx + 1}.mp4")
            part_prompt = (
                prompt
                if idx == 0
                else f"Continue the motion smoothly and seamlessly from the exact ending frame of the previous moment. {prompt}"
            )
            self._generate_single_chunk_sync(
                client=client,
                start_frame_path=current_start_frame,
                output_chunk_path=chunk_out,
                duration_int_sec=dur_s,
                prompt=part_prompt,
                reference_images=chained_refs,
            )
            chunk_paths.append(chunk_out)

            if idx < len(chunk_durations) - 1:
                next_frame = raw_video_path.with_name(f"{raw_video_path.stem}_part{idx + 1}_last.png")
                extract_last_frame(chunk_out, next_frame)
                current_start_frame = next_frame

        stitch_video_only_xfade(chunk_paths, raw_video_path, transition_sec=0.18)
        return raw_video_path

    def _mux_audio_and_subtitles_sync(
        self,
        raw_video_path: Path,
        audio_path: Path,
        output_video_path: Path,
        ass_subtitle_path: Optional[Path],
    ) -> Path:
        from app.pipeline.composer import find_ffmpeg

        ffmpeg_bin = find_ffmpeg()
        fps = settings.get("video.fps", 30)
        output_video_path.parent.mkdir(parents=True, exist_ok=True)

        vf_parts = [
            f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps={fps},setsar=1"
        ]
        if ass_subtitle_path and ass_subtitle_path.exists() and settings.get("subtitles.enabled", True):
            escaped_ass = str(ass_subtitle_path).replace("\\", "/").replace(":", "\\:")
            vf_parts.append(f"subtitles='{escaped_ass}'")

        vf_str = ",".join(vf_parts)

        # Loop raw AI clip slightly if needed and cut cleanly to narration audio (-shortest)
        cmd = [
            ffmpeg_bin, "-y",
            "-stream_loop", "-1",
            "-i", str(raw_video_path),
            "-i", str(audio_path),
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-vf", vf_str,
            "-c:v", "libx264", "-preset", "fast", "-crf", "20",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
            "-pix_fmt", "yuv420p",
            "-shortest",
            str(output_video_path),
        ]

        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"FFmpeg mux failed for Gemini Omni clip: {proc.stderr}")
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
    ) -> Path:
        self.api_key = self.api_key or settings.get_gemini_api_key()
        if not self.api_key:
            logger.warning("[Gemini Omni] GEMINI_API_KEY not set. Falling back to KenBurnsMotionAdapter.")
            return await KenBurnsMotionAdapter().create_motion_clip(
                image_path, audio_path, output_video_path, duration_sec, scene_number, prompt, ass_subtitle_path
            )

        raw_ai_path = output_video_path.with_name(f"scene_{scene_number:02d}_omni_raw.mp4")
        motion_prompt = prompt or "cinematic smooth camera movement, atmospheric dark fantasy lighting"

        try:
            await asyncio.to_thread(
                self._generate_raw_ai_video_sync,
                image_path,
                raw_ai_path,
                duration_sec,
                motion_prompt,
                reference_images,
            )
            await asyncio.to_thread(
                self._mux_audio_and_subtitles_sync,
                raw_ai_path,
                audio_path,
                output_video_path,
                ass_subtitle_path,
            )
            logger.info(f"[Gemini Omni] Scene {scene_number} AI video ready: {output_video_path.name}")
            return output_video_path
        except Exception as e:
            logger.warning(f"[Gemini Omni] Scene {scene_number} failed ({e}). Falling back to KenBurnsMotionAdapter.")
            return await KenBurnsMotionAdapter().create_motion_clip(
                image_path, audio_path, output_video_path, duration_sec, scene_number, prompt, ass_subtitle_path
            )
