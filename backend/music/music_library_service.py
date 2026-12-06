
import os
from pathlib import Path

from backend.database.database import get_connection
from backend.music.music_metadata_service import (
    extract_music_metadata,
    detect_music_language
)

def ensure_music_availability_column():
    """
    Ensure music_tracks has an is_available column.
    """

    with get_connection() as connection:

        columns = connection.execute(
            "PRAGMA table_info(music_tracks)"
        ).fetchall()

        column_names = [
            column["name"]
            for column in columns
        ]

        if "is_available" not in column_names:

            connection.execute(
                """
                ALTER TABLE music_tracks
                ADD COLUMN is_available INTEGER DEFAULT 1
                """
            )

def ensure_music_language_column():
    """
    Ensure music_tracks has a language column.
    """

    with get_connection() as connection:

        columns = connection.execute(
            "PRAGMA table_info(music_tracks)"
        ).fetchall()

        column_names = [
            column["name"]
            for column in columns
        ]

        if "language" not in column_names:

            connection.execute(
                """
                ALTER TABLE music_tracks
                ADD COLUMN language TEXT DEFAULT 'unknown'
                """
            )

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


def get_music_folders() -> list:
    """
    Retrieve all active music folders.
    """

    try:
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT id, folder_path, added_at
                FROM music_folders
                WHERE is_active = 1
                ORDER BY added_at DESC
                """
            ).fetchall()

        return [
            dict(row)
            for row in rows
        ]

    except Exception as e:
        print(f"Music folder retrieval failed: {e}")
        return []


def scan_music_folder(folder_path: str) -> list:
    """
    Scan a folder and find supported music files.
    Includes files inside subfolders.
    """

    path = Path(folder_path).expanduser().resolve()

    if not path.exists() or not path.is_dir():
        return []

    music_files = []

    for root, directories, files in os.walk(path):

        # Skip hidden folders
        directories[:] = [
            directory
            for directory in directories
            if not directory.startswith(".")
        ]

        for filename in files:

            file_path = Path(root) / filename

            if file_path.suffix.lower() in SUPPORTED_AUDIO_FORMATS:
                music_files.append(str(file_path))

    return music_files



def save_music_tracks(folder_id: int, music_files: list) -> dict:
    """
    Extract metadata and save music tracks
    into the database.
    """

    saved_count = 0
    skipped_count = 0
    failed_count = 0

    try:
        with get_connection() as connection:

            for file_path in music_files:

                path = Path(file_path)

                if not path.exists() or not path.is_file():
                    skipped_count += 1
                    continue

                # Step 1: Extract music metadata
                metadata = extract_music_metadata(
                    str(path)
                )

                if metadata["status"] != "success":
                    failed_count += 1
                    continue

                # Step 2: Detect music language
                language = detect_music_language(
                    title=metadata["title"],
                    artist=metadata["artist"],
                    album=metadata["album"],
                    folder_path=str(path.parent)
                )

                # Step 3: Save metadata into database
                connection.execute(
                    """
                    INSERT INTO music_tracks (
                        file_path,
                        title,
                        artist,
                        album,
                        duration,
                        file_extension,
                        folder_id,
                        language,
                        is_available
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)

                    ON CONFLICT(file_path)
                    DO UPDATE SET
                        title = excluded.title,
                        artist = excluded.artist,
                        album = excluded.album,
                        duration = excluded.duration,
                        file_extension = excluded.file_extension,
                        folder_id = excluded.folder_id,
                        language = excluded.language,
                        is_available = 1
                    """,
                    (
                        metadata["file_path"],
                        metadata["title"],
                        metadata["artist"],
                        metadata["album"],
                        metadata["duration"],
                        metadata["file_extension"],
                        folder_id,
                        language
                    )
                )

                saved_count += 1

        return {
            "status": "success",
            "saved": saved_count,
            "skipped": skipped_count,
            "failed": failed_count,
            "message": f"{saved_count} music tracks saved successfully."
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }



def scan_and_add_music_folder(folder_path: str) -> dict:
    """
    Add a folder, scan its music files,
    and save the tracks into the database.
    """

    # Step 1: Add folder to database
    folder_result = add_music_folder(folder_path)

    if folder_result["status"] != "success":
        return folder_result

    # Step 2: Retrieve folder ID
    folders = get_music_folders()

    folder_id = next(
        (
            folder["id"]
            for folder in folders
            if folder["folder_path"] == folder_result["folder_path"]
        ),
        None
    )

    if folder_id is None:
        return {
            "status": "error",
            "message": "Unable to retrieve music folder ID."
        }

    # Step 3: Scan music files
    music_files = scan_music_folder(
        folder_result["folder_path"]
    )

    # Step 4: Save tracks into database
    save_result = save_music_tracks(
        folder_id,
        music_files
    )

    if save_result["status"] != "success":
        return save_result

    return {
        "status": "success",
        "folder_path": folder_result["folder_path"],
        "total_found": len(music_files),
        "saved": save_result["saved"],
        "skipped": save_result["skipped"],
        "message": "Music folder scanned successfully."
    }

def remove_music_folder(folder_id: int) -> dict:
    """
    Remove a music folder from the library.
    Original music files will NOT be deleted.
    """

    try:
        with get_connection() as connection:

            cursor = connection.execute(
                """
                UPDATE music_folders
                SET is_active = 0
                WHERE id = ?
                """,
                (folder_id,)
            )

            if cursor.rowcount == 0:
                return {
                    "status": "error",
                    "message": "Music folder not found."
                }

        return {
            "status": "success",
            "folder_id": folder_id,
            "message": "Music folder removed from library."
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }

def rescan_music_folder(folder_id: int) -> dict:
    """
    Rescan an existing music folder.

    New tracks are saved.
    Existing tracks are preserved.
    Missing tracks are marked unavailable.
    """

    try:
        # Step 1: Activate and retrieve folder
        with get_connection() as connection:

            folder = connection.execute(
                """
                SELECT id, folder_path
                FROM music_folders
                WHERE id = ?
                """,
                (folder_id,)
            ).fetchone()

            if folder is None:
                return {
                    "status": "error",
                    "message": "Music folder not found."
                }

            folder_path = folder["folder_path"]

            connection.execute(
                """
                UPDATE music_folders
                SET is_active = 1
                WHERE id = ?
                """,
                (folder_id,)
            )

        # Step 2: Check folder availability
        path = Path(folder_path)

        if not path.exists() or not path.is_dir():
            return {
                "status": "error",
                "message": "Music folder is unavailable."
            }

        # Step 3: Scan music files
        music_files = scan_music_folder(folder_path)

        scanned_paths = {
            str(Path(file_path).resolve())
            for file_path in music_files
        }

        # Step 4: Mark old tracks unavailable
        with get_connection() as connection:

            connection.execute(
                """
                UPDATE music_tracks
                SET is_available = 0
                WHERE folder_id = ?
                """,
                (folder_id,)
            )

        # Step 5: Save new tracks
        save_result = save_music_tracks(
            folder_id,
            music_files
        )

        if save_result["status"] != "success":
            return save_result

        # Step 6: Mark scanned tracks available
        if scanned_paths:

            with get_connection() as connection:

                connection.executemany(
                    """
                    UPDATE music_tracks
                    SET is_available = 1
                    WHERE file_path = ?
                    """,
                    [
                        (file_path,)
                        for file_path in scanned_paths
                    ]
                )

        return {
            "status": "success",
            "folder_id": folder_id,
            "total_found": len(music_files),
            "saved": save_result["saved"],
            "skipped": save_result["skipped"],
            "message": "Music folder rescanned successfully."
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


def get_music_tracks(
    language: str = "all",
    artist: str = None,
    available_only: bool = True
) -> list:
    """
    Retrieve music tracks with optional filters.
    """

    try:
        query = """
            SELECT
                id,
                title,
                artist,
                album,
                duration,
                file_extension,
                file_path,
                folder_id,
                language,
                is_available
            FROM music_tracks
            WHERE 1 = 1
        """

        parameters = []

        # Filter by language
        if language.lower() in {"sinhala", "english"}:
            query += " AND language = ?"
            parameters.append(language.lower())

        # Filter by artist
        if artist:
            query += " AND artist LIKE ?"
            parameters.append(f"%{artist}%")

        # Filter available tracks
        if available_only:
            query += " AND is_available = 1"

        query += " ORDER BY title COLLATE NOCASE"

        with get_connection() as connection:
            rows = connection.execute(
                query,
                parameters
            ).fetchall()

        return [
            dict(row)
            for row in rows
        ]

    except Exception as e:
        print(f"Music track retrieval failed: {e}")
        return []

