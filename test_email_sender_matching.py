
from backend.emails.email_service import search_emails_by_sender

names = ["Nimal", "Saman", "Kasun"]

for name in names:
    print("\nSEARCHING SENDER:", name)

    try:
        result = search_emails_by_sender(name, max_results=10)

        print("STATUS:", result["status"])
        print("DIRECT MATCHES:", result["count"])
        print("POSSIBLE MATCHES:", result["possible_match_count"])
        print("NOTIFICATIONS:", result["notification_count"])

        for email in result["emails"]:
            print("DIRECT:", email["sender"])
            print("SUBJECT:", email["subject"])

        for email in result["possible_matches"]:
            print("POSSIBLE:", email["sender"])
            print("SUBJECT:", email["subject"])

        for email in result["related_notifications"]:
            print("NOTIFICATION:", email["sender"])
            print("SUBJECT:", email["subject"])

    except Exception as e:
        print("ERROR:", str(e))
