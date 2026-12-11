
from backend.agents.email_agent import detect_email_command

test_commands = [
    "Forward this email",
    "me email eka forward karanna",
    "me mail eka thawath kenekuta yawanna",
    "මේ email එක forward කරන්න",
    "මේ mail එක වෙන කෙනෙකුට යවන්න"
]

for command in test_commands:
    result = detect_email_command(command)

    print("\nCOMMAND:", command)
    print("STATUS:", result.get("status"))
    print("INTENT:", result.get("intent"))
