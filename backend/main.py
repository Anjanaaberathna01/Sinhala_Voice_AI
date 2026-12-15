
import base64
import os
import tempfile
import time

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    HTTPException,
    BackgroundTasks
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from backend.stt_service import transcribe_audio
from backend.tts_service import text_to_speech, initialize_tts
from backend.llm_service import generate_reply, clear_history
from backend.database.database import (
    get_all_memories,
    get_recent_conversations,
    initialize_database,
    save_conversation,
    delete_memory,
    create_task,
    get_tasks,
    get_task,
    update_task,
    delete_task
)
from backend.services.file_service import (
    list_all_authorized_files,
    list_folder_contents,
    search_all_authorized_folders,
    open_file,
    open_folder
)
from backend.orchestrator.agent_orchestrator import orchestrator
from backend.memory_service import (
    extract_memories
)

from backend.memory_command_service import (
    detect_memory_command,
    request_memory_deletion,
    confirm_memory_deletion
)

from backend.task_command_service import (
    detect_task_command,
    create_task_command,
    retrieve_tasks_command,
    generate_task_summary,
    update_task_command,
    complete_task_command,
    update_task_by_name,
    complete_task_by_name,
    request_task_deletion,
    confirm_task_deletion
)


app = FastAPI(
    title="Sinhala Voice AI",
    description="Sinhala Conversational AI Voice Agent",
    version="2.3.0",
)


# ==========================================
# STARTUP
# ==========================================

@app.on_event("startup")
async def startup_event():

    print("\nInitializing SQLite Database...")
    initialize_database()

    print("\nInitializing Sinhala TTS...")
    await run_in_threadpool(initialize_tts, "female")

    print("\nSinhala Voice AI is ready!")


# ==========================================
# CORS
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


VALID_VOICES = ("male", "female")


# ==========================================
# REQUEST MODELS
# ==========================================

class SpeakRequest(BaseModel):
    text: str
    voice: str = "female"


class ChatRequest(BaseModel):
    message: str
    voice: str = "female"
    private: bool = False
    agent: str | None = None

class FileBrowseRequest(BaseModel):
    folder_path: str


class FileSearchRequest(BaseModel):
    query: str


class FileOpenRequest(BaseModel):
    path: str
    item_type: str

class TaskRequest(BaseModel):
    title: str
    description: str | None = None
    priority: str = "medium"
    due_date: str | None = None


# ==========================================
# FILE CLEANUP
# ==========================================

def remove_file(path: str):
    if path and os.path.exists(path):
        os.remove(path)
# ==========================================
# AGENT RESPONSE EXTRACTION 
# ==========================================

def get_agent_response(agent_result: dict) -> str:
    """Extract a user-friendly response from an agent result."""

    if not isinstance(agent_result, dict):
        return str(agent_result)

    response_keys = (
        "message",
        "ai_response",
        "translated_text",
        "summary",
        "text"
    )

    for key in response_keys:
        value = agent_result.get(key)
        if isinstance(value, str) and value.strip():
            return value

    nested_result = agent_result.get("result")

    if isinstance(nested_result, str) and nested_result.strip():
        return nested_result

    if isinstance(nested_result, dict):
        for key in response_keys:
            value = nested_result.get(key)
            if isinstance(value, str) and value.strip():
                return value

        file_path = nested_result.get("file_path")
        if file_path:
            return f"Your file has been created successfully: {file_path}"
        
    if agent_result.get("url"):
        return f"Your request is ready. URL: {agent_result['url']}"
    if agent_result.get("intent") == "list_all_authorized_files":
        return "Your authorized folders and files are ready to view."

    if agent_result.get("status") == "success":
        return "Your request has been completed successfully."

    return agent_result.get(
        "message",
        "Sorry, I couldn't complete that request."
    )

# ==========================================
# BASIC ENDPOINTS
# ==========================================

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

# ==========================================
# FILE MANAGEMENT ENDPOINTS
# ==========================================

