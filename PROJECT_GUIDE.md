# คู่มือระบบ Modular AI Video Automation Pipeline & 2D Cutout Story Studio

---

## 1. ภาพรวมและทางเข้าใช้งาน

โปรแกรมนี้คือระบบสร้างวิดีโอเล่าเรื่องอัตโนมัติแบบ **Modular (Human-in-the-Loop)** ที่พัฒนาต่อยอดเป็น **Hybrid 2D Paper-Cutout Story Studio** สำหรับผลิตคลิปเล่าเรื่องสไตล์การ์ตูน 2D แยกชิ้นส่วนขยับได้ (รองรับทั้ง **16:9 แนวนอน** สำหรับ YouTube และ **9:16 แนวตั้ง** สำหรับ TikTok / Shorts / Reels)

### ความสามารถหลัก
- **ฉาก 2D Flat-Vector แบบเก่า + ระบบ Prompt-to-Blueprint ที่แก้ไขได้ทุกชิ้น:** คืนฉาก 2D ลายเส้นคมสไตล์รูปต้นฉบับ 5 ฉาก (`ถนนตึกแถวไทยกลางคืน`, `ห้องครัวไทย + หม้อควัน`, `ทะเลพายุ + เรือโคลง`, `เวทีประลอง + แถบพลัง HUD`, `สตูดิโอเล่าเรื่อง + จอข้อมูล`) พร้อมฉาก 2D Blueprint แบบแก้ไขได้อีก 3 โลก (`ป่าลึกลับยามค่ำคืน`, `ตลาดนัดสตรีทฟู้ดไทย`, `ดาวเคราะห์ต่างดาวในอวกาศ`) และสร้างฉากโลกใหม่จาก Prompt ภาษาไทย/อังกฤษได้ไม่จำกัดภายใน ~3 วินาที ฟรี ไม่มีลายน้ำ
- **ตัวแก้ไขฉากแบบเรียลไทม์ (Visual 2D Scene Editor):** กดปุ่ม `แก้ไขฉาก` บนหน้าเว็บเพื่อเปลี่ยนสีท้องฟ้า สีพื้น วัตถุบนท้องฟ้า แก้ข้อความบนป้ายร้าน/เรือ/ป้ายบอกทาง และเพิ่ม/ลบ/ย้ายตำแหน่ง/ปรับขนาด/เลือกแอนิเมชันของชิ้นส่วน 2D กว่า 33 แบบ พร้อมพรีวิวสด 60fps แบบไม่ต้องรีโหลดหน้า
- **คลังตัวละคร 2D ขยับได้ (10 ตัวละครมาตรฐาน: ชาย 5 / หญิง 5 + สร้างเพิ่มได้):** แต่ละตัวมีทรงผม ชุด และบุคลิกเฉพาะตัว ขยับปากตามระดับเสียงพูดจริง (Lip-Sync), ขอบสติกเกอร์ขาว, สลับมุมกล้องได้ 4 ระยะ (`medium` ครึ่งตัว, `wide` เต็มตัว, `closeup` ระยะใกล้, `none` โชว์ฉากเต็ม) และรองรับอัปโหลด PNG พื้นโปร่งใส (Hybrid)
- **เอฟเฟกต์บรรยากาศขยับได้ (Animated Overlays):** ซ้อนหมอกลอย (`fog`), หิ่งห้อย (`fireflies`), ประกายแสง (`sparkles`), ดวงดาว/ดาวตก (`stars`), ฝนตก (`rain`), ไอน้ำ/ควัน (`steam`), หิมะ (`snow`), ลำแสง (`spotlight`) และพื้นผิวกระดาษ (`paper_grain`)
- **เล่าเรื่องจากข้อมูลออนไลน์:** ป้อนหัวข้อ วางข้อความ หรือวาง URL บทความ/ข่าวจากอินเทอร์เน็ตเพื่อให้ระบบดึงเนื้อหามาให้ AI เขียนบทและกำกับตัวละครหลักเดินเรื่องข้ามฉาก พร้อมการ์ดสรุปข้อมูลที่หลบตำแหน่งตัวละครอัตโนมัติ
- **Partial Re-roll & Human QC:** ตรวจสอบคลิปบนหน้าเว็บ แก้ Prompt ฉาก, เปลี่ยนฉากในคลัง, เปลี่ยนระยะกล้อง/ท่าทาง/บทพากย์ และสั่งเรนเดอร์ซ่อมเฉพาะฉากได้โดยไม่ต้องทำใหม่ทั้งคลิป
- **ระบบกระจายคลิปหลายแพลตฟอร์ม:** ผูกบัญชี TikTok / YouTube / Facebook แยก Session และ Proxy

