from backend.agents.email_agent import handle_email_command

commands = [
    "Nimal gen awa emails hoyanna",
    "Nimal ගෙන් ආපු ඊමේල් හොයන්න",
    "Find emails from Nimal"
]

for command in commands:
    print("\nCOMMAND:", command)

    result = handle_email_command(command)

    print("STATUS:", result.get("status"))
    print("DIRECT:", result.get("count"))
    print("POSSIBLE:", result.get("possible_match_count"))
    print("NOTIFICATIONS:", result.get("notification_count"))
