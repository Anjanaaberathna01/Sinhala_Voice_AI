from backend.agents.email_agent import handle_email_command

# Step 1: Search and read an email
result = handle_email_command(
    "Read the email about MSc in Data Science"
)

print("STEP 1 STATUS:", result.get("status"))
print("MATCH COUNT:", result.get("count"))

if result.get("status") == "multiple_matches":

    # Step 2: Select the second email
    result = handle_email_command(
        "Read the second email"
    )

    print("\nSTEP 2 STATUS:", result.get("status"))
    print("SENDER:", result.get("sender"))
    print("SUBJECT:", result.get("subject"))
    print("BODY:")
    print(result.get("body"))

else:
    print("RESULT:", result)