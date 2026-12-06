
from pathlib import Path

from backend.services.folder_permission_service import (
    is_folder_authorized
)


def validate_path(target_path: str, must_exist: bool = False) -> dict:
    """
    Validate a file or folder path using ARIA's
    dynamic folder permission database.
    """

    try:
        if not target_path or not str(target_path).strip():
            return {
                "status": "error",
                "message": "Path cannot be empty."
            }

        candidate = Path(target_path).expanduser()

        # Resolve the path to normalize relative paths and
        # prevent directory traversal using ../
        resolved_path = candidate.resolve(strict=False)

        # Check whether the target exists when required.
        if must_exist and not resolved_path.exists():
            return {
                "status": "error",
                "message": "Requested file or folder does not exist."
            }

        # Reject symbolic links in the path.
        current = Path(candidate.anchor)

        for part in candidate.parts[1:]:
            current = current / part

            if current.is_symlink():
                return {
                    "status": "error",
                    "message": "Symbolic links are not allowed."
                }

        permission = is_folder_authorized(str(resolved_path))

        if permission.get("status") != "success":
            return permission

        if not permission.get("authorized"):
            return {
                "status": "error",
                "message": "Access denied. This folder is not authorized."
            }

        return {
            "status": "success",
            "path": str(resolved_path),
            "authorized": True
        }

    except (OSError, ValueError, RuntimeError) as e:
        return {
            "status": "error",
            "message": "Path validation failed.",
            "details": str(e)
        }
