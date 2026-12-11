
from backend.agents.email_agent import (
    reply_email_from_command,
    generate_and_save_reply_draft
)

# Step 1: Find the original email
search_result = reply_email_from_command(
    "Reply to Kaveesha's MSc email"
)

print("SEARCH STATUS:", search_result.get("status"))

# Step 2: If multiple emails are found, select the first
if search_result.get("status") == "multiple_matches":

    from backend.agents.email_agent import select_email_from_command

    search_result = select_email_from_command(
        "first email"
    )

    print("SELECTION STATUS:", search_result.get("status"))

# Step 3: Generate and save the reply draft
if search_result.get("status") == "reply_target_selected":

    result = generate_and_save_reply_draft(
        user_instructions=(
            "I am interested in the MSc programme. "
            "Please provide me with more information "
            "about the programme and the application process."
        ),
        tone="professional",
        language="English"
    )

    print("\nDRAFT STATUS:", result.get("status"))
    print("MESSAGE:", result.get("message"))
    print("SENDER:", result.get("sender"))
    print("SUBJECT:", result.get("original_subject"))
    print("\nGENERATED REPLY:")
    print(result.get("reply_body"))
    print("\nDRAFT ID:", result.get("draft_id"))
    print("THREAD ID:", result.get("thread_id"))

else:
    print("Could not select the original email.")
    print(search_result)
