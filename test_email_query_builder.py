from backend.agents.email_agent import build_gmail_search_query

tests = [
    "Kaveesha gen awa emails hoyanna",
    "Find emails from Google",
    "Job interview gana emails hoyanna",
    "Search emails about Python jobs",
    "Python jobs subject eka thiyana emails hoyanna"
]

for command in tests:
    print("\nCOMMAND:", command)

    try:
        query = build_gmail_search_query(command)
        print("GMAIL QUERY:", query)
    except Exception as e:
        print("ERROR:", str(e))
