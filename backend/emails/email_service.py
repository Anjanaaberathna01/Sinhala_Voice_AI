
import base64
from email.message import EmailMessage
from email.utils import parseaddr
from backend.emails.email_auth_service import get_gmail_service


def _extract_email_body(payload):
    """
    Extract plain text content from Gmail message payload.
    Supports multipart emails.
    """

    mime_type = payload.get("mimeType", "")
    body_data = payload.get("body", {}).get("data")

    if mime_type == "text/plain" and body_data:
        decoded_bytes = base64.urlsafe_b64decode(body_data)
        return decoded_bytes.decode("utf-8", errors="replace")

    # Search nested MIME parts
    for part in payload.get("parts", []):
        body = _extract_email_body(part)

        if body:
            return body

    return ""


def get_latest_emails(max_results=5, unread_only=False):
    """
    Retrieve the latest emails from the Gmail inbox.

    Args:
        max_results: Number of emails to retrieve.
        unread_only: Retrieve only unread emails when True.
    """

    if not isinstance(max_results, int) or not 1 <= max_results <= 50:
        raise ValueError("max_results must be between 1 and 50")

    service = get_gmail_service()

    query = "is:unread" if unread_only else ""

    response = service.users().messages().list(
        userId="me",
        labelIds=["INBOX"],
        q=query,
        maxResults=max_results
    ).execute()

    messages = response.get("messages", [])

    email_list = []

    for message in messages:
        email_data = service.users().messages().get(
            userId="me",
            id=message["id"],
            format="full"
        ).execute()

        payload = email_data.get("payload", {})

        headers = payload.get("headers", [])

        header_map = {
            header["name"].lower(): header["value"]
            for header in headers
        }

        email_item = {
            "id": email_data.get("id"),
            "thread_id": email_data.get("threadId"),
            "sender": header_map.get("from", ""),
            "to": header_map.get("to", ""),
            "subject": header_map.get("subject", "(No Subject)"),
            "date": header_map.get("date", ""),
            "snippet": email_data.get("snippet", ""),
            "body": _extract_email_body(payload)
        }

        email_list.append(email_item)

    return {
        "status": "success",
        "count": len(email_list),
        "emails": email_list
    }


def search_emails(search_query, max_results=10):
    """
    Search Gmail messages using Gmail search operators.

    Examples:
        from:google.com
        subject:Python
        is:unread
        has:attachment
        from:linkedin.com subject:job
    """

    if not isinstance(search_query, str) or not search_query.strip():
        raise ValueError("Search query cannot be empty")

    if not isinstance(max_results, int) or not 1 <= max_results <= 50:
        raise ValueError("max_results must be between 1 and 50")

    service = get_gmail_service()

    response = service.users().messages().list(
        userId="me",
        q=search_query.strip(),
        maxResults=max_results
    ).execute()

    messages = response.get("messages", [])

    email_list = []

    for message in messages:
        email_data = service.users().messages().get(
            userId="me",
            id=message["id"],
            format="full"
        ).execute()

        payload = email_data.get("payload", {})

        headers = payload.get("headers", [])

        header_map = {
            header["name"].lower(): header["value"]
            for header in headers
        }

        email_item = {
            "id": email_data.get("id"),
            "thread_id": email_data.get("threadId"),
            "sender": header_map.get("from", ""),
            "to": header_map.get("to", ""),
            "subject": header_map.get("subject", "(No Subject)"),
            "date": header_map.get("date", ""),
            "snippet": email_data.get("snippet", ""),
            "body": _extract_email_body(payload)
        }

        email_list.append(email_item)

    return {
        "status": "success",
        "query": search_query,
        "count": len(email_list),
        "emails": email_list
    }

