
import sys
import gc
from pathlib import Path

import torch
from TTS.utils.synthesizer import Synthesizer

BASE_DIR = Path(__file__).resolve().parent
MALE_DIR = BASE_DIR / "ai_models" / "tts" / "male"
OUTPUT_DIR = BASE_DIR / "temp_audio"

OUTPUT_DIR.mkdir(exist_ok=True)

sys.path.insert(0, str(MALE_DIR))
from romanizer import sinhala_to_roman

text = "ආයුබෝවන්. ඔබට කොහොමද?"

print("Original Sinhala:", text)

roman_text = sinhala_to_roman(text)
print("Romanized Sinhala:", roman_text)

print("\nLoading Roshan Male TTS model...")

synth = Synthesizer(
    tts_checkpoint=str(MALE_DIR / "Roshan_270000.pth"),
    tts_config_path=str(MALE_DIR / "Roshan_config.json"),
    use_cuda=False
)

print("Model loaded successfully!")
print("Generating Sinhala speech...")

wav = synth.tts(roman_text)

output_path = OUTPUT_DIR / "roshan_test.wav"
synth.save_wav(wav, str(output_path))

print("\nSUCCESS!")
print("Audio saved at:", output_path)

del synth
gc.collect()
