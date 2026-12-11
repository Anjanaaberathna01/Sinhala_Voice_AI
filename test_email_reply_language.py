
from backend.agents.email_agent import detect_reply_language

test_commands = [
    "Please provide more information about the MSc programme.",
    "මට MSc programme එක ගැන වැඩි විස්තර ලබා දෙන්න.",
    "Mata MSc programme eka gana wisthara denna.",
    "Application process eka gana kiyala denna.",
    "I am interested in this programme."
]

for command in test_commands:
    language = detect_reply_language(command)

    print("COMMAND:", command)
    print("DETECTED LANGUAGE:", language)
    print("-" * 50)