### วิธีเปิดใช้งาน
1. ดับเบิลคลิกไฟล์ `start.bat` ในโฟลเดอร์ `D:\WorkSMC\Automated System AI` (หรือรัน `.\.venv\Scripts\python.exe run.py`)
2. เปิดเบราว์เซอร์ไปที่ URL: `http://127.0.0.1:8000`
3. หน้าพรีวิวเอนจิน 2D สด: `http://127.0.0.1:8000/cutout-preview?preview=1`

---

## 2. โครงสร้างไฟล์และที่เก็บข้อมูล

ที่ตั้งโฟลเดอร์หลัก: `D:\WorkSMC\Automated System AI`

```text
D:\WorkSMC\Automated System AI\
├── PROJECT_GUIDE.md                  # เอกสารคู่มือระบบฉบับนี้
├── AI_TOOLS_AND_APIS.md              # คู่มือรวบรวมเครื่องมือทำคลิป AI, ออกแบบ 2D/3D และ API สำหรับต่อยอด
├── README.md                         # คู่มือหน้าแรก GitHub และวิธีติดตั้งสำหรับผู้ใช้ใหม่
├── LICENSE                           # สัญญาอนุญาต MIT License
├── install.bat                       # สคริปต์ติดตั้งอัตโนมัติบน Windows (.venv, Playwright, Auto-FFmpeg, Starter Pack)
├── config.yaml                       # ค่าตั้งต้นระบบ (โหมด, สัดส่วน, โมเดล LLM, เสียง, ซับไตเติล)
├── .env                              # เก็บ GEMINI_API_KEY (เฉพาะโฟลเดอร์นี้ ไม่ขึ้น Git)
├── run.py                            # จุดเริ่มต้นรัน FastAPI / Uvicorn server
├── start.bat                         # สคริปต์เปิดเซิร์ฟเวอร์และเบราว์เซอร์แบบคลิกเดียว
├── auto_generate_pack.bat            # สคริปต์ซิงก์ 10 ตัวละครมาตรฐาน (ชาย 5 / หญิง 5) และเรนเดอร์พรีวิว PNG
├── scripts/
│   └── auto_build_cutout_pack.py     # สคริปต์ล้างฉากเรขาคณิตเก่า ซิงก์ 10 ตัวละคร และสร้าง Contact Sheet
├── requirements.txt                  # รายการ Python packages
├── bin/                              # ไบนารี FFmpeg และ FFprobe แบบพกพา (ffmpeg.exe, ffprobe.exe)
├── assets/
│   ├── audio/                        # ไฟล์เสียง BGM (dark_folk_ambient.wav) และ SFX
│   └── cutout_library/               # คลังตัวละครและฉาก 2D แบบเก็บใช้ซ้ำได้
│       ├── characters.json           # รายการตัวละคร 2D Cutout (มาตรฐาน 10 ตัว: ชาย 5 หญิง 5 + ตัวที่สร้างเพิ่ม)
│       ├── scenes.json               # รายการฉากที่สร้างจาก Prompt หรืออัปโหลด PNG เก็บไว้ใช้ซ้ำ
│       ├── previews/                 # ภาพพรีวิว PNG ของตัวละคร (characters/, contact_sheet_characters_10.png)
│       └── uploads/                  # ภาพฉาก Prompt-to-Scene และไฟล์ PNG อัปโหลด (characters/, scenes/, props/)
├── input/
│   ├── products.json                 # ข้อมูลตัวอย่างสินค้า
│   └── real_clips/                   # ฟุตเทจคลิปจริงสำหรับต่อท้าย (ถ้าใช้)
├── temp_assets/                      # ไฟล์ระหว่างทางแยกตาม clip_id + ฐานข้อมูล pipeline.db
├── 01_pending/                       # คลิปที่เรนเดอร์เสร็จ รอคนตรวจ QC
├── 02_ready/                         # คลิปที่กดอนุมัติแล้ว พร้อมอัปโหลด
├── 03_uploaded/                      # คลิปที่อัปโหลดแล้ว
├── sessions/                         # Chrome Persistent Session ของแต่ละบัญชีโซเชียล
└── app/
    ├── main.py                       # FastAPI Backend & REST API Endpoints ทั้งหมด
    ├── core/
    │   ├── config.py                 # ตัวโหลด .env (Gemini / Cloudflare / HF) และ config.yaml
    │   └── db.py                     # จัดการฐานข้อมูล SQLite (jobs, accounts, upload_tasks)
    ├── cutout/                       # ระบบ Hybrid 2D Paper-Cutout & Editable Vector Blueprint Studio
    │   ├── scene_generator.py        # แปลง Prompt ไทย/อังกฤษ เป็นโครงสร้างฉาก 2D Vector Blueprint (JSON) ด้วย Gemini ฟรี ~3 วิ + เรนเดอร์พรีวิว PNG
    │   ├── library.py                # CRUD คลังตัวละคร (10 ตัวมาตรฐาน) และคลังฉาก 2D (5 ฉากแบบเก่า + 3 โลก Blueprint + ฉากที่สร้างเพิ่ม)
    │   ├── renderer.html             # เอนจิน Canvas 2D (5 ฉากแบบเก่า, ฉาก Blueprint, postMessage พรีวิวสด, shot_type 4 ระยะ, ตัวละคร 10 ชุด, ขอบขาว)
    │   ├── scenes_pack.js            # เอนจินวาดฉาก 2D Flat-Vector Blueprint (33 ชิ้นส่วนพร็อพ, 8 ขอบฟ้า, 9 พื้น, 6 วัตถุฟ้า, เอฟเฟกต์ขยับได้)
    │   ├── audio_envelope.py         # วิเคราะห์ความดังเสียงพูด MP3 รายเฟรมสำหรับขยับปาก (Lip-Sync)
    │   └── web_fetcher.py            # ดึงข้อความบทความ/ข่าวจาก URL ออนไลน์
    ├── adapters/
    │   ├── llm/                      # GeminiLLMAdapter (เขียนบท + scene_prompt สด + shot_type + effects), MockLLMAdapter
    │   ├── visual/                   # GeminiImagenAdapter, PollinationsVisualAdapter, MockVisualAdapter
    │   ├── voice/                    # EdgeTTSAdapter (Multi-speaker ภาษาไทย), MockVoiceAdapter
    │   └── motion/                   # Cutout2DMotionAdapter, KenBurnsMotionAdapter, GeminiOmniMotionAdapter
    ├── pipeline/
    │   ├── script_generator.py       # เรียก LLM สร้างและบันทึก script.json
    │   ├── asset_generator.py        # สร้างเสียง Multi-speaker + SRT และสร้าง/ดึงฉากหลัง Prompt-to-Scene รายฉาก
    │   ├── subtitle.py               # แปลง SRT เป็น ASS พร้อมตัดบรรทัดไทยแบบไม่ฉีกสระ/วรรณยุกต์ (16:9 และ 9:16)
    │   ├── composer.py               # ประกอบฉาก, ต่อฉาก xfade/acrossfade, มิกซ์ BGM, Anti-Ban
    │   └── orchestrator.py           # คุมลำดับการทำงานทั้ง Pipeline และ Partial Re-roll
    ├── uploaders/                    # Playwright Stealth Uploader (TikTok, YouTube, Facebook)
    └── ui/templates/
        └── index.html                # หน้า Web Control Dashboard (Tailwind CSS + Alpine.js)
```