@app.get("/files/authorized")
async def get_authorized_files():
    return await run_in_threadpool(
        list_all_authorized_files
    )


@app.post("/files/browse")
async def browse_authorized_folder(request: FileBrowseRequest):
    return await run_in_threadpool(
        list_folder_contents,
        request.folder_path
    )


@app.post("/files/search")
async def search_authorized_files(request: FileSearchRequest):
    return await run_in_threadpool(
        search_all_authorized_folders,
        request.query
    )


@app.post("/files/open")
async def open_authorized_item(request: FileOpenRequest):

    if request.item_type == "file":
        return await run_in_threadpool(
            open_file,
            request.path
        )

    elif request.item_type == "folder":
        return await run_in_threadpool(
            open_folder,
            request.path
        )

    return {
        "status": "error",
        "message": "Invalid item type. Use 'file' or 'folder'."
    }


# ==========================================
# SPEECH TO TEXT
# ==========================================

@app.post("/transcribe")
async def transcribe(file: UploadFile = File(...)):

    temp_path = None
    total_start = time.perf_counter()

    try:
        audio_data = await file.read()

        if not audio_data:
            raise HTTPException(400, "Empty audio file")

        ext = os.path.splitext(
            file.filename or "audio.wav"
        )[1] or ".wav"

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=ext
        ) as temp_file:

            temp_file.write(audio_data)
            temp_path = temp_file.name

        stt_start = time.perf_counter()

        result = await run_in_threadpool(
            transcribe_audio,
            temp_path
        )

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
        raise HTTPException(
            500,
            f"Transcription failed: {str(e)}"
        )

    finally:
        remove_file(temp_path)


# ==========================================
# TEXT TO SPEECH
# ==========================================

@app.post("/speak")
async def speak(
    req: SpeakRequest,
    background_tasks: BackgroundTasks
):

    if not req.text or not req.text.strip():
        raise HTTPException(400, "Text cannot be empty")

    voice = req.voice.strip().lower()

    if voice not in VALID_VOICES:
        raise HTTPException(
            400,
            "Unsupported voice. Use 'male' or 'female'."
        )

    try:
        tts_start = time.perf_counter()

        audio_path = await run_in_threadpool(
            text_to_speech,
            req.text,
            voice
        )

        tts_time = time.perf_counter() - tts_start

        print("\n========== TTS PERFORMANCE ==========")
        print(f"TTS Time : {tts_time:.2f} seconds")
        print("=====================================\n")

        background_tasks.add_task(
            remove_file,
            audio_path
        )

        return FileResponse(
            path=audio_path,
            media_type="audio/wav",
            filename=f"reply_{voice}.wav",
        )

    except Exception as e:
        raise HTTPException(
            500,
            f"TTS failed: {str(e)}"
        )


# ==========================================
# MAIN CHAT ENDPOINT
# ==========================================

