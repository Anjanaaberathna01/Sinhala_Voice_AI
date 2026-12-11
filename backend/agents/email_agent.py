
import re
import traceback

from backend.emails.email_service import (
    get_latest_emails,
    search_emails,
    search_emails_by_sender,
    get_email_by_id,
    create_email_draft,
    create_reply_draft,
    create_forward_draft
)

from backend.emails.email_composer import (
    generate_email_content,
    generate_and_save_email_draft,
    generate_reply_content
)
from backend.llm_service import generate_auxiliary_reply
_pending_email_results = []
_pending_email_action = "read"
_pending_reply_email = None
_pending_reply_instructions = False
_pending_compose_stage = None
_pending_compose_data = {}
_pending_forward_stage = None
_pending_forward_email = None


def build_gmail_search_query(user_message: str) -> str:
    """
    Convert Sinhala, Singlish or English search commands
    into Gmail search syntax.
    """


    system_instruction = """
You are ARIA's Gmail search query generator.

Convert the user's Sinhala, Singlish or English
natural-language request into a Gmail search query.

IMPORTANT LANGUAGE UNDERSTANDING:

Singlish examples:
- "Kaveesha gen awa emails hoyanna"
  means emails FROM Kaveesha.
- "Google eken awa emails hoyanna"
  means emails FROM Google.
- "Job interview gana emails hoyanna"
  means emails ABOUT job interviews.
- "Python jobs subject eka thiyana emails hoyanna"
  means emails with Python jobs in the subject.

Sinhala examples:
- "Kaveesha ගෙන් ආපු ඊමේල් හොයන්න"
  means emails FROM Kaveesha.
- "Job interview ගැන ඊමේල් හොයන්න"
  means emails ABOUT job interviews.

Rules:
1. Remove command words such as:
   hoyanna, hoyanna, pennanna, balanna,
   gen awa, eken awa, gana, emails, email,
   ඊමේල්, හොයන්න, පෙන්වන්න, බලන්න, ගැන, ගෙන් ආපු.
2. Preserve actual names, sender addresses and search keywords.
3. Sender requests must use from:(sender).
4. Subject requests must use subject:(keywords).
5. Topic requests must return only relevant topic keywords.
6. Preserve requested Gmail operators and date filters.
7. Never invent sender names, addresses or keywords.
8. Return ONLY the Gmail search query.
"""


    prompt = f"""
Convert this email search command into a Gmail search query:

{user_message}
"""

    result = generate_auxiliary_reply(
        prompt,
        system_instruction
    )

    if not isinstance(result, str):
        raise ValueError("Could not generate Gmail search query.")

    query = result.strip().strip("`").strip()

    if not query or len(query) > 200 or "\n" in query:
        raise ValueError("Generated Gmail search query is invalid.")

    return query

def build_reply_search_query(user_message: str) -> str:
    """
    Generate Gmail search query for finding the original
    email that the user wants to reply to.
    """

    system_instruction = """
You are ARIA's Gmail REPLY search query generator.

The user wants to FIND AN EXISTING EMAIL
that they intend to reply to.

IMPORTANT:
1. A person's name in a reply request usually refers
   to the ORIGINAL EMAIL SENDER.
2. Always use from:(sender) for sender names.
3. NEVER use to:(sender) when the user asks to
   reply to someone's email.
4. Preserve relevant subject keywords.
5. Remove words such as reply, respond, email, mail,
   yawanna, karanna, denna and Sinhala command words.
6. Never invent sender names or keywords.
7. Return ONLY a Gmail search query.

Examples:

"Reply to Kaveesha's latest email"
-> from:(Kaveesha)

"Reply to Kaveesha's MSc email"
-> from:(Kaveesha) subject:(MSc)

"Kaveesha ge email ekata reply ekak yawanna"
-> from:(Kaveesha)

"Reply to the email about Python jobs"
-> Python jobs
"""

    prompt = f"""
Generate a Gmail search query to find the ORIGINAL
email that the user wants to reply to.

User command:
{user_message}
"""

    result = generate_auxiliary_reply(
        prompt,
        system_instruction
    )

    if not isinstance(result, str):
        raise ValueError("Could not generate reply search query.")

    query = result.strip().strip("`").strip()

    if not query or len(query) > 200 or "\n" in query:
        raise ValueError("Generated reply search query is invalid.")

    if re.search(r"\bto\s*:", query, re.IGNORECASE):
        raise ValueError(
            "Reply search query must not use the Gmail to: operator."
        )

    return query


