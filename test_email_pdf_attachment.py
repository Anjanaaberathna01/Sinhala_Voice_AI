from backend.emails.email_service import create_email_draft

pdf_path = r"E:\Sinhala_Voice_AI\temp_audio\ARIA_Agent_PDF_Test.pdf"

result = create_email_draft(
    to="anjanaaberathna01@gmail.com",
    subject="ARIA PDF Attachment Test",
    body="This is a test email with a PDF attachment.",
    attachments=[pdf_path]
)

print("Status:", result["status"])
print("Subject:", result["subject"])
print("Attachments:", result["attachments"])
print("Draft ID:", result["draft_id"])
