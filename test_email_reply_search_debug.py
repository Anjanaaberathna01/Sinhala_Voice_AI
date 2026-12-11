from backend.agents.email_agent import build_gmail_search_query, build_reply_search_query
from backend.emails.email_service import search_emails

command = "Reply to Kaveesha's MSc email"

query = build_reply_search_query(
    "Reply to Kaveesha's MSc email"
)

print("GENERATED REPLY QUERY:", query)


result = search_emails(
    search_query=query,
    max_results=10
)

print("\nSEARCH STATUS:", result.get("status"))
print("RESULT COUNT:", result.get("count"))

for index, email in enumerate(result.get("emails", []), start=1):
    print(f"\nEMAIL {index}")
    print("SENDER:", email.get("sender"))
    print("SUBJECT:", email.get("subject"))