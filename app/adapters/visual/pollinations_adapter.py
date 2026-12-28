import asyncio
import logging
import urllib.parse
from pathlib import Path
from typing import Optional
import httpx
from app.adapters.base import BaseVisualAdapter
from app.adapters.visual.mock_adapter import MockVisualAdapter
from app.core.config import settings

logger = logging.getLogger(__name__)


class PollinationsVisualAdapter(BaseVisualAdapter):
    def __init__(self, model: Optional[str] = None):
        cfg_model = model or settings.get("adapters.visual.model", "flux")
        self.model = "flux" if str(cfg_model).startswith("gemini-") else cfg_model

    async def generate_image(self, prompt: str, output_path: Path, aspect_ratio: str = "9:16") -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)

        width, height = (768, 1344) if aspect_ratio == "9:16" else (1344, 768)
        encoded_prompt = urllib.parse.quote(prompt.strip())
        url = (
            f"https://image.pollinations.ai/prompt/{encoded_prompt}"
            f"?width={width}&height={height}&model={self.model}&nologo=true"
        )

        logger.info(f"Generating image via Pollinations AI ({self.model})...")

        max_retries = 2
        for attempt in range(1, max_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=45.0) as client:
                    resp = await client.get(url, follow_redirects=True)
                    if resp.status_code == 200:
                        content_type = resp.headers.get("content-type", "")
                        if "image" in content_type or len(resp.content) > 10000:
                            output_path.write_bytes(resp.content)
                            logger.info(f"Pollinations AI image generated: {output_path.name} ({len(resp.content)} bytes)")
                            return output_path
                    elif resp.status_code in (402, 429):
                        logger.warning(f"Pollinations free cooldown hit ({resp.status_code}), waiting 46s before retry...")
                        if attempt < max_retries:
                            await asyncio.sleep(46.0)
                            continue
                    else:
                        logger.warning(f"Pollinations HTTP error {resp.status_code}: {resp.text[:120]}")
            except Exception as e:
                logger.warning(f"Pollinations attempt {attempt} failed: {e}")

            if attempt < max_retries:
                await asyncio.sleep(2.0)

        logger.warning(f"Pollinations unavailable. Falling back to MockVisualAdapter for {output_path.name}")
        return await MockVisualAdapter().generate_image(prompt, output_path, aspect_ratio)
