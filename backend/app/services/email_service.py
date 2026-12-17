"""Thin Resend/Brevo free-tier email sender + persistent in-app notification helper."""

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import logger
from app.models.clinical_ops import Notification


async def send_email(to_email: str, subject: str, text_body: str) -> bool:
    """Send transactional email via Resend or Brevo; gracefully no-ops when EMAIL_API_KEY is unset."""
    if not settings.EMAIL_API_KEY:
        logger.warning(f"EMAIL_API_KEY not configured; skipped email to {to_email}: {subject}")
        return False
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            if settings.EMAIL_PROVIDER == "brevo":
                res = await client.post(
                    "https://api.brevo.com/v3/smtp/email",
                    headers={"api-key": settings.EMAIL_API_KEY, "Content-Type": "application/json"},
                    json={
                        "sender": {"email": settings.EMAIL_FROM, "name": "NIRMAYA"},
                        "to": [{"email": to_email}],
                        "subject": subject,
                        "textContent": text_body,
                    },
                )
            else:
                res = await client.post(
                    "https://api.resend.com/emails",
                    headers={"Authorization": f"Bearer {settings.EMAIL_API_KEY}", "Content-Type": "application/json"},
                    json={
                        "from": settings.EMAIL_FROM,
                        "to": [to_email],
                        "subject": subject,
                        "text": text_body,
                    },
                )
        return res.status_code in (200, 201, 202)
    except Exception as exc:
        logger.warning(f"Transactional email failed ({settings.EMAIL_PROVIDER}): {exc}")
        return False


async def create_notification(
    db: AsyncSession,
    *,
    user_id: str,
    title: str,
    body: str,
    category: str = "system",
) -> Notification:
    row = Notification(user_id=user_id, title=title[:160], body=body[:500], category=category)
    db.add(row)
    await db.flush()
    return row
