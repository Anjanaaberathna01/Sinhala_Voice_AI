import gc
import importlib
import importlib.util
import sys
import re
import threading
import uuid
import time
from pathlib import Path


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

_tts_lock = threading.Lock()


def _import_romanizer(model_dir: Path):
    romanizer_path = model_dir / "romanizer.py"

    spec = importlib.util.spec_from_file_location(
        "romanizer", romanizer_path
    )

    if spec is None or spec.loader is None:
        raise ImportError(
            f"Could not load romanizer from {romanizer_path}"
        )

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module.sinhala_to_roman


def _load_model(voice: str):
    global _loaded_voice, _synthesizer, _loaded_romanizer

    if voice not in MODELS:
        raise ValueError("Voice must be 'male' or 'female'")

    if _loaded_voice == voice and _synthesizer is not None:
        return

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

    try:
        synthesizer_class = importlib.import_module(
            "TTS.utils.synthesizer"
        ).Synthesizer
    except (ImportError, ModuleNotFoundError) as exc:
        raise RuntimeError(
            "Coqui TTS is unavailable."
        ) from exc

    _loaded_romanizer = _import_romanizer(model_dir)

    print(f"Loading {voice} SinhalaVITS model...")

    load_start = time.perf_counter()

    _synthesizer = synthesizer_class(
        tts_checkpoint=str(checkpoint),
        tts_config_path=str(config),
        use_cuda=False,
    )

    model_load_time = time.perf_counter() - load_start

    _loaded_voice = voice

    print(f"{voice.capitalize()} SinhalaVITS model loaded!")
    print(f"[TTS] Model loading time: {model_load_time:.2f}s")

def initialize_tts(voice: str = "female"):
    """Load the selected TTS model during backend startup."""
    with _tts_lock:
        _load_model(voice)
def prepare_tts_text(text: str) -> str:
    """
    Convert common English acronyms into Sinhala pronunciation
    before Sinhala romanization.
    """

    replacements = {
        "ARIA": "ආරියා",
        "PDF": "පී ඩී එෆ්",
        "AI": "ඒ අයි",
        "API": "ඒ පී අයි",
        "CPU": "සී පී යූ",
        "RAM": "රැම්",
        "USB": "යූ එස් බී",
        "URL": "යූ ආර් එල්",
    }

    pattern = re.compile(
        r"\b(" + "|".join(
            re.escape(word)
            for word in sorted(replacements, key=len, reverse=True)
        ) + r")\b",
        re.IGNORECASE
    )

    return pattern.sub(
        lambda match: replacements[match.group(0).upper()],
        text
    )

def text_to_speech(text: str, voice: str = "female") -> str:
    if not text or not text.strip():
        raise ValueError("TTS text cannot be empty")

    voice = voice.strip().lower()

    with _tts_lock:
        request_start = time.perf_counter()

        # Step 1: Model loading (if required)
        _load_model(voice)

        # Step 2: Romanization
        roman_start = time.perf_counter()

        prepared_text = prepare_tts_text(text.strip())
        roman_text = _loaded_romanizer(prepared_text)

        roman_time = time.perf_counter() - roman_start

        # Step 3: Audio generation
        inference_start = time.perf_counter()

        wav = _synthesizer.tts(roman_text)

        inference_time = time.perf_counter() - inference_start

        # Step 4: Save WAV
        save_start = time.perf_counter()

        filename = f"reply_{uuid.uuid4().hex}.wav"
        output_path = AUDIO_DIR / filename

        _synthesizer.save_wav(wav, str(output_path))

        save_time = time.perf_counter() - save_start

        total_time = time.perf_counter() - request_start

        print("\n========== TTS BREAKDOWN ==========")
        print(f"Romanization : {roman_time:.2f}s")
        print(f"Inference    : {inference_time:.2f}s")
        print(f"WAV Saving   : {save_time:.2f}s")
        print(f"Total TTS    : {total_time:.2f}s")
        print("===================================\n")

    return str(output_path)

