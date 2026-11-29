
import gc
import sys
import uuid
from pathlib import Path

from TTS.utils.synthesizer import Synthesizer

BASE_DIR = Path(__file__).resolve().parent.parent
TTS_DIR = BASE_DIR / "ai_models" / "tts"
AUDIO_DIR = BASE_DIR / "temp_audio"

AUDIO_DIR.mkdir(parents=True, exist_ok=True)

MODELS = {
    "male": {
        "directory": TTS_DIR / "male",
        "checkpoint": "Roshan_270000.pth",
        "config": "Roshan_config.json",
    },
    "female": {
        "directory": TTS_DIR / "female",
        "checkpoint": "Sanuki_190000.pth",
        "config": "Sanuki_config.json",
    },
}

_loaded_voice = None
_synthesizer = None
_loaded_romanizer = None


def _load_model(voice: str):
    global _loaded_voice, _synthesizer, _loaded_romanizer

    if voice not in MODELS:
        raise ValueError("Voice must be 'male' or 'female'")

    if _loaded_voice == voice and _synthesizer is not None:
        return

    # Release previous voice model
    if _synthesizer is not None:
        del _synthesizer
        _synthesizer = None
        _loaded_romanizer = None
        _loaded_voice = None
        gc.collect()

    model_info = MODELS[voice]
    model_dir = model_info["directory"]

    if not model_dir.exists():
        raise FileNotFoundError(f"Model folder not found: {model_dir}")

    checkpoint = model_dir / model_info["checkpoint"]
    config = model_dir / model_info["config"]

    if not checkpoint.exists() or not config.exists():
        raise FileNotFoundError("TTS checkpoint or config file missing")

    # Load the matching romanizer
    romanizer_path = str(model_dir)
    if romanizer_path not in sys.path:
        sys.path.insert(0, romanizer_path)

    from romanizer import sinhala_to_roman

    _loaded_romanizer = sinhala_to_roman

    print(f"Loading {voice} SinhalaVITS model...")

    _synthesizer = Synthesizer(
        tts_checkpoint=str(checkpoint),
        tts_config_path=str(config),
        use_cuda=False
    )

    _loaded_voice = voice
    print(f"{voice.capitalize()} SinhalaVITS model loaded!")


def text_to_speech(text: str, voice: str = "female") -> str:
    if not text or not text.strip():
        raise ValueError("TTS text cannot be empty")

    voice = voice.strip().lower()

    _load_model(voice)

    roman_text = _loaded_romanizer(text.strip())
    wav = _synthesizer.tts(roman_text)

    filename = f"reply_{uuid.uuid4().hex}.wav"
    output_path = AUDIO_DIR / filename

    _synthesizer.save_wav(wav, str(output_path))

    return str(output_path)
