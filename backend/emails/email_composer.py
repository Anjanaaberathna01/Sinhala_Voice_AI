from backend.llm_service import generate_auxiliary_reply
from backend.emails.email_service import create_email_draft
from backend.database.database import get_all_memories

def get_email_signature_name() -> str:
    """
    Retrieve the user's name from ARIA memory.
    """

    try:
        memories = get_all_memories()

        for memory in memories:
            if memory.get("memory_key") == "user_name":
                return str(memory.get("memory_value", "")).strip()

    except Exception as e:
        print("Could not retrieve user name:", e)

    return ""

EMAIL_SYSTEM_INSTRUCTION = """
You are ARIA, an intelligent and professional email writing assistant.

Your task is to create complete, natural, polite and well-structured emails.

IMPORTANT RULES:

1. Always write a meaningful and appropriate email subject.

2. Write a complete email, not just a short sentence or a summary
   of the user's request.

3. Understand the user's intention and expand it into a natural,
   professional email with sufficient context.

4. For a simple thank-you email:
   - Begin with an appropriate greeting.
   - Clearly express gratitude.
   - Briefly explain what you are thankful for, using the
     information provided by the user.
   - Include a polite closing.
   - Keep the email concise but complete.

5. For professional emails, use a clear structure:
   - Greeting
   - Opening sentence
   - Main message
   - Relevant details or request
   - Polite closing
   - Signature, if a name is provided.

6. Normally write around 70-150 words when appropriate.
   Do not unnecessarily lengthen simple emails.

7. Never invent personal details, qualifications, experience,
   achievements, dates, promises or other facts.

8. Use only the information provided by the user.
   Do not invent the recipient's name.
   If the recipient's name is unknown, use an appropriate
   general greeting such as "Hello," or "Dear Sir/Madam,".

9. Never use placeholders such as [Your Name],
   [Recipient Name] or [Company Name].
   If a personal detail is unavailable, omit it.

10. Follow the explicitly requested output language.
    The language used to give the command does not determine
    the language of the email.

11. Follow the requested tone. Use professional and polite
    language by default.

12. Do not include explanations, notes or comments outside
    the email.

13. Do not send emails. Only generate email content.

You MUST use this exact output format:

SUBJECT: [Email subject]

BODY:
[Complete email body]
"""



def generate_email_content(
    purpose: str,
    context: str = "",
    tone: str = "professional",
    language: str = "English",
    user_name: str = ""
) -> dict:
    """
    Generate an email subject and body using ARIA's existing LLM.
    Does not create or send an email.
    """

    if not isinstance(purpose, str) or not purpose.strip():
        return {
            "status": "error",
            "message": "Email purpose cannot be empty."
        }

    prompt = f"""
Write an email based on the following information.

Email purpose:
{purpose.strip()}

Additional context:
{context.strip() if context else "No additional context provided."}

Requested tone:
{tone}

Requested language:
{language}

User's name for email signature:
{user_name if user_name else "Not available"}
Return the subject and body using the required format.
"""

    try:
        generated_text = generate_auxiliary_reply(
            prompt=prompt,
            system_instruction=EMAIL_SYSTEM_INSTRUCTION
        )

        if not generated_text:
            return {
                "status": "error",
                "message": "AI could not generate email content."
            }

        subject_part = generated_text.partition("SUBJECT:")[2]

        if not subject_part:
            return {
                "status": "error",
                "message": "AI response does not contain an email subject."
            }

        subject, separator, body_part = subject_part.partition("BODY:")

        if not separator:
            return {
                "status": "error",
                "message": "AI response does not contain an email body."
            }

        subject = subject.strip()
        body = body_part.strip()

        # Add the user's name as the email signature.
        if user_name:
            last_lines = [
                line.strip()
                for line in body.splitlines()
                if line.strip()
            ]

            if not last_lines or last_lines[-1] != user_name:
                body = body.rstrip() + f"\n\n{user_name}"

        if not subject or not body:
            return {
                "status": "error",
                "message": "Generated subject or body is empty."
            }

        return {
            "status": "success",
            "subject": subject,
            "body": body
        }

    except Exception as e:
        return {
            "status": "error",
            "message": f"Email generation failed: {str(e)}"
        }


