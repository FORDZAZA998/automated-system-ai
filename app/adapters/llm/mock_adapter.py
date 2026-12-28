from typing import Dict, Any, List
from app.adapters.base import BaseLLMAdapter
from app.adapters.voice.edge_tts_adapter import format_dialogues_to_text
from app.core.config import settings
from app.cutout.library import list_cutout_characters


class MockLLMAdapter(BaseLLMAdapter):
    async def generate_script(self, product_info: Dict[str, Any]) -> List[Dict[str, Any]]:
        mode = product_info.get("mode") or settings.get("content_mode", "cutout_story")
        name = product_info.get("name", "เรื่องเล่าจากข้อมูลจริง")
        feature = product_info.get("feature", "สรุปประเด็นเข้าใจง่าย")
        chain = bool(product_info.get("chain_last_frame", settings.get("video.chain_last_frame", False)))

        chars = list_cutout_characters()
        lead_id = product_info.get("lead_character_id") or product_info.get("character_id") or (
            chars[0]["id"] if chars else "char_non"
        )
        second_id = next((c["id"] for c in chars if c["id"] != lead_id), "char_grandma")

        if mode == "cutout_story":
            scenes = [
                {
                    "scene_number": 1,
                    "chain_from_previous": False,
                    "visual_prompt": "นนท์เดินผ่านตึกแถวกลางคืนใต้แสงไฟถนน เริ่มเล่าเรื่อง",
                    "cutout_spec": {
                        "scene_id": "night_shophouse",
                        "camera": "slow_zoom_in",
                        "effects": ["spotlight", "paper_grain"],
                        "sign_text": "ให้เช่า",
                        "actors": [
                            {
                                "character_id": lead_id,
                                "x": 0.42,
                                "action": "walk",
                                "expression": "worried",
                                "facing": "right",
                                "speaking": True,
                            }
                        ],
                    },
                    "dialogues": [
                        {"speaker": "character_male", "text": f"ผมชื่อนนท์ครับ คืนนี้ระหว่างเดินกลับบ้านผ่านตึกแถวเก่า ผมเพิ่งไปเจอเรื่องน่าสนใจเกี่ยวกับ {name} ที่คนกำลังพูดถึงกันทั้งเน็ต"},
                    ],
                    "duration_sec": 10.0,
                },
                {
                    "scene_number": 2,
                    "chain_from_previous": False,
                    "visual_prompt": "ยายศรีถือมือถือในห้องครัวไทยคุยกับนนท์เรื่องข่าวดัง",
                    "cutout_spec": {
                        "scene_id": "thai_kitchen",
                        "camera": "pan_right",
                        "effects": ["steam", "paper_grain"],
                        "actors": [
                            {
                                "character_id": second_id,
                                "x": 0.48,
                                "action": "hold_phone",
                                "expression": "happy",
                                "facing": "left",
                                "speaking": True,
                            }
                        ],
                        "info_card": {
                            "title": "จุดเริ่มต้นเรื่องนี้",
                            "bullets": ["ข้อมูลแชร์ต่อไวในโลกออนไลน์", "หลายคนยังเข้าใจคลาดเคลื่อน"],
                        },
                    },
                    "dialogues": [
                        {"speaker": "character_female", "text": "นนท์เอ๊ย ยายเพิ่งเห็นคลิปแชร์ในมือถือเมื่อกี้เอง เขาเล่ากันว่าเรื่องมันเริ่มมาจากเหตุการณ์กลางทะเลพายุเลยนะลูก"},
                    ],
                    "duration_sec": 10.0,
                },
                {
                    "scene_number": 3,
                    "chain_from_previous": False,
                    "visual_prompt": "ฉากเรือทะเลทองฝ่าพายุฝนและคลื่นสูงกลางทะเล",
                    "cutout_spec": {
                        "scene_id": "stormy_sea",
                        "camera": "shake",
                        "effects": ["rain", "paper_grain"],
                        "boat_name": "ทะเลทอง",
                        "actors": [
                            {
                                "character_id": lead_id,
                                "x": 0.56,
                                "action": "ride_boat",
                                "expression": "shocked",
                                "facing": "right",
                                "speaking": True,
                            }
                        ],
                    },
                    "dialogues": [
                        {"speaker": "narrator", "text": "ท่ามกลางพายุฝนและคลื่นสูงกว่าสามเมตร ทุกคนบนเรือต้องรีบตั้งสติและแก้ปัญหาเฉพาะหน้าในไม่กี่นาที"},
                    ],
                    "duration_sec": 10.0,
                },
                {
                    "scene_number": 4,
                    "chain_from_previous": False,
                    "visual_prompt": "นนท์สรุปข้อคิดและข้อมูลจริงหน้าจอสตูดิโอ",
                    "cutout_spec": {
                        "scene_id": "story_studio",
                        "camera": "slow_zoom_out",
                        "effects": ["paper_grain"],
                        "actors": [
                            {
                                "character_id": lead_id,
                                "x": 0.28,
                                "action": "point_board",
                                "expression": "happy",
                                "facing": "right",
                                "speaking": True,
                            }
                        ],
                        "info_card": {
                            "title": f"สรุปประเด็น: {name[:24]}",
                            "bullets": [
                                "ตรวจสอบข้อเท็จจริงก่อนแชร์ทุกครั้ง",
                                "เตรียมแผนสำรองช่วยลดความเสี่ยงได้จริง",
                            ],
                        },
                    },
                    "dialogues": [
                        {"speaker": "character_male", "text": f"สรุปง่ายๆ จากข้อมูลที่เราค้นมาคือ การตั้งสติและเช็กข้อเท็จจริงสำคัญที่สุดครับ ใครอยากให้ผมเล่าเรื่องไหนต่อคอมเมนต์บอกไว้ได้เลย"},
                    ],
                    "duration_sec": 10.0,
                },
            ]
        elif mode == "dark_fable":
            scenes = [
                {
                    "scene_number": 1,
                    "chain_from_previous": False,
                    "visual_prompt": "Dark fantasy vertical 9:16 single continuous shot of a lone hooded traveler standing before an ancient stone obelisk in mystical fog, 8k",
                    "dialogues": [
                        {"speaker": "narrator", "text": "กาลครั้งหนึ่ง ณ หุบเขาแห่งหมอกนิรันดร์ นักเดินทางหนุ่มเดินมาถึงแท่นศิลาต้องห้าม"},
                        {"speaker": "character_male", "text": "ข้าเดินทางข้ามเจ็ดขุนเขาเพื่อตามหาบ่อน้ำศักดิ์สิทธิ์ ท่านผู้เฒ่า... มันซ่อนอยู่ที่ใดกันแน่"},
                    ],
                    "duration_sec": 12.0,
                },
                {
                    "scene_number": 2,
                    "chain_from_previous": chain,
                    "visual_prompt": "Dark fantasy vertical 9:16 single continuous shot of a robed elder revealing a glowing silver chalice amidst swirling embers, 8k",
                    "dialogues": [
                        {"speaker": "elder", "text": "จงจำไว้... สิ่งใดที่เจ้าตักตวงได้ หากไม่อาจรักษาคุณค่าของมันไว้ มันจะเสื่อมสลายไปต่อหน้าเจ้า"},
                    ],
                    "duration_sec": 10.0,
                },
                {
                    "scene_number": 3,
                    "chain_from_previous": False,
                    "visual_prompt": f"Cinematic dark aesthetic product photography of {name} on ancient stone altar, 8k",
                    "dialogues": [
                        {"speaker": "narrator", "text": f"เรื่องเล่านี้สนับสนุนโดย {name} จุดเด่นคือ {feature} พิกัดในตะกร้าเหลืองมุมซ้ายล่าง"},
                    ],
                    "duration_sec": 6.0,
                },
            ]
        else:
            scenes = [
                {
                    "scene_number": 1,
                    "chain_from_previous": False,
                    "visual_prompt": f"Dramatic cinematic showcase of {name}, 8k",
                    "dialogues": [
                        {"speaker": "narrator", "text": f"ทุกคนรู้ยังครับ ตัวนี้คือ {name} ที่คนตามหากันเยอะมากในตอนนี้"},
                        {"speaker": "character_female", "text": "จริงเหรอคะ มันดีกว่าของทั่วไปยังไง"},
                    ],
                    "duration_sec": 10.0,
                },
                {
                    "scene_number": 2,
                    "chain_from_previous": chain,
                    "visual_prompt": f"Close-up smooth camera glide highlighting {name} and {feature}",
                    "dialogues": [
                        {"speaker": "narrator", "text": f"จุดเด่นหลักเลยคือ {feature} ใช้งานจริงแล้วต่างจากรุ่นเดิมชัดเจน"},
                    ],
                    "duration_sec": 10.0,
                },
            ]

        for s in scenes:
            s["narration_text"] = format_dialogues_to_text(s["dialogues"])
        return scenes
