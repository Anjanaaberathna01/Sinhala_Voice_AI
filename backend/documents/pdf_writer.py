
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer
)
from xml.sax.saxutils import escape

from backend.services.file_security_service import validate_path


MAX_PDF_SIZE = 20 * 1024 * 1024

FONT_PATH = (
    Path(__file__).parent
    / "fonts"
    / "NotoSansSinhala-Regular.ttf"
)

FONT_NAME = "NotoSansSinhala"


def register_sinhala_font():
    if not FONT_PATH.is_file():
        raise FileNotFoundError(
            f"Sinhala font not found: {FONT_PATH}"
        )

    if FONT_NAME not in pdfmetrics.getRegisteredFontNames():
        font = TTFont(
            FONT_NAME,
            str(FONT_PATH),
            shapable=True
        )
        pdfmetrics.registerFont(font)


def create_pdf_document(
    file_path: str,
    title: str,
    paragraphs: list
) -> dict:
    """Create a PDF inside an authorized folder with Sinhala shaping."""

    try:
        if not file_path or not str(file_path).strip():
            return {
                "status": "error",
                "message": "PDF file path cannot be empty."
            }

        if not title or not title.strip():
            return {
                "status": "error",
                "message": "Document title cannot be empty."
            }

        if not isinstance(paragraphs, list) or not paragraphs:
            return {
                "status": "error",
                "message": "At least one paragraph is required."
            }

        if not all(isinstance(p, str) for p in paragraphs):
            return {
                "status": "error",
                "message": "All paragraphs must be strings."
            }

        target = Path(file_path).expanduser()

        if target.suffix.lower() != ".pdf":
            return {
                "status": "error",
                "message": "Output file must have a .pdf extension."
            }

        if target.exists():
            return {
                "status": "error",
                "message": "File already exists. Overwriting is not allowed."
            }

        access = validate_path(
            str(target),
            must_exist=False
        )

        if (
            access.get("status") != "success"
            or not access.get("authorized")
        ):
            return {
                "status": "error",
                "message": "PDF destination is not authorized."
            }

        safe_path = Path(access["path"])

        if not safe_path.parent.is_dir():
            return {
                "status": "error",
                "message": "Destination folder does not exist."
            }

        register_sinhala_font()

        styles = getSampleStyleSheet()

        styles["Title"].fontName = FONT_NAME
        styles["Title"].shaping = True

        styles["BodyText"].fontName = FONT_NAME
        styles["BodyText"].shaping = True

        story = [
            Paragraph(
                escape(title).replace("\n", "<br/>"),
                styles["Title"]
            ),
            Spacer(1, 8 * mm)
        ]

        for paragraph in paragraphs:
            story.append(
                Paragraph(
                    escape(paragraph).replace("\n", "<br/>"),
                    styles["BodyText"]
                )
            )
            story.append(Spacer(1, 4 * mm))

        document = SimpleDocTemplate(
            str(safe_path),
            pagesize=A4,
            rightMargin=20 * mm,
            leftMargin=20 * mm,
            topMargin=20 * mm,
            bottomMargin=20 * mm
        )

        document.build(story)

        if safe_path.stat().st_size > MAX_PDF_SIZE:
            safe_path.unlink(missing_ok=True)
            return {
                "status": "error",
                "message": "Generated PDF exceeds the 20 MB limit."
            }

        return {
            "status": "success",
            "message": "PDF document created successfully.",
            "file_name": safe_path.name,
            "file_path": str(safe_path),
            "paragraph_count": len(paragraphs),
            "file_size": safe_path.stat().st_size
        }

    except Exception as e:
        return {
            "status": "error",
            "message": "Unable to create PDF document.",
            "details": str(e)
        }
