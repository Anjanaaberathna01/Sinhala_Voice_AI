import os
from pathlib import Path
import vlc
import threading

# VLC installation paths
VLC_PATH = r"C:\Program Files\VideoLAN\VLC"
VLC_PLUGIN_PATH = os.path.join(VLC_PATH, "plugins")

# Make VLC DLL files available to Python
vlc_dll_handle = None

if hasattr(os, "add_dll_directory"):
    vlc_dll_handle = os.add_dll_directory(VLC_PATH)

# Set VLC plugin directory
os.environ["VLC_PLUGIN_PATH"] = VLC_PLUGIN_PATH

# Initialize VLC engine
vlc_instance = vlc.Instance()

# Create a reusable media player
media_player = vlc_instance.media_player_new()

# Current music information
current_music = None

# Music playback queue
music_queue = []

# Current queue position
queue_index = -1


def play_music(file_path: str) -> dict:
    """
    Play a music file using VLC.
    """

    global current_music

    try:
        if not os.path.isfile(file_path):
            return {
                "status": "error",
                "message": "Music file not found."
            }

        # Convert file path to absolute path
        file_path = os.path.abspath(file_path)

        # Create VLC media object
        media = vlc_instance.media_new(file_path)

        # Load media into player
        media_player.set_media(media)

        # Start playback
        result = media_player.play()

        if result == -1:
            return {
                "status": "error",
                "message": "Unable to start music playback."
            }

        current_music = file_path

        return {
            "status": "success",
            "file_path": file_path,
            "message": "Music playback started."
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }

def pause_music() -> dict:
    """Pause currently playing music."""

    try:
        if not media_player.is_playing():
            return {
                "status": "error",
                "message": "No music is currently playing."
            }

        media_player.pause()

        return {
            "status": "success",
            "message": "Music paused."
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


def resume_music() -> dict:
    """Resume paused music playback."""

    try:
        if not current_music:
            return {
                "status": "error",
                "message": "No music is selected."
            }

        if media_player.is_playing():
            return {
                "status": "error",
                "message": "Music is already playing."
            }

        media_player.play()

        return {
            "status": "success",
            "message": "Music playback resumed."
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


def stop_music() -> dict:
    """Stop current music playback."""

    global current_music

    try:
        if not current_music:
            return {
                "status": "error",
                "message": "No music is selected."
            }

        media_player.stop()

        current_music = None

        return {
            "status": "success",
            "message": "Music stopped."
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


def next_song() -> dict:
    """Play the next song in the music queue."""

    global queue_index

    try:
        if not music_queue:
            return {
                "status": "error",
                "message": "Music queue is empty."
            }

        if queue_index >= len(music_queue) - 1:
            return {
                "status": "error",
                "message": "No next song available."
            }

        queue_index += 1

        result = play_music(music_queue[queue_index])

        if result["status"] != "success":
            queue_index -= 1
            return result

        return {
            "status": "success",
            "current_index": queue_index,
            "file_path": current_music,
            "message": "Playing next song."
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


def previous_song() -> dict:
    """Play the previous song in the music queue."""

    global queue_index

    try:
        if not music_queue:
            return {
                "status": "error",
                "message": "Music queue is empty."
            }

        if queue_index <= 0:
            return {
                "status": "error",
                "message": "No previous song available."
            }

        queue_index -= 1

        result = play_music(music_queue[queue_index])

        if result["status"] != "success":
            queue_index += 1
            return result

        return {
            "status": "success",
            "current_index": queue_index,
            "file_path": current_music,
            "message": "Playing previous song."
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


def set_music_queue(file_paths: list) -> dict:
    """Set a new music playback queue."""

    global music_queue, queue_index, current_music

    try:
        if not isinstance(file_paths, list):
            return {
                "status": "error",
                "message": "Music queue must be a list."
            }

        # Keep only existing audio files
        valid_files = [
            os.path.abspath(path)
            for path in file_paths
            if isinstance(path, str)
            and os.path.isfile(path)
            and Path(path).suffix.lower() in {
                ".mp3", ".wav", ".flac", ".ogg",
                ".m4a", ".aac", ".wma", ".opus"
            }
        ]

        if not valid_files:
            return {
                "status": "error",
                "message": "No valid music files found."
            }

        # Stop previous playback
        media_player.stop()

        # Set the new queue
        music_queue = valid_files
        queue_index = 0
        current_music = None

        return {
            "status": "success",
            "total_tracks": len(music_queue),
            "queue": music_queue,
            "message": "Music queue created successfully."
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


def play_queue(file_paths: list) -> dict:
    """Set the music queue and play the first track."""

    try:
        # Create a new music queue
        queue_result = set_music_queue(file_paths)

        if queue_result["status"] != "success":
            return queue_result

        # Get the first song
        first_song = music_queue[queue_index]

        # Play the first song
        playback_result = play_music(first_song)

        if playback_result["status"] != "success":
            return playback_result

        return {
            "status": "success",
            "total_tracks": len(music_queue),
            "current_index": queue_index,
            "current_music": current_music,
            "message": "Music queue created and playback started."
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }



def _play_next_from_event():
    """Play the next song outside VLC's event thread."""

    global current_music

    try:
        result = next_song()

        if result.get("status") == "success":
            print("Auto Next:", result.get("file_path"))

        else:
            media_player.stop()
            current_music = None
            print("Music queue finished.")

    except Exception as e:
        print(f"Auto Next failed: {e}")


def on_track_finished(event):
    """Handle VLC's end-of-track event."""

    print("VLC Event: Current track finished.")

    threading.Thread(
        target=_play_next_from_event,
        daemon=True
    ).start()

# Register VLC's end-of-track event.
event_manager = media_player.event_manager()

event_manager.event_attach(
    vlc.EventType.MediaPlayerEndReached,
    on_track_finished
)


