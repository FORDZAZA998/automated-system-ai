import asyncio
import logging
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple
import edge_tts
from app.adapters.base import BaseVoiceAdapter
from app.core.config import settings

logger = logging.getLogger(__name__)

# Speaker voice profiles for Thai storytelling (Narrator + Characters)
# Edge-TTS Thai neural voices: th-TH-NiwatNeural (Male), th-TH-PremwadeeNeural (Female)
# Distinct personas are shaped using voice + rate + pitch.
VOICE_PROFILES: Dict[str, Dict[str, str]] = {
    "narrator": {
        "voice": "th-TH-NiwatNeural",
        "rate": "-6%",
        "pitch": "-4Hz",
        "style": "Narrator",
    },
    "character_male": {
        "voice": "th-TH-NiwatNeural",
        "rate": "+2%",
        "pitch": "+4Hz",
        "style": "CharMale",
    },
    "character_female": {
        "voice": "th-TH-PremwadeeNeural",
        "rate": "+0%",
        "pitch": "+0Hz",
        "style": "CharFemale",
    },
    "character_young": {
        "voice": "th-TH-PremwadeeNeural",
        "rate": "+4%",
        "pitch": "+5Hz",
        "style": "CharFemale",
    },
    "elder": {
        "voice": "th-TH-NiwatNeural",
        "rate": "-12%",
        "pitch": "-10Hz",
        "style": "Elder",
    },
}

# Thai/English text prefix mapping so users can also write multi-speaker lines directly in UI textarea
SPEAKER_PREFIX_ALIASES: Dict[str, str] = {
    "ผู้บรรยาย": "narrator",
    "คนเล่าเรื่อง": "narrator",
    "narrator": "narrator",
    "ตัวละครชาย": "character_male",
    "ชาย": "character_male",
    "พระเอก": "character_male",
    "character_male": "character_male",
    "male": "character_male",
    "ตัวละครหญิง": "character_female",
    "หญิง": "character_female",
    "นางเอก": "character_female",
    "character_female": "character_female",
    "female": "character_female",
    "วัยรุ่น": "character_young",
    "เด็ก": "character_young",
    "character_young": "character_young",
    "ผู้เฒ่า": "elder",
    "ชรา": "elder",
    "นักปราชญ์": "elder",
    "elder": "elder",
}


def normalize_speaker_role(speaker: Optional[str]) -> str:
    if not speaker:
        return "narrator"
    key = speaker.strip().lower()
    if key in VOICE_PROFILES:
        return key
    if key in SPEAKER_PREFIX_ALIASES:
        return SPEAKER_PREFIX_ALIASES[key]
    if "หญิง" in key or "female" in key or "woman" in key or "girl" in key:
        return "character_female"
    if "เฒ่า" in key or "ชรา" in key or "elder" in key or "old" in key or "sage" in key:
        return "elder"
    if "ชาย" in key or "male" in key or "man" in key or "hero" in key or "char" in key:
        return "character_male"
    return "narrator"


def parse_dialogue_lines_from_text(text: str) -> List[Dict[str, str]]:
    """
    Parse optional multi-speaker lines formatted as:
      ผู้บรรยาย: กาลครั้งหนึ่ง...
      ตัวละครหญิง: เจ้าจะไปไหน?
    If no speaker prefixes are found, returns a single narrator entry.
    """
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    if not lines:
        return []

    parsed: List[Dict[str, str]] = []
    found_prefix = False
    prefix_re = re.compile(r"^\[?([^:\[\]]{1,24})\]?\s*[:：]\s*(.+)$")

    for ln in lines:
        m = prefix_re.match(ln)
        if m:
            raw_label = m.group(1).strip()
            body = m.group(2).strip()
            role_key = raw_label.lower()
            if role_key in SPEAKER_PREFIX_ALIASES or role_key in VOICE_PROFILES:
                found_prefix = True
                parsed.append({
                    "speaker": normalize_speaker_role(raw_label),
                    "speaker_name": raw_label,
                    "text": body,
                })
                continue
        parsed.append({"speaker": "narrator", "speaker_name": "ผู้บรรยาย", "text": ln})

    if not found_prefix:
        return [{"speaker": "narrator", "speaker_name": "ผู้บรรยาย", "text": " ".join(lines)}]
    return parsed


