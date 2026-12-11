
from backend.agents.email_agent import (
    handle_email_command,
    _pending_forward_stage,
)

# Start forwarding
step1 = handle_email_command("Forward email from:linkedin.com")

print("\nSTEP 1:")
print("STATUS:", step1.get("status"))
print("MESSAGE:", step1.get("message"))

if step1.get("status") == "multiple_matches":
    step2 = handle_email_command("second email eka")

    print("\nSTEP 2:")
    print("STATUS:", step2.get("status"))
    print("MESSAGE:", step2.get("message"))

    step3 = handle_email_command("invalid-email")

    print("\nSTEP 3 - INVALID RECIPIENT:")
    print("STATUS:", step3.get("status"))
    print("MESSAGE:", step3.get("message"))

    step4 = handle_email_command("anjanaaberathna01@gmail.com")

    print("\nSTEP 4 - VALID RECIPIENT:")
    print("STATUS:", step4.get("status"))
    print("MESSAGE:", step4.get("message"))
    print("SUBJECT:", step4.get("subject"))
    print("DRAFT ID:", step4.get("draft_id"))

else:
    print("Could not start multiple-email forwarding test.")
