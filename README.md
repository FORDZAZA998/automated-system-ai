# Automated System AI — 2D Cutout Story Studio & Video Automation Pipeline

ระบบสร้างวิดีโอเล่าเรื่องการ์ตูน **2D Paper-Cutout** แบบอัตโนมัติ (Human-in-the-Loop) ที่ใช้งานได้ฟรีบน **Gemini Free Tier + Edge-TTS** รองรับทั้ง **16:9 แนวนอน (YouTube)** และ **9:16 แนวตั้ง (TikTok / Shorts / Reels)**

ออกแบบด้วยสถาปัตยกรรม **Modular Adapter Pattern** พร้อมคลังตัวละคร 10 ตัว (ชาย 5 / หญิง 5), คลังฉาก 2D Flat-Vector แบบแก้ไขได้ทุกชิ้นส่วน, ระบบ **Prompt-to-2D-Vector** (สร้างฉากใหม่จากข้อความใน ~3 วินาที ฟรี ไม่มีลายน้ำ) และตัวแก้ไขฉากแบบเรียลไทม์ (**Visual 2D Scene Editor**)

---

## ตัวอย่างฉาก 2D และตัวละครมาตรฐานในระบบ

### คลังฉาก 2D Flat-Vector เริ่มต้น 8 ฉาก (5 ฉากแบบคลาสสิก + 3 โลก 2D Blueprint แก้ไขได้)
![Starter 2D Vector Scenes](docs/scenes_preview.png)

### คลังตัวละคร 2D Cutout 10 ตัวละคร (ชาย 5 / หญิง 5) ขยับปากตามเสียงพูดจริง
![Starter 10 Characters](docs/characters_preview.png)

---

## ความสามารถหลัก (Key Features)

1. **2D Flat-Vector Cutout Engine (ฟรี ไม่ติดลายน้ำ):**
   - ตัวละคร 2D ขอบสติกเกอร์ขาว ขยับปากตรงตามคลื่นเสียงพูดจริง (Audio-Amplitude Lip-Sync), กระพริบตา, เดิน, ชี้ข้อมูล และสลับระยะกล้องได้ 4 ระดับ (`medium`, `wide`, `closeup`, `none`)
   - รองรับโหมด **Hybrid PNG** อัปโหลดรูปตัวละครหรือฉากหลัง PNG เพิ่มเติมได้
2. **Prompt-to-2D-Vector Blueprint & Visual Scene Editor:**
   - พิมพ์คำบรรยายฉากภาษาไทยหรืออังกฤษ (เช่น ป่าลึกลับ, ตลาดนัดไทย, ดาวเคราะห์ต่างดาว, หมู่บ้านหิมะปราสาท) ให้ Gemini ออกแบบเป็นโครงสร้างฉาก 2D แยกชิ้นจากคลังพร็อพ 33 แบบภายใน ~3 วินาที
   - กด `แก้ไขฉาก` เพื่อปรับสีท้องฟ้า/พื้น แก้ข้อความป้ายร้าน/เรือ/ป้ายบอกทาง และเพิ่ม/ลบ/ย้ายตำแหน่ง/ย่อขยายพร็อพพร้อมพรีวิวสด 60fps
3. **เล่าเรื่องจากข้อมูลออนไลน์ + เสียงพากย์ Multi-Speaker ไทยฟรี:**
   - ป้อนหัวข้อ วางข้อความ หรือวาง URL ข่าว/บทความเพื่อให้ระบบดึงเนื้อหามาสร้างบทและขึ้นการ์ดสรุปข้อมูลอัตโนมัติ
   - สังเคราะห์เสียงพากย์หลายตัวละครผ่าน **Edge-TTS ฟรี** พร้อมซับไตเติลภาษาไทยตัดบรรทัดแบบไม่ฉีกสระ/วรรณยุกต์
4. **Human QC, Partial Re-roll & ลบคลิปไม่ผ่าน:**
   - ตรวจพรีวิวคลิปบน Dashboard, แก้บท/ฉาก/ท่าทางแล้วสั่งเรนเดอร์ซ่อมเฉพาะฉากได้โดยไม่ต้องทำใหม่ทั้งคลิป
   - ปุ่มอนุมัติไป `02_ready/`, ปุ่มลบรายรายการ และปุ่มล้างคลิปที่ล้มเหลวทั้งหมดในคลิกเดียว

