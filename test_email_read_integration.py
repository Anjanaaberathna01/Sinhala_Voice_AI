import backend.agents.email_agent as agent

agent._pending_email_results = []

commands = [
    "Read the first email",
    "Kaveesha ge latest email eka open karanna"
]

for command in commands:
    result = agent.detect_email_command(command)
    print("\nCOMMAND:", command)
    print("INTENT:", result.get("intent"))

agent._pending_email_results = [
    {"id": "test_id_1"},
    {"id": "test_id_2"}
]

commands = [
    "Read the first email",
    "second email eka kiyawanna",
    "දෙවෙනි email එක කියවන්න"
]

for command in commands:
    result = agent.detect_email_command(command)
    print("\nCOMMAND:", command)
    print("INTENT:", result.get("intent"))