---

## 3. ขั้นตอนการทำงาน (How It Works)

1. **เตรียมและแก้ไขฉาก 2D ล่วงหน้า (แท็บ Cutout Studio -> `POST /api/cutout/scenes/generate-from-prompt` และ `PUT /api/cutout/scenes/{id}`):**
   - ผู้ใช้พิมพ์ Prompt ภาษาไทยหรืออังกฤษ (เช่น ป่าลึกลับ, ดาวเคราะห์, ตลาดไทย, หมู่บ้านหิมะปราสาท) -> `scene_generator.py` ใช้ `gemini-3.5-flash-lite` ออกแบบโครงสร้างฉากเป็น **2D Flat-Vector Blueprint (JSON)** แยกชิ้น (สีท้องฟ้า, ดวงจันทร์/ดาวเสาร์, แนวภูเขา/เมือง, พื้นดิน, และชิ้นส่วนพร็อพ 2D เช่น ต้นสน, เต็นท์ลายทาง, แผงอาหาร, UFO, คริสตัล, กองไฟ, ป้ายข้อความ) ภายใน ~3 วินาที แล้วบันทึกเข้า `scenes.json` พร้อมเรนเดอร์ภาพพรีวิว PNG
   - ผู้ใช้สามารถกด **`แก้ไขฉาก`** บนฉากแบบเก่าหรือฉาก Blueprint ใดก็ได้ เพื่อเปิด **Visual 2D Scene Editor** เปลี่ยนสี แก้ข้อความป้าย เพิ่ม/ลบ/เลื่อนตำแหน่งพร็อพพร้อมดูพรีวิวสดผ่าน `postMessage` และกดบันทึกได้ทันที
