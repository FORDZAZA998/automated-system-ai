import asyncio
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from playwright.async_api import async_playwright
from app.uploaders.base import BasePlatformUploader
from app.uploaders.browser_manager import BrowserManager

logger = logging.getLogger(__name__)

class FacebookReelsUploader(BasePlatformUploader):
    """Facebook Reels Uploader using Playwright Stealth via Meta Business Suite"""

    @property
    def platform_name(self) -> str:
        return "facebook"

    async def check_login_status(self, account: Dict[str, Any]) -> bool:
        """Check if Facebook session is active"""
        try:
            async with async_playwright() as p:
                context = await BrowserManager.create_context(p, account, headless=True)
                page = await context.new_page()
                await page.goto("https://www.facebook.com", timeout=35000, wait_until="domcontentloaded")
                await asyncio.sleep(4)
                
                # Check if login form is displayed
                login_form = await page.query_selector('input[name="email"], #email')
                is_logged_in = login_form is None and "login" not in page.url
                await context.close()
                return is_logged_in
        except Exception as e:
            logger.error(f"Error checking Facebook login for {account.get('id')}: {e}")
            return False

    async def open_login_window(self, account: Dict[str, Any]):
        """Open browser window for Facebook login"""
        async with async_playwright() as p:
            context = await BrowserManager.create_context(p, account, headless=False)
            page = await context.new_page()
            await page.goto("https://www.facebook.com/login", timeout=60000)
            
            logger.info(f"Opened Facebook login window for {account['id']}. Waiting for login...")
            for _ in range(60):
                await asyncio.sleep(5)
                try:
                    if page.url == "https://www.facebook.com/" or "checkpoint" not in page.url:
                        login_input = await page.query_selector('input[name="email"]')
                        if not login_input and "login" not in page.url:
                            logger.info(f"Facebook login detected for {account['id']}!")
                            await asyncio.sleep(3)
                            break
                except Exception:
                    break
            await context.close()

    async def upload_video(
        self,
        account: Dict[str, Any],
        video_path: str,
        caption: str,
        hashtags: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Upload video to Facebook Reels via Meta Business Suite / Reels Creator"""
        video_file = Path(video_path).resolve()
        if not video_file.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")

        full_caption = caption
        if hashtags:
            full_caption += " " + " ".join(f"#{t.strip('#')}" for t in hashtags)

        async with async_playwright() as p:
            context = await BrowserManager.create_context(p, account, headless=False)
            page = await context.new_page()
            
            try:
                logger.info(f"Navigating to Meta Business Reels Composer for {account['id']}...")
                await page.goto("https://business.facebook.com/latest/reels_composer", timeout=45000, wait_until="domcontentloaded")
                await asyncio.sleep(6)

                if "login" in page.url:
                    await context.close()
                    return {"success": False, "error": "Account not logged into Facebook / Meta Business Suite."}

                # Find file input
                file_input = await page.query_selector('input[type="file"]')
                if not file_input:
                    await context.close()
                    return {"success": False, "error": "File input not found on Reels composer."}

                logger.info(f"Selecting reel video file: {video_file}")
                await file_input.set_input_files(str(video_file))
                await asyncio.sleep(8)

                # Set Caption
                caption_input = await page.query_selector('div[role="textbox"], textarea')
                if caption_input:
                    await caption_input.click()
                    await page.keyboard.press("Control+A")
                    await page.keyboard.press("Backspace")
                    await page.keyboard.type(full_caption, delay=30)

                await asyncio.sleep(3)

                # Click Next buttons until Publish
                for _ in range(2):
                    next_btn = await page.query_selector('div[aria-label="Next"], div[aria-label="ถัดไป"], button:has-text("Next")')
                    if next_btn:
                        await next_btn.click()
                        await asyncio.sleep(2)

                # Publish button
                publish_btn = await page.query_selector('div[aria-label="Publish"], div[aria-label="เผยแพร่"], button:has-text("Publish")')
                if publish_btn:
                    await publish_btn.click()
                    await asyncio.sleep(10)
                    await context.close()
                    return {"success": True, "platform": "facebook", "account": account["id"], "caption": full_caption}
                else:
                    await context.close()
                    return {"success": False, "error": "Publish button not found on Meta Reels composer."}

            except Exception as e:
                logger.error(f"Facebook upload failed: {e}")
                await context.close()
                return {"success": False, "error": str(e)}
