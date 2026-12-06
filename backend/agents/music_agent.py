
from backend.music.music_command_service import detect_music_command

from backend.music.music_search_service import search_music
from backend.music.music_library_service import get_music_tracks
from backend.music.music_player_service import (
    play_music,
    play_queue,
    pause_music,
    resume_music,
    stop_music,
    next_song,
    previous_song
)

from backend.services.volume_service import (
    get_volume,
    set_volume,
    mute_volume,
    unmute_volume
)


def handle_music_command(user_message: str) -> dict:
    """Handle music commands and route them to the correct service."""

    command = detect_music_command(user_message)

    intent = command.get("intent", "none")
    query = command.get("query", "")
    language = command.get("language", "all")
    volume = command.get("volume")

    if intent == "none":
        return {
            "status": "ignored",
            "intent": "none",
            "message": "No music command detected."
        }

    if intent == "search":
        tracks = search_music(query, language=language)

        return {
            "status": "success",
            "intent": intent,
            "total": len(tracks),
            "tracks": tracks,
            "message": "Music search completed."
        }

    if intent == "play":
            
        if query:
            tracks = search_music(query, language=language)

        else:
            tracks = get_music_tracks(language=language)


        if not tracks:
            return {
                "status": "not_found",
                "intent": intent,
                "message": "No matching music tracks found."
            }

        file_paths = [
            track["file_path"] for track in tracks
        ]

        result = play_queue(file_paths)

        return {
            "status": result.get("status", "error"),
            "intent": intent,
            "total_tracks": len(file_paths),
            "tracks": tracks,
            "result": result
        }

    if intent == "pause":
        result = pause_music()

    elif intent == "resume":
        result = resume_music()

    elif intent == "stop":
        result = stop_music()

    elif intent == "next":
        result = next_song()

    elif intent == "previous":
        result = previous_song()

    elif intent == "volume_up":
        current = get_volume()
        result = set_volume(
            min(100, current.get("volume", 50) + 10)
        )

    elif intent == "volume_down":
        current = get_volume()
        result = set_volume(
            max(0, current.get("volume", 50) - 10)
        )

    elif intent == "set_volume":
        result = set_volume(volume)

    elif intent == "mute":
        result = mute_volume()

    elif intent == "unmute":
        result = unmute_volume()

    else:
        return {
            "status": "error",
            "intent": intent,
            "message": "Unsupported music command."
        }

    return {
        "status": result.get("status", "error"),
        "intent": intent,
        "result": result
    }
