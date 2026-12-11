from backend.emails.email_service import create_email_draft

try:
    result = create_email_draft(
        to="anjanaaberathna01@gmail.com",
        subject="Unauthorized Attachment Test",
        body="This should not be created.",
        attachments=[
            r"E:\ARIA_Unauthorized_Test\secret_test.txt"
        ]
    )
    print("UNEXPECTED RESULT:", result)

except PermissionError as e:
    print("SECURITY TEST PASSED")
    print("Blocked:", str(e))
