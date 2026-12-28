import subprocess
import logging
from pathlib import Path
from typing import Optional, List
from app.adapters.motion.base import BaseMotionAdapter
from app.core.config import settings

logger = logging.getLogger(__name__)

class KenBurnsMotionAdapter(BaseMotionAdapter):
    """
    High-performance free motion engine using FFmpeg Ken Burns (Pan & Zoom) algorithm.
    Alternates motion dynamics across scenes to create a professional video feel.
    """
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
        from app.pipeline.composer import find_ffmpeg
        ffmpeg_bin = find_ffmpeg()
        output_video_path.parent.mkdir(parents=True, exist_ok=True)
        
        fps = settings.get("video.fps", 30)
        frames = max(30, int(duration_sec * fps))
        
        # Select motion style according to scene storytelling role
        # Scene 1: Dramatic Hook (Zoom-in)
        # Scene 2: Feature Showcase (Pan-down / Reveal)
        # Scene 3: Lifestyle / Social proof (Zoom-out)
        # Scene 4+: Call to action (Urgent Zoom-in)
        mode = scene_number % 4
        if mode == 1:
            # Slow Zoom In
            zoom_expr = f"zoompan=z='min(zoom+0.0016,1.20)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps={fps}"
        elif mode == 2:
            # Pan Down
            zoom_expr = f"zoompan=z='1.14':x='iw/2-(iw/zoom/2)':y='(ih-ih/zoom)*(on/{frames})':d={frames}:s=1080x1920:fps={fps}"
        elif mode == 3:
            # Slow Zoom Out
            zoom_expr = f"zoompan=z='if(lte(zoom,1.0),1.18,max(1.001,zoom-0.0016))':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps={fps}"
        else:
            # Pan Up with slight zoom
            zoom_expr = f"zoompan=z='min(zoom+0.0012,1.15)':x='iw/2-(iw/zoom/2)':y='(ih-ih/zoom)*(1-on/{frames})':d={frames}:s=1080x1920:fps={fps}"

        # Construct Filter Complex
        # 1. Scale input to canvas, crop to 1080x1920
        # 2. Apply dynamic Ken Burns zoompan
        # 3. Burn subtitles if available
        vf_filters = [
            f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,{zoom_expr}[v_motion]"
        ]
        
        last_v_tag = "[v_motion]"
        if ass_subtitle_path and ass_subtitle_path.exists() and settings.get("subtitles.enabled", True):
            escaped_ass = str(ass_subtitle_path).replace("\\", "/").replace(":", "\\:")
            vf_filters.append(f"{last_v_tag}subtitles='{escaped_ass}'[v_out]")
            last_v_tag = "[v_out]"
            
        filter_str = ";".join(vf_filters)
        
        cmd = [
            ffmpeg_bin, "-y",
            "-i", str(image_path),
            "-i", str(audio_path),
            "-filter_complex", filter_str,
            "-map", last_v_tag,
            "-map", "1:a",
            "-c:v", "libx264", "-preset", "fast", "-crf", "20",
            "-c:a", "aac", "-b:a", "192k",
            "-pix_fmt", "yuv420p",
            "-shortest",
            str(output_video_path)
        ]
        
        logger.info(f"Rendering Ken Burns motion scene {scene_number} ({duration_sec:.1f}s)...")
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if proc.returncode != 0:
            logger.error(f"Ken Burns rendering error: {proc.stderr}")
            raise RuntimeError(f"Ken Burns rendering failed: {proc.stderr}")
            
        return output_video_path
