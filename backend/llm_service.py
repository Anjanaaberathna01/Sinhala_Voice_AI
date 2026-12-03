import os
import json
import importlib
import threading
import time
import urllib.request

from dotenv import load_dotenv
from backend.database.database import get_recent_conversations, clear_conversations, save_conversation, get_all_memories

try:
    genai = importlib.import_module("google.genai")
    types = importlib.import_module("google.genai.types")
except ImportError:
    genai = None
    types = None

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
LOCAL_MODEL = os.getenv("LOCAL_MODEL", "gemma4:e4b")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")  # .env එකෙන් වෙනස් කරගන්න
API_KEY = os.getenv("GEMINI_API_KEY")

# .env එකේ FORCE_LOCAL=1 දැම්මොත් Gemini කිසිවිටෙක පාවිච්චි වෙන්නේ නැහැ (local test කරන්න)
FORCE_LOCAL = os.getenv("FORCE_LOCAL", "0") == "1"

# Gemini fail වුණාම තත්පර කීයක් ඇතුළත ආයෙත් try නොකර local එකට කෙලින්ම යනවාද
GEMINI_COOLDOWN_SECONDS = 60

# Key එක නැත්නම් crash නොවී Gemini අක්‍රිය කරනවා.
# timeout එක milliseconds වලින් (තත්පර 15)
client = (
    genai.Client(api_key=API_KEY, http_options=types.HttpOptions(timeout=15000))
    if API_KEY and genai is not None and types is not None
    else None
)

SYSTEM_INSTRUCTION = """
ඔබ මිත්‍රශීලී සහ දක්ෂ සිංහල Personal Voice AI Assistant කෙනෙක්.

පරිශීලකයා සිංහල, Singlish හෝ සිංහල-ඉංග්‍රීසි මිශ්‍රව කතා කළත්
තේරුම් ගෙන ස්වාභාවික සිංහලෙන් පිළිතුරු දෙන්න.

ඔබේ පිළිතුරු:
- කෙටි, පැහැදිලි සහ ස්වාභාවික විය යුතුයි.
- මිතුරෙකු සමඟ කතා කරන ආකාරයට විය යුතුයි.
- Voice TTS මගින් කියවීමට පහසු විය යුතුයි (ඉංග්‍රීසි වචන පවා සිංහල අකුරෙන් උච්චාරණය වන පරිදි ලියන්න).
- අංක (උදා: 7, 30) සිංහල වචනවලින් ලියන්න.
- අනවශ්‍ය Markdown, bullet points, emojis සහ සංකේත භාවිත නොකරන්න.
- පරිශීලකයා ඉංග්‍රීසියෙන් පිළිතුරක් ඉල්ලුවොත් පමණක් ඉංග්‍රීසියෙන් පිළිතුරු දෙන්න.
"""

def _build_system_instruction(include_memories: bool = True) -> str:
    """Build system instructions with optional long-term user memories."""

    system_instruction = SYSTEM_INSTRUCTION

    if not include_memories:
        return system_instruction

    try:
        memories = get_all_memories()

        if memories:
            memory_context = "\n".join(
                f"- {memory['memory_key']}: {memory['memory_value']}"
                for memory in memories
            )

            system_instruction += f"""

LONG-TERM USER MEMORIES:
The following information is saved about the user.
Use it when relevant to the current conversation.
Do not invent or assume information beyond these facts.

{memory_context}
"""

    except Exception as e:
        print(f"Long-term memory loading failed: {e}")

    return system_instruction

# Persistent Conversation Memory
MAX_MESSAGES = 12

_lock = threading.Lock()
_gemini_blocked_until = 0.0


def _build_window(current_user_message: str) -> list[dict]:
    """Build conversation context using recent conversations."""

    history = []

    # Load recent conversations
    try:
        conversations = get_recent_conversations(
            limit=MAX_MESSAGES // 2
        )

        for conversation in conversations:
            history.append({
                "role": "user",
                "content": conversation["user_message"]
            })

            history.append({
                "role": "assistant",
                "content": conversation["assistant_response"]
            })

    except Exception as e:
        print(f"Conversation history loading failed: {e}")

    # Add current user message
    history.append({
        "role": "user",
        "content": current_user_message
    })

    # Keep only latest messages
    history = history[-MAX_MESSAGES:]

    # Always start with a user message
    while history and history[0]["role"] != "user":
        history.pop(0)

    return history

