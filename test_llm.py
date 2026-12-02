
from backend.llm_service import generate_reply

print("Testing Sinhala LLM Service...")

try:
    message = "මට අද දවසේ වැඩ සැලසුම් කරගන්න උදව් කරන්න."

    reply = generate_reply(message)

    print("\nUser:", message)
    print("\nAI:", reply)
    print("\nLLM Test Successful!")

except Exception as error:
    print("\nLLM Test Failed!")
    print("Error:", error)
