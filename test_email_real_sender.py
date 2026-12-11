from backend.emails.email_service import search_emails_by_sender

result = search_emails_by_sender(
    "Kaveesha Wijesinghe",
    max_results=10
)

print("STATUS:", result["status"])
print("DIRECT:", result["count"])
print("POSSIBLE:", result["possible_match_count"])
print("NOTIFICATIONS:", result["notification_count"])

for email in result["emails"]:
    print("\nSENDER:", email["sender"])
    print("SUBJECT:", email["subject"])