def detect_email_command(user_message: str) -> dict:
    """
    Detect email commands in Sinhala, Singlish and English.
    Supports inbox, search, read, select, reply and compose.
    """

    if not isinstance(user_message, str) or not user_message.strip():
        return {
            "status": "error",
            "message": "Email command cannot be empty."
        }

    message = user_message.strip().lower()


    # Continue an active email composition conversation.
    if _pending_compose_stage == "recipient":
        return {
            "status": "success",
            "intent": "compose_recipient",
            "original_message": user_message.strip()
        }

    if _pending_compose_stage == "purpose":
        return {
            "status": "success",
            "intent": "compose_purpose",
            "original_message": user_message.strip()
        }

    # 1. Reply instructions have the highest priority.


    # Continue an active forward conversation.
    if _pending_forward_stage == "recipient":
        return {
            "status": "success",
            "intent": "forward_recipient",
            "original_message": user_message.strip()
        }

    # This runs after an original email has been selected.
    if _pending_reply_instructions and _pending_reply_email:
        return {
            "status": "success",
            "intent": "reply_instructions",
            "original_message": user_message.strip()
        }

    # 2. Select an email only when search results are pending.
    selection_patterns = [
        r"\b(first|second|third|fourth|fifth)\b",
        r"\b(1st|2nd|3rd|4th|5th)\b",
        r"\bemail number\s+[1-5]\b",
        r"\b(first|second|third|fourth|fifth)\s+email\b",
        r"(palaweni|mulaweni|deweni|thunweni)",
        r"(පළවෙනි|පළමු|දෙවෙනි|දෙවැනි|දෙවන|තුන්වෙනි|තුන්වන)"
    ]

    if _pending_email_results and any(
        re.search(pattern, message)
        for pattern in selection_patterns
    ):
        return {
            "status": "success",
            "intent": "select_email",
            "original_message": user_message.strip()
        }


    # Forward an existing email.
    forward_patterns = [
         # English
        r"\bforward\b",

        # Singlish
        r"forward karanna",
        r"forward ekak yawanna",
        r"email eka forward karanna",
        r"mail eka forward karanna",
        r"email ekak forward karanna",
        r"mail eka thawath kenekuta yawanna",
        r"email eka thawath kenekuta yawanna",
        r"mail eka wena kenekuta yawanna",
        r"email eka wena kenekuta yawanna",
        r"\bmail eka yawanna\b",
        r"\bemail eka yawanna\b",

        # Sinhala
        r"මේ\s*email\s*එක\s*forward\s*කරන්න",
        r"මේ\s*mail\s*එක\s*forward\s*කරන්න",
        r"මේ\s*mail\s*එක\s*වෙන\s*කෙනෙකුට\s*යවන්න",
        r"මේ\s*email\s*එක\s*වෙන\s*කෙනෙකුට\s*යවන්න",
        r"mail\s*එක\s*වෙන\s*කෙනෙකුට\s*යවන්න",
        r"email\s*එක\s*වෙන\s*කෙනෙකුට\s*යවන්න",
        r"මේ\s*mail\s*එක\s*යවන්න",
        r"මේ\s*email\s*එක\s*යවන්න"
    ]


    if any(re.search(pattern, message) for pattern in forward_patterns):
        return {
            "status": "success",
            "intent": "forward_email",
            "original_message": user_message.strip()
        }

    # 3. Reply to an existing email.
    reply_patterns = [
        # English
        r"\breply\b",
        r"\brespond\b",
        r"\banswer\b.*\bemail\b",
        r"\bsend\s+a\s+reply\b",

        # Singlish
        r"reply karanna",
        r"reply ekak yawanna",
        r"reply ekak denna",
        r"email ekata reply",
        r"email ekata uththarayak denna",
        r"email ekata pilithurak yawanna",
        r"email ekata answer ekak denna",

        # Sinhala
        r"ඊමේල් එකට.*(පිළිතුරු|උත්තර|reply)",
        r"(පිළිතුරු|උත්තර).*ඊමේල් එකට",
        r"ඊමේල් එකට.*යවන්න",
        r"ඊමේල් එකට.*දෙන්න",
        r"ලිපියට.*(පිළිතුරු|උත්තර)"
    ]

    if any(re.search(pattern, message) for pattern in reply_patterns):
        return {
            "status": "success",
            "intent": "reply_email",
            "original_message": user_message.strip()
        }

    # 4. Read a particular email.
    read_patterns = [
        # English
        r"\b(read|open)\b.*\b(email|mail)\b",
        r"\b(email|mail)\b.*\b(read|open)\b",
        r"\bemail details\b",

        # Singlish
        r"email eka kiyawanna",
        r"mail eka kiyawanna",
        r"email eka open karanna",
        r"mail eka open karanna",
        r"email eka kiyawala denna",
        r"email eka balala denna",

        # Sinhala
        r"ඊමේල් එක.*(කියවන්න|විවෘත කරන්න|අරින්න)",
        r"(කියවන්න|විවෘත කරන්න|අරින්න).*ඊමේල් එක",
        r"ඊමේල් එක.*කියවලා දෙන්න"
    ]

    if any(re.search(pattern, message) for pattern in read_patterns):
        return {
            "status": "success",
            "intent": "read_email",
            "original_message": user_message.strip()
        }

    # 5. Get latest inbox emails.
    inbox_patterns = [
        # English
        r"\binbox\b",
        r"\bemails?\b.*\b(show|read|check|latest)\b",
        r"\b(check|show|read)\b.*\bemails?\b",

        # Singlish
        r"email tika pennanna",
        r"email tika balanna",
        r"mail tika pennanna",
        r"mail tika balanna",
        r"email balanna",
        r"aluth email",
        r"inbox eka balanna",
        r"mail balanna",
        r"emails?.*(pennanna|balanna)",
        r"(kiyawala nathi|thawama kiyawala nathi).*emails?",

        # Sinhala
        r"ඊමේල්.*(පෙන්වන්න|බලන්න|කියවන්න)",
        r"(පෙන්වන්න|බලන්න|කියවන්න).*ඊමේල්",
        r"(අලුත්|නවතම).*(ඊමේල්|ලිපි)",
        r"(ඊමේල්|ලිපි).*(අලුත්|නවතම)",
        r"එන ලිපි.*(බලන්න|පෙන්වන්න)",
        r"ලිපි.*(පෙන්වන්න|බලන්න)"
    ]

    if any(re.search(pattern, message) for pattern in inbox_patterns):
        unread_only = any(word in message for word in [
            "unread",
            "kiyawala nathi",
            "thawama kiyawala nathi",
            "කියවලා නැති",
            "කියවා නැති",
            "නොකියවූ",
            "නොකියවපු"
        ])

        return {
            "status": "success",
            "intent": "get_latest_emails",
            "unread_only": unread_only
        }

    # 6. Search emails.
    search_patterns = [
        # English
        r"\bsearch\b.*\bemail",
        r"\bfind\b.*\bemail",
        r"\bsearch emails\b",

        # Singlish
        r"emails?\s+hoyanna",
        r"mail\s+hoyanna",
        r"email\s+ekak\s+hoyanna",
        r"gen\s+awa.*emails?",
        r"eken\s+apu.*emails?",

        # Sinhala
        r"ඊමේල්.*හොයන්න",
        r"හොයන්න.*ඊමේල්",
        r"ගෙන්.*ආපු.*ඊමේල්",
        r"ගෙන්.*ලැබුණු.*ඊමේල්",
        r"ඊමේල්.*සොයන්න",
        r"සොයන්න.*ඊමේල්"
    ]

    if any(re.search(pattern, message) for pattern in search_patterns):
        return {
            "status": "success",
            "intent": "search_emails",
            "search_query": user_message.strip()
        }

    # 7. Compose a new email.
    compose_patterns = [
        r"\bcompose\b",
        r"\bwrite email\b",
        r"\bcreate email\b",
        r"\bdraft email\b",
        r"email ekak liyanna",
        r"email ekak hadanna",
        r"mail ekak yawanna"
    ]

    if any(re.search(pattern, message) for pattern in compose_patterns):
        return {
            "status": "success",
            "intent": "compose_email",
            "original_message": user_message.strip()
        }

    return {
        "status": "not_email",
        "message": "This command is not recognized as an email command."
    }


