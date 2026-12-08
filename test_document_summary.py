
from backend.documents.document_summary import summarize_document

sample_text = """
Artificial Intelligence helps businesses automate tasks.
It can analyze data and improve customer services.
"""

commands = [
    ("sinhala", "mata me document eka sinhala walin summary karanna"),
    ("english", "summarize this document in English"),
    ("singlish", "me document eka singlish walin summary karanna")
]

for language, command in commands:
    print(f"\nCOMMAND: {command}")

    result = summarize_document(
        document_text=sample_text,
        language=language,
        detail="normal"
    )

    print("RESULT:", result)
