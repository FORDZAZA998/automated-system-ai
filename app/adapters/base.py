from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from pathlib import Path

class BaseLLMAdapter(ABC):
    @abstractmethod
    async def generate_script(self, product_info: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Takes product specifications/selling points and returns 3-4 scenes.
        Each scene format:
        {
            "scene_number": int,
            "visual_prompt": str, # English prompt optimized for vertical 9:16 generation
            "narration_text": str, # Local language voiceover (e.g. Thai)
            "duration_sec": float  # Target duration ~3-5s
        }
        """
        pass

class BaseVisualAdapter(ABC):
    @abstractmethod
    async def generate_image(self, prompt: str, output_path: Path, aspect_ratio: str = "9:16") -> Path:
        """
        Generates an image from prompt and writes it to output_path.
        Returns the output Path.
        """
        pass

class BaseVoiceAdapter(ABC):
    @abstractmethod
    async def generate_speech(self, text: str, output_audio_path: Path, output_srt_path: Optional[Path] = None) -> Dict[str, Any]:
        """
        Generates TTS audio and optional subtitle sync data.
        Returns dict: {"audio_path": Path, "duration_sec": float, "srt_path": Optional[Path]}
        """
        pass
