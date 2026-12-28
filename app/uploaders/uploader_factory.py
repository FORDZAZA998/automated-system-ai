from typing import Dict
from app.uploaders.base import BasePlatformUploader
from app.uploaders.tiktok_uploader import TikTokUploader
from app.uploaders.youtube_uploader import YouTubeUploader
from app.uploaders.facebook_uploader import FacebookReelsUploader

_UPLOADERS: Dict[str, BasePlatformUploader] = {
    "tiktok": TikTokUploader(),
    "youtube": YouTubeUploader(),
    "facebook": FacebookReelsUploader(),
}

def get_uploader(platform: str) -> BasePlatformUploader:
    """Return uploader instance for the specified platform"""
    plat = platform.lower()
    if plat not in _UPLOADERS:
        raise ValueError(f"Unsupported platform: {platform}. Available: {list(_UPLOADERS.keys())}")
    return _UPLOADERS[plat]
