"""
Sends emails via Power Automate HTTP trigger webhook.
"""
import asyncio
import httpx
import logging
from app.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


async def send_email(to: str, subject: str, body: str,
                     email_type: str = "general") -> dict:
    """
    POST to Power Automate HTTP trigger.
    The PA flow reads 'to', 'subject', 'body' from the JSON body
    and sends via Outlook/Office 365.
    """
    webhook_url = settings.power_automate_email_webhook
    if not webhook_url:
        return {"sent": False, "reason": "POWER_AUTOMATE_EMAIL_WEBHOOK not configured"}

    payload = {
        "to": to,
        "subject": subject,
        "body": body,
        "email_type": email_type
    }

    try:
        async with httpx.AsyncClient(timeout=15.0, verify=settings.power_automate_verify_ssl) as client:
            response = await client.post(webhook_url, json=payload)
            response.raise_for_status()
            logger.info(
                "Power Automate email webhook success (type=%s, status=%s)",
                email_type,
                response.status_code,
            )
            return {"sent": True, "status_code": response.status_code}
    except httpx.HTTPError as e:
        logger.exception("Power Automate email webhook failed (type=%s)", email_type)
        return {"sent": False, "reason": str(e)}


def build_leave_approval_email(employee_name: str, manager_name: str,
                                leave_type: str, start: str, end: str,
                                days: int, request_id: str,
                                approval_url: str = "#") -> tuple[str, str]:
    subject = f"[Action Required] Leave Approval Request – {employee_name}"
    body = f"""
Hi {manager_name},

{employee_name} has submitted a leave request and requires your approval.

Details:
- Request ID: {request_id}
- Leave Type: {leave_type.title()}
- From: {start}  To: {end}
- Working Days: {days}

Please approve or reject via the HR system.

Regards,
HR Copilot System
    """.strip()
    return subject, body


def send_email_sync(to: str, subject: str, body: str,
                    email_type: str = "general") -> dict:
    """
    Synchronous wrapper for send_email, for use in non-async contexts
    such as LangGraph nodes.
    """
    return asyncio.run(send_email(to=to, subject=subject, body=body, email_type=email_type))