@app.post("/chat")
async def chat(req: ChatRequest, background_tasks: BackgroundTasks):

    if not req.message or not req.message.strip():
        raise HTTPException(400, "Message cannot be empty")

    user_message = req.message.strip()
    voice = req.voice.strip().lower()

    if voice not in VALID_VOICES:
        raise HTTPException(
            400,
            "Voice must be male or female"
        )

    audio_path = None
    total_start = time.perf_counter()

    try:

        
        
        # STEP 1: Check pending agent workflows first
        llm_start = time.perf_counter()

        task_command = {
            "intent": "none",
            "task_title": "",
            "search_term": "",
            "priority": "medium",
            "due_date": "",
            "status": "all"
        }

        memory_command = {
            "intent": "none",
            "search_term": ""
        }

        task_intent = "none"
        intent = "none"
        search_term = ""

        agent_handled = False
        agent_result = None

        # Pending File / Email / Windows confirmations
        pending_agent_result = await run_in_threadpool(
            orchestrator.route_pending_command,
            user_message
        )

        if pending_agent_result is not None:
            agent_result = pending_agent_result
            agent_handled = True

            ai_response = get_agent_response(agent_result)

            # Reuse audio generated by Document Agent, if available
            agent_audio_path = agent_result.get("audio_path")

            if agent_audio_path and os.path.exists(agent_audio_path):
                audio_path = agent_audio_path

        else:

            # STEP 2: Detect existing Task commands
            if not req.private:
                task_command = await run_in_threadpool(
                    detect_task_command,
                    user_message
                )

            task_intent = task_command["intent"]

            # STEP 3: Detect Memory commands
            if not req.private and task_intent == "none":
                memory_command = await run_in_threadpool(
                    detect_memory_command,
                    user_message
                )

            intent = memory_command["intent"]
            search_term = memory_command["search_term"]

            # STEP 4: Handle Memory commands
            if intent == "delete":

                result = await run_in_threadpool(
                    request_memory_deletion,
                    search_term
                )
                ai_response = result["message"]

            elif intent == "confirm":

                result = await run_in_threadpool(
                    confirm_memory_deletion,
                    True
                )
                ai_response = result["message"]

            elif intent == "cancel":

                result = await run_in_threadpool(
                    confirm_memory_deletion,
                    False
                )
                ai_response = result["message"]

            elif intent == "save":

                saved_count = await run_in_threadpool(
                    extract_memories,
                    user_message,
                    ""
                )

                if saved_count > 0:
                    ai_response = "ඔව්, ඔබ දුන් තොරතුරු මතකයේ සුරැකුවා."
                else:
                    ai_response = "මට සුරැකිය හැකි පැහැදිලි තොරතුරක් හමු වුණේ නැහැ."

            # STEP 5: Handle existing Task commands
            elif task_intent == "create":

                result = await run_in_threadpool(
                    create_task_command,
                    title=task_command["task_title"],
                    priority=task_command["priority"],
                    due_date=task_command["due_date"] or None
                )

                ai_response = result["message"]

            elif task_intent == "retrieve":

                result = await run_in_threadpool(
                    retrieve_tasks_command,
                    task_command["status"]
                )

                if result["status"] == "success":
                    ai_response = await run_in_threadpool(
                        generate_task_summary,
                        user_message,
                        result["tasks"]
                    )
                else:
                    ai_response = result["message"]

            elif task_intent == "update":

                result = await run_in_threadpool(
                    update_task_by_name,
                    search_term=task_command["search_term"],
                    title=task_command["task_title"] or None,
                    priority=task_command["priority"] or None,
                    due_date=task_command["due_date"] or None
                )

                ai_response = result["message"]

            elif task_intent == "complete":

                result = await run_in_threadpool(
                    complete_task_by_name,
                    task_command["search_term"]
                )

                ai_response = result["message"]

            elif task_intent == "delete":

                result = await run_in_threadpool(
                    request_task_deletion,
                    task_command["search_term"]
                )

                ai_response = result["message"]

            elif task_intent == "confirm":

                result = await run_in_threadpool(
                    confirm_task_deletion,
                    True
                )

                ai_response = result["message"]

            elif task_intent == "cancel":

                result = await run_in_threadpool(
                    confirm_task_deletion,
                    False
                )

                ai_response = result["message"]

            
            # STEP 6: Manual Agent Selection and Automatic Routing
            else:

                if not req.private:

                    # Validate manually selected agent
                    if req.agent is not None and req.agent not in orchestrator.agents:
                        raise HTTPException(
                            400,
                            "Invalid agent selected"
                        )

                    # Use manually selected agent if provided
                    if req.agent is not None:
                        selected_agent = req.agent

                    # Otherwise use automatic classification
                    else:
                        classification = await run_in_threadpool(
                            orchestrator.classify_agent,
                            user_message
                        )

                        selected_agent = classification.get("agent", "none")

                    if selected_agent in orchestrator.agents:

                        agent_result = await run_in_threadpool(
                            orchestrator.route_command,
                            selected_agent,
                            user_message
                        )

                        agent_handled = True

                        ai_response = get_agent_response(agent_result)

                        # Reuse Document Agent generated audio
                        agent_audio_path = agent_result.get("audio_path")

                        if agent_audio_path and os.path.exists(agent_audio_path):
                            audio_path = agent_audio_path

                # Normal AI conversation when no agent is selected
                if not agent_handled:

                    ai_response = await run_in_threadpool(
                        generate_reply,
                        user_message,
                        req.private
                    )


        llm_time = time.perf_counter() - llm_start

        if not ai_response:
            raise HTTPException(
                500,
                "AI response generation failed"
            )

        # STEP 2: Save normal conversation
        # Private conversations are not saved.
        if (
                not req.private
                and intent == "none"
                and task_intent == "none"
                and not agent_handled
            ):
            await run_in_threadpool(
                save_conversation,
                user_message,
                ai_response
            )

        # STEP 3: Generate voice response
        tts_start = time.perf_counter()
        if not audio_path or not os.path.exists(audio_path):
            audio_path = await run_in_threadpool(
                text_to_speech,
                ai_response,
                voice
            )

        tts_time = time.perf_counter() - tts_start

        # STEP 4: Convert audio to Base64
        encoding_start = time.perf_counter()

        with open(audio_path, "rb") as audio_file:

            audio_base64 = base64.b64encode(
                audio_file.read()
            ).decode("utf-8")

        encoding_time = time.perf_counter() - encoding_start

        total_time = time.perf_counter() - total_start

        # Performance logs
        print("\n========== CHAT PERFORMANCE ==========")
        print(f"LLM Time     : {llm_time:.2f} seconds")
        print(f"TTS Time     : {tts_time:.2f} seconds")
        print(f"Encoding     : {encoding_time:.2f} seconds")
        print(f"TOTAL Time   : {total_time:.2f} seconds")
        print("======================================\n")

        # STEP 4.5: Schedule long-term memory extraction
        if (
                not req.private
                and intent == "none"
                and task_intent == "none"
                and not agent_handled
            ):
            background_tasks.add_task(
                extract_memories,
                user_message,
                ai_response
            )

        # STEP 5: Return text + voice + performance
        return {
            "status": "success",

            "user_message": user_message,

            "ai_response": ai_response,

            "file_data": (
                agent_result.get("result")
                if (
                    isinstance(agent_result, dict)
                    and agent_result.get("intent") == "list_all_authorized_files"
                )
                else None
            ),
            "email_data": (
                {
                    "count": agent_result.get("count", 0),
                    "emails": agent_result.get("emails", [])
                }
                if (
                    isinstance(agent_result, dict)
                    and isinstance(agent_result.get("emails"), list)
                )
                else None
            ),

            "voice": voice,

            "audio_format": "wav",

            "audio_base64": audio_base64,

            "private": req.private,

            "performance": {
                "llm_seconds": round(llm_time, 3),
                "tts_seconds": round(tts_time, 3),
                "encoding_seconds": round(encoding_time, 3),
                "total_seconds": round(total_time, 3),
            },
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            500,
            f"Chat processing failed: {str(e)}"
        )

    finally:
        remove_file(audio_path)

