
import sys
import gc
from pathlib import Path

import torch
from TTS.utils.synthesizer import Synthesizer

BASE_DIR = Path(__file__).resolve().parent
FEMALE_DIR = BASE_DIR / "ai_models" / "tts" / "female"
OUTPUT_DIR = BASE_DIR / "temp_audio"

OUTPUT_DIR.mkdir(exist_ok=True)

sys.path.insert(0, str(FEMALE_DIR))
from romanizer import sinhala_to_roman

text = "ආයුබෝවන්. ඔබට කොහොමද?"

print("Original Sinhala:", text)

roman_text = sinhala_to_roman(text)
print("Romanized Sinhala:", roman_text)

print("\nLoading Sanuki Female TTS model...")

synth = Synthesizer(
    tts_checkpoint=str(FEMALE_DIR / "Sanuki_190000.pth"),
    tts_config_path=str(FEMALE_DIR / "Sanuki_config.json"),
    use_cuda=False
)

print("Female model loaded successfully!")
print("Generating Sinhala speech...")

wav = synth.tts(roman_text)

output_path = OUTPUT_DIR / "sanuki_test.wav"
synth.save_wav(wav, str(output_path))

print("\nSUCCESS!")
print("Audio saved at:", output_path)

del synth
gc.collect()