def generate_reply_content(
    email_details: dict,
    user_instructions: str,
    tone: str = "professional",
    language: str = "English"
) -> dict:
    """
    Generate an AI reply based on an existing email
    and the user's instructions.
    """

    if not isinstance(email_details, dict):
        return {
            "status": "error",
            "message": "Invalid original email details."
        }

    if not user_instructions or not user_instructions.strip():
        return {
            "status": "error",
            "message": "Please provide instructions for the reply."
        }

    original_sender = email_details.get("sender", "Unknown")
    original_subject = email_details.get("subject", "")
    original_body = email_details.get("body", "")

    if not original_body.strip():
        original_body = email_details.get("snippet", "")

    if not original_body.strip():
        return {
            "status": "error",
            "message": "Original email has no readable content."
        }

    system_instruction = """
You are ARIA, a professional email reply assistant.

Your task is to write a suitable reply to an existing email.

IMPORTANT RULES:

1. Understand the original email before writing.
2. Follow the user's instructions carefully.
3. Write a natural, polite and professional reply.
4. Never invent personal details, qualifications,
   experience, promises, dates or facts.
5. Only include information provided by the user
   or clearly supported by the original email.
6. Do not copy the entire original email.
7. Do not generate a new subject line.
8. Do not include explanations or comments outside
   the email reply.
9. Use the requested output language.
10. Return ONLY the complete email reply body.
"""

    prompt = f"""
Write a reply to this original email.

ORIGINAL SENDER:
{original_sender}

ORIGINAL SUBJECT:
{original_subject}

ORIGINAL EMAIL:
{original_body}

USER'S REPLY INSTRUCTIONS:
{user_instructions}

TONE:
{tone}

REPLY LANGUAGE:
{language}

Generate only the complete reply email body.
"""

    try:
        result = generate_auxiliary_reply(
            prompt,
            system_instruction
        )

        if not isinstance(result, str) or not result.strip():
            return {
                "status": "error",
                "message": "AI could not generate the reply."
            }

        reply_body = result.strip()

        if reply_body.upper().startswith("BODY:"):
            reply_body = reply_body[5:].strip()

        return {
            "status": "success",
            "message": "AI reply generated successfully.",
            "body": reply_body,
            "tone": tone,
            "language": language
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }

def generate_and_save_email_draft(
    to: str,
    purpose: str,
    context: str = "",
    tone: str = "professional",
    language: str = "English",
    cc: str = None
) -> dict:
    """
    Generate an AI email and save it as a Gmail draft.
    This function NEVER sends the email.
    """

    if not isinstance(to, str) or not to.strip():
        return {
            "status": "error",
            "message": "Recipient email address is required."
        }

    user_name = get_email_signature_name()

    generated = generate_email_content(
            purpose=purpose,
            context=context,
            tone=tone,
            language=language,
            user_name=user_name
        )

    if generated.get("status") != "success":
        return generated

    try:
        draft_result = create_email_draft(
            to=to.strip(),
            subject=generated["subject"],
            body=generated["body"],
            cc=cc
        )

        if draft_result.get("status") != "success":
            return draft_result

        return {
            "status": "success",
            "message": "AI email generated and saved as Gmail draft.",
            "recipient": to.strip(),
            "subject": generated["subject"],
            "body": generated["body"],
            "draft_id": draft_result.get("draft_id"),
            "message_id": draft_result.get("message_id"),
            "thread_id": draft_result.get("thread_id")
        }

    except Exception as e:
        return {
            "status": "error",
            "message": f"Could not save Gmail draft: {str(e)}"
        }