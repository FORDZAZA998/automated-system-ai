import sys
import uvicorn
from app.core.config import settings
from app.core.db import init_db
from app.pipeline.composer import find_ffmpeg

def main():
    print("=" * 60)
    print("  Modular AI Video Automation Pipeline (Human-in-the-Loop)")
    print("=" * 60)
    
    init_db()
    print(" SQLite Database initialized.")
    
    try:
        ffmpeg_path = find_ffmpeg()
        print(f" FFmpeg ready: {ffmpeg_path}")
    except Exception as e:
        print(f"⚠️ Warning: {e}")
        
    host = settings.get("server.host", "127.0.0.1")
    port = settings.get("server.port", 8000)
    
    print(f"\n🚀 Starting Web Dashboard at: http://{host}:{port}")
    print("=" * 60)
    
    uvicorn.run("app.main:app", host=host, port=port, reload=False)

if __name__ == "__main__":
    main()
