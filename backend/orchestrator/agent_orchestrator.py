
from backend.agents.task_agent import handle_task_command
from backend.agents.youtube_agent import detect_youtube_command
from backend.agents.music_agent import handle_music_command
from backend.agents.file_agent import handle_file_command
from backend.agents.browser_agent import handle_browser_command
from backend.agents.windows_control_agent import handle_windows_control_command
from backend.agents.document_agent import handle_document_command
from backend.emails.email_composer import generate_email_content

class AgentOrchestrator:
    """
    Central controller for all AI agents.
    Routes user commands to the appropriate agent.
    """

    def __init__(self):
        self.agents = {
            "task": handle_task_command,
            "music": handle_music_command,
            "youtube": detect_youtube_command,
            "file": handle_file_command,
            "windows_control": handle_windows_control_command,
            "document": handle_document_command,
            "browser": handle_browser_command,
            "email": generate_email_content
        }

    def register_agent(self, agent_name: str, agent_handler):
        """Register a new agent."""
        self.agents[agent_name] = agent_handler

    def get_available_agents(self):
        """Return registered agent names."""
        return list(self.agents.keys())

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
