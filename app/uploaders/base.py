from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from pathlib import Path

class BasePlatformUploader(ABC):
    """Abstract base class for social media platform uploaders (Layer 5)"""

    @property
    @abstractmethod
    def platform_name(self) -> str:
        """Name of the platform (tiktok, youtube, facebook)"""
        pass

    @abstractmethod
    async def check_login_status(self, account: Dict[str, Any]) -> bool:
        """Check if the account profile is logged in and ready"""
        pass

    @abstractmethod
    async def open_login_window(self, account: Dict[str, Any]):
        """Open a headful browser session for manual login by the user"""
        pass

    @abstractmethod
    async def upload_video(
        self,
        account: Dict[str, Any],
        video_path: str,
        caption: str,
        hashtags: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Upload video to the platform and return the result dictionary"""
        pass