def select_email_from_command(user_message: str) -> dict:
    """
    Select an email from previously retrieved search results.
    Supports English, Singlish and Sinhala numbers.
    """

    global _pending_email_results
    global _pending_email_action
    global _pending_reply_email
    global _pending_forward_email

    if not _pending_email_results:
        return {
            "status": "no_pending_selection",
            "message": "There are no pending emails to select."
        }

    message = user_message.lower().strip()

    number_words = {
        1: [
            "first", "1st", "one",
            "palaweni", "mulaweni",
            "පළවෙනි", "පළමු", "මුල්", "මුල", "මුලින්"
        ],
        2: [
            "second", "2nd", "two",
            "deweni", "දෙවෙනි",
            "දෙවනි", "දෙවන", "දෙක", "දෙවැනි"
        ],
        3: [
            "third", "3rd", "three",
            "thunweni", "තුන්වෙනි", "තුන්වන"
        ],
        4: [
            "fourth", "4th", "four",
            "hatara", "හතරවෙනි", "හතරවන"
        ],
        5: [
            "fifth", "5th", "five",
            "pasweni", "පස්වෙනි", "පස්වන"
        ]
    }

    selected_number = None

    digit_match = re.search(r"\b([1-9])\b", message)

    if digit_match:
        selected_number = int(digit_match.group(1))

    else:
        for number, words in number_words.items():
            if any(word in message for word in words):
                selected_number = number
                break

    if selected_number is None:
        return {
            "status": "invalid_selection",
            "message": "Please specify which email number to read."
        }

    if selected_number > len(_pending_email_results):
        return {
            "status": "invalid_selection",
            "message": "That email number is not available."
        }

    selected_email = _pending_email_results[selected_number - 1]

    result = get_email_by_id(selected_email["id"])

    if result.get("status") == "success":

        if _pending_email_action == "reply":
            _pending_reply_email = result
            _pending_email_results = []
            _pending_email_action = "read"

            return {
                "status": "reply_target_selected",
                "message": "Email selected successfully for replying.",
                "email": result 
            }

        
    if _pending_email_action == "forward":
        _pending_forward_email = result
        _pending_email_results = []
        _pending_email_action = "read"

        return {
            "status": "forward_target_selected",
            "message": "Email selected successfully for forwarding.",
            "email": result
        }

    if _pending_email_action == "reply":
        _pending_reply_email = result
        _pending_email_results = []
        _pending_email_action = "read"

        return {
            "status": "reply_target_selected",
            "message": "Email selected successfully for replying.",
            "email": result
        }

    return result


