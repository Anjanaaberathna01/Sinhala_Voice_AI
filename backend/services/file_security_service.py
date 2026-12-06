
from pathlib import Path
import os


# Folders ARIA is allowed to access.
# We will add more folders when the permission system is ready.
ALLOWED_ROOTS = [
    Path(r"E:\Sinhala_Voice_AI\temp_audio")
]


def validate_path(target_path: str, must_exist: bool = False) -> dict:
    """
    Check whether a path is inside an allowed folder.
    Also prevent access through symbolic links.
    """

    try:
        if not target_path or not str(target_path).strip():
            return {
                "status": "error",
                "message": "Path cannot be empty."
            }

        candidate = Path(
            os.path.abspath(
                os.path.expanduser(str(target_path))
            )
        )

        # Reject symbolic links in the target or its parent folders.
        current = candidate

        while True:
            if current.is_symlink():
                return {
                    "status": "error",
                    "message": "Symbolic links are not allowed."
                }

            if current.parent == current:
                break

            current = current.parent

        # Resolve the path to detect paths escaping allowed folders.
        resolved_path = candidate.resolve(strict=False)

        allowed = False

        for root in ALLOWED_ROOTS:
            resolved_root = root.expanduser().resolve(strict=False)

            try:
                resolved_path.relative_to(resolved_root)
                allowed = True
                break
            except ValueError:
                continue

        if not allowed:
            return {
                "status": "error",
                "message": "Access denied. This folder is not allowed."
            }

        if must_exist and not candidate.exists():
            return {
                "status": "error",
                "message": "Requested file or folder does not exist."
            }

        return {
            "status": "success",
            "path": str(candidate)
        }

    except (OSError, ValueError, RuntimeError) as e:
        return {
            "status": "error",
            "message": "Path validation failed.",
            "details": str(e)
        }
