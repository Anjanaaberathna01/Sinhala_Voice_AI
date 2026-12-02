
import sqlite3
from pathlib import Path

# Project root directory
BASE_DIR = Path(__file__).resolve().parents[2]

# Database location
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "assistant.db"


def get_connection():
    """Create and return a SQLite database connection."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():
    """Initialize the Sinhala Voice AI database."""

    with get_connection() as connection:

        connection.executescript("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_message TEXT NOT NULL,
                assistant_response TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS user_memory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                memory_key TEXT NOT NULL,
                memory_value TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                status TEXT DEFAULT 'pending',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                reminder_time DATETIME NOT NULL,
                status TEXT DEFAULT 'pending',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS preferences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                preference_key TEXT NOT NULL UNIQUE,
                preference_value TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS agent_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_name TEXT NOT NULL,
                action TEXT NOT NULL,
                status TEXT,
                details TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_conversations_created
            ON conversations(created_at);

            CREATE INDEX IF NOT EXISTS idx_reminders_time
            ON reminders(reminder_time);
        """)

    print("SQLite Database initialized successfully!")
    print(f"Database location: {DB_PATH}")


def save_conversation(user_message: str, assistant_response: str):
    """Save a user message and AI response to SQLite."""

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO conversations (
                user_message,
                assistant_response
            )
            VALUES (?, ?)
            """,
            (user_message, assistant_response)
        )

        return cursor.lastrowid


def get_recent_conversations(limit: int = 10):
    """Retrieve recent saved conversations."""

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                id,
                user_message,
                assistant_response,
                created_at
            FROM conversations
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,)
        ).fetchall()

        return [dict(row) for row in reversed(rows)]

def clear_conversations():
    """Delete all saved conversations."""
    with get_connection() as connection:
        connection.execute("DELETE FROM conversations")
    return True

def save_memory(memory_key: str, memory_value: str):
    """Save a new memory or update an existing memory."""

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO user_memory (memory_key, memory_value)
            VALUES (?, ?)
            ON CONFLICT(memory_key)
            DO UPDATE SET
                memory_value = excluded.memory_value,
                updated_at = CURRENT_TIMESTAMP
            """,
            (memory_key, memory_value)
        )

    return True


def get_all_memories():
    """Retrieve all saved user memories."""

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT * FROM user_memory
            ORDER BY id ASC
            """
        ).fetchall()

        return [dict(row) for row in rows]


def delete_memory(memory_id: int):
    """Delete a memory using its ID."""

    with get_connection() as connection:
        connection.execute(
            "DELETE FROM user_memory WHERE id = ?",
            (memory_id,)
        )

    return True


def set_preference(key: str, value: str):
    """Save or update a preference."""

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO preferences (preference_key, preference_value)
            VALUES (?, ?)
            ON CONFLICT(preference_key)
            DO UPDATE SET preference_value = excluded.preference_value
            """,
            (key, value)
        )

    return True


def get_preference(key: str, default=None):
    """Retrieve a preference."""

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT preference_value
            FROM preferences
            WHERE preference_key = ?
            """,
            (key,)
        ).fetchone()

        return row["preference_value"] if row else default