def reply_email_from_command(user_message: str) -> dict:
    """
    Find the email that the user wants to reply to.
    If multiple emails match, ask the user to select one.
    """

    global _pending_email_results
    global _pending_email_action
    global _pending_reply_email
    global _pending_reply_instructions

    _pending_email_results = []
    _pending_reply_email = None
    _pending_reply_instructions = False

    search_query = build_reply_search_query(user_message)

    print("REPLY SEARCH QUERY:", search_query)

    result = search_emails(
        search_query=search_query,
        max_results=10
    )

    if result.get("status") != "success":
        return result

    emails = result.get("emails", [])

    if not emails:
        return {
            "status": "not_found",
            "message": "No matching email was found to reply to."
        }

    if len(emails) > 1:
        _pending_email_results = emails
        _pending_email_action = "reply"

        return {
            "status": "multiple_matches",
            "action": "reply",
            "count": len(emails),
            "emails": [
                {
                    "id": email.get("id"),
                    "sender": email.get("sender"),
                    "subject": email.get("subject"),
                    "date": email.get("date"),
                    "snippet": email.get("snippet")
                }
                for email in emails
            ],
            "message": "Multiple emails found. Please select one to reply to."
        }

    selected_email = get_email_by_id(emails[0]["id"])

    if selected_email.get("status") == "success":
        _pending_reply_email = selected_email
        _pending_email_action = "read"

        return {
            "status": "reply_target_selected",
            "message": "Email selected successfully for replying.",
            "email": selected_email
        }

    return selected_email


