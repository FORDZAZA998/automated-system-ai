import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config import PROJECT_ROOT

LIBRARY_DIR = PROJECT_ROOT / "assets" / "cutout_library"
UPLOAD_CHARS_DIR = LIBRARY_DIR / "uploads" / "characters"
UPLOAD_SCENES_DIR = LIBRARY_DIR / "uploads" / "scenes"
UPLOAD_PROPS_DIR = LIBRARY_DIR / "uploads" / "props"
PREVIEWS_DIR = LIBRARY_DIR / "previews"
PREVIEW_CHARS_DIR = PREVIEWS_DIR / "characters"
PREVIEW_SCENES_DIR = PREVIEWS_DIR / "scenes"

CHARACTERS_FILE = LIBRARY_DIR / "characters.json"
SCENES_FILE = LIBRARY_DIR / "scenes.json"


STARTER_CHARACTERS: List[Dict[str, Any]] = [
    # ================= MALE (5) =================
    {
        "id": "char_non",
        "name": "นนท์ (หนุ่มฮู้ดดี้ส้ม)",
        "role": "lead",
        "gender": "male",
        "voice_name": "th-TH-NiwatNeural",
        "speaker_role": "character_male",
        "description": "ชายหนุ่มวัย 26 ปี ผมตั้งสีดำ ใส่เสื้อฮู้ดดี้สีส้ม กางเกงยีนส์เข้ม ตัวละครหลักเดินเรื่องเล่าเหตุการณ์จริงและเรื่องราวรอบโลก",
        "render_type": "vector",
        "png_path": None,
        "sticker_outline": True,
        "appearance": {
            "skin_color": "#f3c7a2",
            "hair_style": "spiky",
            "hair_color": "#1c1c24",
            "outfit_type": "hoodie",
            "top_color": "#e56a1f",
            "accent_color": "#c95314",
            "bottom_color": "#3d4c63",
            "shoe_color": "#272d38",
            "glasses": False,
            "glasses_style": "rect",
            "blush": False,
            "age_lines": False,
            "mustache": False,
            "earrings": False,
            "cap_color": "#dc2626",
            "height_scale": 1.0,
        },
        "created_at": "2026-12-26T00:00:00",
    },
    {
        "id": "char_daniel",
        "name": "ดาเนียล (นักวิเคราะห์ใส่แว่น)",
        "role": "lead",
        "gender": "male",
        "voice_name": "th-TH-NiwatNeural",
        "speaker_role": "elder",
        "description": "นักวิเคราะห์หนุ่มสุขุม ผมสั้นเรียบ แว่นตากรอบดำ สวมสูทแจ็กเก็ตเทาเข้มผูกเนกไทแดง เหมาะสำหรับข่าวเศรษฐกิจ การเงิน และไอที",
        "render_type": "vector",
        "png_path": None,
        "sticker_outline": True,
        "appearance": {
            "skin_color": "#eac09a",
            "hair_style": "neat",
            "hair_color": "#2e241f",
            "outfit_type": "suit_tie",
            "top_color": "#334155",
            "accent_color": "#dc2626",
            "bottom_color": "#1e293b",
            "shoe_color": "#0f172a",
            "glasses": True,
            "glasses_style": "rect",
            "blush": False,
            "age_lines": False,
            "mustache": False,
            "earrings": False,
            "height_scale": 1.03,
        },
        "created_at": "2026-12-26T00:00:01",
    },
    {
        "id": "char_somchai",
        "name": "ลุงสมชาย (ลุงชาวบ้านผู้เฒ่า)",
        "role": "supporting",
        "gender": "male",
        "voice_name": "th-TH-NiwatNeural",
        "speaker_role": "elder",
        "description": "คุณลุงชาวบ้านอารมณ์ดี ผมหงอกขาว มีหนวดขาว ใส่เสื้อเชิ้ตลายสก๊อตพาดผ้าขาวม้าแดง เหมาะกับเรื่องเล่าชาวบ้าน ป่าเขา และตำนาน",
        "render_type": "vector",
        "png_path": None,
        "sticker_outline": True,
        "appearance": {
            "skin_color": "#dfb089",
            "hair_style": "elder_part",
            "hair_color": "#c8c5be",
            "outfit_type": "plaid_sash",
            "top_color": "#3d6b82",
            "accent_color": "#c4382b",
            "bottom_color": "#3d352e",
            "shoe_color": "#2b241f",
            "glasses": False,
            "glasses_style": "round",
            "blush": False,
            "age_lines": True,
            "mustache": True,
            "earrings": False,
            "height_scale": 0.97,
        },
        "created_at": "2026-12-26T00:00:02",
    },
    {
        "id": "char_win",
        "name": "หมอวิน (แพทย์และนักวิทย์)",
        "role": "lead",
        "gender": "male",
        "voice_name": "th-TH-NiwatNeural",
        "speaker_role": "character_male",
        "description": "คุณหมอหนุ่มน่าเชื่อถือ ผมแสกข้างเรียบร้อย สวมเสื้อกาวน์สีขาวทับเสื้อฟ้าพร้อมหูฟังแพทย์คล้องคอ เหมาะกับข่าวสุขภาพ อวกาศ และวิทยาศาสตร์",
        "render_type": "vector",
        "png_path": None,
        "sticker_outline": True,
        "appearance": {
            "skin_color": "#f5cfb0",
            "hair_style": "side_part",
            "hair_color": "#1e2028",
            "outfit_type": "lab_coat",
            "top_color": "#f4f6f8",
            "accent_color": "#0ea5e9",
            "bottom_color": "#334155",
            "shoe_color": "#1e293b",
            "glasses": False,
            "glasses_style": "rect",
            "blush": False,
            "age_lines": False,
            "mustache": False,
            "earrings": False,
            "height_scale": 1.02,
        },
        "created_at": "2026-12-26T00:00:03",
    },
    {
        "id": "char_ken",
        "name": "เคน (หนุ่มสายลุยหมวกแก๊ป)",
        "role": "lead",
        "gender": "male",
        "voice_name": "th-TH-NiwatNeural",
        "speaker_role": "character_male",
        "description": "หนุ่มสายลุยพลังล้น ใส่หมวกแก๊ปสีแดงกลับหลัง แจ็กเก็ตสปอร์ตดำคาดแดง เหมาะสำหรับข่าวแอ็กชัน ผจญภัย และการเดินทาง",
        "render_type": "vector",
        "png_path": None,
        "sticker_outline": True,
        "appearance": {
            "skin_color": "#e3b289",
            "hair_style": "cap_back",
            "hair_color": "#1b1b22",
            "cap_color": "#dc2626",
            "outfit_type": "sport_jacket",
            "top_color": "#1f2937",
            "accent_color": "#ef4444",
            "bottom_color": "#111827",
            "shoe_color": "#dc2626",
            "glasses": False,
            "glasses_style": "rect",
            "blush": False,
            "age_lines": False,
            "mustache": False,
            "earrings": False,
            "height_scale": 1.01,
        },
        "created_at": "2026-12-26T00:00:04",
    },
    # ================= FEMALE (5) =================
    {
        "id": "char_grandma",
        "name": "ยายศรี (คุณยายในครัว)",
        "role": "supporting",
        "gender": "female",
        "voice_name": "th-TH-PremwadeeNeural",
        "speaker_role": "character_female",
        "description": "คุณยายใจดีผมมวยเทา-น้ำตาล ใส่เสื้อแขนสั้นส้มทับด้วยผ้ากันเปื้อนครีม แก้มชมพู เหมาะกับเรื่องอาหาร ตลาด และครอบครัว",
        "render_type": "vector",
        "png_path": None,
        "sticker_outline": True,
        "appearance": {
            "skin_color": "#f5d3b5",
            "hair_style": "bun",
            "hair_color": "#645a56",
            "outfit_type": "apron",
            "top_color": "#d95b38",
            "accent_color": "#f0deb9",
            "bottom_color": "#4f3e49",
            "shoe_color": "#3b2f37",
            "glasses": False,
            "glasses_style": "round",
            "blush": True,
            "age_lines": True,
            "mustache": False,
            "earrings": False,
            "height_scale": 0.93,
        },
        "created_at": "2026-12-26T00:00:05",
    },
    {
        "id": "char_namfon",
        "name": "น้ำฝน (สาวมั่นผมยาว)",
        "role": "lead",
        "gender": "female",
        "voice_name": "th-TH-PremwadeeNeural",
        "speaker_role": "character_female",
        "description": "หญิงสาวผมยาวตรงสีน้ำตาลเข้ม ใส่เสื้อสีฟ้าอมเขียวและกางเกงเข้ม บุคลิกมั่นใจ ฉับไว เหมาะกับประเด็นร้อนและดราม่า",
        "render_type": "vector",
        "png_path": None,
        "sticker_outline": True,
        "appearance": {
            "skin_color": "#e5b58c",
            "hair_style": "long",
            "hair_color": "#352218",
            "outfit_type": "tank",
            "top_color": "#3c7c85",
            "accent_color": "#8bd4dc",
            "bottom_color": "#263242",
            "shoe_color": "#202630",
            "glasses": False,
            "glasses_style": "rect",
            "blush": False,
            "age_lines": False,
            "mustache": False,
            "earrings": False,
            "height_scale": 0.97,
        },
        "created_at": "2026-12-26T00:00:06",
    },
    {
        "id": "char_pim",
        "name": "พิม (ผู้ประกาศสาวออฟฟิศ)",
        "role": "lead",
        "gender": "female",
        "voice_name": "th-TH-PremwadeeNeural",
        "speaker_role": "character_female",
        "description": "ผู้ประกาศข่าวและสาวออฟฟิศมืออาชีพ ผมบ๊อบสั้นประบ่าติดกิ๊บทอง ใส่สูทเบลเซอร์กรมท่าและต่างหูมุก เหมาะกับเล่าข่าวและธุรกิจ",
        "render_type": "vector",
        "png_path": None,
        "sticker_outline": True,
        "appearance": {
            "skin_color": "#f6d5bc",
            "hair_style": "bob_clip",
            "hair_color": "#291c17",
            "outfit_type": "blazer",
            "top_color": "#1e3a5f",
            "accent_color": "#f8fafc",
            "bottom_color": "#172554",
            "shoe_color": "#1e293b",
            "glasses": False,
            "glasses_style": "rect",
            "blush": True,
            "age_lines": False,
            "mustache": False,
            "earrings": True,
            "height_scale": 0.96,
        },
        "created_at": "2026-12-26T00:00:07",
    },
    {
        "id": "char_mint",
        "name": "มิ้นต์ (สาวคาเฟ่หางม้า)",
        "role": "lead",
        "gender": "female",
        "voice_name": "th-TH-PremwadeeNeural",
        "speaker_role": "character_female",
        "description": "สาวสดใสผมมัดหางม้าสูงสีน้ำตาลอ่อน ใส่เสื้อไหมพรมสีชมพูพาสเทลพร้อมผ้าพันคอครีม เหมาะกับรีวิว ท่องเที่ยว คาเฟ่ และตลาด",
        "render_type": "vector",
        "png_path": None,
        "sticker_outline": True,
        "appearance": {
            "skin_color": "#fae0cc",
            "hair_style": "ponytail",
            "hair_color": "#613a26",
            "outfit_type": "sweater_scarf",
            "top_color": "#ec6f9e",
            "accent_color": "#fef08a",
            "bottom_color": "#475569",
            "shoe_color": "#7c2d12",
            "glasses": False,
            "glasses_style": "round",
            "blush": True,
            "age_lines": False,
            "mustache": False,
            "earrings": False,
            "height_scale": 0.94,
        },
        "created_at": "2026-12-26T00:00:08",
    },
    {
        "id": "char_fah",
        "name": "ฟ้า (นักสืบสาวสายลี้ลับ)",
        "role": "lead",
        "gender": "female",
        "voice_name": "th-TH-PremwadeeNeural",
        "speaker_role": "character_female",
        "description": "หญิงสาวลึกลับผมยาวหยักศกสีม่วงเข้ม ใส่แว่นกลมและเสื้อโค้ทยาวสีครามเข้ม เหมาะกับคดีปริศนา เรื่องลี้ลับ ป่าลึก และอวกาศ",
        "render_type": "vector",
        "png_path": None,
        "sticker_outline": True,
        "appearance": {
            "skin_color": "#f1d1bc",
            "hair_style": "wavy_long",
            "hair_color": "#3d1e5c",
            "outfit_type": "trench_coat",
            "top_color": "#312e4a",
            "accent_color": "#a78bfa",
            "bottom_color": "#1e1b2e",
            "shoe_color": "#171424",
            "glasses": True,
            "glasses_style": "round",
            "blush": False,
            "age_lines": False,
            "mustache": False,
            "earrings": True,
            "height_scale": 0.98,
        },
        "created_at": "2026-12-26T00:00:09",
    },
]


