import asyncio
import json
import logging
from typing import Dict, Any, List, Optional
from google import genai
from google.genai import types
from app.adapters.base import BaseLLMAdapter
from app.adapters.voice.edge_tts_adapter import format_dialogues_to_text, normalize_speaker_role
from app.core.config import settings
from app.cutout.library import list_cutout_characters, list_cutout_scenes

logger = logging.getLogger(__name__)

DEFAULT_LLM_MODEL = "gemini-3.5-flash-lite"


def _build_cutout_story_system_prompt(
    target_duration_sec: int,
    multi_speaker: bool,
    lead_char_id: str,
    characters: List[Dict[str, Any]],
    saved_scenes: List[Dict[str, Any]],
    scene_mode: str = "auto_prompt",
    preferred_scene_ids: Optional[List[str]] = None,
) -> str:
    scene_count = 4 if target_duration_sec >= 35 else 3
    per_scene = round(target_duration_sec / scene_count, 1)

    char_catalog = "\n".join(
        f'  - "{c["id"]}": {c["name"]} ({c.get("gender", "male")}, speaker_role="{c.get("speaker_role", "character_male")}") - {c.get("description", "")}'
        for c in characters
    )

    saved_scene_block = ""
    if saved_scenes:
        lines = [
            f'  - "{s["id"]}": {s["name"]} (prompt: {s.get("prompt", s.get("description", ""))[:90]})'
            for s in saved_scenes
        ]
        saved_scene_block = "SAVED SCENES IN USER LIBRARY:\n" + "\n".join(lines) + "\n"

    if scene_mode == "library_only" and saved_scenes:
        scene_instruction = (
            "SCENE MODE: LIBRARY ONLY — Choose the best matching `scene_id` from SAVED SCENES IN USER LIBRARY above "
            "(and still fill `scene_prompt` in English as fallback description)."
        )
    elif preferred_scene_ids:
        scene_instruction = (
            f"SCENE MODE: MIXED — Use these preferred saved scene_id(s) where appropriate: {preferred_scene_ids}, "
            "and for any other scene leave `scene_id` as null and write a rich unique `scene_prompt` in English so a brand-new illustrated backdrop is generated live!"
        )
    else:
        scene_instruction = (
            "SCENE MODE: AUTO PROMPT-TO-SCENE — Leave `scene_id` as null and write a VIVID, DISTINCT English `scene_prompt` "
            "(30-50 words) for EVERY scene so each scene has a completely different, breathtaking illustrated environment "
            "(e.g. misty emerald jungle with glowing fireflies, bustling colorful Thai night street market, crimson alien planet under starry nebula, cozy warm wooden cafe, ancient misty temple). "
            "CRITICAL: `scene_prompt` must describe ONLY the background environment, lighting, weather, and scenery — strictly NO people, NO characters, NO text/letters!"
        )

    speaker_rule = (
        'Use multi-speaker "dialogues" combining "narrator" and character roles ("character_male", "character_female", "elder") for engaging storytelling.'
        if multi_speaker
        else 'Use "narrator" in "dialogues" for clear storytelling narration.'
    )

    return f"""You are an acclaimed Thai 2D Animated Storytelling Director creating a {scene_count}-scene visual episode (~{target_duration_sec} seconds total, ~{per_scene}s per scene).
Each scene combines a UNIQUE rich illustrated background (generated from `scene_prompt` or loaded from library) + animated atmospheric effects + our reusable 2D Paper-Cutout characters with live lip-sync!

AVAILABLE REUSABLE CHARACTERS (use ONLY these exact character_id values):
{char_catalog}

LEAD CHARACTER FOR THIS EPISODE: "{lead_char_id}"

{saved_scene_block}
{scene_instruction}

VISUAL VARIETY & CINEMATIC FRAMING RULES (CRITICAL — NEVER MAKE SCENES LOOK REPETITIVE!):
- Vary `shot_type` across scenes:
  * `"medium"` (waist-up close storytelling frame — use for main talking scenes!)
  * `"wide"` (full-body scenic walk/adventure frame)
  * `"closeup"` (dramatic emotional reaction)
  * `"none"` (pure scenic establishing shot with ZERO actors to let a breathtaking forest/planet/market vista breathe!)
- Alternate actor horizontal placement `x` between left third (`0.26`) and right third (`0.74`) across consecutive scenes so the composition stays dynamic and leaves room for the background and info cards!
- Allowed `action`: "talk", "walk", "hold_phone", "point_board", "shocked", "fight_stand", "knocked_down"
- Allowed `expression`: "neutral", "happy", "worried", "angry", "shocked", "smug"
- Allowed `camera`: "slow_zoom_in", "slow_zoom_out", "pan_left", "pan_right", "shake", "static"
- Allowed `effects` (pick 1-2 atmospheric overlays that match each scene!):
  * "fog" (drifting mist — forests, mountains, mystery)
  * "fireflies" (floating warm light particles — jungles, night markets, magic)
  * "sparkles" (cool glowing dust — fantasy, sci-fi)
  * "stars" (twinkling stars + shooting star — planets, space, night sky)
  * "rain" (falling rain streaks — storms, rainy city)
  * "steam" (rising warm steam — markets, kitchens, cafes)
  * "snow" (drifting snowflakes)
  * "spotlight" (dramatic light beam)
  * "paper_grain" (always include for cohesive 2D cutout texture)

DIALOGUE RULES:
1. Natural, captivating spoken Thai (ภาษาพูดไทยสนุก ชวนฟัง มีจังหวะ).
2. {speaker_rule}
3. ~22-36 Thai words per scene (~{per_scene}s).
4. Include `info_card`: `{{"title": "หัวข้อสั้น", "bullets": ["ประเด็น 1", "ประเด็น 2"]}}` only on 1-2 key fact scenes (keep `null` on atmospheric scenes so visuals stay clean!).

Return STRICTLY valid JSON array of {scene_count} objects:
[
  {{
    "scene_number": 1,
    "visual_prompt": "Short Thai/English summary of scene",
    "cutout_spec": {{
      "scene_id": null,
      "scene_title": "ชื่อฉากสั้นภาษาไทย",
      "scene_prompt": "Lush ancient tropical rainforest at twilight, towering mossy trees, glowing emerald mist, golden sunbeams piercing dense canopy, winding dirt path, rich 2D storybook background art, no people, no text",
      "shot_type": "medium",
      "camera": "slow_zoom_in",
      "effects": ["fog", "fireflies", "paper_grain"],
      "info_card": null,
      "actors": [
        {{
          "character_id": "{lead_char_id}",
          "x": 0.27,
          "shot_type": "medium",
          "action": "walk",
          "expression": "happy",
          "facing": "right",
          "speaking": true
        }}
      ]
    }},
    "dialogues": [
      {{"speaker": "character_male", "text": "..."}}
    ],
    "duration_sec": {per_scene}
  }}
]
"""


