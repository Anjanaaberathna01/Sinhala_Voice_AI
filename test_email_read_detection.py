from backend.agents.email_agent import detect_email_command

commands = [
    "Kaveesha ge latest email eka open karanna",
    "Kaveesha gen awa MSc email eka kiyawanna",
    "Read the email about MSc in Data Science",
    "Open the latest email from Kaveesha",
    "Kaveesha ගෙන් ආපු ඊමේල් එක කියවන්න",
    "ඊමේල් එක විවෘත කරන්න"
]

for command in commands:
    result = detect_email_command(command)

    print("\nCOMMAND:", command)
    print("STATUS:", result["status"])
    print("INTENT:", result.get("intent"))