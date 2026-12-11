
from backend.agents.email_agent import handle_email_command

# STEP 1: Start forwarding with a Gmail search query.
first = handle_email_command(
    "Forward email from:linkedin.com"
)

print("STEP 1:", first.get("status"))
print("MESSAGE:", first.get("message"))

if first.get("status") == "multiple_matches":

    print("\nMATCHING EMAILS:")

    for index, email in enumerate(first.get("emails", []), 1):
        print(index, "|", email.get("subject"))

    # STEP 2: Select second email.
    second = handle_email_command("second email eka")

    print("\nSTEP 2 RESULT:")
    print(second)

    if second.get("status") == "needs_forward_recipient":

        # STEP 3: Provide recipient.
        third = handle_email_command(
            "anjanaaberathna01@gmail.com"
        )

        print("\nSTEP 3:", third.get("status"))
        print("MESSAGE:", third.get("message"))
        print("SUBJECT:", third.get("subject"))
        print("DRAFT ID:", third.get("draft_id"))

else:
    print("\nSearch result:", first)