2. **รับโจทย์และเลือกโหมดฉาก (Frontend -> `POST /api/jobs`):**
   - ผู้ใช้เลือกโหมด (`cutout_story`), สัดส่วน (`16:9` หรือ `9:16`), ตัวละครหลัก, หัวข้อเรื่อง/URL และเลือกวิธีสร้างฉาก:
     - `auto_prompt`: ให้ AI ออกแบบฉาก 2D Vector Blueprint ใหม่ที่ไม่ซ้ำกันให้ทุกฉากระหว่างทำคลิป (เร็ว ~3 วิ/ฉาก ฟรี ไม่มีลายน้ำ พร้อมตัวเลือกบันทึกเข้าคลังไว้แก้ไขต่อได้)
     - `library_only`: สลับใช้ฉาก 2D แบบเก่าและฉาก Blueprint ที่เตรียมไว้ในคลังทันที
3. **กำกับบท ฉาก และมุมกล้อง (LLM Director -> `GeminiLLMAdapter`):**
   - โมเดล `gemini-3.5-flash-lite` วาง JSON Storyboard แยกเป็นฉาก ระบุ `scene_prompt` หรือ `scene_id`, สลับระยะกล้องตัวละคร (`medium` / `wide` / `closeup` / `none`), สลับฝั่งซ้าย-ขวา, เอฟเฟกต์บรรยากาศ (`fog`, `fireflies`, `stars`, `rain`, `steam`, `spotlight`) และบทพูดหลายตัวละคร
4. **สังเคราะห์เสียงพากย์ ซับไตเติล และฉากหลัง (`asset_generator.py` + `subtitle.py`):**
   - สร้างเสียงพากย์ Multi-Speaker `.mp3` + `.srt` ก่อน (ช่วยเกลี่ยเวลาคูลดาวน์ให้ตัวสร้างภาพฟรี) แล้วโหลดฉากจากคลังหรือเจนฉากหลังสดจาก `scene_prompt`
   - แปลง `.srt` เป็น `.ass` พร้อมตัดบรรทัดภาษาไทยแบบไม่ฉีกสระ/วรรณยุกต์แยกจากพยัญชนะ
