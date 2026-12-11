
from backend.agents.email_agent import handle_email_command

# Step 1: Start forwarding.
first = handle_email_command(
    "Forward the email from Kaveesha about MSc"
)

print("STEP 1:", first.get("status"))
print("MESSAGE:", first.get("message"))

if first.get("status") == "needs_forward_recipient":

    # Step 2: Provide recipient.
    second = handle_email_command(
        "anjanaaberathna01@gmail.com"
    )

    print("\nSTEP 2:", second.get("status"))
    print("MESSAGE:", second.get("message"))
    print("SUBJECT:", second.get("subject"))
    print("DRAFT ID:", second.get("draft_id"))

elif first.get("status") == "multiple_matches":

    print("\nMultiple emails found:")
    for index, email in enumerate(first.get("emails", []), 1):
        print(index, email.get("sender"), "|", email.get("subject"))

    print("\nSelect an email manually in the next test.")

