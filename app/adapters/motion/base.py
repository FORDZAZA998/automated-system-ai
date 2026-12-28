from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional, List


class BaseMotionAdapter(ABC):
    @abstractmethod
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
        """
        Creates a motion video clip (9:16) for a single scene combining visual motion and audio.
        """
        pass