5. **เรนเดอร์แอนิเมชัน 2D Cutout รายเฟรม (`Cutout2DMotionAdapter` + `renderer.html`):**
   - วิเคราะห์ความดังเสียงพูดด้วย `audio_envelope.py` เพื่อขยับปากตัวละครตรงจังหวะ
   - วาดฉากหลังแบบ Parallax Overscan + ตัวละคร 2D ขอบสติกเกอร์ขาวในระยะกล้องที่กำหนด + เอฟเฟกต์บรรยากาศขยับได้ + การ์ดสรุปข้อมูลที่สลับฝั่งหลบตัวละครอัตโนมัติ ส่งเฟรมผ่าน Pipe เข้า FFmpeg รวมเสียงและซับไตเติล
6. **ประกอบคลิปเต็มและตรวจ QC (`composer.py` -> `01_pending/` -> `02_ready/`):**
   - ต่อทุกฉากด้วย `xfade` / `acrossfade` -> มิกซ์ BGM -> Anti-Ban -> บันทึกไปที่ `01_pending/{job_id}.mp4`
   - ในหน้า Scene Inspector สามารถแก้ Prompt ฉาก เปลี่ยนฉากในคลัง เปลี่ยนระยะกล้อง/ท่าทาง หรือบทพากย์แล้วกด Re-roll ซ่อมเฉพาะฉากได้ทันที เมื่อพอใจกดอนุมัติเพื่อย้ายไฟล์ไป `02_ready/`

---

## 4. ฐานข้อมูลและแหล่งเก็บข้อมูล

1. **SQLite Database:** `temp_assets/pipeline.db`
   - `jobs`: เก็บประวัติการสร้างวิดีโอ, สถานะ (`queued`, `processing`, `pending`, `approved`, `rejected`, `failed`), สคริปต์ JSON (`script_data`), พาธไฟล์พรีวิว และข้อความ Error
   - `characters` / `backgrounds`: ตาราง Asset Studio รุ่นเดิม (คงไว้เพื่อความเข้ากันได้ย้อนหลัง)
   - `social_accounts`: เก็บบัญชีโซเชียล (TikTok/YouTube/Facebook), Proxy และโฟลเดอร์ Session
   - `upload_tasks`: เก็บคิวและประวัติการอัปโหลดคลิป
2. **JSON Library (คลัง 2D Cutout แบบใช้ซ้ำได้):**
   - `assets/cutout_library/characters.json`: ข้อมูลตัวละคร 2D Rig 10 ตัวมาตรฐาน (ชาย 5 / หญิง 5) และตัวละครที่ผู้ใช้สร้างเพิ่ม (รองรับทั้ง Vector และ Hybrid PNG)
   - `assets/cutout_library/scenes.json`: ข้อมูลฉากที่สร้างจาก Prompt (`prompt`, `english_prompt`, `style_preset`, `aspect_ratio`, `provider`, `bg_png_path`, `default_effects`) หรือฉาก PNG อัปโหลดเอง
3. **Config & Secrets:**
   - `config.yaml`: ค่าคอนฟิกหลักของ Pipeline รวมถึงบล็อก `scene_gen` (`provider`, `style_preset`)
   - `.env`: เก็บ `GEMINI_API_KEY` และ Token เสริมสำหรับสร้างภาพความเร็วสูง (`CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`, `HF_API_TOKEN` — ไม่บังคับ)

---

## 5. เทคโนโลยี เครื่องมือ และวิธีการที่ใช้

- **Backend:** Python 3.14 (`.venv`), FastAPI, Uvicorn, Pydantic, SQLite3, HTTPX
- **AI / LLM & TTS:**
  - `google-genai` SDK (Interactions API) ใช้ `gemini-3.5-flash-lite` (รองรับ Free Tier พร้อม Fallback `gemini-3.1-flash-lite`, `gemma-4-26b-a4b-it`)
  - `edge-tts` เสียงพากย์ไทยฟรี (`th-TH-NiwatNeural`, `th-TH-PremwadeeNeural`) รองรับ Multi-Speaker
- **2D Animation & Video Rendering:**
  - HTML5 Canvas 2D Engine (`renderer.html`) พร้อมเทคนิค Paper-Cutout White Sticker Outline, Paper Grain Texture, Parallax Scroll และ Audio-Amplitude Lip-Sync
  - Playwright (Chrome / Edge Headless) ส่งเฟรมภาพผ่าน Pipe เข้า FFmpeg (`bin/ffmpeg.exe`) เข้ารหัส H.264 + AAC + ASS Subtitles
