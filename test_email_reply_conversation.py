
from backend.agents.email_agent import handle_email_command

# Step 1: Find the original email
first_result = handle_email_command(
    "Reply to Kaveesha's MSc email"
)

print("STEP 1 STATUS:", first_result.get("status"))
print("MESSAGE:", first_result.get("message"))

# Step 2: Select an email if multiple matches exist
if first_result.get("status") == "multiple_matches":

    print("\nMULTIPLE EMAILS FOUND:")

    for index, email in enumerate(
        first_result.get("emails", []),
        start=1
    ):
        print(
            index,
            email.get("sender"),
            email.get("subject")
        )

    second_result = handle_email_command("first email")

else:
    second_result = first_result

print("\nSTEP 2 STATUS:", second_result.get("status"))

# Step 3: Give reply instructions
if second_result.get("status") == "needs_reply_instructions":

    print("ARIA:", second_result.get("message"))

    third_result = handle_email_command(
        "I am interested in the MSc programme. "
        "Please provide more details about the application process."
    )

    print("\nSTEP 3 STATUS:", third_result.get("status"))
    print("MESSAGE:", third_result.get("message"))
    print("SENDER:", third_result.get("sender"))
    print("SUBJECT:", third_result.get("original_subject"))

    print("\nGENERATED REPLY:")
    print(third_result.get("reply_body"))

    print("\nDRAFT ID:", third_result.get("draft_id"))
    print("THREAD ID:", third_result.get("thread_id"))

else:
    print("Reply workflow did not reach instruction stage.")
    print(second_result)
