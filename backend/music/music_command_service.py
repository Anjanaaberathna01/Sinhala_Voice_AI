
import json
import re

from backend.llm_service import generate_auxiliary_reply


MUSIC_COMMAND_SYSTEM = """
You are a multilingual music command classifier
for a personal voice assistant called ARIA.

Understand:
- Sinhala
- Singlish (Romanized Sinhala)
- English
- Mixed Sinhala-English

Identify the user's music command.

Supported intents:

1. play
   Play a song or songs from the music library.

2. search
   Search for a song in the music library without playing it.

3. pause
   Pause the currently playing music.

4. resume
   Resume paused music.

5. stop
   Stop music playback.

6. next
   Play the next song.

7. previous
   Play the previous song.

8. volume_up
   Increase system volume.

9. volume_down
   Decrease system volume.

10. set_volume
    Set system volume to a specific percentage.

11. mute
    Mute system volume.

12. unmute
    Unmute system volume.

13. none
    No music-related command.

Return JSON only using this structure:

{
    "intent": "play",
    "query": "song name",
    "language": "all",
    "volume": null
}

Rules:

- Extract only the actual song name or artist into query.
- For general music requests, query must be empty.
- language must be one of:
  "all", "sinhala", "english".
- If the user requests Sinhala songs, use "sinhala".
- If the user requests English songs, use "english".
- Otherwise use "all".
- For set_volume, extract a number between 0 and 100.
- For all other intents, volume must be null.
- Do not invent song names or volume values.
- Do not confuse YouTube searches with local music library commands.
- If the user does not request a music action, use intent "none".

Examples:

User: Play Arabi Kumari
{"intent":"play","query":"Arabi Kumari","language":"all","volume":null}

User: Sinhala songs play karanna
{"intent":"play","query":"","language":"sinhala","volume":null}

User: Mata Budu Bana Padayak play karanna
{"intent":"play","query":"Budu Bana Padayak","language":"all","volume":null}

User: Search for Iraj songs
{"intent":"search","query":"Iraj","language":"all","volume":null}

User: සින්දුව නවත්වන්න
{"intent":"pause","query":"","language":"all","volume":null}

User: Play the next song
{"intent":"next","query":"","language":"all","volume":null}

User: Volume eka 50% karanna
{"intent":"set_volume","query":"","language":"all","volume":50}

User: Unmute the music
{"intent":"unmute","query":"","language":"all","volume":null}

User: What is the weather today?
{"intent":"none","query":"","language":"all","volume":null}
"""


def detect_music_command(user_message: str) -> dict:
    """Detect music commands in Sinhala, Singlish or English."""

    default_result = {
        "intent": "none",
        "query": "",
        "language": "all",
        "volume": None
    }

    if not user_message or not user_message.strip():
        return default_result

    try:
        response = generate_auxiliary_reply(
            prompt=user_message,
            system_instruction=MUSIC_COMMAND_SYSTEM
        )

        cleaned = response.strip()
        cleaned = re.sub(r"^```(?:json)?", "", cleaned)
        cleaned = re.sub(r"```$", "", cleaned).strip()

        result = json.loads(cleaned)

        allowed_intents = {
            "play", "search", "pause", "resume",
            "stop", "next", "previous",
            "volume_up", "volume_down",
            "set_volume", "mute", "unmute", "none"
        }

        intent = result.get("intent", "none")
        query = result.get("query", "")
        language = result.get("language", "all")
        volume = result.get("volume")

        if intent not in allowed_intents:
            return default_result

        if not isinstance(query, str):
            query = ""

        if language not in {"all", "sinhala", "english"}:
            language = "all"

        if intent == "set_volume":
            if isinstance(volume, bool) or not isinstance(volume, (int, float)):
                return default_result

            if not 0 <= volume <= 100:
                return default_result

            volume = int(volume)

        else:
            volume = None

        return {
            "intent": intent,
            "query": query.strip(),
            "language": language,
            "volume": volume
        }

    except Exception as e:
        print(f"Music command detection error: {e}")
        return default_result
