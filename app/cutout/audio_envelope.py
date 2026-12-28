import array
import logging
import math
import subprocess
from pathlib import Path
from typing import List

from app.pipeline.composer import find_ffmpeg

logger = logging.getLogger(__name__)


def compute_audio_envelope(audio_path: Path, fps: int = 30) -> List[float]:
    """
    Decode audio file to 8kHz mono 16-bit PCM via FFmpeg and compute a smooth
    normalized amplitude envelope [0.0..1.0] per video frame for accurate 2D lip-sync.
    """
    if not audio_path or not audio_path.exists():
        return [0.0]

    ffmpeg_bin = find_ffmpeg()
    sample_rate = 8000
    cmd = [
        ffmpeg_bin,
        "-v", "error",
        "-i", str(audio_path),
        "-ac", "1",
        "-ar", str(sample_rate),
        "-f", "s16le",
        "pipe:1",
    ]
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        raw = proc.stdout
        if not raw:
            return [0.0]

        samples = array.array("h")
        samples.frombytes(raw[: len(raw) - (len(raw) % 2)])
        if not samples:
            return [0.0]

        samples_per_frame = max(1, int(round(sample_rate / float(fps))))
        rms_values: List[float] = []
        total_samples = len(samples)

        for start in range(0, total_samples, samples_per_frame):
            chunk = samples[start : start + samples_per_frame]
            if not chunk:
                break
            sq_sum = 0.0
            for s in chunk:
                sq_sum += float(s) * float(s)
            rms = math.sqrt(sq_sum / len(chunk))
            rms_values.append(rms)

        if not rms_values:
            return [0.0]

        # Normalize using 95th percentile so loud peaks don't crush normal speech
        sorted_rms = sorted(rms_values)
        ref_idx = min(len(sorted_rms) - 1, int(len(sorted_rms) * 0.95))
        ref_peak = max(400.0, sorted_rms[ref_idx])

        env: List[float] = []
        prev = 0.0
        for r in rms_values:
            norm = min(1.0, max(0.0, (r - 180.0) / ref_peak))
            # Gentle temporal smoothing to avoid harsh mouth flicker
            smoothed = prev * 0.35 + norm * 0.65
            env.append(round(smoothed, 3))
            prev = smoothed
        return env
    except Exception as e:
        logger.warning(f"Audio envelope calculation failed for {audio_path.name}: {e}")
        return [0.0]
