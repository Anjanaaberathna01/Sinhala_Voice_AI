from pathlib import Path

from pdf2docx import Converter

from backend.services.file_security_service import validate_path


def convert_pdf_to_word(
    pdf_file_path: str,
    word_file_path: str = ""
) -> dict:
    """
    Convert an authorized PDF file into a Word DOCX document.
    The original PDF will never be modified.
    """

    converter = None
    output_created = False

    try:
        if not pdf_file_path or not str(pdf_file_path).strip():
            return {
                "status": "error",
                "message": "PDF file path is required."
            }

        # Validate the source PDF.
        source_access = validate_path(
            pdf_file_path,
            must_exist=True
        )

        if (
            source_access.get("status") != "success"
            or not source_access.get("authorized")
        ):
            return {
                "status": "error",
                "message": "PDF file is not authorized."
            }

        source_path = Path(source_access["path"])

        if not source_path.is_file():
            return {
                "status": "error",
                "message": "PDF file does not exist."
            }

        if source_path.suffix.lower() != ".pdf":
            return {
                "status": "error",
                "message": "Only PDF files are supported."
            }

        # Limit source PDF size to 20 MB.
        if source_path.stat().st_size > 20 * 1024 * 1024:
            return {
                "status": "error",
                "message": "PDF file exceeds the 20 MB size limit."
            }

        # Use the same folder and filename by default.
        if not word_file_path:
            word_file_path = str(
                source_path.with_suffix(".docx")
            )

        # Validate the destination.
        destination_access = validate_path(word_file_path)

        if (
            destination_access.get("status") != "success"
            or not destination_access.get("authorized")
        ):
            return {
                "status": "error",
                "message": "Word destination is not authorized."
            }

        destination_path = Path(destination_access["path"])

        if destination_path.suffix.lower() != ".docx":
            return {
                "status": "error",
                "message": "Word destination must have a .docx extension."
            }

        if not destination_path.parent.is_dir():
            return {
                "status": "error",
                "message": "Destination folder does not exist."
            }

        if destination_path.exists():
            return {
                "status": "error",
                "message": "A Word file already exists at this location."
            }

        # Convert PDF into DOCX.
        converter = Converter(str(source_path))

        converter.convert(
            str(destination_path),
            start=0,
            end=None
        )

        output_created = destination_path.exists()

        if not output_created:
            return {
                "status": "error",
                "message": "PDF conversion did not create a Word file."
            }

        if destination_path.stat().st_size == 0:
            destination_path.unlink()
            output_created = False

            return {
                "status": "error",
                "message": "Generated Word document is empty."
            }

        return {
            "status": "success",
            "message": "PDF converted to Word successfully.",
            "source_file": source_path.name,
            "word_file": destination_path.name,
            "word_path": str(destination_path),
            "file_size": destination_path.stat().st_size
        }

    except Exception as e:
        return {
            "status": "error",
            "message": "PDF to Word conversion failed.",
            "details": str(e)
        }

    finally:
        if converter is not None:
            try:
                converter.close()
            except Exception:
                pass

        # Remove an incomplete output if conversion failed.
        if (
            output_created
            and "destination_path" in locals()
            and destination_path.exists()
        ):
            # Keep valid output files. Only remove empty partial files.
            try:
                if destination_path.stat().st_size == 0:
                    destination_path.unlink()
            except Exception:
                pass