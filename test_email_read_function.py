from backend.agents.email_agent import read_email_from_command

command = "Read the email about MSc in Data Science"

result = read_email_from_command(command)

print("STATUS:", result.get("status"))
print("MESSAGE:", result.get("message", ""))

if result.get("status") == "success":
    print("SENDER:", result.get("sender"))
    print("SUBJECT:", result.get("subject"))
    print("DATE:", result.get("date"))
    print("\nEMAIL BODY:")
    print(result.get("body", ""))

elif result.get("status") == "multiple_matches":
    print("MATCH COUNT:", result.get("count"))

    for index, email in enumerate(result.get("emails", []), 1):
        print(f"\nEMAIL {index}")
        print("ID:", email.get("id"))
        print("SENDER:", email.get("sender"))
        print("SUBJECT:", email.get("subject"))
        print("DATE:", email.get("date"))