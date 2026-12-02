import os
import json
import importlib
import threading
import time
import urllib.request

from dotenv import load_dotenv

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

# Conversation memory (දැනට සියලු clients අතර shared)
_HISTORY: list[dict] = []
MAX_MESSAGES = 12

_lock = threading.Lock()
_gemini_blocked_until = 0.0


def clear_history() -> None:
    """සංවාද මතකය මකනවා."""
    with _lock:
        _HISTORY.clear()


def _build_window() -> list[dict]:
    """අන්තිම MAX_MESSAGES messages ගන්නවා, ඒත් සැමවිටම 'user' message එකකින් පටන් ගන්නවා."""
    window = list(_HISTORY[-MAX_MESSAGES:])
    while window and window[0]["role"] != "user":
        window.pop(0)
    return window


def _local_reply(history: list[dict]) -> str:
    messages = [{"role": "system", "content": SYSTEM_INSTRUCTION}] + history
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


def _gemini_reply(history: list[dict]) -> str:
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
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=0.6,
        ),
    )
    return (response.text or "").strip()


def generate_reply(user_message: str, private: bool = False) -> str:
    """
    private=True  -> කෙලින්ම Local (Ollama) පමණයි, Gemini එකට කිසිවක් යන්නේ නැහැ.
    private=False -> Gemini first, fail වුණොත් Local.
    """
    global _gemini_blocked_until

    clean_msg = (user_message or "").strip()
    if not clean_msg:
        return "මට මොකුත් ඇහුණේ නැහැ. ආයෙත් කියන්න පුළුවන්ද?"

    with _lock:
        _HISTORY.append({"role": "user", "content": clean_msg})
        del _HISTORY[:-MAX_MESSAGES]  # history අසීමිතව වැඩි වීම නවත්වනවා
        window = _build_window()

        reply = ""

        # 1. Gemini first (private නොවන, key එක තියෙන, cooldown එකේ නැති විට)
        use_gemini = (
            not private
            and not FORCE_LOCAL
            and client is not None
            and time.time() >= _gemini_blocked_until
        )
        if use_gemini:
            try:
                print(f"Trying Gemini first: {GEMINI_MODEL}")
                reply = _gemini_reply(window)
            except Exception as e:
                _gemini_blocked_until = time.time() + GEMINI_COOLDOWN_SECONDS
                print(
                    f"Gemini failed ({e}). "
                    f"Local model පාවිච්චි කරනවා, Gemini නැවත try කරන්නේ "
                    f"තත්පර {GEMINI_COOLDOWN_SECONDS}කින් පසුව."
                )

        # 2. Gemini නැත්නම් / fail වුණොත් / private නම් Local Ollama
        if not reply:
            try:
                print(f"Using local model: {LOCAL_MODEL}")
                reply = _local_reply(window)
            except Exception as e:
                print(f"Local model failed: {e}")

        # 3. දෙකම fail වුණොත්
        if not reply:
            _HISTORY.pop()  # අසාර්ථක turn එක history එකෙන් අයින් කරනවා
            return "සමාවෙන්න, දැන් පිළිතුරක් දෙන්න බැහැ. ආයෙත් උත්සාහ කරමුද?"

        _HISTORY.append({"role": "assistant", "content": reply})
        return reply