def format_dialogues_to_text(dialogues: List[Dict[str, Any]]) -> str:
    """Format structured dialogues into readable Thai text for UI editing."""
    label_map = {
        "narrator": "ผู้บรรยาย",
        "character_male": "ตัวละครชาย",
        "character_female": "ตัวละครหญิง",
        "character_young": "วัยรุ่น",
        "elder": "ผู้เฒ่า",
    }
    out_lines = []
    for d in dialogues:
        txt = str(d.get("text") or "").strip()
        if not txt:
            continue
        role = normalize_speaker_role(d.get("speaker"))
        label = label_map.get(role, "ผู้บรรยาย")
        out_lines.append(f"{label}: {txt}")
    return "\n".join(out_lines)


def _srt_ts_to_ms(ts: str) -> int:
    ts = ts.strip().replace(".", ",")
    h, m, rest = ts.split(":")
    s, ms = rest.split(",")
    return ((int(h) * 3600 + int(m) * 60 + int(s)) * 1000) + int(ms)


def _ms_to_srt_ts(total_ms: int) -> str:
    total_ms = max(0, int(total_ms))
    ms = total_ms % 1000
    total_sec = total_ms // 1000
    s = total_sec % 60
    total_min = total_sec // 60
    m = total_min % 60
    h = total_min // 60
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _shift_and_tag_srt(srt_text: str, offset_ms: int, style_tag: str, start_idx: int) -> Tuple[List[str], int]:
    """Shift SRT cue timestamps by offset_ms and tag with [SPK:Style] for styled ASS subtitles."""
    blocks = re.split(r"\n\s*\n", (srt_text or "").strip())
    out_blocks: List[str] = []
    idx = start_idx
    time_re = re.compile(r"(\d{2}:\d{2}:\d{2}[,\.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,\.]\d{3})")

    for b in blocks:
        lines = [ln.strip() for ln in b.strip().splitlines() if ln.strip()]
        if len(lines) < 3:
            continue
        m = time_re.search(lines[1])
        if not m:
            continue
        s_ms = _srt_ts_to_ms(m.group(1)) + offset_ms
        e_ms = _srt_ts_to_ms(m.group(2)) + offset_ms
        cue_text = " ".join(lines[2:])
        if style_tag and style_tag != "Narrator":
            cue_text = f"[SPK:{style_tag}] {cue_text}"
        out_blocks.append(f"{idx}\n{_ms_to_srt_ts(s_ms)} --> {_ms_to_srt_ts(e_ms)}\n{cue_text}")
        idx += 1

    return out_blocks, idx


