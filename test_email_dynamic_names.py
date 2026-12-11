from backend.agents.email_agent import build_gmail_search_query

tests = [
    "Nimal gen awa emails hoyanna",
    "Saman gen awa emails hoyanna",
    "Kasun gen awa emails hoyanna"
]

for command in tests:
    print("\nCOMMAND:", command)

    try:
        query = build_gmail_search_query(command)
        print("GMAIL QUERY:", query)
    except Exception as e:
        print("ERROR:", str(e))
