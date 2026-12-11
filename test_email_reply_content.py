
from backend.agents.email_agent import reply_email_from_command
from backend.emails.email_composer import generate_reply_content

# Find the original email
email_result = reply_email_from_command(
    "Reply to Kaveesha's MSc email"
)

print("SEARCH STATUS:", email_result.get("status"))

if email_result.get("status") == "reply_target_selected":

    original_email = email_result.get("email")

    # Generate AI reply
    result = generate_reply_content(
        email_details=original_email,
        user_instructions=(
            "I am interested in the MSc programme. "
            "Please provide me with more information "
            "about the programme and application process."
        ),
        tone="professional",
        language="English"
    )

    print("\nREPLY GENERATION STATUS:", result.get("status"))
    print("\nGENERATED REPLY:\n")
    print(result.get("body"))

else:
    print("Could not find the original email.")
    print(email_result)