def get_email_by_id(message_id):
    """
    Retrieve one complete Gmail message using its message ID.
    """

    if not isinstance(message_id, str) or not message_id.strip():
        raise ValueError("Message ID cannot be empty")

    service = get_gmail_service()

    email_data = service.users().messages().get(
        userId="me",
        id=message_id,
        format="full"
    ).execute()

    payload = email_data.get("payload", {})
    headers = payload.get("headers", [])

    header_map = {
        header["name"].lower(): header["value"]
        for header in headers
    }

    return {
        "status": "success",
        "id": email_data.get("id"),
        "thread_id": email_data.get("threadId"),
        "sender": header_map.get("from", ""),
        "to": header_map.get("to", ""),
        "cc": header_map.get("cc", ""),
        "subject": header_map.get("subject", "(No Subject)"),
        "date": header_map.get("date", ""),
        "snippet": email_data.get("snippet", ""),
        "body": _extract_email_body(payload),
        "labels": email_data.get("labelIds", [])
    }

def create_email_draft(to, subject, body, cc=None):
    """
    Create and save an email as a Gmail draft.
    This function does NOT send the email.
    """

    if not isinstance(to, str) or not to.strip():
        raise ValueError("Recipient email cannot be empty")

    if not isinstance(subject, str):
        raise ValueError("Subject must be a string")

    if not isinstance(body, str) or not body.strip():
        raise ValueError("Email body cannot be empty")

    if cc is not None and not isinstance(cc, str):
        raise ValueError("CC must be a string")

    message = EmailMessage()

    message["To"] = to.strip()
    message["Subject"] = subject.strip()

    if cc and cc.strip():
        message["Cc"] = cc.strip()

    message.set_content(body)

    encoded_message = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode("utf-8")

    service = get_gmail_service()

    draft = service.users().drafts().create(
        userId="me",
        body={
            "message": {
                "raw": encoded_message
            }
        }
    ).execute()

    return {
        "status": "success",
        "message": "Email draft created successfully.",
        "draft_id": draft.get("id"),
        "message_id": draft.get("message", {}).get("id"),
        "thread_id": draft.get("message", {}).get("threadId"),
        "to": to.strip(),
        "subject": subject.strip()
    }

def create_reply_draft(message_id, reply_body):
    """
    Create a reply draft inside the original Gmail thread.
    Does NOT send the reply.
    """

    if not isinstance(message_id, str) or not message_id.strip():
        raise ValueError("Message ID cannot be empty")

    if not isinstance(reply_body, str) or not reply_body.strip():
        raise ValueError("Reply body cannot be empty")

    service = get_gmail_service()

    original = service.users().messages().get(
        userId="me",
        id=message_id,
        format="full"
    ).execute()

    payload = original.get("payload", {})
    headers = payload.get("headers", [])

    header_map = {
        header["name"].lower(): header["value"]
        for header in headers
    }

    # Prefer Reply-To; otherwise use the original sender.
    original_sender = (
        header_map.get("reply-to")
        or header_map.get("from", "")
    )

    recipient = parseaddr(original_sender)[1]

    if not recipient:
        raise ValueError("Could not identify the original sender's email address")

    original_subject = header_map.get("subject", "(No Subject)")

    if original_subject.lower().startswith("re:"):
        reply_subject = original_subject
    else:
        reply_subject = f"Re: {original_subject}"

    original_message_id = header_map.get("message-id")

    if not original_message_id:
        raise ValueError("Original email does not contain a Message-ID header")

    references = header_map.get("references", "").strip()

    if original_message_id not in references:
        references = f"{references} {original_message_id}".strip()

    message = EmailMessage()

    message["To"] = recipient
    message["Subject"] = reply_subject
    message["In-Reply-To"] = original_message_id
    message["References"] = references

    message.set_content(reply_body)

    encoded_message = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode("utf-8")

    draft = service.users().drafts().create(
        userId="me",
        body={
            "message": {
                "threadId": original.get("threadId"),
                "raw": encoded_message
            }
        }
    ).execute()

    return {
        "status": "success",
        "message": "Reply draft created successfully.",
        "draft_id": draft.get("id"),
        "message_id": draft.get("message", {}).get("id"),
        "thread_id": draft.get("message", {}).get("threadId"),
        "to": recipient,
        "subject": reply_subject
    }