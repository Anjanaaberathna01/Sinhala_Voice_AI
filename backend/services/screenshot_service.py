import os
from datetime import datetime
from PIL import ImageGrab

from backend.services.file_security_service import validate_path


def capture_screenshot(save_path: str) -> dict:
    """Capture the full screen and save it to an authorized location."""

    try:
        # Validate the destination path
        validation = validate_path(save_path)

        if (
            validation.get("status") != "success"
            or not validation.get("authorized")
        ):
            return {
                "status": "error",
                "message": "Screenshot destination is not authorized."
            }

        # Use the validated path
        save_path = validation["path"]

        # Ensure the destination has PNG extension
        if not save_path.lower().endswith(".png"):
            return {
                "status": "error",
                "message": "Screenshot must be saved as a PNG file."
            }

        # Prevent accidental overwrite
        if os.path.exists(save_path):
            return {
                "status": "error",
                "message": "A file already exists at this location."
            }

        screenshot = ImageGrab.grab()
        screenshot.save(save_path, format="PNG")

        return {
            "status": "success",
            "message": "Screenshot captured successfully.",
            "file_path": save_path,
            "width": screenshot.width,
            "height": screenshot.height
        }

    except Exception as e:
        return {
            "status": "error",
            "message": "Screenshot capture failed.",
            "details": str(e)
        }