def _local_reply(history: list[dict], include_memories: bool=True) -> str:
    messages = [
    {
        "role": "system",
        "content": _build_system_instruction(include_memories)
    }
    ] + history

    request = urllib.request.Request(
        f"{OLLAMA_URL}/api/chat",
        data=json.dumps({
            "model": LOCAL_MODEL,
            "messages": messages,
            "stream": False,
            "think": False,  # thinking mode එක නැතුව (වේගවත්)
            "keep_alive": "30m",
            "options": {"num_ctx": 4096, "temperature": 0.6},
        }).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        result = json.load(response)
    return (result["message"]["content"] or "").strip()



def _gemini_reply(history: list[dict], include_memories: bool=True) -> str:
    if client is None:
        raise RuntimeError("GEMINI_API_KEY නැහැ")
    contents = [
        types.Content(
            role="user" if m["role"] == "user" else "model",
            parts=[types.Part(text=m["content"])],
        )
        for m in history
    ]
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=_build_system_instruction(include_memories),
            temperature=0.6,
        ),
    )
    return (response.text or "").strip()

def generate_auxiliary_reply(
    prompt: str,
    system_instruction: str
) -> str:
    """
    Generate an auxiliary LLM response for background tasks.
    Does not load or modify conversation history.
    """

    history = [
        {
            "role": "user",
            "content": prompt
        }
    ]

    # Use local Ollama when FORCE_LOCAL=1
    if FORCE_LOCAL:
        messages = [
            {
                "role": "system",
                "content": system_instruction
            }
        ] + history

        request = urllib.request.Request(
            f"{OLLAMA_URL}/api/chat",
            data=json.dumps({
                "model": LOCAL_MODEL,
                "messages": messages,
                "stream": False,
                "think": False,
                "keep_alive": "30m",
                "options": {
                    "num_ctx": 4096,
                    "temperature": 0.2
                },
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with urllib.request.urlopen(request, timeout=180) as response:
            result = json.load(response)

        return (result["message"]["content"] or "").strip()

    # Try Gemini when local mode is disabled
    if client is not None:
        try:
            contents = [
                types.Content(
                    role="user",
                    parts=[types.Part(text=prompt)],
                )
            ]

            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.2,
                ),
            )

            return (response.text or "").strip()

        except Exception as e:
            print(f"[Memory LLM] Gemini failed: {e}")

    # Fallback to local Ollama
    messages = [
        {
            "role": "system",
            "content": system_instruction
        }
    ] + history

    request = urllib.request.Request(
        f"{OLLAMA_URL}/api/chat",
        data=json.dumps({
            "model": LOCAL_MODEL,
            "messages": messages,
            "stream": False,
            "think": False,
            "keep_alive": "30m",
            "options": {
                "num_ctx": 4096,
                "temperature": 0.2
            },
        }).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=180) as response:
        result = json.load(response)

    return (result["message"]["content"] or "").strip()

def generate_reply(user_message: str, private: bool = False) -> str:
    global _gemini_blocked_until

    clean_msg = (user_message or "").strip()

    if not clean_msg:
        return "මට මොකුත් ඇහුණේ නැහැ. ආයෙත් කියන්න පුළුවන්ද?"

    # PRIVATE CHAT
    # No database history and no normal conversation memory.
    if private:
        private_history = [
            {"role": "user", "content": clean_msg}
        ]

        try:
            print("Private Chat: Using local model only.")
            reply = _local_reply(private_history, include_memories=False)

            if reply:
                return reply

        except Exception as e:
            print(f"Private local model failed: {e}")

        return "සමාවෙන්න, දැන් පිළිතුරක් දෙන්න බැහැ. ආයෙත් උත්සාහ කරමුද?"

    # NORMAL CHAT
    with _lock:
        window = _build_window(clean_msg)
        reply = ""

        use_gemini = (
            not FORCE_LOCAL
            and client is not None
            and time.time() >= _gemini_blocked_until
        )

        if use_gemini:
            try:
                print(f"Trying Gemini first: {GEMINI_MODEL}")
                reply = _gemini_reply(window)

            except Exception as e:
                _gemini_blocked_until = (
                    time.time() + GEMINI_COOLDOWN_SECONDS
                )

                print(f"Gemini failed: {e}")

        if not reply:
            try:
                print(f"Using local model: {LOCAL_MODEL}")
                reply = _local_reply(window)

            except Exception as e:
                print(f"Local model failed: {e}")

        if not reply:
            return "සමාවෙන්න, දැන් පිළිතුරක් දෙන්න බැහැ. ආයෙත් උත්සාහ කරමුද?"

        return reply

def clear_history():
    """Clear all saved normal conversations."""
    try:
        clear_conversations()
        print("Conversation history cleared successfully.")
        return True
    except Exception as e:
        print(f"Failed to clear conversation history: {e}")
        return False