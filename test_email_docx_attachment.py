from backend.emails.email_service import create_email_draft

docx_path = r"E:\Sinhala_Voice_AI\temp_audio\ARIA_Sinhala_Translation_Test.docx"

result = create_email_draft(
    to="anjanaaberathna01@gmail.com",
    subject="ARIA DOCX Attachment Test",
    body="This is a test email with a Word document attached.",
    attachments=[docx_path]
)

print("Status:", result["status"])
print("Subject:", result["subject"])
print("Attachments:", result["attachments"])
print("Draft ID:", result["draft_id"])