- **Frontend:** HTML5 + Tailwind CSS + Alpine.js + FontAwesome (ไม่มีการใช้อีโมจิ)

---

## 6. ระบบอื่นที่เชื่อมต่อกัน (Integrations)

- **Google Gemini API (`https://generativelanguage.googleapis.com/v1/interactions`):** ใช้เขียนบท กำกับ JSON Storyboard และแปล/ขยาย Prompt ฉากภาษาไทยเป็นอังกฤษ (กำหนด Key ใน `.env`)
- **Multi-Provider Prompt-to-Scene Image APIs (`app/cutout/scene_generator.py`):**
  - **Pollinations FLUX (`https://image.pollinations.ai`):** ค่าเริ่มต้นฟรี ไม่ต้องสมัคร Key (ระบบจัดการคูลดาวน์และครอปขอบล่างตัดลายน้ำให้อัตโนมัติ)
  - **Cloudflare Workers AI (`@cf/black-forest-labs/flux-1-schnell`) / Hugging Face Inference (`FLUX.1-schnell`):** ตัวเลือกเสริมฟรีความเร็วสูง (2-4 วินาที/ภาพ) กรอก Token ได้ในหน้าตั้งค่า Dashboard
  - **Gemini Nano Banana (`gemini-nano-banana-2.1`):** ตัวเลือกสำหรับผู้ใช้ Paid Tier
- **Microsoft Edge Neural TTS (Online):** ใช้สังเคราะห์เสียงพากย์ภาษาไทยและคำนวณ Timestamp ซับไตเติล
- **Web Article URLs (HTTP GET):** ดึงข้อความอ้างอิงจากหน้าเว็บ/ข่าวที่ผู้ใช้ระบุผ่าน `app/cutout/web_fetcher.py`
- **Google Chrome / Microsoft Edge บนเครื่อง Windows:** ถูกเรียกใช้ผ่าน Playwright สำหรับเรนเดอร์เฟรม Canvas 2D และรัน Stealth Uploader

---

## 7. ประวัติการแก้ไข (Changelog)

