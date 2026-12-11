
import json


from backend.agents.task_agent import handle_task_command
from backend.agents.youtube_agent import search_youtube
from backend.agents.music_agent import handle_music_command
from backend.agents.browser_agent import handle_browser_command
from backend.agents.windows_control_agent import handle_windows_control_command
from backend.agents.document_agent import handle_document_command
from backend.agents import file_agent, email_agent
from backend.agents import windows_control_agent

from backend.llm_service import generate_auxiliary_reply

class AgentOrchestrator:
    """
    Central controller for all AI agents.
    Routes user commands to the appropriate agent.
    """

    def __init__(self):
        self.agents = {
            "task": handle_task_command,
            "music": handle_music_command,
            "youtube": search_youtube,
            "file": file_agent.handle_file_command,
            "windows_control": handle_windows_control_command,
            "document": handle_document_command,
            "browser": handle_browser_command,
            "email": email_agent.handle_email_command
        }

    def register_agent(self, agent_name: str, agent_handler):
        """Register a new agent."""
        self.agents[agent_name] = agent_handler

    def get_available_agents(self):
        """Return registered agent names."""
        return list(self.agents.keys())


    def classify_agent(self, user_message: str) -> dict:
        """
        Identify the correct agent for a user command.
        Uses the existing auxiliary LLM service.
        """

        system_instruction = """
You are ARIA's Agent Classification System.

Your task is to identify which agent should handle the user's command.

Available agents:

1. task
   - Create, retrieve, update, complete or delete tasks.
   - Task reminders and task summaries.

2. music
   - Play, pause, resume, stop music.
   - Next, previous, volume and music library commands.

3. youtube
   - Search for videos, songs, tutorials and other content on YouTube.

4. file
   - Create, read, rename, copy, move, delete and search files or folders.
   - List folder contents and open folders.

5. windows_control
   - Control Windows volume, mute, battery, Bluetooth and power actions.

6. document
   - Create, read, summarize, translate and convert documents.
   - Generate cover letters and other requested documents.

7. browser
   - Open websites and perform general web searches.
   - Browser navigation and tab-related commands.

8. email
   - Read, search, compose, reply to, forward and manage emails.

IMPORTANT RULES:

- Understand Sinhala, Singlish and English.
- Identify the user's actual intention, not just individual keywords.
- Select only one agent.
- If the message is ordinary conversation or does not require an agent,
  select "none".
- Do not execute commands.
- Do not provide explanations.
- Return ONLY valid JSON.

Required JSON format:

{
    "agent": "task",
    "reason": "The user wants to create a task."
}

For ordinary conversation:

{
    "agent": "none",
    "reason": "This is ordinary conversation."
}
"""

        try:
            response = generate_auxiliary_reply(
                prompt=user_message,
                system_instruction=system_instruction
            )

            # Extract JSON if the model adds extra text or code fences.
            start = response.find("{")
            end = response.rfind("}")

            if start == -1 or end == -1 or end < start:
                raise ValueError("Invalid classification JSON.")

            result = json.loads(response[start:end + 1])

            agent_name = result.get("agent")

            allowed_agents = set(self.agents.keys()) | {"none"}

            if agent_name not in allowed_agents:
                raise ValueError(
                    f"Invalid agent selected: {agent_name}"
                )

            return {
                "agent": agent_name,
                "reason": str(result.get("reason", ""))
            }

        except Exception as e:
            return {
                "agent": "none",
                "reason": "Agent classification failed.",
                "details": str(e)
            }

    def route_pending_command(self, user_message: str):
        """
        Route replies to agents that already have pending workflows.
        Return None when no pending workflow exists.
        """

        # 1. File Agent pending workflows
        if (
            file_agent.pending_file_selection is not None
            or file_agent.pending_file_action is not None
        ):
            return self.route_command("file", user_message)

        # 2. Email Agent pending workflows
        email_pending = (
            bool(email_agent._pending_email_results)
            or email_agent._pending_compose_stage is not None
            or email_agent._pending_forward_stage is not None
            or email_agent._pending_reply_instructions
        )

        if email_pending:
            return self.route_command("email", user_message)
                # Handle pending Windows power confirmations.
        if windows_control_agent.pending_power_action is not None:
            return self.route_command(
                "windows_control",
                user_message
            )
        # No pending workflow
        return None

    def route_command(self, agent_name: str, user_message: str) -> dict:
        """Route a command to the selected agent."""

        agent = self.agents.get(agent_name)

        if agent is None:
            return {
                "status": "error",
                "message": f"Agent '{agent_name}' is not registered."
            }

        try:
            return agent(user_message)

        except Exception as e:
            return {
                "status": "error",
                "message": "Agent execution failed.",
                "details": str(e)
            }


orchestrator = AgentOrchestrator()
