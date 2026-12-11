import base64
import mimetypes
from pathlib import Path
from email.message import EmailMessage
from email.utils import parseaddr

from backend.emails.email_auth_service import get_gmail_service
from backend.services.file_security_service import validate_path



def _extract_email_body(payload):
    """
    Extract plain text content from Gmail message payload.
    Safely handles missing or None MIME body/parts.
    """

    if not isinstance(payload, dict):
        return ""

    mime_type = payload.get("mimeType", "")

    body_info = payload.get("body") or {}
    body_data = body_info.get("data")

    if mime_type == "text/plain" and body_data:
        decoded_bytes = base64.urlsafe_b64decode(body_data)
        return decoded_bytes.decode("utf-8", errors="replace")

    # Search nested MIME parts safely.
    parts = payload.get("parts") or []

    for part in parts:
        if not isinstance(part, dict):
            continue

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



def search_emails_by_sender(sender_name, max_results=10):
    """
    Search Gmail and classify results into:
    1. Direct sender matches
    2. Possible sender matches
    3. Notifications mentioning the requested name
    """

    if not isinstance(sender_name, str) or not sender_name.strip():
        raise ValueError("Sender name cannot be empty")

    if not isinstance(max_results, int) or not 1 <= max_results <= 50:
        raise ValueError("max_results must be between 1 and 50")

    sender_name = " ".join(sender_name.strip().casefold().split())

    if len(sender_name) > 150:
        raise ValueError("Sender name is too long")

    result = search_emails(
        search_query=f'from:({sender_name})',
        max_results=50
    )

    matched_emails = []
    possible_matches = []
    related_notifications = []

    for email_item in result.get("emails", []):
        sender_header = email_item.get("sender", "")
        display_name, sender_address = parseaddr(sender_header)

        normalized_name = " ".join(
            display_name.casefold().split()
        )
        normalized_address = sender_address.casefold()

        subject = email_item.get("subject", "")
        body = email_item.get("body", "")

        normalized_subject = subject.casefold()
        normalized_body = body.casefold()

        # Exact sender display-name or email-address match.
        if (
            normalized_name == sender_name
            or normalized_address == sender_name
        ):
            matched_emails.append(email_item)
            continue

        # Check whether the requested name appears as a
        # separate word in the sender display name.
        sender_words = normalized_name.split()

        if sender_name in sender_words:
            possible_matches.append(email_item)
            continue

        # Name appears in subject/body, but sender is different.
        if (
            sender_name in normalized_subject
            or sender_name in normalized_body
        ):
            related_notifications.append(email_item)

    return {
        "status": "success",
        "search_type": "sender",
        "sender_name": sender_name,
        "count": len(matched_emails),
        "emails": matched_emails,
        "possible_match_count": len(possible_matches),
        "possible_matches": possible_matches,
        "notification_count": len(related_notifications),
        "related_notifications": related_notifications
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

def create_email_draft(to, subject, body, cc=None, attachments=None):
    """
    Create and save an email as a Gmail draft.
    Supports secure file attachments.
    This function does NOT send the email.
    """

    if not isinstance(to, str) or not to.strip():
        raise ValueError("Recipient email cannot be empty")

    recipient = parseaddr(to)[1]

    if not recipient or "@" not in recipient:
        raise ValueError("Invalid recipient email address")

    if not isinstance(subject, str) or not subject.strip():
        raise ValueError("Subject cannot be empty")

    if not isinstance(body, str) or not body.strip():
        raise ValueError("Email body cannot be empty")

    if cc is not None and not isinstance(cc, str):
        raise ValueError("CC must be a string")

    if attachments is None:
        attachments = []

    if not isinstance(attachments, (list, tuple)):
        raise ValueError("Attachments must be a list of file paths")

    if len(attachments) > 10:
        raise ValueError("Maximum 10 attachments are allowed")

    message = EmailMessage()

    message["To"] = to.strip()
    message["Subject"] = subject.strip()

    if cc and cc.strip():
        message["Cc"] = cc.strip()

    message.set_content(body)

    attached_files = []

    for file_path in attachments:

        if not isinstance(file_path, str) or not file_path.strip():
            raise ValueError("Invalid attachment file path")

        validation = validate_path(
            file_path,
            must_exist=True
        )

        if validation.get("status") != "success":
            raise PermissionError(
                validation.get("message", "File access denied")
            )

        if not validation.get("authorized"):
            raise PermissionError(
                "Attachment is outside authorized folders"
            )

        path = Path(file_path).resolve(strict=True)

        if not path.is_file():
            raise ValueError(
                f"Attachment is not a file: {path.name}"
            )

        if path.stat().st_size > 20 * 1024 * 1024:
            raise ValueError(
                f"Attachment exceeds 20 MB: {path.name}"
            )

        mime_type, encoding = mimetypes.guess_type(str(path))

        if not mime_type:
            mime_type = "application/octet-stream"

        maintype, subtype = mime_type.split("/", 1)

        with open(path, "rb") as file:
            file_data = file.read()

        message.add_attachment(
            file_data,
            maintype=maintype,
            subtype=subtype,
            filename=path.name
        )

        attached_files.append(path.name)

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
        "subject": subject.strip(),
        "attachments": attached_files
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


def create_forward_draft(message_id, to):
    """
    Create a forward email draft using an existing Gmail message.
    Does NOT send the email.
    """

    if not isinstance(message_id, str) or not message_id.strip():
        raise ValueError("Message ID cannot be empty")

    if not isinstance(to, str) or not to.strip():
        raise ValueError("Forward recipient cannot be empty")

    # Retrieve the original email.
    original = get_email_by_id(message_id)

    if original.get("status") != "success":
        raise ValueError("Could not retrieve the original email")

    original_sender = original.get("sender", "")
    original_subject = original.get("subject", "(No Subject)")
    original_date = original.get("date", "")
    original_to = original.get("to", "")
    original_cc = original.get("cc", "")
    original_body = original.get("body", "")

    if not original_body.strip():
        original_body = original.get("snippet", "")

    if not original_body.strip():
        raise ValueError("Original email has no readable content")

    # Prepare forwarded subject.
    if original_subject.lower().startswith("fwd:"):
        forward_subject = original_subject
    else:
        forward_subject = f"Fwd: {original_subject}"

    # Build the forwarded email body.
    forwarded_body = f"""
---------- Forwarded message ----------

From: {original_sender}
Date: {original_date}
Subject: {original_subject}
To: {original_to}
"""

    if original_cc:
        forwarded_body += f"Cc: {original_cc}\n"

    forwarded_body += f"""

{original_body}
"""

    # Save as a Gmail draft only.
    draft_result = create_email_draft(
        to=to.strip(),
        subject=forward_subject,
        body=forwarded_body
    )

    if draft_result.get("status") != "success":
        return draft_result

    return {
        "status": "success",
        "message": "Forward email draft created successfully.",
        "draft_id": draft_result.get("draft_id"),
        "message_id": draft_result.get("message_id"),
        "thread_id": draft_result.get("thread_id"),
        "to": to.strip(),
        "subject": forward_subject,
        "original_sender": original_sender
    }
