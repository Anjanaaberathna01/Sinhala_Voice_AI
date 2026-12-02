
import os
import tempfile

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from backend.stt_service import transcribe_audio
from backend.tts_service import text_to_speech
from backend.llm_service import generate_reply

app = FastAPI(
    title="Sinhala Voice AI",
    description="Sinhala Conversational AI Voice Agent",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class SpeakRequest(BaseModel):
    text: str
    voice: str = "female"

class ChatRequest(BaseModel):
    message: str
    voice: str = "female"

def remove_file(path: str):
    if path and os.path.exists(path):
        os.remove(path)


@app.get("/")
async def root():
    return {
        "message": "Sinhala Voice AI Backend is Running!",
        "status": "success"
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.get("/voices")
async def voices():
    return {
        "default": "female",
        "voices": [
            {
                "id": "female",
                "gender": "female",
                "voice_name": "Sanuki SinhalaVITS"
            },
            {
                "id": "male",
                "gender": "male",
                "voice_name": "Roshan SinhalaVITS"
            }
        ]
    }


@app.post("/transcribe")
async def transcribe(file: UploadFile = File(...)):
    temp_path = None

    try:
        audio_data = await file.read()

        if not audio_data:
            raise HTTPException(400, "Empty audio file")

        ext = os.path.splitext(file.filename or "audio.wav")[1] or ".wav"

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=ext
        ) as temp_file:
            temp_file.write(audio_data)
            temp_path = temp_file.name

        result = transcribe_audio(temp_path)

        return {
            "status": "success",
            "transcription": result["text"],
            "language": result["language"],
            "language_probability": result["language_probability"]
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(500, f"Transcription failed: {str(e)}")

    finally:
        remove_file(temp_path)


@app.post("/speak")
async def speak(
    req: SpeakRequest,
    background_tasks: BackgroundTasks
):
    if not req.text or not req.text.strip():
        raise HTTPException(400, "Text cannot be empty")

    voice = req.voice.strip().lower()

    if voice not in ["male", "female"]:
        raise HTTPException(
            400,
            "Unsupported voice. Use 'male' or 'female'."
        )

    try:
        audio_path = text_to_speech(req.text, voice)

        background_tasks.add_task(remove_file, audio_path)

        return FileResponse(
            path=audio_path,
            media_type="audio/wav",
            filename=f"reply_{voice}.wav"
        )

    except Exception as e:
        raise HTTPException(500, f"TTS failed: {str(e)}")

@app.post("/chat")
async def chat(req: ChatRequest):
    if not req.message or not req.message.strip():
        raise HTTPException(400, "Message cannot be empty")

    voice = req.voice.strip().lower()

    if voice not in ["male", "female"]:
        raise HTTPException(400, "Voice must be male or female")

    audio_path = None

    try:
        # Step 1: Gemini response
        ai_response = generate_reply(req.message)

        # Step 2: Sinhala TTS
        audio_path = text_to_speech(ai_response, voice)

        # Step 3: Read generated audio
        with open(audio_path, "rb") as audio_file:
            audio_data = audio_file.read()

        # Step 4: Encode audio
        import base64
        audio_base64 = base64.b64encode(audio_data).decode("utf-8")

        return {
            "status": "success",
            "user_message": req.message,
            "ai_response": ai_response,
            "voice": voice,
            "audio_format": "wav",
            "audio_base64": audio_base64
        }

    except Exception as e:
        raise HTTPException(500, f"Chat processing failed: {str(e)}")

    finally:
        remove_file(audio_path)