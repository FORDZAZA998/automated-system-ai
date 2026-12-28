import html
import logging
import re
from typing import Dict
import httpx

logger = logging.getLogger(__name__)

SCRIPT_STYLE_RE = re.compile(r"<(script|style|noscript|svg|header|footer|nav)[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
TAG_RE = re.compile(r"<[^>]+>")
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
META_DESC_RE = re.compile(
    r'<meta[^>]+(?:name=["\']description["\']|property=["\']og:description["\'])[^>]+content=["\']([^"\']+)["\']',
    re.IGNORECASE,
)
WHITESPACE_RE = re.compile(r"\s+")


async def fetch_web_article_text(url: str, max_chars: int = 3500) -> Dict[str, str]:
    """
    Fetch readable article text from a user-supplied URL (news/blog/wiki)
    so the lead 2D character can narrate stories grounded in real online info.
    """
    clean_url = (url or "").strip()
    if not clean_url.startswith(("http://", "https://")):
        raise ValueError("URL must start with http:// or https://")

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "th-TH,th;q=0.9,en;q=0.8",
    }

    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
        resp = await client.get(clean_url, headers=headers)
        resp.raise_for_status()
        raw_html = resp.text

    title_match = TITLE_RE.search(raw_html)
    title = html.unescape(WHITESPACE_RE.sub(" ", title_match.group(1))).strip() if title_match else ""

    desc_match = META_DESC_RE.search(raw_html)
    desc = html.unescape(WHITESPACE_RE.sub(" ", desc_match.group(1))).strip() if desc_match else ""

    cleaned = SCRIPT_STYLE_RE.sub(" ", raw_html)
    cleaned = TAG_RE.sub(" ", cleaned)
    cleaned = html.unescape(cleaned)
    cleaned = WHITESPACE_RE.sub(" ", cleaned).strip()

    if len(cleaned) > max_chars:
        cleaned = cleaned[:max_chars].rsplit(" ", 1)[0] + "..."

    return {
        "url": clean_url,
        "title": title,
        "description": desc,
        "content": cleaned,
    }
