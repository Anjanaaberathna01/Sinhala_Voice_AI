from backend.agents.email_agent import detect_email_command

commands = [
    "Reply to Kaveesha's latest email",
    "Send a reply to this email",
    "Kaveesha ge email ekata reply ekak yawanna",
    "Email ekata reply karanna",
    "Kaveesha ta reply ekak denna",
    "ඊමේල් එකට පිළිතුරක් යවන්න",
    "ඊමේල් එකට උත්තරයක් දෙන්න",
    "Kaveesha ගේ ඊමේල් එකට පිළිතුරු යවන්න"
]

for command in commands:
    result = detect_email_command(command)

    print("\nCOMMAND:", command)
    print("STATUS:", result.get("status"))
    print("INTENT:", result.get("intent"))