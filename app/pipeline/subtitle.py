import re
from pathlib import Path
from typing import List
from app.core.config import settings

SPEAKER_TAG_RE = re.compile(r"^\[SPK:([A-Za-z0-9_]+)\]\s*")
# Thai combining vowels, tone marks, and diacritics that must NEVER be separated from their base consonant
THAI_COMBINING_CHARS = set(
    "\u0e31\u0e34\u0e35\u0e36\u0e37\u0e38\u0e39\u0e3a\u0e47\u0e48\u0e49\u0e4a\u0e4b\u0e4c\u0e4d\u0e4e"
)
# Thai leading vowels that belong to the FOLLOWING consonant (prefer not ending a line right after them)
THAI_LEADING_VOWELS = set("\u0e40\u0e41\u0e42\u0e43\u0e44")


def _slice_thai_safe(text: str, pos: int, max_chars: int) -> int:
    """Return a clean end index starting from pos without splitting Thai consonant+vowel/tone clusters."""
    n = len(text)
    end = min(n, pos + max_chars)
    if end >= n:
        return n
    # Never start the next line with a combining vowel/tone mark
    while end < n and text[end] in THAI_COMBINING_CHARS:
        end += 1
    # Avoid leaving a lone leading vowel (เ แ โ ใ ไ) dangling at the end of a line
    if end > pos + 4 and text[end - 1] in THAI_LEADING_VOWELS:
        end -= 1
    return end


def parse_srt_time(ts_str: str) -> str:
    # 00:00:01,234 -> 0:00:01.23
    ts = ts_str.strip().replace(",", ".")
    parts = ts.split(":")
    if len(parts) == 3:
        h, m, s = parts
        s_float = float(s)
        return f"{int(h)}:{int(m):02d}:{s_float:05.2f}"
    return ts


def _wrap_thai_subtitle(text: str, max_chars: int = 30) -> str:
    """
    Wrap long Thai/mixed lines cleanly into balanced lines using ASS \\N breaks
    so text never clips off the left or right screen edges on 9:16 or 16:9.
    """
    clean = re.sub(r"\s+", " ", (text or "").strip())
    if len(clean) <= max_chars:
        return clean

    tokens = clean.split(" ")
    lines: List[str] = []
    cur = ""

    for tok in tokens:
        if not cur:
            if len(tok) <= max_chars:
                cur = tok
            else:
                # Hard-wrap very long unspaced Thai phrase cleanly (cluster-safe)
                pos = 0
                while pos < len(tok):
                    nxt = _slice_thai_safe(tok, pos, max_chars)
                    chunk = tok[pos:nxt]
                    pos = nxt
                    if pos < len(tok):
                        lines.append(chunk)
                    else:
                        cur = chunk
        elif len(cur) + 1 + len(tok) <= max_chars:
            cur = f"{cur} {tok}"
        else:
            lines.append(cur)
            if len(tok) <= max_chars:
                cur = tok
            else:
                pos = 0
                cur = ""
                while pos < len(tok):
                    nxt = _slice_thai_safe(tok, pos, max_chars)
                    chunk = tok[pos:nxt]
                    pos = nxt
                    if pos < len(tok):
                        lines.append(chunk)
                    else:
                        cur = chunk
    if cur:
        lines.append(cur)

    # Never drop trailing text lines — keep every word intact!
    return r"\N".join(lines)


def srt_to_ass(srt_file: Path, ass_file: Path, width: int = 1080, height: int = 1920):
    """
    Converts SRT file to crisp high-impact ASS subtitles scaled accurately for
    both 16:9 horizontal (1920x1080) and 9:16 vertical (1080x1920).
    Supports multi-speaker color styles via optional [SPK:CharMale/CharFemale/Elder] tags.
    """
    if not srt_file.exists():
        return

    is_landscape = width >= height
    font_name = settings.get("subtitles.font_name", "Leelawadee UI")
    primary_color = settings.get("subtitles.primary_color", "&H00FFFFFF")
    outline_color = settings.get("subtitles.outline_color", "&H00000000")

    if is_landscape:
        font_size = int(settings.get("subtitles.landscape_font_size", 54) or 54)
        outline_width = int(settings.get("subtitles.outline_width", 5) or 5)
        margin_lr = 140
        margin_v = int(settings.get("subtitles.landscape_bottom_margin", 54) or 54)
        max_chars = 52
    else:
        font_size = int(settings.get("subtitles.portrait_font_size", 44) or 44)
        outline_width = int(settings.get("subtitles.outline_width", 4) or 4)
        margin_lr = 70
        margin_v = int(settings.get("subtitles.bottom_margin", 260) or 260)
        max_chars = 33

    # Distinct readable colors in ASS BGR format (&H00BBGGRR):
    # Default/Narrator: crisp white
    # CharMale: warm amber/gold (&H0066D9FF)
    # CharFemale: soft rose-pink/peach (&H00C8B4FF)
    # Elder: pale cyan (&H00FFE6A8)
    ass_header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font_name},{font_size},{primary_color},&H000000FF,{outline_color},&H90000000,-1,0,0,0,100,100,0,0,1,{outline_width},2,2,{margin_lr},{margin_lr},{margin_v},1
Style: Narrator,{font_name},{font_size},{primary_color},&H000000FF,{outline_color},&H90000000,-1,0,0,0,100,100,0,0,1,{outline_width},2,2,{margin_lr},{margin_lr},{margin_v},1
Style: CharMale,{font_name},{font_size},&H0066D9FF,&H000000FF,{outline_color},&H90000000,-1,0,0,0,100,100,0,0,1,{outline_width},2,2,{margin_lr},{margin_lr},{margin_v},1
Style: CharFemale,{font_name},{font_size},&H00C8B4FF,&H000000FF,{outline_color},&H90000000,-1,0,0,0,100,100,0,0,1,{outline_width},2,2,{margin_lr},{margin_lr},{margin_v},1
Style: Elder,{font_name},{font_size},&H00FFE6A8,&H000000FF,{outline_color},&H90000000,-1,-1,0,0,100,100,0,0,1,{outline_width},2,2,{margin_lr},{margin_lr},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    valid_styles = {"Default", "Narrator", "CharMale", "CharFemale", "Elder"}
    srt_content = srt_file.read_text(encoding="utf-8")
    blocks = re.split(r"\n\s*\n", srt_content.strip())

    events = []
    for b in blocks:
        lines = b.strip().split("\n")
        if len(lines) >= 3:
            time_match = re.search(
                r"(\d{2}:\d{2}:\d{2}[,\.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,\.]\d{3})",
                lines[1],
            )
            if time_match:
                start_t = parse_srt_time(time_match.group(1))
                end_t = parse_srt_time(time_match.group(2))
                text = " ".join([l.strip() for l in lines[2:]])
                style = "Default"
                m_spk = SPEAKER_TAG_RE.match(text)
                if m_spk:
                    cand = m_spk.group(1)
                    if cand in valid_styles:
                        style = cand
                    text = text[m_spk.end():].strip()
                if style in ("CharMale", "CharFemale", "Elder") and not (text.startswith("“") or text.startswith('"')):
                    text = f"“{text}”"
                wrapped = _wrap_thai_subtitle(text, max_chars=max_chars)
                events.append(f"Dialogue: 0,{start_t},{end_t},{style},,0,0,0,,{wrapped}")

    ass_file.parent.mkdir(parents=True, exist_ok=True)
    with open(ass_file, "w", encoding="utf-8") as f:
        f.write(ass_header + "\n".join(events))
