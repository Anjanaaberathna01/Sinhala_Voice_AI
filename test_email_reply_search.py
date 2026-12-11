from backend.agents.email_agent import handle_email_command

result = handle_email_command(
    "Reply to Kaveesha's MSc email"
)

print("STATUS:", result.get("status"))
print("MESSAGE:", result.get("message"))

if result.get("email"):
    print("SENDER:", result["email"].get("sender"))
    print("SUBJECT:", result["email"].get("subject"))

if result.get("emails"):
    for index, email in enumerate(result["emails"], 1):
        print(f"\nEMAIL {index}")
        print("SENDER:", email.get("sender"))
        print("SUBJECT:", email.get("subject"))