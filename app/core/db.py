import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
from app.core.config import settings

def get_db_path() -> Path:
    db_file = settings.path("db_path")
    db_file.parent.mkdir(parents=True, exist_ok=True)
    return db_file

def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    with conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                product_id TEXT NOT NULL,
                product_name TEXT NOT NULL,
                status TEXT NOT NULL, -- queued | processing | pending | approved | rejected | posted
                target_platform TEXT DEFAULT 'all',
                real_clip_filename TEXT,
                character_id TEXT,
                background_id TEXT,
                script_data TEXT, -- JSON string of 3-4 scenes
                preview_video_path TEXT,
                error_message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # Backward compatibility for jobs table
        try:
            conn.execute("ALTER TABLE jobs ADD COLUMN character_id TEXT")
        except sqlite3.OperationalError:
            pass
        try:
            conn.execute("ALTER TABLE jobs ADD COLUMN background_id TEXT")
        except sqlite3.OperationalError:
            pass

        # Characters Table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS characters (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                gender TEXT DEFAULT 'female',
                style_prompt TEXT NOT NULL,
                voice_name TEXT DEFAULT 'th-TH-PremwadeeNeural',
                avatar_path TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Backgrounds Table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS backgrounds (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                setting_prompt TEXT NOT NULL,
                lighting_style TEXT DEFAULT 'warm natural',
                preview_path TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Social Accounts Table (Layer 5)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS social_accounts (
                id TEXT PRIMARY KEY,
                platform TEXT NOT NULL, -- tiktok | youtube | facebook
                name TEXT NOT NULL,
                proxy TEXT,
                user_data_dir TEXT NOT NULL,
                status TEXT DEFAULT 'ready', -- ready | need_login | error
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Upload Tasks Table (Layer 5)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS upload_tasks (
                id TEXT PRIMARY KEY,
                job_id TEXT,
                account_id TEXT NOT NULL,
                platform TEXT NOT NULL,
                video_path TEXT NOT NULL,
                caption TEXT,
                status TEXT DEFAULT 'queued', -- queued | uploading | success | failed
                error_message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP
            )
        """)

        # Seed starter characters & backgrounds if table empty
        cur = conn.execute("SELECT COUNT(*) FROM characters")
        if cur.fetchone()[0] == 0:
            seed_now = datetime.utcnow().isoformat()
            conn.execute("""
                INSERT INTO characters (id, name, gender, style_prompt, voice_name, created_at)
                VALUES 
                ('char_mini', 'น้องมินิ (สายรีวิวของกิน/ของใช้)', 'female', 
                 '24-year-old friendly Thai female lifestyle creator, shoulder-length soft brown hair, cheerful warm smile, wearing cozy oversized cream knit sweater, clean natural aesthetic look', 
                 'th-TH-NiwatNeural', ?),
                ('char_top', 'พี่ท็อป (สายแก็ดเจ็ต/ไอที)', 'male', 
                 '28-year-old smart modern Thai male tech creator, neat modern haircut, thin stylish glasses, wearing minimalist dark charcoal grey polo shirt, professional and trustworthy look', 
                 'th-TH-NiwatNeural', ?)
            """, (seed_now, seed_now))

        cur_bg = conn.execute("SELECT COUNT(*) FROM backgrounds")
        if cur_bg.fetchone()[0] == 0:
            seed_now = datetime.utcnow().isoformat()
            conn.execute("""
                INSERT INTO backgrounds (id, name, setting_prompt, lighting_style, created_at)
                VALUES 
                ('bg_studio', 'สตูดิโอมินิมอลอบอุ่น (Minimal Studio)', 
                 'modern minimalist indoor creator studio, light natural oak wooden table, soft warm daylight from large window, subtle indoor green plants, clean uncluttered aesthetic, 8k resolution', 
                 'Warm Daylight', ?),
                ('bg_cozy_desk', 'โต๊ะทำงานโมเดิร์นคลีน (Modern Desk Setup)', 
                 'contemporary clean workstation, matte black and natural wood desk, soft ambient warm rim lighting, neat modern shelf in soft blur background, premium aesthetic interior', 
                 'Warm Accent & Soft Rim', ?)
            """, (seed_now, seed_now))

    conn.close()

# Jobs DB operations
def create_job(
    job_id: str,
    product_id: str,
    product_name: str,
    real_clip_filename: Optional[str] = None,
    target_platform: str = "all",
    character_id: Optional[str] = None,
    background_id: Optional[str] = None
) -> Dict[str, Any]:
    now = datetime.utcnow().isoformat()
    conn = get_connection()
    with conn:
        conn.execute("""
            INSERT OR REPLACE INTO jobs (id, product_id, product_name, status, target_platform, real_clip_filename, character_id, background_id, created_at, updated_at)
            VALUES (?, ?, ?, 'queued', ?, ?, ?, ?, ?, ?)
        """, (job_id, product_id, product_name, target_platform, real_clip_filename, character_id, background_id, now, now))
    conn.close()
    return get_job(job_id)

def get_job(job_id: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    if d.get("script_data"):
        try:
            d["script_data"] = json.loads(d["script_data"])
        except Exception:
            pass
    return d

def list_jobs(status: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
    conn = get_connection()
    if status:
        cursor = conn.execute("SELECT * FROM jobs WHERE status = ? ORDER BY created_at DESC LIMIT ?", (status, limit))
    else:
        cursor = conn.execute("SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    conn.close()
    result = []
    for r in rows:
        d = dict(r)
        if d.get("script_data"):
            try:
                d["script_data"] = json.loads(d["script_data"])
            except Exception:
                pass
        result.append(d)
    return result

def update_job_status(job_id: str, status: str, preview_path: Optional[str] = None, error: Optional[str] = None):
    now = datetime.utcnow().isoformat()
    conn = get_connection()
    with conn:
        if preview_path is not None and error is not None:
            conn.execute("UPDATE jobs SET status = ?, preview_video_path = ?, error_message = ?, updated_at = ? WHERE id = ?",
                         (status, preview_path, error, now, job_id))
        elif preview_path is not None:
            conn.execute("UPDATE jobs SET status = ?, preview_video_path = ?, updated_at = ? WHERE id = ?",
                         (status, preview_path, now, job_id))
        elif error is not None:
            conn.execute("UPDATE jobs SET status = ?, error_message = ?, updated_at = ? WHERE id = ?",
                         (status, error, now, job_id))
        else:
            conn.execute("UPDATE jobs SET status = ?, updated_at = ? WHERE id = ?",
                         (status, now, job_id))
    conn.close()

def update_job_script(job_id: str, script_data: Dict[str, Any]):
    now = datetime.utcnow().isoformat()
    script_str = json.dumps(script_data, ensure_ascii=False)
    conn = get_connection()
    with conn:
        conn.execute("UPDATE jobs SET script_data = ?, updated_at = ? WHERE id = ?",
                     (script_str, now, job_id))
    conn.close()

def delete_job(job_id: str):
    conn = get_connection()
    with conn:
        conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
    conn.close()

# Characters CRUD
def create_character(char_id: str, name: str, gender: str, style_prompt: str, voice_name: str, avatar_path: Optional[str] = None) -> Dict[str, Any]:
    now = datetime.utcnow().isoformat()
    conn = get_connection()
    with conn:
        conn.execute("""
            INSERT OR REPLACE INTO characters (id, name, gender, style_prompt, voice_name, avatar_path, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (char_id, name, gender, style_prompt, voice_name, avatar_path, now))
    conn.close()
    return get_character(char_id)

def get_character(char_id: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.execute("SELECT * FROM characters WHERE id = ?", (char_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def list_characters() -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.execute("SELECT * FROM characters ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def delete_character(char_id: str):
    conn = get_connection()
    with conn:
        conn.execute("DELETE FROM characters WHERE id = ?", (char_id,))
    conn.close()

# Backgrounds CRUD
def create_background(bg_id: str, name: str, setting_prompt: str, lighting_style: str, preview_path: Optional[str] = None) -> Dict[str, Any]:
    now = datetime.utcnow().isoformat()
    conn = get_connection()
    with conn:
        conn.execute("""
            INSERT OR REPLACE INTO backgrounds (id, name, setting_prompt, lighting_style, preview_path, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (bg_id, name, setting_prompt, lighting_style, preview_path, now))
    conn.close()
    return get_background(bg_id)

def get_background(bg_id: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.execute("SELECT * FROM backgrounds WHERE id = ?", (bg_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def list_backgrounds() -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.execute("SELECT * FROM backgrounds ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def delete_background(bg_id: str):
    conn = get_connection()
    with conn:
        conn.execute("DELETE FROM backgrounds WHERE id = ?", (bg_id,))
    conn.close()

# Social Accounts CRUD (Layer 5)
def create_social_account(acc_id: str, platform: str, name: str, proxy: Optional[str] = None, user_data_dir: Optional[str] = None) -> Dict[str, Any]:
    if not user_data_dir:
        user_data_dir = f"sessions/{acc_id}"
    now = datetime.utcnow().isoformat()
    conn = get_connection()
    with conn:
        conn.execute("""
            INSERT OR REPLACE INTO social_accounts (id, platform, name, proxy, user_data_dir, status, created_at)
            VALUES (?, ?, ?, ?, ?, 'ready', ?)
        """, (acc_id, platform, name, proxy, user_data_dir, now))
    conn.close()
    return get_social_account(acc_id)

def get_social_account(acc_id: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.execute("SELECT * FROM social_accounts WHERE id = ?", (acc_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def list_social_accounts(platform: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = get_connection()
    if platform:
        cursor = conn.execute("SELECT * FROM social_accounts WHERE platform = ? ORDER BY created_at DESC", (platform,))
    else:
        cursor = conn.execute("SELECT * FROM social_accounts ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def update_social_account_status(acc_id: str, status: str):
    conn = get_connection()
    with conn:
        conn.execute("UPDATE social_accounts SET status = ? WHERE id = ?", (status, acc_id))
    conn.close()

def delete_social_account(acc_id: str):
    conn = get_connection()
    with conn:
        conn.execute("DELETE FROM social_accounts WHERE id = ?", (acc_id,))
    conn.close()

# Upload Tasks CRUD (Layer 5)
def create_upload_task(task_id: str, job_id: Optional[str], account_id: str, platform: str, video_path: str, caption: str) -> Dict[str, Any]:
    now = datetime.utcnow().isoformat()
    conn = get_connection()
    with conn:
        conn.execute("""
            INSERT INTO upload_tasks (id, job_id, account_id, platform, video_path, caption, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 'queued', ?)
        """, (task_id, job_id, account_id, platform, video_path, caption, now))
    conn.close()
    return get_upload_task(task_id)

def get_upload_task(task_id: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.execute("SELECT * FROM upload_tasks WHERE id = ?", (task_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def update_upload_task_status(task_id: str, status: str, error_message: Optional[str] = None):
    now = datetime.utcnow().isoformat()
    conn = get_connection()
    with conn:
        conn.execute("""
            UPDATE upload_tasks 
            SET status = ?, error_message = ?, completed_at = ?
            WHERE id = ?
        """, (status, error_message, now if status in ('success', 'failed') else None, task_id))
    conn.close()

def list_upload_tasks(limit: int = 50) -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.execute("""
        SELECT u.*, a.name as account_name 
        FROM upload_tasks u
        LEFT JOIN social_accounts a ON u.account_id = a.id
        ORDER BY u.created_at DESC LIMIT ?
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]
