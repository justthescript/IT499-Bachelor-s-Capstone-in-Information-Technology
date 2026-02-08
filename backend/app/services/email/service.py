import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.models.communication_log import CommunicationLog, CommunicationChannel, CommunicationStatus
import logging

logger = logging.getLogger(__name__)


async def send_email(to_email: str, subject: str, body: str) -> bool:
    """
    Simple standalone email function for sending emails without database logging.

    Args:
        to_email: Recipient email address
        subject: Email subject
        body: HTML body content

    Returns:
        True if successful, False otherwise
    """
    try:
        message = MIMEMultipart("alternative")
        message["Subject"] = subject
        message["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
        message["To"] = to_email

        html_part = MIMEText(body, "html")
        message.attach(html_part)

        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(message)

        logger.info(f"Email sent successfully to {to_email}")
        return True

    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {e}")
        return False


class EmailService:
    """Service for sending emails via SMTP."""

    def __init__(self):
        self.smtp_host = settings.SMTP_HOST
        self.smtp_port = settings.SMTP_PORT
        self.smtp_user = settings.SMTP_USER
        self.smtp_password = settings.SMTP_PASSWORD
        self.from_email = settings.SMTP_FROM_EMAIL
        self.from_name = settings.SMTP_FROM_NAME

    async def send_email(
        self,
        db: AsyncSession,
        to_email: str,
        subject: str,
        body_html: str,
        template_key: str,
    ) -> bool:
        """
        Send an email and log it.

        Args:
            db: Database session
            to_email: Recipient email address
            subject: Email subject
            body_html: HTML body content
            template_key: Template identifier for logging

        Returns:
            True if successful, False otherwise
        """
        try:
            message = MIMEMultipart("alternative")
            message["Subject"] = subject
            message["From"] = f"{self.from_name} <{self.from_email}>"
            message["To"] = to_email

            html_part = MIMEText(body_html, "html")
            message.attach(html_part)

            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(message)

            logger.info(f"Email sent successfully to {to_email}")

            # Log the communication
            body_preview = body_html[:200] if body_html else None
            comm_log = CommunicationLog(
                recipient=to_email,
                channel=CommunicationChannel.EMAIL,
                template_key=template_key,
                subject=subject,
                body_preview=body_preview,
                sent_at=datetime.utcnow(),
                status=CommunicationStatus.SENT,
            )
            db.add(comm_log)
            await db.commit()

            return True

        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {e}")

            # Log the failed attempt
            comm_log = CommunicationLog(
                recipient=to_email,
                channel=CommunicationChannel.EMAIL,
                template_key=template_key,
                subject=subject,
                body_preview=None,
                sent_at=datetime.utcnow(),
                status=CommunicationStatus.FAILED,
            )
            db.add(comm_log)
            await db.commit()

            return False

    async def send_foster_approval_email(
        self, db: AsyncSession, foster_email: str, foster_name: str, form_token: str
    ) -> bool:
        """
        Send foster application approval email with profile completion link.

        Args:
            db: Database session
            foster_email: Foster's email address
            foster_name: Foster's name
            form_token: Signed token for the form

        Returns:
            True if successful, False otherwise
        """
        form_url = f"{settings.FRONTEND_URL}/public/foster-profile/{form_token}"

        subject = "Your Foster Application Has Been Approved! 🐾"
        body_html = f"""
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>Foster Application Approved</title>
  <style>
    body {{ margin:0; padding:0; background:#f6f6f6; }}
    img {{ border:0; outline:none; text-decoration:none; -ms-interpolation-mode:bicubic; }}
    table {{ border-collapse:collapse; }}
    .preheader {{ display:none !important; visibility:hidden; opacity:0; color:transparent; height:0; width:0; max-height:0; max-width:0; overflow:hidden; }}
    a {{ text-decoration:none; }}
  </style>
</head>

<body style="margin:0; padding:0; background-color:#f6f6f6;">
  <div class="preheader">
    Your foster application is approved. Create your Foster Profile to get started!
  </div>

  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background-color:#f6f6f6; padding:24px 12px;">
    <tr>
      <td align="center">
        <table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:600px; max-width:600px; background:#ffffff; border-radius:16px; overflow:hidden; box-shadow:0 6px 22px rgba(0,0,0,0.08);">

          <tr>
            <td style="padding:0;">
              <div style="height:8px; background:linear-gradient(90deg,#f39c12,#f9d423,#f39c12);"></div>
            </td>
          </tr>

          <tr>
            <td align="center" style="padding:26px 24px 10px 24px;">
              <img
             src="https://static.wixstatic.com/media/4cb683_a8d649d3589846568a30460f1d077d32~mv2.png/v1/fill/w_362,h_362,al_c,q_85,usm_0.66_1.00_0.01,enc_avif,quality_auto/bddc_logo-removebg-preview.png"
                alt="Big Dogs Don't Cry"
                width="170"
                style="display:block; width:170px; max-width:70%; height:auto;"
              />
            </td>
          </tr>

          <tr>
            <td align="center" style="padding:10px 28px 0 28px;">
              <h1 style="margin:0; font-family:Arial, Helvetica, sans-serif; font-size:26px; line-height:1.25; color:#1f1f1f;">
                Your foster application has been approved!
              </h1>
              <p style="margin:12px 0 0 0; font-family:Arial, Helvetica, sans-serif; font-size:16px; line-height:1.6; color:#444;">
                We're so excited to welcome you to the Big Dogs Don't Cry family.
              </p>
            </td>
          </tr>

          <tr>
            <td style="padding:18px 28px 0 28px;">
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#fff7e8; border:1px solid #ffe2b8; border-radius:14px;">
                <tr>
                  <td style="padding:18px 18px;">
                    <p style="margin:0; font-family:Arial, Helvetica, sans-serif; font-size:16px; line-height:1.7; color:#2b2b2b;">
                      <strong>One last step</strong> before you're ready to roll: please create your
                      <strong>Foster Profile</strong>. This helps us match you with the right pup based on
                      your home, preferences, and capacity.
                    </p>
                    <p style="margin:10px 0 0 0; font-family:Arial, Helvetica, sans-serif; font-size:16px; line-height:1.7; color:#2b2b2b;">
                      Think of it as your "foster superpower" setup. 🐾
                    </p>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <tr>
            <td align="center" style="padding:22px 28px 6px 28px;">
              <a
                href="{form_url}"
                style="display:inline-block; font-family:Arial, Helvetica, sans-serif; font-size:16px; font-weight:700; color:#ffffff; background:#f39c12; border-radius:12px; padding:14px 22px; border:1px solid rgba(0,0,0,0.06);"
              >
                Complete My Foster Profile
              </a>

              <p style="margin:12px 0 0 0; font-family:Arial, Helvetica, sans-serif; font-size:13px; line-height:1.6; color:#666;">
                Button not working? Copy and paste this link into your browser:<br />
                <span style="word-break:break-all; color:#8a5a00;">
                  {form_url}
                </span>
              </p>
            </td>
          </tr>

          <tr>
            <td style="padding:10px 28px 0 28px;">
              <p style="margin:0; font-family:Arial, Helvetica, sans-serif; font-size:15px; line-height:1.7; color:#444;">
                Thanks again for being the kind of human who makes room for a dog who needs it.
                Fosters are the reason we can save lives, and we're genuinely grateful you're here.
              </p>
            </td>
          </tr>

          <tr>
            <td style="padding:18px 28px 26px 28px;">
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-top:1px solid #eee; margin-top:18px;">
                <tr>
                  <td style="padding-top:16px;">
                    <p style="margin:0; font-family:Arial, Helvetica, sans-serif; font-size:12px; line-height:1.6; color:#777;">
                      Big Dogs Don't Cry Animal Rescue<br />
                      You're receiving this because you applied to foster with us.
                    </p>
                    <p style="margin:8px 0 0 0; font-family:Arial, Helvetica, sans-serif; font-size:12px; line-height:1.6; color:#777;">
                      © Big Dogs Don't Cry. All pawprints reserved. 🐶
                    </p>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

        </table>
      </td>
    </tr>
  </table>
</body>
</html>
        """

        return await self.send_email(
            db=db,
            to_email=foster_email,
            subject=subject,
            body_html=body_html,
            template_key="foster_approval",
        )

    async def send_foster_profile_form(
        self, db: AsyncSession, foster_email: str, foster_name: str, form_token: str
    ) -> bool:
        """
        Legacy method - redirects to send_foster_approval_email.
        Kept for backward compatibility.
        """
        return await self.send_foster_approval_email(db, foster_email, foster_name, form_token)
