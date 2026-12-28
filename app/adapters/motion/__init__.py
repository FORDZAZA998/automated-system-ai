from app.core.config import settings
from app.adapters.motion.base import BaseMotionAdapter
from app.adapters.motion.ken_burns import KenBurnsMotionAdapter
from app.adapters.motion.belt_adapter import BeltVideoAdapter
from app.adapters.motion.gemini_omni_adapter import GeminiOmniMotionAdapter
from app.adapters.motion.cutout_2d_adapter import Cutout2DMotionAdapter


def get_motion_adapter(override_engine: str = None) -> BaseMotionAdapter:
    engine = override_engine or settings.get("video.motion_engine", "cutout_2d")
    if engine == "cutout_2d":
        return Cutout2DMotionAdapter()
    if engine == "gemini_omni":
        return GeminiOmniMotionAdapter()
    if engine == "belt_ai":
        return BeltVideoAdapter()
    return KenBurnsMotionAdapter()