- **2026-12-28:**
  - เปลี่ยนระบบฉากจากภาพ AI สมจริง (Pollinations) กลับมาเป็น **ฉาก 2D Flat-Vector Paper-Cutout สไตล์แบบเก่า** ที่สีและลายเส้นเข้ากับตัวละคร 100% และแก้ไขทุกชิ้นส่วนได้ง่าย
  - คืน **5 ฉากมาตรฐานรายละเอียดสูงแบบเก่า** (`ถนนตึกแถวไทยกลางคืน`, `ห้องครัวไทย + หม้อควัน`, `ทะเลพายุ + เรือโคลง`, `เวทีประลอง + แถบพลัง HUD`, `สตูดิโอเล่าเรื่อง + จอข้อมูล`) พร้อมสร้าง **3 ฉาก 2D Vector Blueprint แบบแก้ไขได้** (`ป่าลึกลับยามค่ำคืน`, `ตลาดนัดสตรีทฟู้ดไทย`, `ดาวเคราะห์ต่างดาวในอวกาศ`) รวม 8 ฉากเริ่มต้น
  - สร้างเอนจิน **Modular Editable 2D Vector Blueprint** ใน `scenes_pack.js` รองรับพร็อพ 2D ลายเส้นคม 33 แบบ, ขอบฟ้า 8 แบบ, พื้น 9 แบบ, วัตถุท้องฟ้า 6 แบบ และแอนิเมชันรายชิ้น (`sway`, `bob`, `pulse`, `drift`, `spin`)
  - ปรับ `scene_generator.py` และ `POST /api/cutout/scenes/generate-from-prompt` ให้ใช้ `gemini-3.5-flash-lite` แปลง Prompt ไทย/อังกฤษ เป็นโครงสร้างฉาก 2D Blueprint JSON ที่แก้ไขได้ภายใน ~3 วินาที (ฟรี ไม่มีลายน้ำ ไม่ติดคูลดาวน์ 45 วิ)
  - เพิ่ม **Visual 2D Scene Editor** ในหน้า Dashboard (`index.html`) และ `PUT /api/cutout/scenes/{id}` + `postMessage` ใน `renderer.html` ให้แก้สีท้องฟ้า/พื้น ป้ายข้อความ และเพิ่ม/ลบ/เลื่อนตำแหน่ง/ปรับขนาดพร็อพได้แบบเรียลไทม์ 60fps
  - เพิ่มระบบ **ลบคลิปที่ไม่ผ่าน/ล้มเหลว** (`DELETE /api/jobs/{job_id}` และ `POST /api/jobs/cleanup-failed`) พร้อมปุ่มถังขยะรายรายการ, ปุ่ม `ลบไม่ผ่าน (N)` แบบล้างทั้งหมดในคลิกเดียว, และแสดงกล่องข้อความ Error ชัดเจนบนหน้า QC Inspector
  - เพิ่มเอกสารอ้างอิง `AI_TOOLS_AND_APIS.md` รวบรวมเครื่องมือทำคลิป AI ที่มี API, เครื่องมือออกแบบ 2D (Recraft SVG, Rive, Spine, Live2D, Figma) และ 3D (Tripo3D, Meshy, Rodin, Spline, Blender) สำหรับต่อยอดในอนาคต
  - เตรียมโปรเจกต์ขึ้น GitHub (`FORDZAZA998/automated-system-ai`): เพิ่ม Auto-FFmpeg fallback (`imageio-ffmpeg` + `ffmpeg -i` duration fallback) ใน `composer.py`, อัปเดต `requirements.txt` (เพิ่ม `playwright` และ `imageio-ffmpeg`), สร้าง `install.bat`, `LICENSE` (MIT), ปรับ `.gitignore` กัน Key/ไฟล์ใหญ่ 625 MB, และยกเครื่อง `README.md` พร้อมภาพตัวอย่างใน `docs/`
  - ปรับจูนการวางเฟรมแนวตั้ง **9:16 (`1080x1920`)** ใน `renderer.html` และ `cutout_2d_adapter.py` (จัดตัวละครเดี่ยวและเรือ `ทะเลทอง` ให้อยู่กลางจอ หลบการ์ดข้อมูลด้านบนและซับไตเติลด้านล่าง) และแก้ `subtitle.py` ไม่ให้ตัดคำบรรทัดที่ 4 ทิ้งบนจอแนวตั้ง
  - แก้การลบคลิปให้ปลอดภัยจากอาการไฟล์ถูกล็อกขณะเล่น `<video>` บน Windows (`_safe_unlink` + ลบแถว SQLite ก่อน + ปลด `selectedJob` ก่อนยิง `DELETE` + แจ้งเตือน Error หากเซิร์ฟเวอร์ยังไม่รีสตาร์ต)