def forward_email_from_command(user_message: str) -> dict:
    """
    Find the email that the user wants to forward.
    If multiple emails match, ask the user to select one.
    """

    global _pending_email_results
    global _pending_email_action
    global _pending_forward_email

    _pending_email_results = []
    _pending_forward_email = None

    search_query = build_gmail_search_query(user_message)

    print("FORWARD SEARCH QUERY:", search_query)

    result = search_emails(
        search_query=search_query,
        max_results=10
    )

    if result.get("status") != "success":
        return result

    emails = result.get("emails", [])

    if not emails:
        return {
            "status": "not_found",
            "message": "No matching email was found to forward."
        }

    if len(emails) > 1:
        _pending_email_results = emails
        _pending_email_action = "forward"

        return {
            "status": "multiple_matches",
            "action": "forward",
            "count": len(emails),
            "emails": [
                {
                    "id": email.get("id"),
                    "sender": email.get("sender"),
                    "subject": email.get("subject"),
                    "date": email.get("date"),
                    "snippet": email.get("snippet")
                }
                for email in emails
            ],
            "message": "Multiple emails found. Please select one to forward."
        }

    selected_email = get_email_by_id(emails[0]["id"])

    if selected_email.get("status") == "success":
        _pending_forward_email = selected_email
        _pending_email_action = "read"

        return {
            "status": "forward_target_selected",
            "message": "Email selected successfully for forwarding.",
            "email": selected_email
        }

    return selected_email


def detect_reply_language(user_instructions: str) -> str:
    """
    Detect whether reply instructions are in
    Sinhala, Singlish or English.
    """

    if not isinstance(user_instructions, str):
        return "English"

    message = user_instructions.strip().lower()

    if not message:
        return "English"

    # Sinhala Unicode character detection
    if re.search(r"[\u0D80-\u0DFF]", message):
        return "Sinhala"

    # Common Singlish words
    singlish_words = {
        "mama", "mata", "mage", "oya", "oyata",
        "karanna", "karala", "denna", "danna",
        "kiyanna", "kiyala", "thiyenawa",
        "thiyenne", "puluwan", "oni", "one",
        "epa", "ganna", "yanna", "yawanna",
        "hoyanna", "pennanna", "balanna",
        "mokakda", "kohomada", "ekata",
        "eka", "gana", "gena", "wenawa",
        "wenne", "hari", "nathnam", "machan"
    }

    words = set(re.findall(r"[a-zA-Z]+", message))

    singlish_matches = words.intersection(singlish_words)

    # Two or more Singlish indicators are treated as Singlish.
    if len(singlish_matches) >= 2:
        return "Sinhala"

    return "English"