# ==========================================
# MEMORY MANAGEMENT
# ==========================================

@app.get("/memories")
async def get_memories():

    try:
        memories = await run_in_threadpool(
            get_all_memories
        )

        return {
            "status": "success",
            "total": len(memories),
            "memories": memories
        }

    except Exception as e:
        print(f"Memory retrieval failed: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve memories."
        )
# ==========================================
# DELETE MEMORY 
# ==========================================

@app.delete("/memories/{memory_id}")
async def remove_memory(memory_id: int):

    try:
        memories = await run_in_threadpool(
            get_all_memories
        )

        memory_exists = any(
            memory["id"] == memory_id
            for memory in memories
        )

        if not memory_exists:
            raise HTTPException(
                status_code=404,
                detail="Memory not found."
            )

        await run_in_threadpool(
            delete_memory,
            memory_id
        )

        return {
            "status": "success",
            "message": "Memory deleted successfully.",
            "memory_id": memory_id
        }

    except HTTPException:
        raise

    except Exception as e:
        print(f"Memory deletion failed: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to delete memory."
        )

# ==========================================
# RESET CONVERSATION
# ==========================================

@app.post("/reset")
async def reset():

    success = await run_in_threadpool(clear_history)

    if not success:
        raise HTTPException(
            500,
            "Failed to clear conversation history"
        )

    return {
        "status": "success",
        "message": "Conversation history cleared",
    }

