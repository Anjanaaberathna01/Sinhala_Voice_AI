from pathlib import Path

from mutagen import File as MutagenFile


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

def extract_music_metadata(file_path: str) -> dict:
    """
    Extract metadata from an audio file.
    """

    path = Path(file_path)

    if not path.exists() or not path.is_file():
        return {
            "status": "error",
            "message": "Music file not found."
        }

    extension = path.suffix.lower()

    if extension not in SUPPORTED_AUDIO_FORMATS:
        return {
            "status": "error",
            "message": "Unsupported audio format."
        }

    try:
        audio = MutagenFile(str(path), easy=True)

        title = path.stem
        artist = None
        album = None
        duration = None

        if audio is not None:

            title = audio.get("title", [title])[0]
            artist = audio.get("artist", [None])[0]
            album = audio.get("album", [None])[0]

            if audio.info:
                duration = round(audio.info.length, 2)

        return {
            "status": "success",
            "title": str(title),
            "artist": str(artist) if artist else None,
            "album": str(album) if album else None,
            "duration": duration,
            "file_extension": extension,
            "file_path": str(path.resolve())
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }

def detect_music_language(
    title: str = "",
    artist: str = "",
    album: str = "",
    folder_path: str = ""
) -> str:
    """
    Detect music language using filename,
    artist, album and folder name hints.

    Returns: sinhala, english or unknown.
    """

    text = " ".join([
        title or "",
        artist or "",
        album or "",
        folder_path or ""
    ]).lower()

    sinhala_keywords = [
        "sinhala",
        "sinhalese",
        "සිංහල",
        "sindu",
        "sinhala songs",
        "sinhala music"
    ]

    english_keywords = [
        "english",
        "english songs",
        "english music",
        "western songs"
    ]

    if any(keyword in text for keyword in sinhala_keywords):
        return "sinhala"

    if any(keyword in text for keyword in english_keywords):
        return "english"

    return "unknown"