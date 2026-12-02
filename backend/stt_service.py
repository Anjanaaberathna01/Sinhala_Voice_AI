import threading
from pathlib import Path

from faster_whisper import WhisperModel

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "models" / "sinhala-whisper-ct2"

# Load the fine-tuned Sinhala Whisper model once
model = WhisperModel(
    str(MODEL_PATH),
    device="cpu",
    compute_type="int8",
)

# Requests දෙකක් එකවර එකම model එකට එන එක වළක්වනවා (RAM/CPU ආරක්ෂාවටත්)
_stt_lock = threading.Lock()


def transcribe_audio(audio_path: str):
    with _stt_lock:
        segments, info = model.transcribe(
            audio_path,
            language="si",
            task="transcribe",
            beam_size=1,
            vad_filter=True,
        )

        # segments කියන්නේ generator එකක්; lock එක ඇතුළේම කියවා ඉවර කරනවා
        text = " ".join(segment.text.strip() for segment in segments)

    return {
        "text": text,
        "language": info.language,
        "language_probability": round(info.language_probability, 3),
    }