- **2026-12-27:**
  - ถอดฉากเรขาคณิตแบบเดิม 20 ฉากที่ดูซ้ำกันออกทั้งหมด (คงไว้เฉพาะ 10 ตัวละครมาตรฐาน ชาย 5 / หญิง 5 และตัวละครที่ผู้ใช้สร้างเอง)
  - สร้างระบบ **Multi-Provider Prompt-to-Scene** (`app/cutout/scene_generator.py` + `POST /api/cutout/scenes/generate-from-prompt`) รองรับทั้งการ **สร้างฉากจาก Prompt เก็บเข้าคลังก่อนทำคลิป** และ **ให้ AI คิด Prompt สร้างฉากสดระหว่างทำคลิปอัตโนมัติ** พร้อมแปล Prompt ไทยเป็นอังกฤษด้วย `gemini-3.5-flash-lite`, ตัดลายน้ำขอบล่าง และปรับสัดส่วน 16:9 / 9:16 อัตโนมัติ
  - อัปเกรด `renderer.html` และ `scenes_pack.js` เพิ่มมุมกล้องตัวละคร 4 ระยะ (`medium`, `wide`, `closeup`, `none`), การเลื่อน Parallax บนภาพฉากวาด, เอฟเฟกต์บรรยากาศขยับได้ (`fog`, `fireflies`, `sparkles`, `stars` แบบกระจายธรรมชาติพร้อมดาวตก, `rain`, `steam`, `snow`, `spotlight`), และปรับกล่อง Info Card ให้พอดีเนื้อหาพร้อมสลับฝั่งหลบตัวละครอัตโนมัติ
  - ปรับปรุง `subtitle.py` เพิ่มฟังก์ชัน `_slice_thai_safe` ป้องกันการตัดบรรทัดฉีกสระ/วรรณยุกต์ไทยแยกจากพยัญชนะ
  - อัปเดตหน้าเว็บ Dashboard (`index.html`) เพิ่ม Prompt-to-Scene Builder พร้อมปุ่มตัวอย่างกดใส่ทันที, ตัวเลือกโหมดสร้างฉาก (`auto_prompt` / `library_only`) ในหน้าสร้างวิดีโอใหม่, ช่องแก้ `scene_prompt` + `shot_type` ใน Scene Inspector, และช่องใส่ Token เสริม Cloudflare / Hugging Face ในหน้าตั้งค่า
  - ทดสอบสร้างฉาก 3 โลกจริง (ป่าลึกลับ, ตลาดไทย, ดาวเคราะห์ต่างดาว) และเรนเดอร์คลิป 16:9 เต็ม 1 คลิปผ่านครบทุกขั้นตอน (`01_pending/clip_20261227_010809_prompt3.mp4`)

- **2026-12-26:**
  - สร้างเอนจิน **Hybrid 2D Paper-Cutout Story Studio** (`app/cutout/library.py`, `renderer.html`, `audio_envelope.py`, `web_fetcher.py`, `cutout_2d_adapter.py`) ประกอบฉาก 2D หลายเลเยอร์ขยับได้ (ถนนตึกแถวกลางคืน, ห้องครัวไทย, ทะเลพายุเรือโคลง, เวทีประลอง, สตูดิโอจอข้อมูล) พร้อมตัวละครขอบสติกเกอร์ขาวขยับปากตามเสียงพูดจริง และรองรับอัปโหลด PNG เสริม
  - เพิ่มการรองรับสัดส่วน **16:9 (1920x1080)** และ **9:16 (1080x1920)** ตลอดทั้ง Pipeline (`composer.py`, `subtitle.py`, `orchestrator.py`, `index.html`)
  - อัปเกรด LLM Adapter เป็น `gemini-3.5-flash-lite` เพื่อใช้งานได้เสถียรบน Free Tier และแก้ปัญหา Timeout / 429 ค้าง รวมถึงแก้ Pollinations Adapter ไม่ให้ส่ง Gemini Key ปะปนและรองรับคูลดาวน์ 46 วินาที
  - ปรับปรุง `subtitle.py` ให้ตัดบรรทัดภาษาไทยอัตโนมัติไม่ล้นขอบจอทั้ง 16:9 และ 9:16
  - ยกเครื่องหน้า Dashboard (`index.html`) เพิ่มแท็บคลังตัวละคร & ฉาก 2D พร้อมพรีวิวขยับได้สด และรองรับการดึงข้อมูลจากลิงก์เว็บมาเล่าเรื่อง
  - เพิ่มแพ็ก **20 ฉากขยับได้เฉพาะทาง (4 หมวดงาน)** ใน `scenes_pack.js` และ **10 ตัวละครเอกลักษณ์ไม่ซ้ำ (ชาย 5 หญิง 5)** พร้อมคำสั่งออโต้รัน `auto_generate_pack.bat` / `scripts/auto_build_cutout_pack.py` และปุ่มรันออโต้บนหน้า Cutout Studio ที่เรนเดอร์พรีวิว PNG ครบทั้ง 30 ชิ้น + Contact Sheet ใน ~5 วินาที พร้อมตัวกรองหมวด/เพศและ Modal พรีวิวขยับสด
  - สร้างไฟล์ `PROJECT_GUIDE.md` ประจำโปรเจกต์
