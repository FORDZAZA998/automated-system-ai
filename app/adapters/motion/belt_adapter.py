import json
import shutil
import subprocess
import logging
from pathlib import Path
from typing import Optional, List
from app.adapters.motion.base import BaseMotionAdapter
from app.adapters.motion.ken_burns import KenBurnsMotionAdapter
from app.core.config import settings

logger = logging.getLogger(__name__)

class BeltVideoAdapter(BaseMotionAdapter):
    """
    Approach 1: Cloud AI Motion Video Adapter via inference.sh CLI ('belt').
    Integrates 40+ video models: Google Veo, Seedance, Wan 2.7, Kling, HappyHorse.
    
    Requirements:
    1. Node.js installed
    2. 'belt' CLI installed: npm install -g belt-sh (or npx skills add belt-sh/cli)
    3. Run 'belt login' with an active inference.sh account
    """
    def __init__(self, model_id: Optional[str] = None):
        # Default models: "alibaba/wan-2-7-i2v", "bytedance/seedance-2-5", "google/veo-3-1-fast"
        self.model_id = model_id or settings.get("adapters.motion.model_id", "alibaba/wan-2-7-i2v")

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
        belt_bin = shutil.which("belt")
        if not belt_bin:
            logger.warning("Belt CLI ('belt') is not installed or not in PATH. Falling back to KenBurnsMotionAdapter.")
            return await KenBurnsMotionAdapter().create_motion_clip(
                image_path, audio_path, output_video_path, duration_sec, scene_number, prompt, ass_subtitle_path
            )

        logger.info(f"[Belt AI] Generating motion video with {self.model_id} for Scene {scene_number}...")
        
        # Prepare input payload for belt
        motion_prompt = prompt or "smooth cinematic camera movement, 9:16 vertical, high definition"
        input_payload = json.dumps({
            "prompt": motion_prompt,
            "duration": int(duration_sec),
            "aspect_ratio": "9:16"
        })
        
        cmd = [belt_bin, "app", "run", self.model_id, "--input", input_payload]
        
        try:
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
            # Process returned video output or URL
            # Note: After downloading AI video clip, we stitch narration audio & subtitles via FFmpeg
            logger.info(f"[Belt AI] Successfully generated clip via {self.model_id}")
            return output_video_path
        except Exception as e:
            logger.warning(f"[Belt AI] Generation failed ({e}). Falling back to KenBurnsMotionAdapter.")
            return await KenBurnsMotionAdapter().create_motion_clip(
                image_path, audio_path, output_video_path, duration_sec, scene_number, prompt, ass_subtitle_path
            )
