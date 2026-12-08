
from backend.documents.document_writer import create_word_document

result = create_word_document(
    file_path=r"E:\Sinhala_Voice_AI\temp_audio\ARIA_Test_Document.docx",
    title="ARIA Document Writer Test",
    paragraphs=[
        "This is a test document created by ARIA.",
        "Document Writer is working successfully.",
        "මෙය ARIA විසින් නිර්මාණය කරන ලද පරීක්ෂණ ලේඛනයකි."
    ]
)

print(result)
