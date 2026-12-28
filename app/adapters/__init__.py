from app.core.config import settings
from app.adapters.base import BaseLLMAdapter, BaseVisualAdapter, BaseVoiceAdapter
from app.adapters.llm.mock_adapter import MockLLMAdapter
from app.adapters.llm.gemini_adapter import GeminiLLMAdapter
from app.adapters.visual.mock_adapter import MockVisualAdapter
from app.adapters.visual.imagen_adapter import GeminiImagenAdapter
from app.adapters.visual.pollinations_adapter import PollinationsVisualAdapter
from app.adapters.voice.mock_adapter import MockVoiceAdapter
from app.adapters.voice.edge_tts_adapter import EdgeTTSAdapter

def get_llm_adapter(override_provider: str = None) -> BaseLLMAdapter:
    provider = override_provider or settings.get("adapters.llm.provider", "mock")
    if provider == "gemini":
        return GeminiLLMAdapter()
    return MockLLMAdapter()

def get_visual_adapter(override_provider: str = None) -> BaseVisualAdapter:
    provider = override_provider or settings.get("adapters.visual.provider", "pollinations")
    if provider == "pollinations":
        return PollinationsVisualAdapter()
    elif provider == "gemini_imagen":
        return GeminiImagenAdapter()
    return MockVisualAdapter()

def get_voice_adapter(override_provider: str = None, override_voice: str = None) -> BaseVoiceAdapter:
    provider = override_provider or settings.get("adapters.voice.provider", "edge_tts")
    if provider == "edge_tts":
        return EdgeTTSAdapter(voice=override_voice)
    return MockVoiceAdapter()