class EdgeTTSAdapter(BaseVoiceAdapter):
    def __init__(self, voice: Optional[str] = None, rate: Optional[str] = None, pitch: Optional[str] = None):
        self.voice = voice or settings.get("adapters.voice.voice", "th-TH-NiwatNeural")
        default_rate = "-6%" if settings.get("content_mode") == "dark_fable" else "+0%"
        self.rate = rate or settings.get("adapters.voice.rate", default_rate)
        self.pitch = pitch or settings.get("adapters.voice.pitch", "+0Hz")
        self.volume = settings.get("adapters.voice.volume", "+0%")

    async def _synthesize_single(
        self,
        text: str,
        output_audio_path: Path,
        output_srt_path: Optional[Path] = None,
        voice: Optional[str] = None,
        rate: Optional[str] = None,
        pitch: Optional[str] = None,
    ) -> Dict[str, Any]:
        output_audio_path.parent.mkdir(parents=True, exist_ok=True)
        use_voice = voice or self.voice
        use_rate = rate or self.rate
        use_pitch = pitch or self.pitch

        last_err = None
        for attempt in range(1, 4):
            try:
                communicate = edge_tts.Communicate(
                    text,
                    use_voice,
                    rate=use_rate,
                    volume=self.volume,
                    pitch=use_pitch,
                )
                sub_maker = edge_tts.SubMaker()

                with open(output_audio_path, "wb") as audio_file:
                    async for chunk in communicate.stream():
                        if chunk["type"] == "audio":
                            audio_file.write(chunk["data"])
                        elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                            sub_maker.feed(chunk)

                if output_audio_path.exists() and output_audio_path.stat().st_size > 500:
                    from app.pipeline.composer import get_audio_duration_ffprobe
                    duration_sec = get_audio_duration_ffprobe(output_audio_path)

                    if output_srt_path:
                        output_srt_path.parent.mkdir(parents=True, exist_ok=True)
                        srt_content = sub_maker.get_srt()
                        if not srt_content.strip():
                            end_ts = _ms_to_srt_ts(int(duration_sec * 1000))
                            srt_content = f"1\n00:00:00,000 --> {end_ts}\n{text}\n"
                        output_srt_path.write_text(srt_content, encoding="utf-8")

                    return {
                        "audio_path": output_audio_path,
                        "duration_sec": max(1.0, duration_sec),
                        "srt_path": output_srt_path if output_srt_path and output_srt_path.exists() else None,
                    }
            except Exception as e:
                last_err = e
                logger.warning(f"EdgeTTS attempt {attempt} failed for '{text[:20]}...': {e}")
                await asyncio.sleep(0.5 * attempt)

        # Fallback to reliable NiwatNeural with higher pitch if PremwadeeNeural hits transient Edge-TTS hiccup
        if use_voice != "th-TH-NiwatNeural":
            logger.warning(f"Voice {use_voice} failed ({last_err}), retrying with th-TH-NiwatNeural...")
            try:
                communicate = edge_tts.Communicate(
                    text,
                    "th-TH-NiwatNeural",
                    rate=use_rate,
                    volume=self.volume,
                    pitch="+14Hz",
                )
                sub_maker = edge_tts.SubMaker()
                with open(output_audio_path, "wb") as audio_file:
                    async for chunk in communicate.stream():
                        if chunk["type"] == "audio":
                            audio_file.write(chunk["data"])
                        elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                            sub_maker.feed(chunk)
                if output_audio_path.exists() and output_audio_path.stat().st_size > 500:
                    from app.pipeline.composer import get_audio_duration_ffprobe
                    duration_sec = get_audio_duration_ffprobe(output_audio_path)
                    if output_srt_path:
                        output_srt_path.parent.mkdir(parents=True, exist_ok=True)
                        srt_content = sub_maker.get_srt() or f"1\n00:00:00,000 --> {_ms_to_srt_ts(int(duration_sec * 1000))}\n{text}\n"
                        output_srt_path.write_text(srt_content, encoding="utf-8")
                    return {
                        "audio_path": output_audio_path,
                        "duration_sec": max(1.0, duration_sec),
                        "srt_path": output_srt_path if output_srt_path and output_srt_path.exists() else None,
                    }
            except Exception as fb_err:
                last_err = fb_err

        logger.error(f"All EdgeTTS attempts failed ({last_err}), falling back to MockVoiceAdapter")
        from app.adapters.voice.mock_adapter import MockVoiceAdapter
        return await MockVoiceAdapter().generate_speech(text, output_audio_path, output_srt_path)

    async def generate_speech(
        self,
        text: str,
        output_audio_path: Path,
        output_srt_path: Optional[Path] = None,
    ) -> Dict[str, Any]:
        # Automatically detect multi-speaker formatted text (e.g. "ผู้บรรยาย: ...\nตัวละครหญิง: ...")
        dialogues = parse_dialogue_lines_from_text(text)
        if len(dialogues) > 1 or (len(dialogues) == 1 and dialogues[0].get("speaker") != "narrator"):
            return await self.generate_dialogue_speech(dialogues, output_audio_path, output_srt_path)

        res = await self._synthesize_single(text, output_audio_path, output_srt_path)
        res["duration_sec"] = max(2.5, res["duration_sec"])
        return res

    async def generate_dialogue_speech(
        self,
        dialogues: List[Dict[str, Any]],
        output_audio_path: Path,
        output_srt_path: Optional[Path] = None,
        pause_between_speakers_sec: float = 0.28,
        pause_same_speaker_sec: float = 0.16,
    ) -> Dict[str, Any]:
        """
        Synthesize multi-speaker Thai narration (Narrator + Character voices) in a single scene,
        merging audio cleanly with natural breathing pauses and synchronized styled SRT subtitles.
        """
        clean_lines = [d for d in dialogues if str(d.get("text") or "").strip()]
        if not clean_lines:
            return await self._synthesize_single("...", output_audio_path, output_srt_path)

        # Single line fast path
        if len(clean_lines) == 1:
            line = clean_lines[0]
            role = normalize_speaker_role(line.get("speaker"))
            profile = VOICE_PROFILES.get(role, VOICE_PROFILES["narrator"])
            use_voice = self.voice if role == "narrator" else profile["voice"]
            res = await self._synthesize_single(
                text=line["text"].strip(),
                output_audio_path=output_audio_path,
                output_srt_path=output_srt_path,
                voice=use_voice,
                rate=profile["rate"],
                pitch=profile["pitch"],
            )
            # Tag SRT style if character speaks solo
            if output_srt_path and output_srt_path.exists() and profile["style"] != "Narrator":
                raw_srt = output_srt_path.read_text(encoding="utf-8")
                tagged_blocks, _ = _shift_and_tag_srt(raw_srt, 0, profile["style"], 1)
                if tagged_blocks:
                    output_srt_path.write_text("\n\n".join(tagged_blocks) + "\n", encoding="utf-8")
            res["duration_sec"] = max(2.5, res["duration_sec"])
            return res

        from app.pipeline.composer import find_ffmpeg, get_audio_duration_ffprobe
        ffmpeg_bin = find_ffmpeg()
        output_audio_path.parent.mkdir(parents=True, exist_ok=True)

        with tempfile.TemporaryDirectory(prefix="tts_dlg_") as tmpdir:
            tmp_path = Path(tmpdir)
            segment_files: List[Path] = []
            segment_pauses: List[float] = []
            merged_srt_blocks: List[str] = []
            srt_idx = 1
            offset_ms = 0
            prev_role: Optional[str] = None

            for i, line in enumerate(clean_lines):
                role = normalize_speaker_role(line.get("speaker"))
                profile = VOICE_PROFILES.get(role, VOICE_PROFILES["narrator"])
                use_voice = self.voice if role == "narrator" else profile["voice"]
                text = line["text"].strip()

                seg_mp3 = tmp_path / f"seg_{i:02d}.mp3"
                seg_srt = tmp_path / f"seg_{i:02d}.srt"
                seg_res = await self._synthesize_single(
                    text=text,
                    output_audio_path=seg_mp3,
                    output_srt_path=seg_srt,
                    voice=use_voice,
                    rate=profile["rate"],
                    pitch=profile["pitch"],
                )
                await asyncio.sleep(0.35)
                seg_dur = float(seg_res["duration_sec"])

                # Add natural pause before this segment if not first
                if i > 0:
                    pause_s = pause_same_speaker_sec if role == prev_role else pause_between_speakers_sec
                    segment_pauses.append(pause_s)
                    offset_ms += int(round(pause_s * 1000))

                segment_files.append(seg_mp3)

                if seg_srt.exists():
                    raw_srt = seg_srt.read_text(encoding="utf-8")
                    blocks, srt_idx = _shift_and_tag_srt(raw_srt, offset_ms, profile["style"], srt_idx)
                    merged_srt_blocks.extend(blocks)

                offset_ms += int(round(seg_dur * 1000))
                prev_role = role

            # Build FFmpeg filter_complex to concatenate normalized audio segments with short silence gaps
            cmd = [ffmpeg_bin, "-y"]
            for sf in segment_files:
                cmd.extend(["-i", str(sf)])

            filter_parts = []
            concat_inputs = []
            for idx in range(len(segment_files)):
                filter_parts.append(f"[{idx}:a]aresample=44100,aformat=channel_layouts=stereo[a{idx}]")
                concat_inputs.append(f"[a{idx}]")
                if idx < len(segment_pauses):
                    pause_d = segment_pauses[idx]
                    filter_parts.append(
                        f"aevalsrc=0:channel_layout=stereo:sample_rate=44100:d={pause_d:.3f}[sil{idx}]"
                    )
                    concat_inputs.append(f"[sil{idx}]")

            total_streams = len(concat_inputs)
            filter_parts.append(f"{''.join(concat_inputs)}concat=n={total_streams}:v=0:a=1[aout]")
            filter_complex = ";".join(filter_parts)

            cmd.extend([
                "-filter_complex", filter_complex,
                "-map", "[aout]",
                "-c:a", "libmp3lame", "-b:a", "192k",
                str(output_audio_path),
            ])

            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            if proc.returncode != 0:
                logger.error(f"FFmpeg dialogue merge failed: {proc.stderr}")
                raise RuntimeError(f"Failed to merge multi-speaker dialogue audio: {proc.stderr}")

        if output_srt_path and merged_srt_blocks:
            output_srt_path.parent.mkdir(parents=True, exist_ok=True)
            output_srt_path.write_text("\n\n".join(merged_srt_blocks) + "\n", encoding="utf-8")

        final_duration = get_audio_duration_ffprobe(output_audio_path)
        logger.info(
            f"[EdgeTTS] Multi-speaker dialogue merged ({len(clean_lines)} lines, {final_duration:.2f}s) -> {output_audio_path.name}"
        )
        return {
            "audio_path": output_audio_path,
            "duration_sec": max(2.5, final_duration),
            "srt_path": output_srt_path if output_srt_path and output_srt_path.exists() else None,
        }
