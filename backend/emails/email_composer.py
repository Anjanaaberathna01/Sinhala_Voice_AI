from backend.llm_service import generate_auxiliary_reply
from backend.emails.email_service import create_email_draft


EMAIL_SYSTEM_INSTRUCTION = """
You are ARIA, a professional email writing assistant.

Your task is to write clear, natural and professional emails.

Rules:
1. Write an appropriate email subject.
2. Write the complete email body.
3. Never invent personal details, qualifications, experience or achievements.
4. Use only the information provided by the user.
5. Follow the requested language and tone.
6. Do not include explanations outside the requested email.
7. Do not send emails. Only generate email content.

You MUST use this exact output format:

SUBJECT: [Email subject]

BODY:
[Complete email body]
"""


def generate_email_content(
    purpose: str,
    context: str = "",
    tone: str = "professional",
    language: str = "English"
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

    generated = generate_email_content(
        purpose=purpose,
        context=context,
        tone=tone,
        language=language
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