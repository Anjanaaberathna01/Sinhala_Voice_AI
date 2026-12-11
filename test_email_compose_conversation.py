
from backend.agents.email_agent import handle_email_command

# Step 1: Start composing
first_result = handle_email_command(
    "Compose an email"
)

print("STEP 1:", first_result.get("status"))
print("ARIA:", first_result.get("message"))

# Step 2: Provide recipient
second_result = handle_email_command(
    "anjanaaberathna01@gmail.com"
)

print("\nSTEP 2:", second_result.get("status"))
print("ARIA:", second_result.get("message"))

# Step 3: Provide email purpose
third_result = handle_email_command(
    "MSc programme eka gena wisthara dunnata "
    "sthuthi karala Sinhala walin professional email ekak liyanna."

)

print("\nSTEP 3:", third_result.get("status"))
print("MESSAGE:", third_result.get("message"))
print("RECIPIENT:", third_result.get("recipient"))
print("SUBJECT:", third_result.get("subject"))
print("\nGENERATED EMAIL:")
print(third_result.get("body"))
print("\nDRAFT ID:", third_result.get("draft_id"))
