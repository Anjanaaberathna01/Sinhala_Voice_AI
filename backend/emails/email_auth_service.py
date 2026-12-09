
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.exceptions import RefreshError
from googleapiclient.discovery import build


# Gmail permissions required by ARIA
SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
]

# Project root: E:\Sinhala_Voice_AI
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# OAuth credentials and user token locations
CREDENTIALS_FILE = PROJECT_ROOT / "secrets" / "gmail_credentials.json"
TOKEN_FILE = PROJECT_ROOT / "secrets" / "gmail_token.json"


def get_gmail_credentials():
    """
    Authenticate ARIA with Gmail using OAuth 2.0.
    Reuse and refresh the saved token when possible.
    """

    if not CREDENTIALS_FILE.exists():
        raise FileNotFoundError(
            f"Gmail credentials file not found: {CREDENTIALS_FILE}"
        )

    credentials = None

    # Load previously authorized credentials
    if TOKEN_FILE.exists():
        credentials = Credentials.from_authorized_user_file(
            str(TOKEN_FILE),
            SCOPES
        )

        # Check whether the saved token has the required permissions
        if not credentials.has_scopes(SCOPES):
            credentials = None

    # Refresh expired credentials when possible
    if credentials and credentials.expired and credentials.refresh_token:
        try:
            credentials.refresh(Request())
        except RefreshError:
            credentials = None

    # Start OAuth login if no valid credentials are available
    if not credentials or not credentials.valid:
        flow = InstalledAppFlow.from_client_secrets_file(
            str(CREDENTIALS_FILE),
            SCOPES
        )

        credentials = flow.run_local_server(port=0)

    # Save token for future use
    TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(TOKEN_FILE, "w", encoding="utf-8") as token_file:
        token_file.write(credentials.to_json())

    return credentials


def get_gmail_service():
    """
    Create and return an authenticated Gmail API service.
    """

    credentials = get_gmail_credentials()

    service = build(
        "gmail",
        "v1",
        credentials=credentials,
        cache_discovery=False
    )

    return service
