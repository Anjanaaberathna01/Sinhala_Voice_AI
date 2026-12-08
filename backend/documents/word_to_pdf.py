
import os
from pathlib import Path

import pythoncom
import win32com.client

from backend.services.file_security_service import validate_path


def convert_word_to_pdf(
    word_file_path: str,
    pdf_file_path: str = ""
) -> dict:
    """
    Convert an authorized Word DOCX file into PDF
    using Microsoft Word.
    Original Word file will never be modified.
    """

    word_app = None
    document = None
    initialized_com = False

    try:
        if not word_file_path or not str(word_file_path).strip():
            return {
                "status": "error",
                "message": "Word file path is required."
            }

        # Validate the source Word document.
        source_access = validate_path(
            word_file_path,
            must_exist=True
        )

        if (
            source_access.get("status") != "success"
            or not source_access.get("authorized")
        ):
            return {
                "status": "error",
                "message": "Word file is not authorized."
            }

        source_path = Path(source_access["path"])

        if not source_path.is_file():
            return {
                "status": "error",
                "message": "Word file does not exist."
            }

        if source_path.suffix.lower() != ".docx":
            return {
                "status": "error",
                "message": "Only DOCX files are supported."
            }

        # If no PDF path is supplied, use the same folder
        # and filename as the original Word document.
        if not pdf_file_path:
            pdf_file_path = str(
                source_path.with_suffix(".pdf")
            )

        # Validate the PDF destination.
        destination_access = validate_path(pdf_file_path)

        if (
            destination_access.get("status") != "success"
            or not destination_access.get("authorized")
        ):
            return {
                "status": "error",
                "message": "PDF destination is not authorized."
            }

        destination_path = Path(destination_access["path"])

        if destination_path.suffix.lower() != ".pdf":
            return {
                "status": "error",
                "message": "PDF destination must have a .pdf extension."
            }

        if not destination_path.parent.is_dir():
            return {
                "status": "error",
                "message": "PDF destination folder does not exist."
            }

        if destination_path.exists():
            return {
                "status": "error",
                "message": "A PDF file already exists at this location."
            }

        # Initialize Windows COM automation.
        pythoncom.CoInitialize()
        initialized_com = True

        # Start Microsoft Word in the background.
        word_app = win32com.client.DispatchEx(
            "Word.Application"
        )

        word_app.Visible = False
        word_app.DisplayAlerts = 0

        # Open the original document as read-only.
        document = word_app.Documents.Open(
            FileName=str(source_path),
            ReadOnly=True,
            AddToRecentFiles=False
        )

        # Export as PDF (17 = PDF format).
        document.ExportAsFixedFormat(
            OutputFileName=str(destination_path),
            ExportFormat=17
        )

        if not destination_path.is_file():
            return {
                "status": "error",
                "message": "PDF conversion did not create the output file."
            }

        if destination_path.stat().st_size == 0:
            destination_path.unlink()

            return {
                "status": "error",
                "message": "Generated PDF file is empty."
            }

        return {
            "status": "success",
            "message": "Word document converted to PDF successfully.",
            "source_file": source_path.name,
            "pdf_file": destination_path.name,
            "pdf_path": str(destination_path),
            "file_size": destination_path.stat().st_size
        }

    except Exception as e:
        return {
            "status": "error",
            "message": "Word to PDF conversion failed.",
            "details": str(e)
        }

    finally:
        if document is not None:
            try:
                document.Close(SaveChanges=False)
            except Exception:
                pass

        if word_app is not None:
            try:
                word_app.Quit()
            except Exception:
                pass

        if initialized_com:
            pythoncom.CoUninitialize()
