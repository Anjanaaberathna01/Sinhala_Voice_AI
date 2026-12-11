from backend.agents.email_agent import handle_email_command

tests = [
    "LinkedIn එකෙන් ආපු ඊමේල් හොයන්න",
    "LinkedIn eken apu emails hoyanna",
    "Search my emails from LinkedIn"
]

for command in tests:
    print("\nCOMMAND:", command)
    result = handle_email_command(command)
    print("STATUS:", result.get("status"))
    print("QUERY:", result.get("query"))
    print("COUNT:", result.get("count"))

    for email in result.get("emails", []):
        print("From:", email.get("sender"))
        print("Subject:", email.get("subject"))
