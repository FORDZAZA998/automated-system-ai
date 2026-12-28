import asyncio
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from playwright.async_api import async_playwright
from app.uploaders.base import BasePlatformUploader
from app.uploaders.browser_manager import BrowserManager

logger = logging.getLogger(__name__)

class YouTubeUploader(BasePlatformUploader):
    """YouTube Shorts Uploader via YouTube Studio web interface using Playwright Stealth"""

    @property
    def platform_name(self) -> str:
        return "youtube"

    async def check_login_status(self, account: Dict[str, Any]) -> bool:
        """Check if Google / YouTube Studio session is active"""
        try:
            async with async_playwright() as p:
                context = await BrowserManager.create_context(p, account, headless=True)
                page = await context.new_page()
                await page.goto("https://studio.youtube.com", timeout=35000, wait_until="domcontentloaded")
                await asyncio.sleep(4)
                
                current_url = page.url
                is_logged_in = "accounts.google.com" not in current_url and "studio.youtube.com" in current_url
                await context.close()
                return is_logged_in
        except Exception as e:
            logger.error(f"Error checking YouTube login for {account.get('id')}: {e}")
            return False

    async def open_login_window(self, account: Dict[str, Any]):
        """Open browser window for manual Google / YouTube Studio login"""
        async with async_playwright() as p:
            context = await BrowserManager.create_context(p, account, headless=False)
            page = await context.new_page()
            await page.goto("https://studio.youtube.com", timeout=60000)
            
            logger.info(f"Opened YouTube Studio login window for {account['id']}. Waiting for login...")
            for _ in range(60):
                await asyncio.sleep(5)
                try:
                    if "studio.youtube.com/channel" in page.url:
                        logger.info(f"YouTube login detected for {account['id']}!")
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
        """Upload video as YouTube Short via YouTube Studio"""
        video_file = Path(video_path).resolve()
        if not video_file.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")

        # Ensure #Shorts is present in caption or hashtags
        full_tags = list(hashtags) if hashtags else []
        if not any("shorts" in t.lower() for t in full_tags) and "#Shorts" not in caption:
            full_tags.append("Shorts")

        full_caption = caption
        if full_tags:
            full_caption += " " + " ".join(f"#{t.strip('#')}" for t in full_tags)

        async with async_playwright() as p:
            context = await BrowserManager.create_context(p, account, headless=False)
            page = await context.new_page()
            
            try:
                logger.info(f"Navigating to YouTube Studio for {account['id']}...")
                await page.goto("https://studio.youtube.com", timeout=45000, wait_until="domcontentloaded")
                await asyncio.sleep(4)

                if "accounts.google.com" in page.url:
                    await context.close()
                    return {"success": False, "error": "Account not logged in to Google. Please run Login first."}

                # Click Create button
                create_btn = await page.query_selector('#create-icon, button[aria-label="Create"], button[aria-label="สร้าง"]')
                if create_btn:
                    await create_btn.click()
                    await asyncio.sleep(1)

                # Click Upload videos
                upload_menu_item = await page.query_selector('tp-yt-paper-item:has-text("Upload videos"), tp-yt-paper-item:has-text("อัปโหลดวิดีโอ")')
                if upload_menu_item:
                    await upload_menu_item.click()
                    await asyncio.sleep(2)

                # Set input file
                file_input = await page.query_selector('input[type="file"]')
                if not file_input:
                    await context.close()
                    return {"success": False, "error": "Upload file input not found in YouTube Studio."}

                logger.info(f"Selecting video file: {video_file}")
                await file_input.set_input_files(str(video_file))
                await asyncio.sleep(8)

                # Set Title
                title_box = await page.query_selector('#textbox[aria-label="Add a title that describes your video (type @ to mention a channel)"], #title-textarea #textbox')
                if title_box:
                    await title_box.click()
                    await page.keyboard.press("Control+A")
                    await page.keyboard.press("Backspace")
                    # Title limit is 100 chars
                    short_title = full_caption[:95]
                    await page.keyboard.type(short_title, delay=30)

                await asyncio.sleep(2)

                # Select "No, it's not made for kids" (Name: NOT_MADE_FOR_KIDS)
                not_for_kids_radio = await page.query_selector('tp-yt-paper-radio-button[name="VIDEO_MADE_FOR_KIDS_NOT_MFK"]')
                if not_for_kids_radio:
                    await not_for_kids_radio.click()

                await asyncio.sleep(2)

                # Click Next through tabs (Details -> Video elements -> Checks -> Visibility)
                for _ in range(3):
                    next_btn = await page.query_selector('#next-button')
                    if next_btn:
                        await next_btn.click()
                        await asyncio.sleep(2)

                # Set visibility to Public (or Unlisted if configured)
                public_radio = await page.query_selector('tp-yt-paper-radio-button[name="PUBLIC"]')
                if public_radio:
                    await public_radio.click()
                    await asyncio.sleep(1)

                # Click Save/Publish
                done_btn = await page.query_selector('#done-button')
                if done_btn:
                    await done_btn.click()
                    await asyncio.sleep(8)
                    await context.close()
                    return {"success": True, "platform": "youtube", "account": account["id"], "caption": full_caption}
                else:
                    await context.close()
                    return {"success": False, "error": "Publish button (#done-button) not found."}

            except Exception as e:
                logger.error(f"YouTube upload failed: {e}")
                await context.close()
                return {"success": False, "error": str(e)}
