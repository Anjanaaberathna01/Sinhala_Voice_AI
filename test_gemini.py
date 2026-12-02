
from backend.ai_service import get_ai_response

print("Testing Gemini AI...")

message = "ආයුබෝවන්! ඔයා කවුද? මට සිංහලෙන් පිළිතුරු දෙන්න."

try:
    response = get_ai_response(message)

    print("\nUser:", message)
    print("\nGemini:", response)
    print("\nGemini API Test Successful!")

except Exception as e:
    print("\nGemini API Test Failed!")
    print("Error:", str(e))
