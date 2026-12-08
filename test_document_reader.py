
from backend.documents.document_reader import read_document

pdf_path = r"E:\Sinhala_Voice_AI\temp_audio\cover letter.pdf"
docx_path = r"E:\Sinhala_Voice_AI\temp_audio\test.docx"

print("PDF RESULT:")
print(read_document(pdf_path))

print("\nDOCX RESULT:")
print(read_document(docx_path))
