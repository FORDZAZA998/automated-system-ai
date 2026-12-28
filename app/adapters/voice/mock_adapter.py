import subprocess
import shutil
from pathlib import Path
from typing import Dict, Any, Optional
from app.adapters.base import BaseVoiceAdapter

class MockVoiceAdapter(BaseVoiceAdapter):
    async def generate_speech(self, text: str, output_audio_path: Path, output_srt_path: Optional[Path] = None) -> Dict[str, Any]:
        output_audio_path.parent.mkdir(parents=True, exist_ok=True)
        duration_sec = max(3.0, len(text) / 10.0)
        
        # Generate valid silent MP3/AAC via FFmpeg if available, or write valid WAV header
        from app.pipeline.composer import find_ffmpeg
        try:
            ffmpeg_bin = find_ffmpeg()
            cmd = [
                ffmpeg_bin, "-y",
                "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=mono",
                "-t", f"{duration_sec:.2f}",
                "-q:a", "9", "-acodec", "libmp3lame",
                str(output_audio_path)
            ]
            subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        except Exception:
            # Fallback: create tiny valid mono wav file
            import wave
            with wave.open(str(output_audio_path.with_suffix(".wav")), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(44100)
                wf.writeframes(b"\x00\x00" * int(44100 * duration_sec))
            shutil.move(output_audio_path.with_suffix(".wav"), output_audio_path)
            
        if output_srt_path:
            output_srt_path.parent.mkdir(parents=True, exist_ok=True)
            output_srt_path.write_text(f"1\n00:00:00,000 --> 00:00:{int(duration_sec):02d},000\n{text}\n", encoding="utf-8")
            
        return {
            "audio_path": output_audio_path,
            "duration_sec": duration_sec,
            "srt_path": output_srt_path
        }