# ==========================================
# CONVERSATION HISTORY
# ==========================================

@app.get("/history")
async def get_history(limit: int = 50):

    if limit < 1 or limit > 500:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 500."
        )

    try:
        conversations = await run_in_threadpool(
            get_recent_conversations,
            limit
        )

        return {
            "status": "success",
            "total": len(conversations),
            "conversations": conversations
        }

    except Exception as e:
        print(f"Conversation retrieval failed: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve conversation history."
        )

# ==========================================
# CLEAR CONVERSATION HISTORY
# ==========================================

@app.delete("/history")
async def delete_history():

    try:
        success = await run_in_threadpool(
            clear_history
        )

        if not success:
            raise HTTPException(
                status_code=500,
                detail="Failed to clear conversation history."
            )

        return {
            "status": "success",
            "message": "Conversation history cleared successfully."
        }

    except HTTPException:
        raise

    except Exception as e:
        print(f"Conversation history deletion failed: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to delete conversation history."
        )


# ==========================================
# TASK MANAGEMENT ENDPOINTS
# ==========================================

@app.post("/tasks")
async def create_new_task(req: TaskRequest):

    valid_priorities = ("low", "medium", "high", "urgent")

    if req.priority not in valid_priorities:
        raise HTTPException(
            status_code=400,
            detail="Invalid task priority"
        )

    task_id = create_task(
        title=req.title,
        description=req.description,
        priority=req.priority,
        due_date=req.due_date
    )

    return {
        "status": "success",
        "message": "Task created successfully",
        "task": get_task(task_id)
    }


@app.get("/tasks")
async def list_tasks(status: str = "all"):

    valid_statuses = ("all", "pending", "in_progress", "completed")

    if status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail="Invalid task status"
        )

    tasks = get_tasks(status)

    return {
        "status": "success",
        "total": len(tasks),
        "tasks": tasks
    }


@app.get("/tasks/{task_id}")
async def retrieve_task(task_id: int):

    task = get_task(task_id)

    if not task:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    return {
        "status": "success",
        "task": task
    }


@app.put("/tasks/{task_id}")
async def modify_task(task_id: int, req: TaskRequest):

    valid_priorities = ("low", "medium", "high", "urgent")

    if req.priority not in valid_priorities:
        raise HTTPException(
            status_code=400,
            detail="Invalid task priority"
        )

    updated = update_task(
        task_id=task_id,
        title=req.title,
        description=req.description,
        priority=req.priority,
        due_date=req.due_date
    )

    if not updated:
        raise HTTPException(
            status_code=404,
            detail="Task not found or no changes made"
        )

    return {
        "status": "success",
        "message": "Task updated successfully",
        "task": get_task(task_id)
    }


@app.patch("/tasks/{task_id}/complete")
async def complete_task(task_id: int):

    updated = update_task(
        task_id=task_id,
        status="completed"
    )

    if not updated:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    return {
        "status": "success",
        "message": "Task completed successfully",
        "task": get_task(task_id)
    }


@app.delete("/tasks/{task_id}")
async def remove_task(task_id: int):

    task = get_task(task_id)

    if not task:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    deleted = delete_task(task_id)

    return {
        "status": "success",
        "message": "Task deleted successfully"
    }