def _build_dark_fable_system_prompt(target_duration_sec: int, multi_speaker: bool, chain_last_frame: bool) -> str:
    story_sec = max(15, target_duration_sec - 5)
    chunk_count = 3 if target_duration_sec >= 30 else 2
    per_chunk = round(story_sec / chunk_count, 1)
    total_scenes = chunk_count + 1
    return f"""You are a Dark Fantasy Fable Storyteller creating a {total_scenes}-scene Thai script (~{target_duration_sec}s total).
Return strictly valid JSON array of {total_scenes} objects with keys: scene_number, chain_from_previous, visual_prompt (English 8k dark fantasy), dialogues ([{{"speaker": "narrator"|"character_male"|"character_female"|"elder", "text": "..."}}]), duration_sec (~{per_chunk})."""


def _build_standard_affiliate_system_prompt(target_duration_sec: int, multi_speaker: bool, chain_last_frame: bool) -> str:
    chunk_count = 4 if target_duration_sec >= 35 else 3
    per_chunk = round(target_duration_sec / chunk_count, 1)
    return f"""You are a Thai viral short-form video copywriter creating a {chunk_count}-scene script (~{target_duration_sec}s total).
Return strictly valid JSON array of {chunk_count} objects with keys: scene_number, chain_from_previous, visual_prompt, dialogues, duration_sec (~{per_chunk})."""


def _normalize_model_name(model: str) -> str:
    if not model:
        return DEFAULT_LLM_MODEL
    lower = model.strip().lower()
    if lower.startswith(("gemini-1.5", "gemini-2.0", "gemini-2.5")):
        return DEFAULT_LLM_MODEL
    return model.strip()