def detect_requested_email_language(user_message: str) -> str:
    """
    Detect the language requested for the generated email,
    not merely the language used in the command.
    """

    message = user_message.lower()

    sinhala_patterns = [
        r"සිංහලෙන්",
        r"සිංහල භාෂාවෙන්",
        r"\bin sinhala\b",
        r"\bsinhala walin\b",
        r"\bsinhala language\b"
    ]

    english_patterns = [
        r"ඉංග්‍රීසියෙන්",
        r"ඉංග්‍රීසි භාෂාවෙන්",
        r"\bin english\b",
        r"\benglish walin\b",
        r"\benglish language\b",
        r"\benglish\s*වලින්"
    ]

    if any(re.search(p, message) for p in english_patterns):
        return "English"

    if any(re.search(p, message) for p in sinhala_patterns):
        return "Sinhala"

    return detect_reply_language(user_message)

def generate_and_save_reply_draft(
    user_instructions: str,
    tone: str = "professional",
    language: str = "English"
) -> dict:
    """
    Generate an AI reply to the selected email
    and save it as a Gmail draft.
    """

    global _pending_reply_email
    global _pending_reply_instructions

    if not _pending_reply_email:
        return {
            "status": "error",
            "message": "Please select an email to reply to first."
        }

    original_email = _pending_reply_email

    # Generate the AI reply
    generated = generate_reply_content(
        email_details=original_email,
        user_instructions=user_instructions,
        tone=tone,
        language=language
    )

    if generated.get("status") != "success":
        return generated

    reply_body = generated.get("body", "").strip()

    if not reply_body:
        return {
            "status": "error",
            "message": "Generated reply is empty."
        }

    # Save the reply as a draft in the original email thread
    draft_result = create_reply_draft(
        message_id=original_email["id"],
        reply_body=reply_body
    )

    if draft_result.get("status") != "success":
        return draft_result
    
    # Clear reply conversation state after successful draft creation
    _pending_reply_email = None
    _pending_reply_instructions = False

    return {
        "status": "success",
        "message": "AI reply generated and saved as Gmail draft.",
        "sender": original_email.get("sender"),
        "original_subject": original_email.get("subject"),
        "reply_body": reply_body,
        "draft_id": draft_result.get("draft_id"),
        "message_id": draft_result.get("message_id"),
        "thread_id": draft_result.get("thread_id")
    }

def read_email_from_command(user_message: str) -> dict:
    """
    Search for an email and retrieve its full content.
    If multiple emails match, return a selection list.
    """
    global _pending_email_action
    global _pending_email_results
    _pending_email_results = []
    search_query = build_gmail_search_query(user_message)

    result = search_emails(
        search_query=search_query,
        max_results=10
    )

    if result.get("status") != "success":
        return result

    emails = result.get("emails", [])

    if not emails:
        return {
            "status": "not_found",
            "message": "No matching emails were found."
        }
    _pending_email_action = "read"
    _pending_email_results = []

    if len(emails) > 1:
        _pending_email_results = emails
        return {
            "status": "multiple_matches",
            "count": len(emails),
            "emails": [
                {
                    "id": email.get("id"),
                    "sender": email.get("sender"),
                    "subject": email.get("subject"),
                    "date": email.get("date"),
                    "snippet": email.get("snippet")
                }
                for email in emails
            ],
            "message": "Multiple emails found. Please select one."
        }

    selected_email = get_email_by_id(emails[0]["id"])

    return selected_email


