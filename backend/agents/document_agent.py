
import json

from backend.llm_service import generate_auxiliary_reply

from backend.documents.document_translation import translate_document_text
from backend.tts_service import text_to_speech
from backend.documents.pdf_writer import create_pdf_document
from backend.documents.document_reader import read_document
from backend.documents.document_summary import summarize_document
from backend.documents.word_to_pdf import convert_word_to_pdf
from backend.documents.pdf_to_word import convert_pdf_to_word
from backend.documents.document_writer import create_word_document
from backend.documents.document_generation import (
    generate_document_content,
    create_cover_letter_word
)


DOCUMENT_COMMAND_SYSTEM = """
You are ARIA's document command classifier.

Understand:
- Sinhala
- Singlish (Romanized Sinhala)
- English
- Mixed Sinhala-English

Supported intents:
- read_document
- summarize_document
- create_pdf_document
- convert_word_to_pdf
- convert_pdf_to_word
- create_cover_letter
- translate_and_read_document
- translate_and_create_document
- none

Return ONLY valid JSON.

Format:
{
    "intent": "intent_name",
    "file_path": "",
    "destination_path": "",
    "document_title": "",
    "paragraphs": [],
    "detail": "normal",
    "output_language": "auto",
    "job_title": "",
    "job_description": ""
}

General rules:
- Use only paths explicitly provided by the user.
- Never invent file paths.
- For reading and summarizing, file_path is the source document path.
- For conversions, file_path is the source file path.
- For conversions, destination_path is the optional output path.
- For PDF creation, destination_path is the output PDF path.
- If the intent is unclear, use none.

Reading:
- read_document: Read or extract text from an existing PDF or DOCX.

Summarizing:
- summarize_document: Summarize an existing document.
- detail can be short, normal, or detailed.
- output_language defaults to auto.
- Only change output_language if the user explicitly requests
  a different summary language or translation.
- The command language must not determine summary language.

PDF creation:
- create_pdf_document: Create a new PDF document.
- Extract the requested document title.
- Extract all requested content as a list of paragraphs.
- Put the explicitly provided output path in destination_path.
- If no output path is provided, use an empty string.
- If no title is provided, use an empty string.
- If no content is provided, use an empty paragraphs list.
- Do not confuse creating a PDF with reading an existing PDF.

Word to PDF:
- convert_word_to_pdf: Convert an existing Word DOCX to PDF.
- Understand:
  "Convert Word to PDF",
  "Save this Word document as PDF",
  "Word eka PDF karanna",
  "Word file eka PDF ekak widihata save karanna",
  "Word එක PDF කරන්න".
- Put the source Word path in file_path.
- Put the explicitly provided output PDF path in destination_path.
- Never confuse conversion with creating a new PDF.

PDF to Word:
- convert_pdf_to_word: Convert an existing PDF to Word DOCX.
- Understand:
  "Convert PDF to Word",
  "Save this PDF as a Word document",
  "PDF eka Word karanna",
  "PDF eka Word document ekak widihata save karanna",
  "PDF එක Word කරන්න".
- Put the source PDF path in file_path.
- Put the explicitly provided output DOCX path in destination_path.
- Never confuse conversion with reading or summarizing.

Cover Letter:
- The ONLY valid intent for generating a cover letter is
  create_cover_letter.
- Never use create_cover_letter_word or generate_document_content
  as the intent.
- Generate a professional job application cover letter using
  the applicant's existing CV.
- Understand English, Sinhala, Singlish and mixed-language requests.
- file_path must contain the explicitly provided CV file path.
- destination_path must contain the explicitly provided output Word
  document path.
- job_title must contain the target job title.
- job_description must contain the job description supplied by the user.
- output_language defaults to auto unless explicitly requested.
- Never invent CV paths or output paths.
- Never invent qualifications, skills, experience or achievements.
- Use only information supported by the CV.
- Do not confuse this with creating a normal PDF document.

Translation:
- translate_and_read_document:
  Translate an existing English PDF or DOCX document into Sinhala
  and read the translated content aloud using ARIA's Sinhala TTS.

- translate_and_create_document:
  Translate an existing English PDF or DOCX document into Sinhala
  and create a new Word DOCX document containing the translation.

Understand English, Sinhala, Singlish and mixed-language requests.

Examples for translate_and_read_document:
- "Translate my document and read it aloud"
- "Translate this PDF into Sinhala and speak it"
- "Translate karala kiyawanna"
- "Document eka Sinhala walata harawala kiyawanna"
- "සිංහලට පරිවර්තනය කරලා කියවන්න"
- "පරිවර්තනය කරලා මට ඇහෙන්න කියන්න"

Examples for translate_and_create_document:
- "Translate document to Sinhala and create Word file"
- "Translate this PDF and save it as a Word document"
- "Translate karala Word document ekak hadanna"
- "Document eka Sinhala walata harawala Word ekak hadanna"
- "සිංහලට පරිවර්තනය කරලා Word document එකක් හදන්න"
- "පරිවර්තනය කරලා Word file එකක් හදලා දෙන්න"

Translation rules:
- file_path must contain the explicitly provided source PDF or DOCX path.
- destination_path must contain the explicitly provided output DOCX path
  for translate_and_create_document.
- destination_path must be empty for translate_and_read_document
  unless the user explicitly requests another supported output.
- Never invent source or destination paths.
- Never overwrite or modify the original document.
- Translation output language must be Sinhala.
- Do not summarize instead of translating.
- Translate the complete readable document content.
- Do not confuse translation with document summarization.
- Do not confuse translate-and-read with translate-and-create.

Do not mistake the user's command language for
the requested document content language.
"""


