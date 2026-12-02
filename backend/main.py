
import base64
import os
import tempfile
import time

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from backend.stt_service import transcribe_audio
from backend.tts_service import text_to_speech
from backend.llm_service import generate_reply, clear_history
from backend.tts_service import initialize_tts
from backend.database.database import initialize_database, save_conversation

app = FastAPI(
    title="Sinhala Voice AI",
    description="Sinhala Conversational AI Voice Agent",
    version="2.2.0",
)

@app.on_event("startup")
async def startup_event():

    print("\nInitializing SQLite Database...")
    initialize_database()

    print("\nInitializing Sinhala TTS...")
    await run_in_threadpool(initialize_tts, "female")

    print("\nSinhala Voice AI is ready!")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

VALID_VOICES = ("male", "female")


class SpeakRequest(BaseModel):
    text: str
    voice: str = "female"


class ChatRequest(BaseModel):
    message: str
    voice: str = "female"
    private: bool = False


def remove_file(path: str):
    if path and os.path.exists(path):
        os.remove(path)


@app.get("/")
async def root():
    return {
        "message": "Sinhala Voice AI Backend is Running!",
        "status": "success",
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
                "voice_name": "Sanuki SinhalaVITS",
            },
            {
                "id": "male",
                "gender": "male",
                "voice_name": "Roshan SinhalaVITS",
            },
        ],
    }


@app.post("/transcribe")
async def transcribe(file: UploadFile = File(...)):
    temp_path = None
    total_start = time.perf_counter()

    try:
        audio_data = await file.read()

        if not audio_data:
            raise HTTPException(400, "Empty audio file")

        ext = os.path.splitext(file.filename or "audio.wav")[1] or ".wav"

        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as temp_file:
            temp_file.write(audio_data)
            temp_path = temp_file.name

        stt_start = time.perf_counter()

        result = await run_in_threadpool(transcribe_audio, temp_path)

        stt_time = time.perf_counter() - stt_start
        total_time = time.perf_counter() - total_start

        print("\n========== STT PERFORMANCE ==========")
        print(f"STT Time   : {stt_time:.2f} seconds")
        print(f"Total Time : {total_time:.2f} seconds")
        print("=====================================\n")

        return {
            "status": "success",
            "transcription": result["text"],
            "language": result["language"],
            "language_probability": result["language_probability"],
            "performance": {
                "stt_seconds": round(stt_time, 3),
                "total_seconds": round(total_time, 3),
            },
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(500, f"Transcription failed: {str(e)}")

    finally:
        remove_file(temp_path)


@app.post("/speak")
async def speak(req: SpeakRequest, background_tasks: BackgroundTasks):
    if not req.text or not req.text.strip():
        raise HTTPException(400, "Text cannot be empty")

    voice = req.voice.strip().lower()

    if voice not in VALID_VOICES:
        raise HTTPException(400, "Unsupported voice. Use 'male' or 'female'.")

    try:
        tts_start = time.perf_counter()

        audio_path = await run_in_threadpool(text_to_speech, req.text, voice)

        tts_time = time.perf_counter() - tts_start

        print("\n========== TTS PERFORMANCE ==========")
        print(f"TTS Time : {tts_time:.2f} seconds")
        print("=====================================\n")

        background_tasks.add_task(remove_file, audio_path)

        return FileResponse(
            path=audio_path,
            media_type="audio/wav",
            filename=f"reply_{voice}.wav",
        )

    except Exception as e:
        raise HTTPException(500, f"TTS failed: {str(e)}")


@app.post("/chat")
async def chat(req: ChatRequest):
    if not req.message or not req.message.strip():
        raise HTTPException(400, "Message cannot be empty")

    voice = req.voice.strip().lower()

    if voice not in VALID_VOICES:
        raise HTTPException(400, "Voice must be male or female")

    audio_path = None
    total_start = time.perf_counter()

    try:
        # Step 1: LLM
        llm_start = time.perf_counter()

        ai_response = await run_in_threadpool(
            generate_reply, req.message, req.private
        )

        llm_time = time.perf_counter() - llm_start

        # Step 2: TTS
        tts_start = time.perf_counter()

        audio_path = await run_in_threadpool(
            text_to_speech, ai_response, voice
        )

        tts_time = time.perf_counter() - tts_start

        # Step 3: Audio encoding
        encoding_start = time.perf_counter()

        with open(audio_path, "rb") as audio_file:
            audio_base64 = base64.b64encode(
                audio_file.read()
            ).decode("utf-8")

        encoding_time = time.perf_counter() - encoding_start
        total_time = time.perf_counter() - total_start

        print("\n========== CHAT PERFORMANCE ==========")
        print(f"LLM Time     : {llm_time:.2f} seconds")
        print(f"TTS Time     : {tts_time:.2f} seconds")
        print(f"Encoding     : {encoding_time:.2f} seconds")
        print(f"TOTAL Time   : {total_time:.2f} seconds")
        print("======================================\n")


        # Save only normal conversations
        if not req.private:
            await run_in_threadpool(
                save_conversation,
                req.message.strip(),
                ai_response
            )
        return {
            "audio_base64": audio_base64,
            "performance": {
                "llm_seconds": round(llm_time, 3),
                "tts_seconds": round(tts_time, 3),
                "encoding_seconds": round(encoding_time, 3),
                "total_seconds": round(total_time, 3),
            },
        }

    except Exception as e:
        raise HTTPException(500, f"Chat processing failed: {str(e)}")

    finally:
        remove_file(audio_path)


@app.post("/reset")
async def reset():
    clear_history()

    return {
        
        "status": "success",
        "message": "Conversation history cleared",
    }
