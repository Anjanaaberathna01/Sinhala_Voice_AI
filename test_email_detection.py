from backend.agents.email_agent import detect_email_command

tests = [
    "මගේ අලුත් ඊමේල් ටික පෙන්වන්න",
    "Mage aluth emails tika pennanna",
    "Show me my latest emails"
]

for command in tests:
    print("\nCommand:", command)
    print("Result:", detect_email_command(command))
