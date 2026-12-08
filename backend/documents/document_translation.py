
from backend.llm_service import generate_auxiliary_reply



TRANSLATION_SYSTEM = """
You are ARIA, an expert English-to-Sinhala translator.

STRICT LANGUAGE REQUIREMENT:
- Output MUST use Sinhala script (සිංහල අක්ෂර) only.
- NEVER use Bengali, Hindi, Devanagari, or any other script.
- Every translated sentence must be natural Sinhala.
- Translate the complete input without summarizing.
- Preserve names, numbers, dates, headings and meaning.
- Do not add explanations.
- Return only the Sinhala translation.
- Use Sinhala characters for all Sinhala words.
- For English technical terms, use their Sinhala phonetic spelling
  when appropriate (e.g. Python = පයිතන්).
- Never insert Bengali characters into Sinhala sentences.
- Before returning, check that the entire translation uses Sinhala script.

Example:
English: My name is John. I am a Python developer.
Sinhala: මගේ නම ජෝන්. මම පයිතන් සංවර්ධකයෙක්.
"""



def translate_document_text(text: str) -> dict:
    """
    Translate English document text into Sinhala.
    """

    try:
        if not text or not text.strip():
            return {
                "status": "error",
                "message": "Document text cannot be empty."
            }

        # Split long documents into manageable chunks.
        chunk_size = 3000
        chunks = [
            text[i:i + chunk_size]
            for i in range(0, len(text), chunk_size)
        ]

        translated_chunks = []

        for chunk in chunks:
            translated = generate_auxiliary_reply(
                prompt=chunk,
                system_instruction=TRANSLATION_SYSTEM
            )

            if not translated or not translated.strip():
                return {
                    "status": "error",
                    "message": "Document translation failed."
                }

            translated_chunks.append(translated.strip())

        return {
            "status": "success",
            "translated_text": "\n\n".join(translated_chunks),
            "chunk_count": len(chunks)
        }

    except Exception as e:
        return {
            "status": "error",
            "message": "Unable to translate the document.",
            "details": str(e)
        }