STARTER_SCENES: List[Dict[str, Any]] = [
    # --- 5 Classic Handcrafted 2D Cutout Scenes (Exact Match to Reference Style) ---
    {
        "id": "scene_night_shophouse",
        "name": "ถนนตึกแถวไทยกลางคืน (แบบเก่า)",
        "category": "classic",
        "template": "night_shophouse",
        "render_type": "vector",
        "description": "ฉากถนนตึกแถวไทยยามค่ำคืน มีเสาไฟส่องแสง ป้ายให้เช่า และดวงจันทร์ เหมาะสำหรับเล่าเรื่องชีวิตจริงและเดินเล่าเรื่อง",
        "prompt": "ถนนตึกแถวไทยกลางคืน เสาไฟถนน ป้ายให้เช่า",
        "style_preset": "flat_cutout_2d",
        "provider": "classic_vector",
        "bg_png_path": None,
        "prop_png_path": None,
        "default_effects": ["paper_grain"],
        "palette": {
            "sky_top": "#28396b",
            "sky_bottom": "#425991",
            "wall_color": "#4f6ca6",
            "sign_text": "ให้เช่า",
        },
        "blueprint": None,
        "created_at": "2026-12-26T00:00:00",
    },
    {
        "id": "scene_thai_kitchen",
        "name": "ห้องครัวไทย + หม้อควัน (แบบเก่า)",
        "category": "classic",
        "template": "thai_kitchen",
        "render_type": "vector",
        "description": "ห้องครัวไทยกระเบื้องพาสเทล เคาน์เตอร์ทำอาหาร หม้อต้มมีควันลอย ชั้นวางเครื่องปรุง จานชาม และปฏิทินติดผนัง",
        "prompt": "ห้องครัวไทย เคาน์เตอร์ทำอาหาร หม้อต้มควันลอย",
        "style_preset": "flat_cutout_2d",
        "provider": "classic_vector",
        "bg_png_path": None,
        "prop_png_path": None,
        "default_effects": ["paper_grain"],
        "palette": {
            "wall_top": "#ecdca8",
            "tile_a": "#84b0a2",
            "tile_b": "#739e90",
        },
        "blueprint": None,
        "created_at": "2026-12-26T00:00:01",
    },
    {
        "id": "scene_stormy_sea",
        "name": "ทะเลพายุ + เรือโคลง (แบบเก่า)",
        "category": "classic",
        "template": "stormy_sea",
        "render_type": "vector",
        "description": "กลางทะเลพายุฝนตกหนัก เรือโดยสารโคลงเคลงฝ่าคลื่น พร้อมห่วงยางและข้าวของลอยน้ำ เหมาะสำหรับฉากตื่นเต้นและเล่าเหตุการณ์ระทึก",
        "prompt": "ทะเลพายุฝนตกหนัก เรือโดยสารทะเลทองฝ่าคลื่น",
        "style_preset": "flat_cutout_2d",
        "provider": "classic_vector",
        "bg_png_path": None,
        "prop_png_path": None,
        "default_effects": ["rain", "paper_grain"],
        "palette": {
            "sky_top": "#35284c",
            "sky_bottom": "#4f416e",
            "sea_back": "#3e5273",
            "sea_front": "#4f678c",
            "boat_name": "ทะเลทอง",
        },
        "blueprint": None,
        "created_at": "2026-12-26T00:00:02",
    },
    {
        "id": "scene_arena_stage",
        "name": "เวทีประลอง + แถบพลัง HUD (แบบเก่า)",
        "category": "classic",
        "template": "arena_stage",
        "render_type": "vector",
        "description": "สนามประลองหรือเวทีแข่งขัน มีอัฒจันทร์ผู้ชมเชียร์ เส้นวงแหวนสีทอง และแถบพลัง HP ด้านบน",
        "prompt": "สนามประลอง อัฒจันทร์ผู้ชม แถบพลัง",
        "style_preset": "flat_cutout_2d",
        "provider": "classic_vector",
        "bg_png_path": None,
        "prop_png_path": None,
        "default_effects": ["paper_grain"],
        "palette": {
            "bg_dark": "#181421",
            "ring_gold": "#c2a559",
            "round_label": "ยก 2",
        },
        "blueprint": None,
        "created_at": "2026-12-26T00:00:03",
    },
    {
        "id": "scene_story_studio",
        "name": "สตูดิโอเล่าเรื่อง + จอข้อมูล (แบบเก่า)",
        "category": "classic",
        "template": "story_studio",
        "render_type": "vector",
        "description": "ห้องสตูดิโอเล่าข่าวและสรุปข้อมูลจากเว็บ มีโต๊ะไมโครโฟน หน้าต่างวิวเมือง และจอแสดงสรุปประเด็นสำคัญ",
        "prompt": "ห้องสตูดิโอเล่าเรื่อง โต๊ะไมโครโฟน จอข้อมูล",
        "style_preset": "flat_cutout_2d",
        "provider": "classic_vector",
        "bg_png_path": None,
        "prop_png_path": None,
        "default_effects": ["paper_grain"],
        "palette": {
            "wall_top": "#1b243b",
            "wall_bottom": "#2a3859",
        },
        "blueprint": None,
        "created_at": "2026-12-26T00:00:04",
    },
    # --- 3 Editable 2D Flat-Vector Blueprint Starter Worlds (Forest, Thai Market, Alien Planet) ---
    {
        "id": "scene_enchanted_forest",
        "name": "ป่าลึกลับยามค่ำคืน (2D แก้ไขได้)",
        "category": "blueprint",
        "template": "vector_blueprint",
        "render_type": "vector_blueprint",
        "description": "ป่าดงดิบสไตล์การ์ตูน 2D ลายเส้นคม มีดวงจันทร์ ภูเขา ป่าสน เห็ดแดง กองไฟ ป้ายไม้ป่าโบราณ หมอกและหิ่งห้อย แก้สีและย้ายของได้ทุกชิ้น",
        "prompt": "ป่าดงดิบโบราณยามค่ำคืน มีต้นไม้ใหญ่ เห็ดแดง กองไฟ ป้ายไม้ หมอกและหิ่งห้อย",
        "style_preset": "flat_cutout_2d",
        "provider": "vector_blueprint",
        "bg_png_path": None,
        "prop_png_path": None,
        "default_effects": ["fog", "fireflies", "paper_grain"],
        "palette": {},
        "blueprint": {
            "sky": {"top": "#182940", "bottom": "#2d4f69"},
            "celestial": {"type": "moon", "x": 0.78, "y": 0.20, "size": 1.05, "color": "#fef9c3", "ring_color": "#fde047"},
            "backdrop_hills": [
                {"type": "mountains", "y": 0.60, "height": 0.20, "color": "#1e374d", "count": 5},
                {"type": "forest_silhouette", "y": 0.69, "height": 0.18, "color": "#1a3c36", "count": 7},
            ],
            "ground": {"type": "dirt_path", "y": 0.72, "color": "#2f6342", "accent_color": "#8f6f51"},
            "elements": [
                {"id": "f_1", "type": "pine_tree", "x": 0.10, "y": 0.76, "scale": 1.35, "color": "#1f5e42", "accent": "#34d399", "label": "", "flip": False, "anim": "sway"},
                {"id": "f_2", "type": "broad_tree", "x": 0.24, "y": 0.74, "scale": 1.15, "color": "#2b7552", "accent": "#4ade80", "label": "", "flip": False, "anim": "sway"},
                {"id": "f_3", "type": "pine_tree", "x": 0.90, "y": 0.78, "scale": 1.40, "color": "#1b4f39", "accent": "#34d399", "label": "", "flip": False, "anim": "sway"},
                {"id": "f_4", "type": "broad_tree", "x": 0.74, "y": 0.73, "scale": 1.10, "color": "#266849", "accent": "#4ade80", "label": "", "flip": True, "anim": "sway"},
                {"id": "f_5", "type": "signpost", "x": 0.61, "y": 0.76, "scale": 0.88, "color": "#fef3c7", "accent": "#78350f", "label": "ป่าโบราณ", "flip": False, "anim": "none"},
                {"id": "f_6", "type": "campfire", "x": 0.45, "y": 0.83, "scale": 0.85, "color": "#f97316", "accent": "#fef08a", "label": "", "flip": False, "anim": "none"},
                {"id": "f_7", "type": "mushroom", "x": 0.17, "y": 0.84, "scale": 0.75, "color": "#ef4444", "accent": "#fef9c3", "label": "", "flip": False, "anim": "none"},
                {"id": "f_8", "type": "bush", "x": 0.82, "y": 0.85, "scale": 1.00, "color": "#15803d", "accent": "#fb7185", "label": "", "flip": False, "anim": "sway"},
            ],
            "lighting": {"tint": "moonlight"},
        },
        "created_at": "2026-12-26T00:00:05",
    },
    {
        "id": "scene_thai_market",
        "name": "ตลาดนัดสตรีทฟู้ดไทย (2D แก้ไขได้)",
        "category": "blueprint",
        "template": "vector_blueprint",
        "render_type": "vector_blueprint",
        "description": "ตลาดนัดไทยตอนเย็นสไตล์ 2D Flat Vector มีเต็นท์ลายทางหลากสี แผงผัดไทย ไฟราวโคมไฟ เสาไฟ และไอน้ำอาหาร แก้ข้อความป้ายและสีเต็นท์ได้ทันที",
        "prompt": "ตลาดนัดสตรีทฟู้ดไทยตอนเย็น เต็นท์ลายทาง แผงอาหาร ไฟราวอบอุ่น",
        "style_preset": "flat_cutout_2d",
        "provider": "vector_blueprint",
        "bg_png_path": None,
        "prop_png_path": None,
        "default_effects": ["steam", "paper_grain"],
        "palette": {},
        "blueprint": {
            "sky": {"top": "#262d54", "bottom": "#944f62"},
            "celestial": {"type": "moon", "x": 0.88, "y": 0.15, "size": 0.72, "color": "#fef3c7", "ring_color": "#fde047"},
            "backdrop_hills": [
                {"type": "city_skyline", "y": 0.68, "height": 0.28, "color": "#2c3354", "count": 6},
            ],
            "ground": {"type": "road", "y": 0.73, "color": "#475569", "accent_color": "#facc15"},
            "elements": [
                {"id": "m_1", "type": "lantern_string", "x": 0.27, "y": 0.15, "scale": 1.05, "color": "#f97316", "accent": "#facc15", "label": "", "flip": False, "anim": "sway"},
                {"id": "m_2", "type": "lantern_string", "x": 0.73, "y": 0.15, "scale": 1.05, "color": "#fb7185", "accent": "#38bdf8", "label": "", "flip": False, "anim": "sway"},
                {"id": "m_3", "type": "striped_tent", "x": 0.18, "y": 0.75, "scale": 1.15, "color": "#dc2626", "accent": "#fef3c7", "label": "ตลาดนัดไทย", "flip": False, "anim": "none"},
                {"id": "m_4", "type": "market_stall", "x": 0.52, "y": 0.77, "scale": 1.18, "color": "#0d9488", "accent": "#fff7ed", "label": "ผัดไทย 50.-", "flip": False, "anim": "none"},
                {"id": "m_5", "type": "striped_tent", "x": 0.84, "y": 0.76, "scale": 1.10, "color": "#f59e0b", "accent": "#fef9c3", "label": "ผลไม้สด", "flip": False, "anim": "none"},
                {"id": "m_6", "type": "lamp_post", "x": 0.35, "y": 0.74, "scale": 1.00, "color": "#334155", "accent": "#fef08a", "label": "", "flip": False, "anim": "none"},
                {"id": "m_7", "type": "pot_steam", "x": 0.66, "y": 0.80, "scale": 0.82, "color": "#94a3b8", "accent": "#e2e8f0", "label": "", "flip": False, "anim": "none"},
            ],
            "lighting": {"tint": "warm_glow"},
        },
        "created_at": "2026-12-26T00:00:06",
    },
    {
        "id": "scene_alien_planet",
        "name": "ดาวเคราะห์ต่างดาวในอวกาศ (2D แก้ไขได้)",
        "category": "blueprint",
        "template": "vector_blueprint",
        "render_type": "vector_blueprint",
        "description": "พื้นผิวดาวเคราะห์ต่างดาวสไตล์ 2D ลายเส้นคม มีดาวเสาร์วงแหวนขนาดใหญ่ ยาน UFO จรวด คริสตัลเรืองแสง พืชต่างดาว และดวงดาวระยิบระยับ",
        "prompt": "พื้นผิวดาวเคราะห์ต่างดาว มีดาวเสาร์วงแหวน จรวด ยาน UFO และคริสตัลเรืองแสง",
        "style_preset": "flat_cutout_2d",
        "provider": "vector_blueprint",
        "bg_png_path": None,
        "prop_png_path": None,
        "default_effects": ["stars", "sparkles", "paper_grain"],
        "palette": {},
        "blueprint": {
            "sky": {"top": "#161133", "bottom": "#3b1d60"},
            "celestial": {"type": "ringed_planet", "x": 0.76, "y": 0.24, "size": 1.35, "color": "#f97316", "ring_color": "#fde047"},
            "backdrop_hills": [
                {"type": "craters", "y": 0.62, "height": 0.22, "color": "#581c87", "count": 6},
                {"type": "mountains", "y": 0.72, "height": 0.16, "color": "#7e22ce", "count": 5},
            ],
            "ground": {"type": "alien_rock", "y": 0.73, "color": "#9333ea", "accent_color": "#c084fc"},
            "elements": [
                {"id": "p_1", "type": "planet_small", "x": 0.17, "y": 0.20, "scale": 0.85, "color": "#38bdf8", "accent": "#e0f2fe", "label": "", "flip": False, "anim": "bob"},
                {"id": "p_2", "type": "ufo", "x": 0.44, "y": 0.25, "scale": 0.92, "color": "#cbd5e1", "accent": "#22d3ee", "label": "", "flip": False, "anim": "bob"},
                {"id": "p_3", "type": "crystal", "x": 0.13, "y": 0.78, "scale": 1.25, "color": "#22d3ee", "accent": "#67e8f9", "label": "", "flip": False, "anim": "pulse"},
                {"id": "p_4", "type": "crystal", "x": 0.87, "y": 0.82, "scale": 1.35, "color": "#f472b6", "accent": "#fbcfe8", "label": "", "flip": False, "anim": "pulse"},
                {"id": "p_5", "type": "rocket", "x": 0.70, "y": 0.72, "scale": 1.12, "color": "#f8fafc", "accent": "#ef4444", "label": "", "flip": False, "anim": "none"},
                {"id": "p_6", "type": "alien_plant", "x": 0.32, "y": 0.77, "scale": 0.95, "color": "#a855f7", "accent": "#2dd4bf", "label": "", "flip": False, "anim": "sway"},
                {"id": "p_7", "type": "rock", "x": 0.54, "y": 0.84, "scale": 0.85, "color": "#6b21a8", "accent": "#a855f7", "label": "", "flip": False, "anim": "none"},
            ],
            "lighting": {"tint": "neon_purple"},
        },
        "created_at": "2026-12-26T00:00:07",
    },
]


