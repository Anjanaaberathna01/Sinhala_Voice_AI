from pathlib import Path
from faster_whisper import WhisperModel

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "models" / "sinhala-whisper-ct2"

# Load the fine-tuned Sinhala Whisper model once
model = WhisperModel(
    str(MODEL_PATH),
    device="cpu",
    compute_type="int8"
)

def transcribe_audio(audio_path: str):
    segments, info = model.transcribe(
        audio_path,
        language="si",
        task="transcribe",
        beam_size=1,
        vad_filter=True
    )

    text = " ".join(segment.text.strip() for segment in segments)

    return {
        "text": text,
        "language": info.language,
        "language_probability": round(info.language_probability, 3)
    }