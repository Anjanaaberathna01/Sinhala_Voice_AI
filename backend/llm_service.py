import os
import httpx
from dotenv import load_dotenv
from google import genai
from google.genai import types

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
LOCAL_MODEL = os.getenv("LOCAL_MODEL", "gemma4:e4b")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash") # අවශ්‍ය නම් .env එකෙන් වෙනස් කරගන්න
API_KEY = os.getenv("GEMINI_API_KEY")

client = genai.Client(api_key=API_KEY) if API_KEY else None

SYSTEM_INSTRUCTION = """
ඔබ මිත්‍රශීලී සහ දක්ෂ සිංහල Personal Voice AI Assistant කෙනෙක්.

පරිශීලකයා සිංහල, Singlish හෝ සිංහල-ඉංග්‍රීසි මිශ්‍රව කතා කළත්
තේරුම් ගෙන ස්වාභාවික සිංහලෙන් පිළිතුරු දෙන්න.

ඔබේ පිළිතුරු:
- කෙටි, පැහැදිලි සහ ස්වාභාවික විය යුතුයි.
- මිතුරෙකු සමඟ කතා කරන ආකාරයට විය යුතුයි.
- Voice TTS මගින් කියවීමට පහසු විය යුතුයි (ඉංග්‍රීසි වචන පවා සිංහල අකුරෙන් උච්චාරණය වන පරිදි ලියන්න).
- අනවශ්‍ය Markdown, bullet points, emojis සහ සංකේත භාවිත නොකරන්න.
- පරිශීලකයා ඉංග්‍රීසියෙන් පිළිතුරක් ඉල්ලුවොත් පමණක් ඉංග්‍රීසියෙන් පිළිතුරු දෙන්න.
"""

# Conversation memory
_HISTORY: list[dict] = []
MAX_MESSAGES = 12


def _local_reply(history: list[dict]) -> str:
    messages = [{"role": "system", "content": SYSTEM_INSTRUCTION}] + history
    r = httpx.post(
        f"{OLLAMA_URL}/api/chat",
        json={
            "model": LOCAL_MODEL,
            "messages": messages,
            "stream": False,
            "think": False,          # <-- මේක දාන්න
            "keep_alive": "30m",
            "options": {"num_ctx": 4096, "temperature": 0.6},
        },
        timeout=180,  # පළමු call එකේදී model load වෙන්න වෙලා යනවා
    )
    r.raise_for_status()
    return (r.json()["message"]["content"] or "").strip()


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
            http_options=types.HttpOptions(timeout=15000),
        ),
    )
    return (response.text or "").strip()


def generate_reply(user_message: str, private: bool = False) -> str:
    """private=True නම් කෙලින්ම Local model එක පාවිච්චි කරනවා. නැත්නම් Gemini first, fail වුණොත් Local."""
    clean_msg = (user_message or "").strip()
    if not clean_msg:
        return "මට මොකුත් ඇහුණේ නැහැ. ආයෙත් කියන්න පුළුවන්ද?"

    _HISTORY.append({"role": "user", "content": clean_msg})
    window = _HISTORY[-MAX_MESSAGES:]

    reply = ""

    # 1. private=False නම් මුලින්ම Gemini try කරනවා
    if not private:
        try:
            print(f"Trying Gemini first: {GEMINI_MODEL}")
            reply = _gemini_reply(window)
        except Exception as e:
            print(f"Gemini failed ({e}). Falling back to local model...")

    # 2. Gemini fail වුණොත් හෝ private=True නම් Local Ollama පාවිච්චි කරනවා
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