def detect_document_command(user_message: str) -> dict:
    prompt = f"""
Analyze this user message and identify the document command.

Extract all relevant information into the JSON fields.

For a cover letter:
- intent must be create_cover_letter.
- file_path is the CV source path.
- destination_path is the output Word document path.
- job_title is the target job title.
- job_description is the supplied job description.
- Do not invent missing information.

User message: {user_message}

Return only valid JSON.
"""

    default_result = {
        "intent": "none",
        "file_path": "",
        "destination_path": "",
        "document_title": "",
        "paragraphs": [],
        "detail": "normal",
        "output_language": "auto",
        "job_title": "",
        "job_description": ""
    }

    try:
        response = generate_auxiliary_reply(
            prompt,
            DOCUMENT_COMMAND_SYSTEM
        )

        if not response:
            return default_result

        cleaned_response = response.strip()

        if cleaned_response.startswith("```"):
            cleaned_response = cleaned_response.replace(
                "```json", ""
            ).replace("```", "").strip()

        result = json.loads(cleaned_response)

        if not isinstance(result, dict):
            return default_result

        message_lower = user_message.lower()

                # ----------------------------------------------
        # Cover letter intent correction
        # ----------------------------------------------
        cover_letter_keywords = [
            "cover letter",
            "coverletter",
            "cover_letter",
            "cover letter ekak",
            "professional cover letter",
            "cover letter ekak hadanna",
            "cover letter ekak liyanna",
            "cover letter ekak denna",
            "cover letter ekak create karanna",
            "cover letter ekak generate karanna",
            "cover letter ekak hadala denna",
            "cover letter එකක්",
            "ආවරණ ලිපියක්"
        ]

        is_cover_letter = any(
            keyword in message_lower
            for keyword in cover_letter_keywords
        )

        if is_cover_letter:
            result["intent"] = "create_cover_letter"

            import re

            title_match = re.search(
                r"job title is\s+(.+?)(?=\s+job description:|$)",
                user_message,
                re.IGNORECASE
            )

            if title_match:
                result["job_title"] = title_match.group(1).strip().rstrip(".")

            description_match = re.search(
                r"job description:\s*(.+?)(?=\s+save the word document at|$)",
                user_message,
                re.IGNORECASE | re.DOTALL
            )

            if description_match:
                result["job_description"] = (
                    description_match.group(1).strip().rstrip(".")
                )

                # ----------------------------------------------
        # Document translation intent correction
        # ----------------------------------------------

        translate_read_keywords = [
            "translate and read",
            "translate and speak",
            "translate document and read",
            "translate document and speak",
            "translate my document and read",
            "translate my document and read it aloud",
            "translate my document and speak",
            "translate my document and speak aloud",
            "translate karala kiyawanna",
            "translate karala kiyanna",
            "sinhala walata harawala kiyawanna",
            "read it aloud in sinhala",
            "read the translation aloud",
            "සිංහලට පරිවර්තනය කරලා කියවන්න",
            "සිංහලට හරවලා කියවන්න",
            "පරිවර්තනය කරලා කියවන්න"
        ]

        translate_create_keywords = [
            "translate and create",
            "translate and save",
            "translate document to sinhala and create",
            "translate document to sinhala and save",
            "translate karala document ekak hadanna",
            "translate karala word ekak hadanna",
            "sinhala translation document ekak hadanna",
            "sinhala word document ekak hadanna",
            "සිංහලට පරිවර්තනය කරලා document එකක් හදන්න",
            "සිංහලට පරිවර්තනය කරලා word එකක් හදන්න",
            "පරිවර්තනය කරලා word document එකක් හදන්න"
        ]

        is_translate_read = any(
            keyword in message_lower
            for keyword in translate_read_keywords
        )

        is_translate_create = any(
            keyword in message_lower
            for keyword in translate_create_keywords
        )

        if not is_cover_letter:
            if is_translate_read:
                result["intent"] = "translate_and_read_document"

            elif is_translate_create:
                result["intent"] = "translate_and_create_document"
        
        # ----------------------------------------------
        # Summary intent correction
        # ----------------------------------------------
        summary_keywords = [
            "summarize",
            "summarise",
            "summary",
            "give me a summary",
            "make a summary",
            "summarize this document",
            "summarize the document",
            "summarize the pdf",
            "document eka summarize",
            "pdf eka summarize",
            "summary ekak denna",
            "summary ekak hadanna",
            "summary ekak karanna",
            "summary ekak liyanna",
            "summary ekak danna",
            "සාරාංශයක්",
            "සාරාංශයක් දෙන්න",
            "සාරාංශයක් හදන්න"
        ]

        if (
            not is_cover_letter
            and any(
                keyword in message_lower
                for keyword in summary_keywords
            )
        ):
            result["intent"] = "summarize_document"

        # ----------------------------------------------
        # Normalize returned fields
        # ----------------------------------------------
        return {
            "intent": result.get("intent", "none"),
            "file_path": result.get("file_path", ""),
            "destination_path": result.get("destination_path", ""),
            "document_title": result.get("document_title", ""),
            "paragraphs": result.get("paragraphs", []),
            "detail": result.get("detail", "normal"),
            "output_language": result.get("output_language", "auto"),
            "job_title": result.get("job_title", ""),
            "job_description": result.get("job_description", "")
        }

    except Exception:
        return default_result


