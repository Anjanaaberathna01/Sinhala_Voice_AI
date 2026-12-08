
from pathlib import Path

from docx import Document

from backend.services.file_security_service import validate_path

def create_word_document(
    file_path: str,
    title: str,
    paragraphs: list
) -> dict:
    """
    Create a new Word document inside an authorized folder.
    Existing files will never be overwritten.
    """

    try:
        if not file_path or not str(file_path).strip():
            return {
                "status": "error",
                "message": "Document path cannot be empty."
            }

        if not isinstance(title, str):
            return {
                "status": "error",
                "message": "Document title must be text."
            }

        if not isinstance(paragraphs, list):
            return {
                "status": "error",
                "message": "Paragraphs must be provided as a list."
            }

        if not all(isinstance(item, str) for item in paragraphs):
            return {
                "status": "error",
                "message": "Every paragraph must contain text."
            }

        # Validate the destination using ARIA's security system.
        access = validate_path(file_path)

        if (
            access.get("status") != "success"
            or not access.get("authorized")
        ):
            return {
                "status": "error",
                "message": "Document destination is not authorized."
            }

        safe_path = Path(access["path"])

        # Only DOCX files are supported.
        if safe_path.suffix.lower() != ".docx":
            return {
                "status": "error",
                "message": "Only DOCX documents can be created."
            }

        # The destination folder must already exist.
        if not safe_path.parent.is_dir():
            return {
                "status": "error",
                "message": "Destination folder does not exist."
            }

        # Never overwrite an existing document.
        if safe_path.exists():
            return {
                "status": "error",
                "message": "A file already exists at this location."
            }

        # Create the Word document.
        document = Document()

        if title.strip():
            document.add_heading(title, level=1)

        for paragraph in paragraphs:
            document.add_paragraph(paragraph)

        document.save(str(safe_path))

        return {
            "status": "success",
            "message": "Word document created successfully.",
            "file_name": safe_path.name,
            "file_path": str(safe_path),
            "paragraph_count": len(paragraphs)
        }

    except Exception as e:
        return {
            "status": "error",
            "message": "Unable to create Word document.",
            "details": str(e)
        }

