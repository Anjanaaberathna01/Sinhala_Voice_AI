
import os
from dotenv import load_dotenv
from google import genai

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_PATH = os.path.join(BASE_DIR, ".env")

load_dotenv(ENV_PATH)

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env file")

client = genai.Client(api_key=API_KEY)


def get_ai_response(message: str) -> str:
    if not message or not message.strip():
        raise ValueError("Message cannot be empty")

    response = client.interactions.create(
        model="gemini-3.8-flash",
        input=message.strip()
    )

    return response.output_text or "සමාවෙන්න, මට පිළිතුරක් ලබා දෙන්න බැරි වුණා."