def handle_document_command(user_message: str) -> dict:

    command = detect_document_command(user_message)

    intent = command["intent"]
    file_path = command["file_path"]
    destination_path = command["destination_path"]

    if intent == "none":
        return {
            "status": "ignored",
            "intent": "none",
            "message": "No document command detected."
        }

    # --------------------------------------------------
    # Create a new PDF document
    # --------------------------------------------------
    if intent == "create_pdf_document":

        document_title = command["document_title"]
        paragraphs = command["paragraphs"]

        if not destination_path:
            return {
                "status": "path_required",
                "intent": intent,
                "message": "Please specify where to save the PDF document."
            }

        if not document_title:
            return {
                "status": "title_required",
                "intent": intent,
                "message": "Please specify the PDF document title."
            }

        if not isinstance(paragraphs, list) or not paragraphs:
            return {
                "status": "content_required",
                "intent": intent,
                "message": "Please provide the content for the PDF document."
            }

        result = create_pdf_document(
            file_path=destination_path,
            title=document_title,
            paragraphs=paragraphs
        )

        return {
            "status": result.get("status", "error"),
            "intent": intent,
            "result": result
        }

    # --------------------------------------------------
    # Convert Word to PDF
    # --------------------------------------------------
    if intent == "convert_word_to_pdf":

        if not file_path:
            return {
                "status": "path_required",
                "intent": intent,
                "message": "Please specify the source Word document path."
            }

        result = convert_word_to_pdf(
            word_file_path=file_path,
            pdf_file_path=destination_path
        )

        return {
            "status": result.get("status", "error"),
            "intent": intent,
            "result": result
        }

    # --------------------------------------------------
    # Convert PDF to Word
    # --------------------------------------------------
    if intent == "convert_pdf_to_word":

        if not file_path:
            return {
                "status": "path_required",
                "intent": intent,
                "message": "Please specify the source PDF document path."
            }

        result = convert_pdf_to_word(
            pdf_file_path=file_path,
            word_file_path=destination_path
        )

        return {
            "status": result.get("status", "error"),
            "intent": intent,
            "result": result
        }

    # --------------------------------------------------
    # Create a professional Cover Letter
    # --------------------------------------------------
    if intent == "create_cover_letter":

        job_title = command["job_title"]
        job_description = command["job_description"]
        output_language = command["output_language"]

        if not file_path:
            return {
                "status": "path_required",
                "intent": intent,
                "message": "Please provide the path to your CV."
            }

        if not destination_path:
            return {
                "status": "path_required",
                "intent": intent,
                "message": "Please specify where to save the cover letter Word document."
            }

        if not job_title:
            return {
                "status": "job_title_required",
                "intent": intent,
                "message": "Please provide the target job title."
            }

        if not job_description:
            return {
                "status": "job_description_required",
                "intent": intent,
                "message": "Please provide the job description."
            }

        # Read the applicant's CV.
        cv_result = read_document(file_path)

        if cv_result.get("status") != "success":
            return {
                "status": cv_result.get("status", "error"),
                "intent": intent,
                "message": "Unable to read the supplied CV.",
                "result": cv_result
            }

        cv_text = cv_result.get("text", "")

        if not cv_text or not cv_text.strip():
            return {
                "status": "error",
                "intent": intent,
                "message": "The supplied CV does not contain readable text."
            }

        # Generate the cover letter using ARIA's LLM.
        generated_result = generate_document_content(
            document_type="cover_letter",
            source_text=cv_text,
            job_title=job_title,
            job_description=job_description,
            language=output_language
        )

        if generated_result.get("status") != "success":
            return {
                "status": generated_result.get("status", "error"),
                "intent": intent,
                "message": "Cover letter generation failed.",
                "result": generated_result
            }

        # Save the generated cover letter as a Word document.
        word_result = create_cover_letter_word(
            file_path=destination_path,
            job_title=job_title,
            generated_result=generated_result
        )

        return {
            "status": word_result.get("status", "error"),
            "intent": intent,
            "result": word_result
        }


    # --------------------------------------------------
    # Translate an existing document and read aloud
    # --------------------------------------------------
    if intent == "translate_and_read_document":

        if not file_path:
            return {
                "status": "path_required",
                "intent": intent,
                "message": "Please specify the document to translate."
            }

        # Read the source PDF or DOCX.
        document_result = read_document(file_path)

        if document_result.get("status") != "success":
            return {
                "status": document_result.get("status", "error"),
                "intent": intent,
                "message": "Unable to read the source document.",
                "result": document_result
            }

        source_text = document_result.get("text", "")

        if not source_text.strip():
            return {
                "status": "error",
                "intent": intent,
                "message": "The source document contains no readable text."
            }

        # Translate the document into Sinhala.
        translation_result = translate_document_text(source_text)

        if translation_result.get("status") != "success":
            return {
                "status": translation_result.get("status", "error"),
                "intent": intent,
                "message": "Document translation failed.",
                "result": translation_result
            }

        translated_text = translation_result.get("translated_text", "")

        if not translated_text.strip():
            return {
                "status": "error",
                "intent": intent,
                "message": "Translation returned empty text."
            }

        # Generate Sinhala speech using ARIA's existing TTS.
        try:
            audio_path = text_to_speech(
                text=translated_text,
                voice="female"
            )
        except Exception as e:
            return {
                "status": "error",
                "intent": intent,
                "message": "Sinhala translation succeeded, but speech generation failed.",
                "details": str(e),
                "translated_text": translated_text
            }

        return {
            "status": "success",
            "intent": intent,
            "file_name": document_result.get("file_name"),
            "translated_text": translated_text,
            "audio_path": audio_path,
            "audio_format": "wav"
        }

        # --------------------------------------------------
    # Translate an existing document and create Word file
    # --------------------------------------------------
    if intent == "translate_and_create_document":

        if not file_path:
            return {
                "status": "path_required",
                "intent": intent,
                "message": "Please specify the source document."
            }

        if not destination_path:
            return {
                "status": "path_required",
                "intent": intent,
                "message": "Please specify where to save the Sinhala Word document."
            }

        # Read the original PDF or DOCX.
        document_result = read_document(file_path)

        if document_result.get("status") != "success":
            return {
                "status": document_result.get("status", "error"),
                "intent": intent,
                "message": "Unable to read the source document.",
                "result": document_result
            }

        source_text = document_result.get("text", "")

        if not source_text or not source_text.strip():
            return {
                "status": "error",
                "intent": intent,
                "message": "The source document contains no readable text."
            }

        # Translate the document into Sinhala.
        translation_result = translate_document_text(source_text)

        if translation_result.get("status") != "success":
            return {
                "status": translation_result.get("status", "error"),
                "intent": intent,
                "message": "Document translation failed.",
                "result": translation_result
            }

        translated_text = translation_result.get("translated_text", "")

        if not translated_text or not translated_text.strip():
            return {
                "status": "error",
                "intent": intent,
                "message": "Translation returned empty text."
            }

        # Split translated content into Word paragraphs.
        paragraphs = [
            paragraph.strip()
            for paragraph in translated_text.split("\n\n")
            if paragraph.strip()
        ]

        # Create a new Word document.
        word_result = create_word_document(
            file_path=destination_path,
            title=f"Sinhala Translation - {document_result.get('file_name', 'Document')}",
            paragraphs=paragraphs
        )

        return {
            "status": word_result.get("status", "error"),
            "intent": intent,
            "source_file": document_result.get("file_name"),
            "translated_paragraphs": len(paragraphs),
            "result": word_result
        }

    # --------------------------------------------------
    # Read or summarize an existing document
    # --------------------------------------------------
    if intent in ("read_document", "summarize_document"):

        if not file_path:
            return {
                "status": "path_required",
                "intent": intent,
                "message": "Please specify the document or select a file."
            }

        document_result = read_document(file_path)

        if document_result.get("status") != "success":
            return {
                "status": document_result.get("status", "error"),
                "intent": intent,
                "result": document_result
            }

        if intent == "read_document":
            return {
                "status": "success",
                "intent": intent,
                "result": document_result
            }

        summary_result = summarize_document(
            document_result.get("text", ""),
            language=command["output_language"],
            detail=command["detail"]
        )

        return {
            "status": summary_result.get("status", "error"),
            "intent": intent,
            "result": summary_result
        }

    return {
        "status": "ignored",
        "intent": intent,
        "message": "Unsupported document command."
    }
