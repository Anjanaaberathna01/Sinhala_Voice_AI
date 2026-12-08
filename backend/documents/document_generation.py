
from backend.llm_service import generate_auxiliary_reply
from backend.documents.document_writer import create_word_document

DOCUMENT_WRITING_SYSTEM = """
You are ARIA, a professional document writing assistant.

Your task is to write accurate, professional documents
using information supplied by the user.

Important rules:
- Use only facts provided in the source information.
- Never invent qualifications, work experience,
  education, skills, achievements, or personal details.
- Follow the supplied job description when writing cover letters.
- Highlight relevant experience and skills from the CV.
- Do not copy the entire CV into the cover letter.
- Use a professional, natural writing style.
- Do not include explanations before or after the document.
- Return only the completed document content.
"""


def generate_document_content(
    document_type: str,
    source_text: str,
    job_title: str = "",
    job_description: str = "",
    language: str = "auto"
) -> dict:
    """
    Generate professional document content using ARIA's LLM.
    """

    try:
        if not document_type or not document_type.strip():
            return {
                "status": "error",
                "message": "Document type is required."
            }

        if not source_text or not source_text.strip():
            return {
                "status": "error",
                "message": "Source information is required."
            }

        if document_type == "cover_letter":
            if not job_title.strip():
                return {
                    "status": "error",
                    "message": "Job title is required."
                }

            if not job_description.strip():
                return {
                    "status": "error",
                    "message": "Job description is required."
                }

            task = f"""
Write a professional job application cover letter.

JOB TITLE:
{job_title}

JOB DESCRIPTION:
{job_description}

APPLICANT CV:
{source_text}

The cover letter must:
- Be tailored to this specific job.
- Highlight relevant skills and experience.
- Use only information supported by the CV.
- Avoid invented personal information.
- Be ready to use as a professional cover letter.
"""

        else:
            task = f"""
Write the following document type:
{document_type}

SOURCE INFORMATION:
{source_text}
"""

        language_instruction = {
            "auto": "Use the language most appropriate to the supplied source and request.",
            "english": "Write the document in professional English.",
            "sinhala": "Write the document in natural Sinhala.",
            "singlish": "Write the document in natural Singlish using Roman Sinhala letters."
        }

        instruction = language_instruction.get(
            language,
            language_instruction["auto"]
        )

        prompt = f"""
{task}

OUTPUT LANGUAGE:
{instruction}
"""

        generated_content = generate_auxiliary_reply(
            prompt,
            DOCUMENT_WRITING_SYSTEM
        )

        if not generated_content or not str(generated_content).strip():
            return {
                "status": "error",
                "message": "Unable to generate document content."
            }

        return {
            "status": "success",
            "document_type": document_type,
            "content": str(generated_content).strip(),
            "language": language
        }

    except Exception as e:
        return {
            "status": "error",
            "message": "Document generation failed.",
            "details": str(e)
        }

def create_cover_letter_word(
    file_path: str,
    job_title: str,
    generated_result: dict
) -> dict:
    """
    Save an AI-generated cover letter as a Word document.
    """

    try:
        if not file_path or not file_path.strip():
            return {
                "status": "error",
                "message": "Word document path is required."
            }

        if not job_title or not job_title.strip():
            return {
                "status": "error",
                "message": "Job title is required."
            }

        if not isinstance(generated_result, dict):
            return {
                "status": "error",
                "message": "Invalid generated document result."
            }

        if generated_result.get("status") != "success":
            return {
                "status": "error",
                "message": "Cover letter generation was not successful."
            }

        content = generated_result.get("content", "")

        if not isinstance(content, str) or not content.strip():
            return {
                "status": "error",
                "message": "Cover letter content is empty."
            }

        # Split the generated cover letter into paragraphs.
        paragraphs = [
            paragraph.strip()
            for paragraph in content.split("\n\n")
            if paragraph.strip()
        ]

        if not paragraphs:
            return {
                "status": "error",
                "message": "No valid paragraphs found."
            }

        # Create the Word document using the existing writer.
        result = create_word_document(
            file_path=file_path,
            title="Cover Letter",
            paragraphs=paragraphs
        )

        if result.get("status") != "success":
            return result

        return {
            "status": "success",
            "message": "Cover letter Word document created successfully.",
            "document_type": "cover_letter",
            "job_title": job_title,
            "file_name": result.get("file_name"),
            "file_path": result.get("file_path"),
            "paragraph_count": result.get("paragraph_count")
        }

    except Exception as e:
        return {
            "status": "error",
            "message": "Unable to create cover letter Word document.",
            "details": str(e)
        }