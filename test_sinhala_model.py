
import torch
from transformers import (
    AutoProcessor,
    AutoModelForSpeechSeq2Seq
)

MODEL_ID = "SinhaSpeech/whisper-small-sinhala-run12-best"

print("Loading Sinhala processor...")

processor = AutoProcessor.from_pretrained(MODEL_ID)

print("Loading Sinhala Whisper model...")

model = AutoModelForSpeechSeq2Seq.from_pretrained(
    MODEL_ID,
    dtype=torch.float32,
    low_cpu_mem_usage=True
)

model.to("cpu")
model.eval()

print("\n================================")
print("Sinhala Whisper Model Loaded!")
print("================================")
print("Model:", MODEL_ID)
print("Device: CPU")
print("Parameters:", sum(p.numel() for p in model.parameters()))
print("Status: READY")
