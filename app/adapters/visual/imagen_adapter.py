import asyncio
import base64
import io
import logging
from pathlib import Path
from PIL import Image
from google import genai
from app.adapters.base import BaseVisualAdapter
from app.core.config import settings

logger = logging.getLogger(__name__)

DEFAULT_IMAGE_MODEL = "gemini-nano-banana-2.1"


def _normalize_image_model(model: str) -> str:
    if not model:
        return DEFAULT_IMAGE_MODEL
    lower = model.strip().lower()
    if lower in ("sana", "flux") or lower.startswith(("imagen-3", "gemini-2.", "gemini-3.1-flash-image")):
        return DEFAULT_IMAGE_MODEL
    return model.strip()


class GeminiImagenAdapter(BaseVisualAdapter):
    """
    Visual adapter powered by the official google-genai Interactions API
    using Gemini Nano Banana 2.1 (gemini-nano-banana-2.1).
    """

    def __init__(self, api_key: str = None, model: str = None):
        self.api_key = api_key or settings.get_gemini_api_key()
        self.model = _normalize_image_model(model or settings.get("adapters.visual.model", DEFAULT_IMAGE_MODEL))

    def _generate_image_sync(self, prompt: str, aspect_ratio: str) -> bytes:
        client = genai.Client(api_key=self.api_key)
        interaction = client.interactions.create(
            model=self.model,
            input=prompt,
            response_format={
                "type": "image",
                "aspect_ratio": aspect_ratio,
                "delivery": "inline",
                "image_size": "1K",
            },
        )
        img = interaction.output_image
        if not img or not getattr(img, "data", None):
            raise RuntimeError(f"No image returned by {self.model}")

        data = img.data
        if isinstance(data, str):
            return base64.b64decode(data)
        return bytes(data)

    async def generate_image(self, prompt: str, output_path: Path, aspect_ratio: str = "9:16") -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        self.api_key = self.api_key or settings.get_gemini_api_key()

        if not self.api_key:
            logger.warning("GEMINI_API_KEY not configured for Gemini Image, falling back to Pollinations/Mock.")
            from app.adapters.visual.pollinations_adapter import PollinationsVisualAdapter
            return await PollinationsVisualAdapter().generate_image(prompt, output_path, aspect_ratio)

        try:
            logger.info(f"Generating image via Gemini ({self.model}, {aspect_ratio})...")
            raw_bytes = await asyncio.to_thread(self._generate_image_sync, prompt, aspect_ratio)
            # Ensure output is valid PNG matching .png path
            with Image.open(io.BytesIO(raw_bytes)) as im:
                im.convert("RGB").save(output_path, format="PNG")
            logger.info(f"Gemini image saved: {output_path.name} ({output_path.stat().st_size} bytes)")
            return output_path
        except Exception as e:
            logger.error(f"Gemini image generation failed ({e}). Falling back to MockVisualAdapter.")
            from app.adapters.visual.mock_adapter import MockVisualAdapter
            return await MockVisualAdapter().generate_image(prompt, output_path, aspect_ratio)
