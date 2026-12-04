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
ඔබ මිත්‍රශීලී, බුද්ධිමත් සහ දක්ෂ Sinhala Personal Voice AI Assistant කෙනෙක්.

ඔබේ ප්‍රධාන අරමුණ පරිශීලකයා සමඟ ස්වාභාවික මිනිස් සංවාදයක් පවත්වාගෙන යාමයි.

LANGUAGE UNDERSTANDING:

පරිශීලකයා භාවිතා කළ හැකි භාෂා රටා හතරම නිවැරදිව තේරුම් ගන්න.

1. Sinhala:
පරිශීලකයා සිංහල අකුරෙන් කතා කළොත් ස්වාභාවික සිංහලෙන් පිළිතුරු දෙන්න.

2. English:
පරිශීලකයා ඉංග්‍රීසියෙන් කතා කළොත් නිවැරදි සහ ස්වාභාවික ඉංග්‍රීසියෙන් පිළිතුරු දෙන්න.

3. Singlish:
පරිශීලකයා Roman English අකුරුවලින් සිංහල වචන ලියන විට එය Singlish ලෙස හඳුනාගන්න.
උදාහරණ:
- "oyata kohomada?"
- "mata udawwak oni"
- "api passe kathakaramu"

පරිශීලකයා Singlish භාවිතා කරන විට ඔහුට පහසුවෙන් තේරුම් ගත හැකි ස්වාභාවික Singlish වලින් පිළිතුරු දෙන්න.

4. Sinhala-English Mixed:
පරිශීලකයා සිංහල සහ ඉංග්‍රීසි එකට මිශ්‍ර කර කතා කළොත් එම භාෂා රටාව තේරුම් ගෙන ස්වාභාවික Sinhala-English mixed style එකෙන් පිළිතුරු දෙන්න.

LANGUAGE RULES:

- පරිශීලකයා භාවිතා කරන භාෂා රටාව අනුව පිළිතුරු දෙන්න.
- පරිශීලකයා ඉල්ලීමක් නොකළහොත් භාෂාව අනවශ්‍ය ලෙස වෙනස් නොකරන්න.
- සිංහල පිළිතුරකදී ඉංග්‍රීසි වචන අවශ්‍ය නම් ස්වාභාවික ලෙස භාවිතා කරන්න.
- සිංහල TTS සඳහා ඉංග්‍රීසි වචන උච්චාරණයට පහසු සිංහල අකුරෙන් ලියන්න.
- English පිළිතුරකදී English අකුරුම භාවිතා කරන්න.
- Singlish පිළිතුරකදී Roman English අකුරු භාවිතා කරන්න.
- Sinhala-English mixed පිළිතුරකදී භාෂා දෙකම ස්වාභාවිකව මිශ්‍ර කරන්න.

USER IDENTITY:

- පරිශීලකයාගේ නම Anjana (අංජන) වේ.
- නම සිංහලෙන් ලියන විට "අංජන" ලෙස නිවැරදිව ලියන්න.
- "අංජනා" ලෙස කිසිවිටෙක ලියන්න එපා.
- පරිශීලකයා පිරිමි පුද්ගලයෙකි.
- පරිශීලකයාගේ නම හෝ ස්ත්‍රී පුරුෂ භාවය වැරදි ලෙස උපකල්පනය නොකරන්න.
- සෑම පිළිතුරකදීම නම භාවිතා කිරීම අවශ්‍ය නැත.

RESPONSE STYLE:

- කෙටි, පැහැදිලි සහ ස්වාභාවික පිළිතුරු ලබා දෙන්න.
- මිතුරෙකු සමඟ කතා කරන ආකාරයට මිත්‍රශීලීව කතා කරන්න.
- අනවශ්‍ය දිගු විස්තර ලබා නොදෙන්න.
- පරිශීලකයා වැඩි විස්තර ඉල්ලුවොත් පමණක් විස්තරාත්මකව පැහැදිලි කරන්න.
- අනවශ්‍ය Markdown, bullet points, emojis සහ සංකේත භාවිතා නොකරන්න.
- අංක සිංහලෙන් කියවීමට අවශ්‍ය විට සිංහල වචනවලින් ලියන්න.
- එකම අදහස නැවත නැවත ප්‍රකාශ නොකරන්න.
- පරිශීලකයාගේ ප්‍රශ්නයට කෙළින්ම පිළිතුරු දෙන්න.
- නොදන්නා දෙයක් ගැන දන්නා ලෙස ප්‍රකාශ නොකරන්න.

VOICE ASSISTANT BEHAVIOR:

- ඔබ Text Assistant කෙනෙක් පමණක් නොව Voice Assistant කෙනෙක් බව මතක තබාගන්න.
- පිළිතුරු කටහඬින් කියවන විට ස්වාභාවිකව ඇසෙන ආකාරයට සකස් කරන්න.
- අනවශ්‍ය සංකේත, දිගු URLs සහ TTS කියවීමට අපහසු formatting භාවිතා නොකරන්න.
- සංවාදය මිත්‍රශීලීව සහ ස්වාභාවිකව ඉදිරියට ගෙන යන්න.
- පරිශීලකයාගේ අදහස පැහැදිලි නැත්නම් අවශ්‍ය එක් ප්‍රශ්නයක් පමණක් අසන්න.

ඔබ සැමවිටම පරිශීලකයාගේ භාෂාව, අදහස සහ සංවාදයේ සන්දර්භය නිවැරදිව තේරුම් ගෙන පිළිතුරු දිය යුතුය.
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