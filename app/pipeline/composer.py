import os
import re
import shutil
import subprocess
import random
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from app.core.config import settings, PROJECT_ROOT
from app.pipeline.subtitle import srt_to_ass

logger = logging.getLogger(__name__)
_FFMPEG_DUR_RE = re.compile(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")


def resolve_video_dimensions(aspect_ratio: Optional[str] = None) -> Tuple[int, int]:
    ratio = (aspect_ratio or settings.get("video.aspect_ratio", "16:9") or "16:9").strip()
    if ratio == "9:16":
        return (1080, 1920)
    return (1920, 1080)


def find_ffmpeg() -> str:
    # 1. Check project local bin/
    local_bin = PROJECT_ROOT / "bin"
    if local_bin.exists():
        direct = local_bin / "ffmpeg.exe"
        if direct.exists():
            return str(direct)
        for found in local_bin.glob("**/ffmpeg.exe"):
            return str(found)

    # 2. Check system PATH (Windows / macOS / Linux)
    sys_ffmpeg = shutil.which("ffmpeg")
    if sys_ffmpeg:
        return sys_ffmpeg

    # 3. Check AppData WinGet Links (Windows)
    winget_link = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Links" / "ffmpeg.exe"
    if winget_link.exists():
        return str(winget_link)

    # 4. Automatic bundled fallback via imageio-ffmpeg (installed by requirements.txt)
    try:
        import imageio_ffmpeg
        bundled = imageio_ffmpeg.get_ffmpeg_exe()
        if bundled and os.path.exists(bundled):
            return bundled
    except Exception:
        pass

    raise RuntimeError("FFmpeg executable not found. Run install.bat or pip install imageio-ffmpeg.")


def _find_ffprobe() -> Optional[str]:
    ffmpeg_bin = find_ffmpeg()
    if ffmpeg_bin.lower().endswith("ffmpeg.exe"):
        cand = ffmpeg_bin[:-10] + "ffprobe.exe"
        if os.path.exists(cand):
            return cand
    elif ffmpeg_bin.endswith("ffmpeg"):
        cand = ffmpeg_bin[:-6] + "ffprobe"
        if os.path.exists(cand):
            return cand
    return shutil.which("ffprobe")


def get_audio_duration_ffprobe(media_path: Path) -> float:
    if not Path(media_path).exists():
        return 3.5
    ffprobe = _find_ffprobe()
    if ffprobe:
        try:
            cmd = [
                ffprobe, "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", str(media_path),
            ]
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
            return float(res.stdout.strip())
        except Exception as e:
            logger.warning(f"ffprobe duration failed for {media_path}: {e}")

    # Fallback: parse Duration directly from `ffmpeg -i` stderr (works with imageio-ffmpeg without ffprobe)
    try:
        ffmpeg_bin = find_ffmpeg()
        proc = subprocess.run(
            [ffmpeg_bin, "-hide_banner", "-i", str(media_path)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        m = _FFMPEG_DUR_RE.search(proc.stderr or "")
        if m:
            h, mn, sec = int(m.group(1)), int(m.group(2)), float(m.group(3))
            return h * 3600.0 + mn * 60.0 + sec
    except Exception as e:
        logger.warning(f"ffmpeg duration fallback failed for {media_path}: {e}")
    return 3.5


def has_audio_stream(media_path: Path) -> bool:
    if not Path(media_path).exists():
        return True
    ffprobe = _find_ffprobe()
    if ffprobe:
        try:
            cmd = [
                ffprobe, "-v", "error", "-select_streams", "a",
                "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(media_path),
            ]
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            return bool(res.stdout.strip())
        except Exception:
            return True

    try:
        ffmpeg_bin = find_ffmpeg()
        proc = subprocess.run(
            [ffmpeg_bin, "-hide_banner", "-i", str(media_path)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        return "Audio:" in (proc.stderr or "")
    except Exception:
        return True


def extract_last_frame(video_path: Path, output_image_path: Path) -> Path:
    ffmpeg_bin = find_ffmpeg()
    output_image_path.parent.mkdir(parents=True, exist_ok=True)

    for seek_offset in ("-0.12", "-0.35", "-0.8"):
        cmd = [
            ffmpeg_bin, "-y",
            "-sseof", seek_offset,
            "-i", str(video_path),
            "-update", "1",
            "-frames:v", "1",
            "-q:v", "2",
            str(output_image_path),
        ]
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if proc.returncode == 0 and output_image_path.exists() and output_image_path.stat().st_size > 500:
            logger.info(f"Extracted last frame from {video_path.name} -> {output_image_path.name}")
            return output_image_path

    cmd = [
        ffmpeg_bin, "-y",
        "-i", str(video_path),
        "-frames:v", "1",
        "-q:v", "2",
        str(output_image_path),
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0 or not output_image_path.exists():
        raise RuntimeError(f"Failed to extract last frame from {video_path}: {proc.stderr}")
    return output_image_path


def stitch_video_only_xfade(
    video_paths: List[Path],
    output_path: Path,
    transition_sec: float = 0.18,
    transition_type: str = "fade",
    aspect_ratio: Optional[str] = None,
) -> Path:
    if not video_paths:
        raise ValueError("No video paths provided for stitching.")
    if len(video_paths) == 1:
        shutil.copy2(video_paths[0], output_path)
        return output_path

    ffmpeg_bin = find_ffmpeg()
    fps = settings.get("video.fps", 30)
    w, h = resolve_video_dimensions(aspect_ratio)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    durations = [max(0.5, get_audio_duration_ffprobe(p)) for p in video_paths]
    t = min(transition_sec, min(durations) / 3.0)

    cmd = [ffmpeg_bin, "-y"]
    for p in video_paths:
        cmd.extend(["-i", str(p)])

    filter_parts = []
    for i in range(len(video_paths)):
        filter_parts.append(
            f"[{i}:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps},format=yuv420p,settb=AVTB,setpts=PTS-STARTPTS[v{i}]"
        )

    acc = durations[0]
    prev_tag = "[v0]"
    for i in range(1, len(video_paths)):
        offset = max(0.0, acc - t)
        out_tag = f"[vx{i}]"
        filter_parts.append(
            f"{prev_tag}[v{i}]xfade=transition={transition_type}:duration={t:.3f}:offset={offset:.3f}{out_tag}"
        )
        prev_tag = out_tag
        acc = acc + durations[i] - t

    cmd.extend([
        "-filter_complex", ";".join(filter_parts),
        "-map", prev_tag,
        "-an",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19",
        "-pix_fmt", "yuv420p",
        str(output_path),
    ])

    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg video-only xfade stitch failed: {proc.stderr}")
    return output_path


async def compose_scene_video(
    image_path: Path,
    audio_path: Path,
    output_video_path: Path,
    srt_path: Optional[Path] = None,
    scene_number: int = 1,
    prompt: Optional[str] = None,
    reference_images: Optional[List[Path]] = None,
    cutout_spec: Optional[Dict[str, Any]] = None,
    aspect_ratio: Optional[str] = None,
    lead_character_id: Optional[str] = None,
    motion_engine_override: Optional[str] = None,
) -> Path:
    from app.adapters.motion import get_motion_adapter

    engine = motion_engine_override or settings.get("video.motion_engine", "cutout_2d")
    ratio = (aspect_ratio or settings.get("video.aspect_ratio", "16:9") or "16:9").strip()
    w, h = resolve_video_dimensions(ratio)

    # Subtitle conversion to ASS sized for target aspect ratio
    ass_path = None
    if srt_path and srt_path.exists() and settings.get("subtitles.enabled", True):
        ass_path = output_video_path.with_suffix(".ass")
        srt_to_ass(srt_path, ass_path, width=w, height=h)

    duration_sec = get_audio_duration_ffprobe(audio_path)

    # 1. Hybrid 2D Cutout Motion Engine
    if engine == "cutout_2d":
        adapter = get_motion_adapter("cutout_2d")
        return await adapter.create_motion_clip(
            image_path=image_path,
            audio_path=audio_path,
            output_video_path=output_video_path,
            duration_sec=duration_sec,
            scene_number=scene_number,
            prompt=prompt,
            ass_subtitle_path=ass_path,
            reference_images=reference_images,
            cutout_spec=cutout_spec,
            aspect_ratio=ratio,
            lead_character_id=lead_character_id,
        )

    # 2. Other Dynamic Motion Modes (Gemini Omni AI Video, Ken Burns, Belt AI)
    if engine in ("gemini_omni", "ken_burns", "belt_ai"):
        adapter = get_motion_adapter(engine)
        return await adapter.create_motion_clip(
            image_path=image_path,
            audio_path=audio_path,
            output_video_path=output_video_path,
            duration_sec=duration_sec,
            scene_number=scene_number,
            prompt=prompt,
            ass_subtitle_path=ass_path,
            reference_images=reference_images,
        )

    # 3. Static Fallback Mode
    ffmpeg_bin = find_ffmpeg()
    output_video_path.parent.mkdir(parents=True, exist_ok=True)

    vf_filters = [
        f"scale={w}:{h}:force_original_aspect_ratio=decrease",
        f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black",
        "setsar=1",
    ]

    if ass_path and ass_path.exists():
        escaped_ass = str(ass_path).replace("\\", "/").replace(":", "\\:")
        vf_filters.append(f"subtitles='{escaped_ass}'")

    vf_str = ",".join(vf_filters)

    cmd = [
        ffmpeg_bin, "-y",
        "-loop", "1", "-framerate", "30", "-i", str(image_path),
        "-i", str(audio_path),
        "-vf", vf_str,
        "-c:v", "libx264", "-tune", "stillimage",
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
        "-pix_fmt", "yuv420p",
        "-shortest",
        str(output_video_path),
    ]

    logger.info(f"Rendering static scene video: {output_video_path.name}")
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        logger.error(f"FFmpeg error: {proc.stderr}")
        raise RuntimeError(f"FFmpeg scene render failed: {proc.stderr}")

    return output_video_path


async def prepare_real_clip(
    raw_clip_path: Path,
    output_path: Path,
    max_duration: float = 4.0,
    aspect_ratio: Optional[str] = None,
) -> Path:
    ffmpeg_bin = find_ffmpeg()
    fps = settings.get("video.fps", 30)
    w, h = resolve_video_dimensions(aspect_ratio)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps},setsar=1"
    clip_has_audio = has_audio_stream(raw_clip_path)

    if clip_has_audio:
        cmd = [
            ffmpeg_bin, "-y",
            "-ss", "0", "-t", str(max_duration),
            "-i", str(raw_clip_path),
            "-vf", vf,
            "-c:v", "libx264", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
            "-pix_fmt", "yuv420p",
            str(output_path),
        ]
    else:
        cmd = [
            ffmpeg_bin, "-y",
            "-ss", "0", "-t", str(max_duration),
            "-i", str(raw_clip_path),
            "-f", "lavfi", "-t", str(max_duration), "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
            "-map", "0:v:0", "-map", "1:a:0",
            "-vf", vf,
            "-c:v", "libx264", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
            "-pix_fmt", "yuv420p",
            "-shortest",
            str(output_path),
        ]

    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        logger.error(f"Failed to prepare real clip: {proc.stderr}")
        raise RuntimeError(f"Real clip processing failed: {proc.stderr}")

    return output_path


def _assemble_with_xfade(
    ffmpeg_bin: str,
    all_clips: List[Path],
    output_path: Path,
    transition_type: str = "fade",
    transition_sec: float = 0.25,
    aspect_ratio: Optional[str] = None,
) -> bool:
    if len(all_clips) < 2:
        return False

    fps = settings.get("video.fps", 30)
    w, h = resolve_video_dimensions(aspect_ratio)
    durations = [max(0.6, get_audio_duration_ffprobe(c)) for c in all_clips]
    t = max(0.08, min(float(transition_sec), min(durations) / 3.0))

    cmd = [ffmpeg_bin, "-y"]
    for c in all_clips:
        cmd.extend(["-i", str(c)])

    filter_parts = []
    for i, c in enumerate(all_clips):
        filter_parts.append(
            f"[{i}:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps},format=yuv420p,settb=AVTB,setpts=PTS-STARTPTS[v{i}]"
        )
        if has_audio_stream(c):
            filter_parts.append(
                f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS[a{i}]"
            )
        else:
            filter_parts.append(
                f"aevalsrc=0:channel_layout=stereo:sample_rate=44100:d={durations[i]:.3f}[a{i}]"
            )

    acc = durations[0]
    v_prev = "[v0]"
    a_prev = "[a0]"
    for i in range(1, len(all_clips)):
        offset = max(0.0, acc - t)
        v_out = f"[vx{i}]"
        a_out = f"[ax{i}]"
        filter_parts.append(
            f"{v_prev}[v{i}]xfade=transition={transition_type}:duration={t:.3f}:offset={offset:.3f}{v_out}"
        )
        filter_parts.append(
            f"{a_prev}[a{i}]acrossfade=d={t:.3f}:c1=tri:c2=tri{a_out}"
        )
        v_prev = v_out
        a_prev = a_out
        acc = acc + durations[i] - t

    cmd.extend([
        "-filter_complex", ";".join(filter_parts),
        "-map", v_prev,
        "-map", a_prev,
        "-c:v", "libx264", "-preset", "fast", "-crf", "20",
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
        "-pix_fmt", "yuv420p",
        str(output_path),
    ])

    logger.info(
        f"Stitching {len(all_clips)} clips ({w}x{h}) with smooth xfade ({transition_type}, {t:.2f}s) + acrossfade..."
    )
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        logger.warning(f"Smooth xfade stitch failed ({proc.stderr[-300:]}), falling back to standard concat.")
        return False
    return True


async def assemble_full_video(
    clip_id: str,
    scene_videos: List[Path],
    real_clip_path: Optional[Path] = None,
    apply_anti_ban: bool = True,
    smooth_transition: Optional[bool] = None,
    aspect_ratio: Optional[str] = None,
) -> Path:
    ffmpeg_bin = find_ffmpeg()
    temp_dir = settings.path("temp_assets") / clip_id
    concat_list_file = temp_dir / "concat_list.txt"
    raw_assembled = temp_dir / "raw_assembled.mp4"
    final_output = temp_dir / "final_preview.mp4"

    all_clips = list(scene_videos)
    if real_clip_path and real_clip_path.exists():
        all_clips.append(real_clip_path)

    use_xfade = (
        bool(smooth_transition)
        if smooth_transition is not None
        else bool(settings.get("video.smooth_transition", True))
    )
    tr_type = str(settings.get("video.transition_type", "fade") or "fade")
    tr_dur = float(settings.get("video.transition_duration_sec", 0.25) or 0.25)

    stitched_smoothly = False
    if use_xfade and len(all_clips) >= 2:
        stitched_smoothly = _assemble_with_xfade(
            ffmpeg_bin=ffmpeg_bin,
            all_clips=all_clips,
            output_path=raw_assembled,
            transition_type=tr_type,
            transition_sec=tr_dur,
            aspect_ratio=aspect_ratio,
        )

    if not stitched_smoothly:
        if len(all_clips) == 1:
            shutil.copy2(all_clips[0], raw_assembled)
        else:
            with open(concat_list_file, "w", encoding="utf-8") as f:
                for c in all_clips:
                    clean_path = str(c.resolve()).replace("\\", "/")
                    f.write(f"file '{clean_path}'\n")

            concat_cmd = [
                ffmpeg_bin, "-y",
                "-f", "concat", "-safe", "0",
                "-i", str(concat_list_file),
                "-c", "copy",
                str(raw_assembled),
            ]
            proc = subprocess.run(concat_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            if proc.returncode != 0:
                logger.error(f"Concat error: {proc.stderr}")
                raise RuntimeError(f"Video concat failed: {proc.stderr}")

    # Mix subtle Background Atmosphere / BGM
    current_assembled = raw_assembled
    bgm_enabled = settings.get("audio.bgm_enabled", True)
    bgm_rel = settings.get("audio.bgm_file", "assets/audio/bgm/dark_folk_ambient.wav")
    bgm_path = PROJECT_ROOT / bgm_rel
    bgm_vol = settings.get("audio.bgm_volume", 0.12)

    if bgm_enabled and bgm_path.exists():
        bgm_assembled = temp_dir / "bgm_assembled.mp4"
        logger.info(f"Mixing Ambient BGM ({bgm_path.name}) into {clip_id}...")
        bgm_cmd = [
            ffmpeg_bin, "-y",
            "-i", str(raw_assembled),
            "-i", str(bgm_path),
            "-filter_complex",
            f"[1:a]aloop=loop=-1:size=2e+09,volume={bgm_vol}[bgm];[0:a]volume=1.0[voice];[voice][bgm]amix=inputs=2:duration=first:dropout_transition=2[aout]",
            "-map", "0:v", "-map", "[aout]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            str(bgm_assembled),
        ]
        proc_bgm = subprocess.run(bgm_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if proc_bgm.returncode == 0:
            current_assembled = bgm_assembled
        else:
            logger.warning(f"BGM mixing failed: {proc_bgm.stderr}, using unmixed video")

    if not apply_anti_ban:
        shutil.copy2(current_assembled, final_output)
    else:
        speed_factor = 1.0 + random.uniform(-0.005, 0.005)
        brightness_val = random.uniform(-0.008, 0.008)
        contrast_val = 1.0 + random.uniform(-0.008, 0.008)
        random_hash_seed = f"hash_seed_{random.randint(1000000, 9999999)}"

        pts_factor = 1.0 / speed_factor
        anti_ban_vf = f"setpts={pts_factor:.4f}*PTS,eq=brightness={brightness_val:.3f}:contrast={contrast_val:.3f}"
        anti_ban_af = f"atempo={speed_factor:.4f}"

        anti_ban_cmd = [
            ffmpeg_bin, "-y",
            "-i", str(current_assembled),
            "-vf", anti_ban_vf,
            "-af", anti_ban_af,
            "-c:v", "libx264", "-preset", "fast", "-crf", "20",
            "-c:a", "aac", "-b:a", "192k",
            "-pix_fmt", "yuv420p",
            "-map_metadata", "-1",
            "-metadata", f"comment={random_hash_seed}",
            str(final_output),
        ]

        logger.info(f"Applying Anti-Ban filters to {clip_id}...")
        proc_ab = subprocess.run(anti_ban_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if proc_ab.returncode != 0:
            logger.warning(f"Anti-ban pass failed, falling back to clean assembled: {proc_ab.stderr}")
            shutil.copy2(current_assembled, final_output)

    pending_dir = settings.path("pending")
    pending_dir.mkdir(parents=True, exist_ok=True)
    pending_target = pending_dir / f"{clip_id}.mp4"
    shutil.copy2(final_output, pending_target)

    return final_output
