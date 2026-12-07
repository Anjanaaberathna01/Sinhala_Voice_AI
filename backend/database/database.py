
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

                CREATE TABLE IF NOT EXISTS pending_memory_deletion (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                memory_ids TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            
                CREATE TABLE IF NOT EXISTS pending_task_deletion (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                task_ids TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

                CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                status TEXT DEFAULT 'pending',
                priority TEXT DEFAULT 'medium',
                due_date DATETIME,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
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

            CREATE TABLE IF NOT EXISTS music_folders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                folder_path TEXT NOT NULL UNIQUE,
                is_active INTEGER DEFAULT 1,
                added_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS authorized_folders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                folder_path TEXT NOT NULL UNIQUE,
                is_active INTEGER DEFAULT 1,
                added_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );


            CREATE TABLE IF NOT EXISTS device_permissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                permission_key TEXT NOT NULL UNIQUE,
                is_granted INTEGER NOT NULL DEFAULT 0,
                granted_at DATETIME,
                revoked_at DATETIME
            );

            CREATE TABLE IF NOT EXISTS music_tracks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_path TEXT NOT NULL UNIQUE,
                title TEXT,
                artist TEXT,
                album TEXT,
                duration REAL,
                file_extension TEXT,
                folder_id INTEGER,
                scanned_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (folder_id)
                    REFERENCES music_folders(id)
                    ON DELETE SET NULL
            );

            CREATE INDEX IF NOT EXISTS idx_music_tracks_title
            ON music_tracks(title);

            CREATE INDEX IF NOT EXISTS idx_music_tracks_artist
            ON music_tracks(artist);


            CREATE INDEX IF NOT EXISTS idx_conversations_created
            ON conversations(created_at);

            CREATE INDEX IF NOT EXISTS idx_reminders_time
            ON reminders(reminder_time);
        """)

            # Upgrade existing tasks table safely
        task_columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(tasks)"
            ).fetchall()
        }

        if "priority" not in task_columns:
            connection.execute(
                "ALTER TABLE tasks ADD COLUMN priority TEXT DEFAULT 'medium'"
            )

        if "due_date" not in task_columns:
            connection.execute(
                "ALTER TABLE tasks ADD COLUMN due_date DATETIME"
            )

        if "updated_at" not in task_columns:
            connection.execute(
                "ALTER TABLE tasks ADD COLUMN updated_at DATETIME"
            )

            connection.execute(
                """
                UPDATE tasks
                SET updated_at = CURRENT_TIMESTAMP
                WHERE updated_at IS NULL
                """
            )

        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_tasks_due_date ON tasks(due_date)"
        )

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

def save_pending_memory_deletion(memory_ids: list[int]):
    """Save memory IDs awaiting user confirmation."""

    ids_text = ",".join(str(memory_id) for memory_id in memory_ids)

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO pending_memory_deletion (id, memory_ids)
            VALUES (1, ?)
            ON CONFLICT(id)
            DO UPDATE SET
                memory_ids = excluded.memory_ids,
                created_at = CURRENT_TIMESTAMP
            """,
            (ids_text,)
        )

    return True


def get_pending_memory_deletion():
    """Retrieve memory IDs awaiting confirmation."""

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT memory_ids
            FROM pending_memory_deletion
            WHERE id = 1
            """
        ).fetchone()

    if not row or not row["memory_ids"]:
        return []

    return [
        int(memory_id)
        for memory_id in row["memory_ids"].split(",")
        if memory_id.strip().isdigit()
    ]


def clear_pending_memory_deletion():
    """Clear the pending memory deletion request."""

    with get_connection() as connection:
        connection.execute(
            "DELETE FROM pending_memory_deletion WHERE id = 1"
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


def create_task(title, description=None, priority="medium", due_date=None):
    """Create a new task and return its ID."""
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            INSERT INTO tasks (title, description, priority, due_date)
            VALUES (?, ?, ?, ?)
            """,
            (title, description, priority, due_date)
        )

        connection.commit()
        return cursor.lastrowid

    finally:
        connection.close()


def get_tasks(status="all"):
    """Get all tasks or filter tasks by status."""
    connection = get_connection()

    try:
        if status == "all":
            rows = connection.execute(
                "SELECT * FROM tasks ORDER BY created_at DESC"
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT * FROM tasks
                WHERE status = ?
                ORDER BY created_at DESC
                """,
                (status,)
            ).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()


def get_task(task_id):
    """Get a single task by ID."""
    connection = get_connection()

    try:
        row = connection.execute(
            "SELECT * FROM tasks WHERE id = ?",
            (task_id,)
        ).fetchone()

        return dict(row) if row else None

    finally:
        connection.close()


def update_task(task_id, title=None, description=None,
                status=None, priority=None, due_date=None):
    """Update task details."""
    fields = {
        "title": title,
        "description": description,
        "status": status,
        "priority": priority,
        "due_date": due_date
    }

    updates = {
        key: value
        for key, value in fields.items()
        if value is not None
    }

    if not updates:
        return False

    updates["updated_at"] = None

    set_clause = ", ".join(
        f"{column} = ?" if value is not None
        else f"{column} = CURRENT_TIMESTAMP"
        for column, value in updates.items()
    )

    values = [
        value for value in updates.values()
        if value is not None
    ]

    values.append(task_id)

    connection = get_connection()

    try:
        cursor = connection.execute(
            f"""
            UPDATE tasks
            SET {set_clause}
            WHERE id = ?
            """,
            values
        )

        connection.commit()
        return cursor.rowcount > 0

    finally:
        connection.close()


def delete_task(task_id):
    """Delete a task by ID."""
    connection = get_connection()

    try:
        cursor = connection.execute(
            "DELETE FROM tasks WHERE id = ?",
            (task_id,)
        )

        connection.commit()
        return cursor.rowcount > 0

    finally:
        connection.close()

def save_pending_task_deletion(task_ids: list[int]):
    """Save task IDs awaiting user confirmation."""

    ids_text = ",".join(str(task_id) for task_id in task_ids)

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO pending_task_deletion (id, task_ids)
            VALUES (1, ?)
            ON CONFLICT(id)
            DO UPDATE SET
                task_ids = excluded.task_ids,
                created_at = CURRENT_TIMESTAMP
            """,
            (ids_text,)
        )

    return True


def get_pending_task_deletion():
    """Retrieve task IDs awaiting confirmation."""

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT task_ids
            FROM pending_task_deletion
            WHERE id = 1
            """
        ).fetchone()

    if not row or not row["task_ids"]:
        return []

    return [
        int(task_id)
        for task_id in row["task_ids"].split(",")
        if task_id.strip().isdigit()
    ]


def clear_pending_task_deletion():
    """Clear the pending task deletion request."""

    with get_connection() as connection:
        connection.execute(
            "DELETE FROM pending_task_deletion WHERE id = 1"
        )

    return True