def handle_email_command(user_message: str) -> dict:
    """
    Main Email Agent handler.
    Routes inbox, search, read, reply and compose commands.
    """

    global _pending_reply_instructions
    global _pending_compose_stage
    global _pending_compose_data
    global _pending_forward_stage
    global _pending_forward_email

    detected = detect_email_command(user_message)

    if detected.get("status") != "success":
        return detected

    intent = detected["intent"]

    try:
        # Read a particular email.
        if intent == "read_email":
            return read_email_from_command(user_message)

        # Select an email from pending results.
        if intent == "select_email":
            result = select_email_from_command(user_message)

            if result.get("status") == "forward_target_selected":
                _pending_forward_stage = "recipient"

                return {
                    "status": "needs_forward_recipient",
                    "message": "Who should I forward this email to?",
                    "email": result.get("email")
                }
            
            if result.get("status") == "reply_target_selected":
                _pending_reply_instructions = True

                return {
                    "status": "needs_reply_instructions",
                    "message": "What would you like to say in your reply?",
                    "email": result.get("email")
                }

            return result

                # Start a forward workflow.
        if intent == "forward_email":
            result = forward_email_from_command(user_message)

            if result.get("status") == "forward_target_selected":
                _pending_forward_stage = "recipient"

                return {
                    "status": "needs_forward_recipient",
                    "message": "Who should I forward this email to?",
                    "email": result.get("email")
                }

            return result
        
        # Start a reply workflow.
        if intent == "reply_email":
            result = reply_email_from_command(user_message)

            if result.get("status") == "reply_target_selected":
                _pending_reply_instructions = True

                return {
                    "status": "needs_reply_instructions",
                    "message": "What would you like to say in your reply?",
                    "email": result.get("email")
                }

            return result

        # Generate AI reply and save it as a Gmail draft.
        
        if intent == "reply_instructions":

            reply_language = detect_reply_language(user_message)

            print("DETECTED REPLY LANGUAGE:", reply_language)

            result = generate_and_save_reply_draft(
                user_instructions=user_message,
                tone="professional",
                language=reply_language
            )

            if result.get("status") == "success":
                _pending_reply_instructions = False

            return result

        # Get latest inbox emails.
        if intent == "get_latest_emails":
            return get_latest_emails(
                max_results=5,
                unread_only=detected["unread_only"]
            )

        # Search emails.
        if intent == "search_emails":
            search_query = build_gmail_search_query(user_message)

            sender_match = re.search(
                r'\bfrom:\s*\(?([^)]*)\)?',
                search_query,
                re.IGNORECASE
            )

            if sender_match:
                sender_name = (
                    sender_match.group(1)
                    .strip()
                    .strip('"')
                    .strip("'")
                )

                return search_emails_by_sender(
                    sender_name=sender_name,
                    max_results=10
                )

            return search_emails(
                search_query=search_query,
                max_results=10
            )

                # Receive recipient and create forward draft.
        if intent == "forward_recipient":

            recipient = user_message.strip()

            if not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.[^@\s]+",
                recipient
            ):
                return {
                    "status": "needs_forward_recipient",
                    "message": "Please provide a valid email address."
                }

            if not _pending_forward_email:
                _pending_forward_stage = None
                return {
                    "status": "error",
                    "message": "No email is currently selected for forwarding."
                }

            result = create_forward_draft(
                message_id=_pending_forward_email["id"],
                to=recipient
            )

            if result.get("status") == "success":
                _pending_forward_stage = None
                _pending_forward_email = None

            return result
        #
        # Start composing a new email.
        if intent == "compose_email":

            _pending_compose_stage = "recipient"
            _pending_compose_data = {}

            return {
                "status": "needs_recipient",
                "message": "Who should I send this email to?"
            }

        # Receive the recipient email address.
        if intent == "compose_recipient":

            recipient = user_message.strip()

            if not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.[^@\s]+",
                recipient
            ):
                return {
                    "status": "needs_recipient",
                    "message": "Please provide a valid email address."
                }

            _pending_compose_data["to"] = recipient
            _pending_compose_stage = "purpose"

            return {
                "status": "needs_purpose",
                "message": "What is the purpose of this email?"
            }

        # Receive purpose and generate the email draft.
        if intent == "compose_purpose":

            purpose = user_message.strip()

            if not purpose:
                return {
                    "status": "needs_purpose",
                    "message": "Please describe what this email should be about."
                }

            reply_language = detect_requested_email_language(purpose)

            result = generate_and_save_email_draft(
                to=_pending_compose_data["to"],
                purpose=purpose,
                context="",
                tone="professional",
                language=reply_language
            )

            if result.get("status") == "success":
                _pending_compose_stage = None
                _pending_compose_data = {}

            return result


        return {
            "status": "error",
            "message": "Unsupported email intent."
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        return {
            "status": "error",
            "message": "Email operation failed.",
            "details": str(e)
        }

