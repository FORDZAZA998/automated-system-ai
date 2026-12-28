import asyncio
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from playwright.async_api import async_playwright
from app.uploaders.base import BasePlatformUploader
from app.uploaders.browser_manager import BrowserManager

logger = logging.getLogger(__name__)

class TikTokUploader(BasePlatformUploader):
    """TikTok Web Creator Studio Uploader using Playwright Stealth"""

    @property
    def platform_name(self) -> str:
        return "tiktok"

    async def check_login_status(self, account: Dict[str, Any]) -> bool:
        """Check if TikTok account is logged in"""
        try:
            async with async_playwright() as p:
                context = await BrowserManager.create_context(p, account, headless=True)
                page = await context.new_page()
                await page.goto("https://www.tiktok.com/creator-center/upload", timeout=20000, wait_until="domcontentloaded")
                await asyncio.sleep(2)
                
                # If redirected to login, status is false
                current_url = page.url
                is_logged_in = "login" not in current_url and "creator-center/upload" in current_url
                await context.close()
                return is_logged_in
        except Exception as e:
            logger.error(f"Error checking TikTok login status for {account.get('id')}: {e}")
            return False

    async def open_login_window(self, account: Dict[str, Any]):
        """Open headful browser window for manual QR/password login"""
        async with async_playwright() as p:
            context = await BrowserManager.create_context(p, account, headless=False)
            page = await context.new_page()
            await page.goto("https://www.tiktok.com/login", timeout=60000)
            
            logger.info(f"Opened TikTok login browser for {account['id']}. Waiting for user action...")
            # Wait up to 5 minutes or until user closes or navigates to feed/creator center
            for _ in range(60):
                await asyncio.sleep(5)
                try:
                    if "creator-center" in page.url or "foryou" in page.url or page.url == "https://www.tiktok.com/":
                        logger.info(f"TikTok login detected for {account['id']}!")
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
        """Upload video to TikTok via Creator Studio"""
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
                logger.info(f"Navigating to TikTok upload page for {account['id']}...")
                await page.goto("https://www.tiktok.com/creator-center/upload?from=upload", timeout=45000, wait_until="domcontentloaded")
                await asyncio.sleep(5)

                if "login" in page.url:
                    await context.close()
                    return {"success": False, "error": "Account not logged in. Please run Login first."}

                # Find file input (may be inside an iframe in TikTok Creator Center)
                file_input = None
                for frame in page.frames:
                    try:
                        elem = await frame.query_selector('input[type="file"]')
                        if elem:
                            file_input = elem
                            break
                    except Exception:
                        pass
                
                if not file_input:
                    file_input = await page.query_selector('input[type="file"]')

                if not file_input:
                    await context.close()
                    return {"success": False, "error": "Could not find file upload input on TikTok page."}

                logger.info(f"Uploading file: {video_file}")
                await file_input.set_input_files(str(video_file))

                # Wait for upload and processing
                await asyncio.sleep(8)

                # Set caption
                # Look for contenteditable or textarea
                caption_elem = await page.query_selector('div[contenteditable="true"]')
                if caption_elem:
                    await caption_elem.click()
                    await page.keyboard.press("Control+A")
                    await page.keyboard.press("Backspace")
                    await page.keyboard.type(full_caption, delay=50)
                else:
                    textarea = await page.query_selector('textarea')
                    if textarea:
                        await textarea.fill(full_caption)

                await asyncio.sleep(3)

                # Look for Post button
                post_btn = await page.query_selector('button:has-text("Post"), button:has-text("โพสต์")')
                if post_btn:
                    # In production/dry-run, we can click post
                    await post_btn.click()
                    await asyncio.sleep(10)
                    await context.close()
                    return {"success": True, "platform": "tiktok", "account": account["id"], "caption": full_caption}
                else:
                    await context.close()
                    return {"success": False, "error": "Post button not found after file upload."}

            except Exception as e:
                logger.error(f"TikTok upload failed: {e}")
                await context.close()
                return {"success": False, "error": str(e)}