---

## วิธีติดตั้งและใช้งาน (Quick Start)

### สิ่งที่ต้องมีในเครื่อง
- **Python 3.10 ขึ้นไป** (ตอนติดตั้งบน Windows ให้ติ๊ก `Add Python to PATH`)
- **Google Chrome** หรือ **Microsoft Edge** (สำหรับเอนจินเรนเดอร์ 2D Canvas)
- **Gemini API Key ฟรี** จาก [Google AI Studio](https://aistudio.google.com/apikey)

### สำหรับ Windows (ติดตั้งแบบคลิกเดียว)
```bash
git clone https://github.com/FORDZAZA998/automated-system-ai.git
cd automated-system-ai
```
1. ดับเบิลคลิกไฟล์ **`install.bat`** (ระบบจะสร้าง `.venv`, ลงไลบรารีทั้งหมดรวม Playwright และ Auto-FFmpeg, สร้าง `.env` และเตรียมคลัง 10 ตัวละคร + 8 ฉากเริ่มต้นให้อัตโนมัติ)
2. ดับเบิลคลิกไฟล์ **`start.bat`** แล้วเปิดหน้าเว็บที่ `http://127.0.0.1:8000`
3. กดปุ่ม **`ตั้งค่า`** มุมขวาบน -> วาง `GEMINI_API_KEY` -> กด **`ทดสอบ Key`** และ **`บันทึกการตั้งค่า`**
4. กด **`สร้างวิดีโอใหม่`** เพื่อสร้างคลิปแรกได้ทันที

### สำหรับ macOS / Linux
```bash
git clone https://github.com/FORDZAZA998/automated-system-ai.git
cd automated-system-ai
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env
python scripts/auto_build_cutout_pack.py
python run.py
```
จากนั้นเปิดเบราว์เซอร์ไปที่ `http://127.0.0.1:8000`

---

## โครงสร้างโปรเจกต์ (Project Structure)

```text
automated-system-ai/
├── install.bat                   # ตัวติดตั้งอัตโนมัติสำหรับ Windows
├── start.bat                     # สคริปต์เปิดเซิร์ฟเวอร์และ Dashboard
├── run.py                        # จุดเริ่มต้นรัน FastAPI / Uvicorn
├── config.yaml                   # ค่าตั้งต้นระบบ (โมเดล, สัดส่วน, ซับไตเติล, BGM)
├── .env.example                  # ตัวอย่างไฟล์เก็บ GEMINI_API_KEY
├── requirements.txt              # รายการ Python packages (รวม Playwright & Auto-FFmpeg)
├── PROJECT_GUIDE.md              # คู่มือสถาปัตยกรรมระบบฉบับเต็ม (ภาษาไทย)
├── AI_TOOLS_AND_APIS.md          # คู่มือเครื่องมือ AI ทำคลิป, 2D และ 3D สำหรับต่อยอด
├── assets/audio/                 # ไฟล์เสียง BGM และ SFX
├── scripts/
│   └── auto_build_cutout_pack.py # สคริปต์สร้างคลังมาตรฐานและเรนเดอร์พรีวิว PNG
└── app/
    ├── main.py                   # FastAPI REST API Endpoints
    ├── core/                     # Config loader และ SQLite Job Database
    ├── cutout/                   # 2D Cutout Engine (renderer.html, scenes_pack.js, scene_generator.py, library.py)
    ├── adapters/                 # Modular Adapters (LLM, Voice, Visual, Motion)
    ├── pipeline/                 # Script, Asset, Subtitle, FFmpeg Composer, Orchestrator
    ├── uploaders/                # Playwright Stealth Uploader (YouTube / TikTok / Facebook)
    └── ui/templates/index.html   # Web Dashboard + Visual 2D Scene Editor
```

---

## เอกสารเพิ่มเติม
- คู่มืออธิบายการทำงานทุกไฟล์อย่างละเอียด: [PROJECT_GUIDE.md](PROJECT_GUIDE.md)
- แหล่งรวม API ทำคลิป AI และเครื่องมือออกแบบ 2D/3D สำหรับต่อยอด: [AI_TOOLS_AND_APIS.md](AI_TOOLS_AND_APIS.md)

## License
เผยแพร่ภายใต้สัญญาอนุญาต [MIT License](LICENSE)
