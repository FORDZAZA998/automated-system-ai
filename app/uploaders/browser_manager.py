import os
import re
from pathlib import Path
from typing import Dict, Any, Optional
from urllib.parse import urlparse

STEALTH_INIT_SCRIPT = """
// Overwrite navigator.webdriver
Object.defineProperty(navigator, 'webdriver', {
    get: () => undefined
});

// Mock Chrome runtime
window.chrome = {
    runtime: {},
    app: {},
    csi: () => {},
    loadTimes: () => {}
};

// Mock plugins
Object.defineProperty(navigator, 'plugins', {
    get: () => [1, 2, 3, 4, 5]
});

// Mock languages
Object.defineProperty(navigator, 'languages', {
    get: () => ['th-TH', 'th', 'en-US', 'en']
});
"""

def parse_proxy(proxy_str: Optional[str]) -> Optional[Dict[str, str]]:
    """Parse proxy URL into Playwright proxy format"""
    if not proxy_str or not proxy_str.strip():
        return None
    
    proxy_str = proxy_str.strip()
    if not proxy_str.startswith("http://") and not proxy_str.startswith("https://"):
        proxy_str = "http://" + proxy_str

    parsed = urlparse(proxy_str)
    server = f"{parsed.scheme}://{parsed.hostname}:{parsed.port or 8080}"
    
    proxy_config = {"server": server}
    if parsed.username:
        proxy_config["username"] = parsed.username
    if parsed.password:
        proxy_config["password"] = parsed.password
        
    return proxy_config

class BrowserManager:
    """Manages Playwright contexts, Stealth injections, and Persistent user profiles"""

    @staticmethod
    def get_user_data_path(account_id: str) -> Path:
        base_dir = Path("sessions") / account_id
        base_dir.mkdir(parents=True, exist_ok=True)
        return base_dir.resolve()

    @staticmethod
    async def create_context(playwright_instance, account: Dict[str, Any], headless: bool = True):
        user_data_dir = BrowserManager.get_user_data_path(account["id"])
        proxy_config = parse_proxy(account.get("proxy"))

        args = [
            "--disable-blink-features=AutomationControlled",
            "--disable-infobars",
            "--no-first-run",
            "--no-service-autorun",
            "--password-store=basic",
            "--lang=th-TH,th,en",
        ]

        context = await playwright_instance.chromium.launch_persistent_context(
            user_data_dir=str(user_data_dir),
            channel="chrome",
            headless=headless,
            proxy=proxy_config,
            args=args,
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        )

        # Inject stealth evasions into all pages
        await context.add_init_script(STEALTH_INIT_SCRIPT)
        return context
