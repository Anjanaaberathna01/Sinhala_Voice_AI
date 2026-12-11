from backend.agents.email_agent import detect_email_command

commands = [
    "Nimal gen awa emails hoyanna",
    "Nimal ගෙන් ආපු ඊමේල් හොයන්න",
    "Find emails from Nimal"
]

for command in commands:
    result = detect_email_command(command)

    print("\nCOMMAND:", command)
    print("STATUS:", result.get("status"))
    print("INTENT:", result.get("intent"))
