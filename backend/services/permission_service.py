
from backend.database.database import get_connection


def has_permission(permission_key: str) -> bool:
    """Check whether a device permission has been granted."""

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT is_granted
            FROM device_permissions
            WHERE permission_key = ?
            """,
            (permission_key,)
        ).fetchone()

    return bool(row and row["is_granted"])


def grant_permission(permission_key: str) -> bool:
    """Grant or update a device permission."""

    if not permission_key or not permission_key.strip():
        return False

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO device_permissions (
                permission_key,
                is_granted,
                granted_at,
                revoked_at
            )
            VALUES (?, 1, CURRENT_TIMESTAMP, NULL)
            ON CONFLICT(permission_key)
            DO UPDATE SET
                is_granted = 1,
                granted_at = CURRENT_TIMESTAMP,
                revoked_at = NULL
            """,
            (permission_key,)
        )

    return True


def revoke_permission(permission_key: str) -> bool:
    """Revoke an existing device permission."""

    if not permission_key or not permission_key.strip():
        return False

    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE device_permissions
            SET
                is_granted = 0,
                revoked_at = CURRENT_TIMESTAMP
            WHERE permission_key = ?
            """,
            (permission_key,)
        )

    return cursor.rowcount > 0


def get_permission(permission_key: str):
    """Get details of a device permission."""

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM device_permissions
            WHERE permission_key = ?
            """,
            (permission_key,)
        ).fetchone()

    return dict(row) if row else None