def _normalize_scenes(
    scenes: List[Dict[str, Any]],
    chain_last_frame: bool,
    lead_char_id: Optional[str] = None,
    valid_scene_ids: Optional[List[str]] = None,
    valid_char_ids: Optional[List[str]] = None,
    preferred_scene_ids: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    normalized: List[Dict[str, Any]] = []
    total = len(scenes)
    scene_id_set = set(valid_scene_ids or [])
    char_id_set = set(valid_char_ids or [])
    pref_list = [sid for sid in (preferred_scene_ids or []) if sid in scene_id_set]

    for idx, s in enumerate(scenes):
        s_num = int(s.get("scene_number") or (idx + 1))
        dialogues = s.get("dialogues") or []
        clean_dialogues = []
        if isinstance(dialogues, list):
            for d in dialogues:
                if isinstance(d, dict) and str(d.get("text") or "").strip():
                    clean_dialogues.append({
                        "speaker": normalize_speaker_role(d.get("speaker")),
                        "text": str(d["text"]).strip(),
                    })

        narration_text = str(s.get("narration_text") or "").strip()
        if clean_dialogues:
            narration_text = format_dialogues_to_text(clean_dialogues)
        elif narration_text:
            clean_dialogues = [{"speaker": "narrator", "text": narration_text}]

        chains = bool(s.get("chain_from_previous", False)) and chain_last_frame and (s_num > 1) and (s_num < total)

        cutout_spec = s.get("cutout_spec")
        if isinstance(cutout_spec, dict):
            sid = cutout_spec.get("scene_id")
            if sid and sid not in scene_id_set:
                cutout_spec["scene_id"] = None
            if not cutout_spec.get("scene_id") and idx < len(pref_list):
                cutout_spec["scene_id"] = pref_list[idx]

            shot_type = cutout_spec.get("shot_type") or "medium"
            cutout_spec["shot_type"] = shot_type

            actors = cutout_spec.get("actors")
            if actors is None:
                actors = []
            clean_actors = []
            if shot_type != "none":
                for a in actors:
                    if isinstance(a, dict):
                        cid = a.get("character_id")
                        if char_id_set and cid not in char_id_set:
                            cid = lead_char_id or (valid_char_ids[0] if valid_char_ids else "char_non")
                        a["character_id"] = cid
                        a.setdefault("shot_type", shot_type)
                        clean_actors.append(a)
                if not clean_actors and lead_char_id:
                    clean_actors = [{
                        "character_id": lead_char_id,
                        "x": 0.27 if idx % 2 == 0 else 0.73,
                        "shot_type": shot_type,
                        "action": "talk",
                        "expression": "neutral",
                        "facing": "right" if idx % 2 == 0 else "left",
                        "speaking": True,
                    }]
            cutout_spec["actors"] = clean_actors

        normalized.append({
            "scene_number": s_num,
            "chain_from_previous": chains,
            "visual_prompt": str(s.get("visual_prompt") or "").strip(),
            "cutout_spec": cutout_spec,
            "narration_text": narration_text,
            "dialogues": clean_dialogues,
            "duration_sec": float(s.get("duration_sec") or 10.0),
        })
    return normalized


class GeminiLLMAdapter(BaseLLMAdapter):
    def __init__(self, api_key: str = None, model: str = None):
        self.api_key = api_key or settings.get_gemini_api_key()
        self.model = _normalize_model_name(model or settings.get("adapters.llm.model", DEFAULT_LLM_MODEL))

    def _call_gemini_sync(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        client = genai.Client(
            api_key=self.api_key,
            http_options=types.HttpOptions(timeout=45_000),
        )
        candidate_models = [self.model]
        for fallback in ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemma-4-26b-a4b-it"):
            if fallback not in candidate_models:
                candidate_models.append(fallback)

        last_err = None
        for model_name in candidate_models:
            try:
                kwargs: Dict[str, Any] = {
                    "model": model_name,
                    "system_instruction": system_prompt,
                    "input": user_prompt,
                    "generation_config": {"temperature": float(temperature)},
                }
                if not model_name.startswith("gemma-"):
                    kwargs["response_format"] = {"type": "text", "mime_type": "application/json"}

                interaction = client.interactions.create(**kwargs)
                return interaction.output_text or ""
            except Exception as e:
                last_err = e
                logger.warning(f"Gemini LLM model '{model_name}' failed ({str(e)[:140]}), trying fallback...")
                continue
        raise last_err

    async def generate_script(self, product_info: Dict[str, Any]) -> List[Dict[str, Any]]:
        mode = product_info.get("mode") or settings.get("content_mode", "cutout_story")
        target_duration = int(product_info.get("target_duration_sec") or settings.get("video.target_duration_sec", 35))
        target_duration = max(15, min(90, target_duration))
        multi_speaker = (
            product_info["multi_speaker"]
            if "multi_speaker" in product_info and product_info["multi_speaker"] is not None
            else bool(settings.get("audio.multi_speaker", True))
        )
        chain_last_frame = bool(product_info.get("chain_last_frame", False))
        scene_mode = product_info.get("scene_mode") or "auto_prompt"
        preferred_scenes = product_info.get("preferred_scene_ids") or []

        cutout_chars = list_cutout_characters()
        cutout_scenes = list_cutout_scenes()
        lead_char_id = (
            product_info.get("lead_character_id")
            or product_info.get("character_id")
            or (cutout_chars[0]["id"] if cutout_chars else "char_non")
        )
        if cutout_chars and lead_char_id not in {c["id"] for c in cutout_chars}:
            lead_char_id = cutout_chars[0]["id"]

        self.api_key = self.api_key or settings.get_gemini_api_key()
        if not self.api_key:
            from app.adapters.llm.mock_adapter import MockLLMAdapter
            return await MockLLMAdapter().generate_script(product_info)

        if mode == "cutout_story":
            system_prompt = _build_cutout_story_system_prompt(
                target_duration_sec=target_duration,
                multi_speaker=multi_speaker,
                lead_char_id=lead_char_id,
                characters=cutout_chars,
                saved_scenes=cutout_scenes,
                scene_mode=scene_mode,
                preferred_scene_ids=preferred_scenes,
            )
        elif mode == "dark_fable":
            system_prompt = _build_dark_fable_system_prompt(target_duration, multi_speaker, chain_last_frame)
        else:
            system_prompt = _build_standard_affiliate_system_prompt(target_duration, multi_speaker, chain_last_frame)

        prod_name = product_info.get("name", "เรื่องเล่าประจำวัน")
        prod_feature = product_info.get("feature", "")
        story_theme = product_info.get("story_theme") or prod_name
        source_notes = (product_info.get("source_notes") or "").strip()

        if mode == "cutout_story":
            notes_block = f"\nWeb Research / Facts to weave into the episode:\n{source_notes}\n" if source_notes else ""
            user_prompt = f"""Create an exciting ~{target_duration}-second 2D Cutout animated episode in Thai.
Episode Topic: {story_theme}
Lead Character ID: {lead_char_id}{notes_block}
Ensure EVERY scene feels visually distinct with rich unique scenery, varied camera/shot framing, and natural Thai dialogue!
"""
        else:
            user_prompt = f"Topic: {story_theme}\nProduct: {prod_name}\nFeature: {prod_feature}\nDuration: {target_duration}s"

        temperature = settings.get("adapters.llm.temperature", 0.75)
        logger.info(f"Generating ~{target_duration}s {mode} script (scene_mode={scene_mode}, lead={lead_char_id})...")
        try:
            raw_text = await asyncio.to_thread(self._call_gemini_sync, system_prompt, user_prompt, temperature)
            cleaned = raw_text.strip()
            if cleaned.startswith("```"):
                lines = cleaned.splitlines()
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].strip() == "```":
                    lines = lines[:-1]
                cleaned = "\n".join(lines).strip()
            if not cleaned.startswith("[") and "[" in cleaned and "]" in cleaned:
                cleaned = cleaned[cleaned.find("[") : cleaned.rfind("]") + 1]

            scenes = json.loads(cleaned)
            if isinstance(scenes, dict) and "scenes" in scenes:
                scenes = scenes["scenes"]
            return _normalize_scenes(
                scenes,
                chain_last_frame=chain_last_frame,
                lead_char_id=lead_char_id,
                valid_scene_ids=[s["id"] for s in cutout_scenes],
                valid_char_ids=[c["id"] for c in cutout_chars],
                preferred_scene_ids=preferred_scenes,
            )
        except Exception as e:
            logger.error(f"Gemini script generation failed ({e}). Falling back to MockLLMAdapter.")
            from app.adapters.llm.mock_adapter import MockLLMAdapter
            return await MockLLMAdapter().generate_script(product_info)
