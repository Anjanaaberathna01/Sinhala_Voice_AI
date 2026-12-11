from backend.agents.email_agent import build_gmail_search_query

commands = [
    "Kaveesha ge latest email eka open karanna",
    "Kaveesha gen awa MSc email eka kiyawanna",
    "Read the email about MSc in Data Science"
]

for command in commands:
    print("\nCOMMAND:", command)
    try:
        query = build_gmail_search_query(command)
        print("GMAIL QUERY:", query)
    except Exception as e:
        print("ERROR:", e)
