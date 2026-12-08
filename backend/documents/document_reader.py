
from pathlib import Path

from pypdf import PdfReader
from docx import Document

from backend.services.file_security_service import validate_path


MAX_DOCUMENT_SIZE = 20 * 1024 * 1024  # 20 MB


def read_document(file_path: str) -> dict:
    """
    Safely read text from authorized PDF and DOCX documents.
    """

    try:
        if not file_path or not str(file_path).strip():
            return {
                "status": "error",
                "message": "Document path cannot be empty."
            }

        # Validate access using ARIA's existing security system.
        access = validate_path(
            file_path,
            must_exist=True
        )

        if (
            access.get("status") != "success"
            or not access.get("authorized")
        ):
            return {
                "status": "error",
                "message": "Document path is not authorized."
            }

        safe_path = Path(access["path"])

        if not safe_path.is_file():
            return {
                "status": "error",
                "message": "The requested path is not a file."
            }

        # Check document size before reading.
        if safe_path.stat().st_size > MAX_DOCUMENT_SIZE:
            return {
                "status": "error",
                "message": "Document exceeds the 20 MB size limit."
            }

        extension = safe_path.suffix.lower()

        # Read PDF documents.
        if extension == ".pdf":
            reader = PdfReader(str(safe_path))

            if reader.is_encrypted:
                return {
                    "status": "error",
                    "message": "Encrypted PDF documents are not supported."
                }

            pages = []
            for page in reader.pages:
                pages.append(page.extract_text() or "")

            return {
                "status": "success",
                "file_name": safe_path.name,
                "file_type": "pdf",
                "page_count": len(pages),
                "text": "\n".join(pages)
            }

        # Read Word documents.
        elif extension == ".docx":
            document = Document(str(safe_path))

            paragraphs = [
                paragraph.text
                for paragraph in document.paragraphs
                if paragraph.text.strip()
            ]

            return {
                "status": "success",
                "file_name": safe_path.name,
                "file_type": "docx",
                "paragraph_count": len(paragraphs),
                "text": "\n".join(paragraphs)
            }

        else:
            return {
                "status": "error",
                "message": "Unsupported document format. Use PDF or DOCX."
            }

    except Exception as e:
        return {
            "status": "error",
            "message": "Unable to read the document.",
            "details": str(e)
        }
