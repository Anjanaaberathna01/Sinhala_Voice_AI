
from backend.emails.email_service import get_email_by_id

result = get_email_by_id(
    "1a2605e7dd75ac50"
)

print("STATUS:", result.get("status"))
print("SENDER:", result.get("sender"))
print("SUBJECT:", result.get("subject"))
print("BODY:", result.get("body")[:500])
