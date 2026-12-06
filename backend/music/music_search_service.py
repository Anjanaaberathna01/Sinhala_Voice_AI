from backend.database.database import get_connection


def search_music(
    query: str,
    language: str = "all",
    limit: int = 20
) -> list:
    """
    Search music tracks by title, artist, or album.
    """

    if not query or not query.strip():
        return []

    try:
        search_term = f"%{query.strip()}%"

        sql_query = """
            SELECT
                id,
                title,
                artist,
                album,
                duration,
                file_path,
                language
            FROM music_tracks
            WHERE is_available = 1
            AND (
                title LIKE ?
                OR artist LIKE ?
                OR album LIKE ?
            )
        """

        parameters = [
            search_term,
            search_term,
            search_term
        ]

        if language.lower() in {"sinhala", "english"}:
            sql_query += " AND language = ?"
            parameters.append(language.lower())

        sql_query += """
            ORDER BY title COLLATE NOCASE
            LIMIT ?
        """

        parameters.append(max(1, min(limit, 100)))

        with get_connection() as connection:
            rows = connection.execute(
                sql_query,
                parameters
            ).fetchall()

        return [dict(row) for row in rows]

    except Exception as e:
        print(f"Music search failed: {e}")
        return []
