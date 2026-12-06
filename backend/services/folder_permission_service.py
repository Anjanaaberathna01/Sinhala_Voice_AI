
from pathlib import Path

from backend.database.database import get_connection


def authorize_folder(folder_path: str) -> dict:
    """
    Grant ARIA permission to access an existing folder.
    """

    try:
        if not folder_path or not folder_path.strip():
            return {
                "status": "error",
                "message": "Folder path cannot be empty."
            }

        path = Path(folder_path).expanduser().resolve(strict=True)

        if not path.is_dir():
            return {
                "status": "error",
                "message": "Selected path is not a folder."
            }

        normalized_path = str(path)

        with get_connection() as connection:
            existing = connection.execute(
                """
                SELECT id, is_active
                FROM authorized_folders
                WHERE folder_path = ?
                """,
                (normalized_path,)
            ).fetchone()

            if existing:
                if existing["is_active"]:
                    return {
                        "status": "error",
                        "message": "Folder is already authorized."
                    }

                connection.execute(
                    """
                    UPDATE authorized_folders
                    SET is_active = 1
                    WHERE id = ?
                    """,
                    (existing["id"],)
                )

                return {
                    "status": "success",
                    "message": "Folder access restored successfully.",
                    "folder_path": normalized_path
                }

            connection.execute(
                """
                INSERT INTO authorized_folders (folder_path)
                VALUES (?)
                """,
                (normalized_path,)
            )

        return {
            "status": "success",
            "message": "Folder authorized successfully.",
            "folder_path": normalized_path
        }

    except (OSError, ValueError, RuntimeError) as e:
        return {
            "status": "error",
            "message": "Unable to authorize folder.",
            "details": str(e)
        }



def get_authorized_folders() -> dict:
    """
    Retrieve all folders currently authorized for ARIA.
    """

    try:
        with get_connection() as connection:

            rows = connection.execute(
                """
                SELECT id, folder_path, added_at
                FROM authorized_folders
                WHERE is_active = 1
                ORDER BY added_at DESC
                """
            ).fetchall()

        folders = [
            {
                "id": row["id"],
                "folder_path": row["folder_path"],
                "added_at": row["added_at"]
            }
            for row in rows
        ]

        return {
            "status": "success",
            "total": len(folders),
            "folders": folders
        }
    
    except Exception as e:
        return {
            "status": "error",
            "message": "Unable to retrieve authorized folders.",
            "details": str(e)
        }


def revoke_folder_access(folder_id: int) -> dict:
    """
    Revoke ARIA's access to an authorized folder.
    The actual folder is never deleted.
    """

    try:
        with get_connection() as connection:

            existing = connection.execute(
                """
                SELECT id, folder_path, is_active
                FROM authorized_folders
                WHERE id = ?
                """,
                (folder_id,)
            ).fetchone()

            if existing is None:
                return {
                    "status": "error",
                    "message": "Authorized folder not found."
                }

            if not existing["is_active"]:
                return {
                    "status": "error",
                    "message": "Folder access is already revoked."
                }

            connection.execute(
                """
                UPDATE authorized_folders
                SET is_active = 0
                WHERE id = ?
                """,
                (folder_id,)
            )

        return {
            "status": "success",
            "message": "Folder access revoked successfully.",
            "folder_id": folder_id,
            "folder_path": existing["folder_path"]
        }

    except Exception as e:
        return {
            "status": "error",
            "message": "Unable to revoke folder access.",
            "details": str(e)
        }


def is_folder_authorized(target_path: str) -> dict:
    """
    Check whether a target path is inside an active authorized folder.
    """

    try:
        if not target_path or not str(target_path).strip():
            return {
                "status": "error",
                "authorized": False,
                "message": "Path cannot be empty."
            }

        candidate = Path(target_path).expanduser()

        # Reject symbolic links in the target or its parent folders.
        current = candidate

        while True:
            if current.is_symlink():
                return {
                    "status": "error",
                    "authorized": False,
                    "message": "Symbolic links are not allowed."
                }

            if current.parent == current:
                break

            current = current.parent

        resolved_path = candidate.resolve(strict=False)

        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT folder_path
                FROM authorized_folders
                WHERE is_active = 1
                """
            ).fetchall()

        for row in rows:
            root = Path(row["folder_path"]).resolve(strict=False)

            try:
                resolved_path.relative_to(root)

                return {
                    "status": "success",
                    "authorized": True,
                    "folder_path": str(root)
                }

            except ValueError:
                continue

        return {
            "status": "success",
            "authorized": False,
            "message": "Access denied. Folder is not authorized."
        }

    except (OSError, ValueError, RuntimeError) as e:
        return {
            "status": "error",
            "authorized": False,
            "message": "Unable to verify folder permission.",
            "details": str(e)
        }