def ensure_library_initialized() -> None:
    for d in (
        LIBRARY_DIR,
        UPLOAD_CHARS_DIR,
        UPLOAD_SCENES_DIR,
        UPLOAD_PROPS_DIR,
        PREVIEWS_DIR,
        PREVIEW_CHARS_DIR,
        PREVIEW_SCENES_DIR,
    ):
        d.mkdir(parents=True, exist_ok=True)
    if not CHARACTERS_FILE.exists():
        CHARACTERS_FILE.write_text(
            json.dumps(STARTER_CHARACTERS, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    if not SCENES_FILE.exists():
        SCENES_FILE.write_text(
            json.dumps(STARTER_SCENES, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


def sync_starter_characters(overwrite_defaults: bool = True, remove_ai_photo_scenes: bool = True) -> Dict[str, int]:
    """
    Sync the 10 distinct starter characters (5M/5F) AND the 8 classic + editable 2D vector blueprint scenes,
    while preserving any user custom characters and custom vector/blueprint scenes.
    """
    ensure_library_initialized()
    existing_chars = list_cutout_characters()
    starter_char_ids = {c["id"] for c in STARTER_CHARACTERS}

    if overwrite_defaults:
        custom_chars = [c for c in existing_chars if c["id"] not in starter_char_ids]
        merged_chars = list(STARTER_CHARACTERS) + custom_chars
    else:
        ex_ids = {c["id"] for c in existing_chars}
        merged_chars = existing_chars + [c for c in STARTER_CHARACTERS if c["id"] not in ex_ids]

    for item in merged_chars:
        item.pop("preview_url", None)
    CHARACTERS_FILE.write_text(json.dumps(merged_chars, ensure_ascii=False, indent=2), encoding="utf-8")

    existing_scenes = list_cutout_scenes()
    starter_scene_ids = {s["id"] for s in STARTER_SCENES}
    custom_scenes = []
    for sc in existing_scenes:
        if sc["id"] in starter_scene_ids:
            continue
        if remove_ai_photo_scenes and sc.get("render_type") == "ai_prompt":
            continue
        custom_scenes.append(sc)

    merged_scenes = list(STARTER_SCENES) + custom_scenes
    for item in merged_scenes:
        item.pop("preview_url", None)
    SCENES_FILE.write_text(json.dumps(merged_scenes, ensure_ascii=False, indent=2), encoding="utf-8")

    return {"characters": len(merged_chars), "scenes": len(merged_scenes)}


def clear_legacy_vector_scenes() -> int:
    """Remove old dark photorealistic ai_prompt scenes when switching back to clean 2D vector style."""
    ensure_library_initialized()
    scenes = list_cutout_scenes()
    kept = [s for s in scenes if s.get("render_type") != "ai_prompt"]
    removed = len(scenes) - len(kept)
    for item in kept:
        item.pop("preview_url", None)
    SCENES_FILE.write_text(json.dumps(kept, ensure_ascii=False, indent=2), encoding="utf-8")
    return removed


def list_cutout_characters() -> List[Dict[str, Any]]:
    ensure_library_initialized()
    try:
        items = json.loads(CHARACTERS_FILE.read_text(encoding="utf-8"))
    except Exception:
        items = list(STARTER_CHARACTERS)
    for c in items:
        p = PREVIEW_CHARS_DIR / f"{c['id']}.png"
        c["preview_url"] = f"/api/cutout/preview-img/characters/{c['id']}.png" if p.exists() else None
    return items


def get_cutout_character(char_id: str) -> Optional[Dict[str, Any]]:
    for c in list_cutout_characters():
        if c["id"] == char_id:
            return c
    return None


def save_cutout_character(data: Dict[str, Any]) -> Dict[str, Any]:
    ensure_library_initialized()
    chars = list_cutout_characters()
    char_id = (data.get("id") or "").strip() or f"char_{uuid.uuid4().hex[:6]}"
    now = datetime.utcnow().isoformat()

    existing_idx = next((i for i, c in enumerate(chars) if c["id"] == char_id), None)
    record: Dict[str, Any] = {
        "id": char_id,
        "name": str(data.get("name") or "ตัวละครใหม่").strip(),
        "role": data.get("role") or "lead",
        "gender": data.get("gender") or "male",
        "voice_name": data.get("voice_name") or (
            "th-TH-PremwadeeNeural" if data.get("gender") == "female" else "th-TH-NiwatNeural"
        ),
        "speaker_role": data.get("speaker_role") or (
            "character_female" if data.get("gender") == "female" else "character_male"
        ),
        "description": str(data.get("description") or "").strip(),
        "render_type": data.get("render_type") or "vector",
        "png_path": data.get("png_path"),
        "sticker_outline": bool(data.get("sticker_outline", True)),
        "appearance": data.get("appearance") or STARTER_CHARACTERS[0]["appearance"],
        "created_at": chars[existing_idx]["created_at"] if existing_idx is not None else now,
        "updated_at": now,
    }

    if existing_idx is not None:
        chars[existing_idx] = record
    else:
        chars.insert(0, record)

    for item in chars:
        item.pop("preview_url", None)
    CHARACTERS_FILE.write_text(json.dumps(chars, ensure_ascii=False, indent=2), encoding="utf-8")
    return record


def delete_cutout_character(char_id: str) -> bool:
    ensure_library_initialized()
    chars = list_cutout_characters()
    filtered = [c for c in chars if c["id"] != char_id]
    if len(filtered) == len(chars):
        return False
    for item in filtered:
        item.pop("preview_url", None)
    CHARACTERS_FILE.write_text(json.dumps(filtered, ensure_ascii=False, indent=2), encoding="utf-8")
    return True


def list_cutout_scenes() -> List[Dict[str, Any]]:
    ensure_library_initialized()
    try:
        items = json.loads(SCENES_FILE.read_text(encoding="utf-8"))
    except Exception:
        items = []
    for s in items:
        if s.get("bg_png_path") and resolve_asset_path(s["bg_png_path"]):
            s["preview_url"] = f"/api/cutout/asset?path={s['bg_png_path']}"
        else:
            p = PREVIEW_SCENES_DIR / f"{s['id']}.png"
            s["preview_url"] = f"/api/cutout/preview-img/scenes/{s['id']}.png" if p.exists() else None
    return items


def get_cutout_scene(scene_id: str) -> Optional[Dict[str, Any]]:
    for s in list_cutout_scenes():
        if s["id"] == scene_id:
            return s
    return None


def save_cutout_scene(data: Dict[str, Any]) -> Dict[str, Any]:
    ensure_library_initialized()
    scenes = list_cutout_scenes()
    scene_id = (data.get("id") or "").strip() or f"scene_{uuid.uuid4().hex[:6]}"
    now = datetime.utcnow().isoformat()

    existing_idx = next((i for i, s in enumerate(scenes) if s["id"] == scene_id), None)
    prev = scenes[existing_idx] if existing_idx is not None else {}
    record: Dict[str, Any] = {
        "id": scene_id,
        "name": str(data.get("name") or prev.get("name") or "ฉาก 2D ใหม่").strip(),
        "category": data.get("category") or prev.get("category") or ("blueprint" if data.get("blueprint") else "custom"),
        "prompt": str(data.get("prompt") if data.get("prompt") is not None else prev.get("prompt") or "").strip(),
        "style_preset": data.get("style_preset") or prev.get("style_preset") or "flat_cutout_2d",
        "aspect_ratio": data.get("aspect_ratio") or prev.get("aspect_ratio") or "16:9",
        "provider": data.get("provider") or prev.get("provider") or "vector_blueprint",
        "template": data.get("template") or prev.get("template") or ("vector_blueprint" if data.get("blueprint") else "story_studio"),
        "render_type": data.get("render_type") or prev.get("render_type") or ("vector_blueprint" if data.get("blueprint") else "vector"),
        "bg_png_path": data.get("bg_png_path") if "bg_png_path" in data else prev.get("bg_png_path"),
        "prop_png_path": data.get("prop_png_path") if "prop_png_path" in data else prev.get("prop_png_path"),
        "description": str(data.get("description") if data.get("description") is not None else (prev.get("description") or data.get("prompt") or "")).strip(),
        "default_effects": data.get("default_effects") if data.get("default_effects") is not None else (prev.get("default_effects") or ["paper_grain"]),
        "palette": data.get("palette") if data.get("palette") is not None else (prev.get("palette") or {}),
        "blueprint": data.get("blueprint") if "blueprint" in data else prev.get("blueprint"),
        "created_at": prev.get("created_at") or now,
        "updated_at": now,
    }

    if existing_idx is not None:
        scenes[existing_idx] = record
    else:
        scenes.insert(0, record)

    for item in scenes:
        item.pop("preview_url", None)
    SCENES_FILE.write_text(json.dumps(scenes, ensure_ascii=False, indent=2), encoding="utf-8")

    # Attach live preview_url on return
    if record.get("bg_png_path") and resolve_asset_path(record["bg_png_path"]):
        record["preview_url"] = f"/api/cutout/asset?path={record['bg_png_path']}"
    else:
        p = PREVIEW_SCENES_DIR / f"{scene_id}.png"
        record["preview_url"] = f"/api/cutout/preview-img/scenes/{scene_id}.png" if p.exists() else None
    return record


def delete_cutout_scene(scene_id: str) -> bool:
    ensure_library_initialized()
    scenes = list_cutout_scenes()
    filtered = [s for s in scenes if s["id"] != scene_id]
    if len(filtered) == len(scenes):
        return False
    for item in filtered:
        item.pop("preview_url", None)
    SCENES_FILE.write_text(json.dumps(filtered, ensure_ascii=False, indent=2), encoding="utf-8")
    return True


def save_uploaded_asset_bytes(category: str, filename: str, content: bytes) -> str:
    ensure_library_initialized()
    folder_map = {
        "character": UPLOAD_CHARS_DIR,
        "scene": UPLOAD_SCENES_DIR,
        "prop": UPLOAD_PROPS_DIR,
    }
    target_dir = folder_map.get(category, UPLOAD_PROPS_DIR)
    ext = Path(filename or "asset.png").suffix.lower()
    if ext not in (".png", ".jpg", ".jpeg", ".webp"):
        ext = ".png"
    safe_name = f"{category}_{uuid.uuid4().hex[:8]}{ext}"
    out_path = target_dir / safe_name
    out_path.write_bytes(content)
    return str(out_path.relative_to(PROJECT_ROOT)).replace("\\", "/")


def resolve_asset_path(rel_or_abs: Optional[str]) -> Optional[Path]:
    if not rel_or_abs:
        return None
    p = Path(rel_or_abs)
    if p.is_absolute() and p.exists():
        return p
    cand = PROJECT_ROOT / rel_or_abs
    if cand.exists():
        return cand
    return None
