
import os
from pathlib import Path

from backend.database.database import get_connection


# Supported music file formats
SUPPORTED_AUDIO_FORMATS = {
    ".mp3",
    ".wav",
    ".flac",
    ".ogg",
    ".m4a",
    ".aac",
    ".wma",
    ".opus",
}


def add_music_folder(folder_path: str) -> dict:
    """
    Add a music folder to the library database.
    """

    try:
        path = Path(folder_path).expanduser().resolve()

        if not path.exists():
            return {
                "status": "error",
                "message": "Folder does not exist."
            }

        if not path.is_dir():
            return {
                "status": "error",
                "message": "The selected path is not a folder."
            }

        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO music_folders (folder_path)
                VALUES (?)
                ON CONFLICT(folder_path)
                DO UPDATE SET is_active = 1
                """,
                (str(path),)
            )

        return {
            "status": "success",
            "folder_path": str(path),
            "message": "Music folder added successfully."
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }
