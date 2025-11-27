"""Email service for sending notifications."""

import structlog
from typing import Optional
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from src.config import settings
from src.models.tenant import Tenant

logger = structlog.get_logger()

# Try to import aiosmtplib
try:
    import aiosmtplib
    SMTP_AVAILABLE = True
except ImportError:
    SMTP_AVAILABLE = False
    logger.warning("aiosmtplib not available, email sending will be simulated")


class EmailService:
    """Service for sending emails."""

    def __init__(self):
        self.smtp_host = settings.smtp_host
        self.smtp_port = settings.smtp_port
        self.smtp_user = settings.smtp_user
        self.smtp_password = settings.smtp_password
        self.from_name = settings.smtp_from_name
        self.from_email = settings.smtp_from_email
        self.frontend_url = settings.frontend_url
        self.admin_alert_email = settings.admin_alert_email

    async def send_welcome_email(self, tenant: Tenant, temp_password: str):
        """Send welcome email to new tenant admin."""
        subject = f"Welcome to AgentCare - Your Free Trial is Ready!"

        # Generate login URL
        login_url = f"{self.frontend_url}/login"

        # HTML email body
        html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background: linear-gradient(135deg, #6366f1, #8b5cf6); padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
        .header h1 {{ color: white; margin: 0; }}
        .content {{ background: #f9fafb; padding: 30px; border-radius: 0 0 10px 10px; }}
        .credentials {{ background: white; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #6366f1; }}
        .button {{ display: inline-block; background: linear-gradient(135deg, #6366f1, #8b5cf6); color: white; padding: 12px 30px; text-decoration: none; border-radius: 6px; margin: 20px 0; }}
        .footer {{ text-align: center; color: #666; font-size: 12px; margin-top: 30px; }}
        .warning {{ background: #fef3c7; padding: 15px; border-radius: 6px; margin: 20px 0; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Welcome to AgentCare!</h1>
        </div>
        <div class="content">
            <p>Hi {tenant.admin_first_name},</p>

            <p>Congratulations! Your free 30-day trial for <strong>{tenant.company_name}</strong> is now active.</p>

            <div class="credentials">
                <h3 style="margin-top: 0;">Your Login Credentials</h3>
                <p><strong>Email:</strong> {tenant.admin_email}</p>
                <p><strong>Temporary Password:</strong> {temp_password}</p>
                <p><strong>Portal URL:</strong> {self.frontend_url}</p>
            </div>

            <div class="warning">
                <strong>Important:</strong> For security, you will be asked to change your password on first login.
            </div>

            <center>
                <a href="{login_url}" class="button">Login to AgentCare</a>
            </center>

            <h3>What's Next?</h3>
            <ul>
                <li>Log in and explore your dashboard</li>
                <li>Set up your company profile</li>
                <li>Add your team members</li>
                <li>Start creating service requests</li>
            </ul>

            <p>Need help getting started? Our support team is here for you at <a href="mailto:support@agentcare.com">support@agentcare.com</a></p>

            <p>Best regards,<br>
            The AgentCare Team</p>
        </div>
        <div class="footer">
            <p>&copy; 2024 AgentCare Technologies. All rights reserved.</p>
            <p>Dubai, UAE</p>
        </div>
    </div>
</body>
</html>
"""

        # Plain text version
        text_body = f"""
Welcome to AgentCare!

Hi {tenant.admin_first_name},

Congratulations! Your free 30-day trial for {tenant.company_name} is now active.

Your Login Credentials:
- Email: {tenant.admin_email}
- Temporary Password: {temp_password}
- Portal URL: {self.frontend_url}

IMPORTANT: For security, you will be asked to change your password on first login.

What's Next?
1. Log in and explore your dashboard
2. Set up your company profile
3. Add your team members
4. Start creating service requests

Need help? Contact us at support@agentcare.com

Best regards,
The AgentCare Team
"""

        await self._send_email(
            to_email=tenant.admin_email,
            to_name=f"{tenant.admin_first_name} {tenant.admin_last_name}",
            subject=subject,
            html_body=html_body,
            text_body=text_body,
        )

    async def send_provisioning_complete_email(self, tenant: Tenant):
        """Send email when tenant provisioning is complete."""
        subject = "Your AgentCare Account is Ready!"

        html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Your Account is Ready!</h1>
        <p>Hi {tenant.admin_first_name},</p>
        <p>Great news! Your AgentCare account for <strong>{tenant.company_name}</strong> has been fully set up and is ready to use.</p>
        <p>Your subdomain: <strong>{tenant.subdomain}.agentcare.com</strong></p>
        <p>Start managing your maintenance services with AI-powered efficiency!</p>
        <p>Best regards,<br>The AgentCare Team</p>
    </div>
</body>
</html>
"""

        text_body = f"""
Your Account is Ready!

Hi {tenant.admin_first_name},

Great news! Your AgentCare account for {tenant.company_name} has been fully set up.

Your subdomain: {tenant.subdomain}.agentcare.com

Start managing your maintenance services with AI-powered efficiency!

Best regards,
The AgentCare Team
"""

        await self._send_email(
            to_email=tenant.admin_email,
            to_name=f"{tenant.admin_first_name} {tenant.admin_last_name}",
            subject=subject,
            html_body=html_body,
            text_body=text_body,
        )

    async def _send_email(
        self,
        to_email: str,
        to_name: str,
        subject: str,
        html_body: str,
        text_body: str,
    ):
        """Send an email."""
        logger.info("Sending email", to=to_email, subject=subject)

        if not SMTP_AVAILABLE or not self.smtp_user or not self.smtp_password:
            # Simulate email sending in development
            logger.info(
                "Email simulated (SMTP not configured)",
                to=to_email,
                subject=subject,
            )
            return

        try:
            # Create message
            message = MIMEMultipart("alternative")
            message["Subject"] = subject
            message["From"] = f"{self.from_name} <{self.from_email}>"
            message["To"] = f"{to_name} <{to_email}>"

            # Attach parts
            message.attach(MIMEText(text_body, "plain"))
            message.attach(MIMEText(html_body, "html"))

            # Send email
            await aiosmtplib.send(
                message,
                hostname=self.smtp_host,
                port=self.smtp_port,
                username=self.smtp_user,
                password=self.smtp_password,
                start_tls=True,
            )

            logger.info("Email sent successfully", to=to_email)

        except Exception as e:
            logger.error("Failed to send email", to=to_email, error=str(e))
            # Don't raise - email failure shouldn't block registration


    async def send_chat_transcript_email(
        self,
        to_email: str,
        to_name: str,
        session_id: str,
        messages: list,
        agent_name: str,
    ):
        """Send chat transcript to user's email."""
        subject = f"Your AgentCare Chat Transcript - Session {session_id[:8]}"

        # Format messages into HTML
        messages_html = ""
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            timestamp = msg.get("timestamp", "")

            if role == "user":
                messages_html += f"""
                <div style="background: #f0f4f8; padding: 12px 16px; border-radius: 12px 12px 12px 0; margin: 8px 0; margin-right: 40px;">
                    <p style="margin: 0; font-size: 12px; color: #666; margin-bottom: 4px;"><strong>You</strong> {timestamp}</p>
                    <p style="margin: 0;">{content}</p>
                </div>
                """
            else:
                messages_html += f"""
                <div style="background: linear-gradient(135deg, #6366f1, #8b5cf6); color: white; padding: 12px 16px; border-radius: 12px 12px 0 12px; margin: 8px 0; margin-left: 40px;">
                    <p style="margin: 0; font-size: 12px; opacity: 0.9; margin-bottom: 4px;"><strong>{agent_name}</strong> {timestamp}</p>
                    <p style="margin: 0;">{content}</p>
                </div>
                """

        html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; background: #f5f5f5; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background: linear-gradient(135deg, #6366f1, #8b5cf6); padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
        .header h1 {{ color: white; margin: 0; font-size: 24px; }}
        .header p {{ color: rgba(255,255,255,0.9); margin: 8px 0 0 0; }}
        .content {{ background: white; padding: 20px 30px; border-radius: 0 0 10px 10px; }}
        .messages {{ margin: 20px 0; }}
        .footer {{ text-align: center; color: #666; font-size: 12px; margin-top: 30px; padding: 20px; }}
        .cta {{ text-align: center; margin: 30px 0; }}
        .button {{ display: inline-block; background: linear-gradient(135deg, #6366f1, #8b5cf6); color: white; padding: 12px 30px; text-decoration: none; border-radius: 6px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Chat Transcript</h1>
            <p>Your conversation with {agent_name}</p>
        </div>
        <div class="content">
            <p>Hi {to_name},</p>
            <p>Thank you for chatting with us! Here's a copy of your conversation for your records.</p>

            <div class="messages">
                {messages_html}
            </div>

            <div class="cta">
                <p>Have more questions? Continue the conversation anytime!</p>
                <a href="{self.frontend_url}" class="button">Visit AgentCare</a>
            </div>
        </div>
        <div class="footer">
            <p>Session ID: {session_id}</p>
            <p>&copy; 2024 AgentCare Technologies. All rights reserved.</p>
        </div>
    </div>
</body>
</html>
"""

        # Plain text version
        text_messages = ""
        for msg in messages:
            role = "You" if msg.get("role") == "user" else agent_name
            content = msg.get("content", "")
            text_messages += f"{role}: {content}\n\n"

        text_body = f"""
Chat Transcript - Session {session_id[:8]}

Hi {to_name},

Thank you for chatting with us! Here's a copy of your conversation:

{text_messages}

Have more questions? Visit us at {self.frontend_url}

Session ID: {session_id}

Best regards,
The AgentCare Team
"""

        await self._send_email(
            to_email=to_email,
            to_name=to_name,
            subject=subject,
            html_body=html_body,
            text_body=text_body,
        )

        logger.info("Chat transcript email sent", to=to_email, session_id=session_id)

    async def send_session_failure_email(
        self,
        session_id: str,
        error_message: str,
        messages: list,
        registration_data: Optional[dict] = None,
    ):
        """Send failure notification to admin with complete chat transcript for debugging."""
        from datetime import datetime

        subject = "AgentCare - Chat session failed"

        # Format messages into HTML for debugging
        messages_html = ""
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            timestamp = msg.get("timestamp", "")

            if role == "user":
                messages_html += f"""
                <div style="background: #e3f2fd; padding: 12px 16px; border-radius: 8px; margin: 8px 0; border-left: 4px solid #2196f3;">
                    <p style="margin: 0; font-size: 12px; color: #666; margin-bottom: 4px;"><strong>User</strong> {timestamp}</p>
                    <pre style="margin: 0; white-space: pre-wrap; font-family: monospace;">{content}</pre>
                </div>
                """
            else:
                messages_html += f"""
                <div style="background: #f3e5f5; padding: 12px 16px; border-radius: 8px; margin: 8px 0; border-left: 4px solid #9c27b0;">
                    <p style="margin: 0; font-size: 12px; color: #666; margin-bottom: 4px;"><strong>Assistant</strong> {timestamp}</p>
                    <pre style="margin: 0; white-space: pre-wrap; font-family: monospace;">{content}</pre>
                </div>
                """

        # Format registration data if available
        registration_html = ""
        if registration_data:
            registration_html = """
            <div style="background: #fff3e0; padding: 15px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #ff9800;">
                <h3 style="margin-top: 0; color: #e65100;">Registration Data Collected</h3>
                <table style="width: 100%; border-collapse: collapse;">
            """
            for key, value in registration_data.items():
                registration_html += f"""
                    <tr>
                        <td style="padding: 5px 10px; border-bottom: 1px solid #ddd; font-weight: bold;">{key}</td>
                        <td style="padding: 5px 10px; border-bottom: 1px solid #ddd;">{value}</td>
                    </tr>
                """
            registration_html += """
                </table>
            </div>
            """

        html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; background: #f5f5f5; }}
        .container {{ max-width: 800px; margin: 0 auto; padding: 20px; }}
        .header {{ background: #d32f2f; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
        .header h1 {{ color: white; margin: 0; font-size: 24px; }}
        .header p {{ color: rgba(255,255,255,0.9); margin: 8px 0 0 0; }}
        .content {{ background: white; padding: 20px 30px; border-radius: 0 0 10px 10px; }}
        .error-box {{ background: #ffebee; padding: 15px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #d32f2f; }}
        .messages {{ margin: 20px 0; }}
        .footer {{ text-align: center; color: #666; font-size: 12px; margin-top: 30px; padding: 20px; }}
        pre {{ background: #f5f5f5; padding: 10px; border-radius: 4px; overflow-x: auto; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Chat Session Failed</h1>
            <p>Action Required: Debug session failure</p>
        </div>
        <div class="content">
            <p><strong>Session ID:</strong> {session_id}</p>
            <p><strong>Timestamp:</strong> {datetime.utcnow().isoformat()}</p>

            <div class="error-box">
                <h3 style="margin-top: 0; color: #c62828;">Error Details</h3>
                <pre>{error_message}</pre>
            </div>

            {registration_html}

            <h3>Complete Chat Transcript</h3>
            <p style="color: #666; font-size: 14px;">Full conversation for debugging purposes:</p>
            <div class="messages">
                {messages_html}
            </div>
        </div>
        <div class="footer">
            <p>This is an automated notification from AgentCare</p>
            <p>Please investigate and resolve the issue.</p>
        </div>
    </div>
</body>
</html>
"""

        # Plain text version
        text_messages = ""
        for msg in messages:
            role = "User" if msg.get("role") == "user" else "Assistant"
            content = msg.get("content", "")
            text_messages += f"{role}: {content}\n\n"

        registration_text = ""
        if registration_data:
            registration_text = "\n--- Registration Data ---\n"
            for key, value in registration_data.items():
                registration_text += f"{key}: {value}\n"
            registration_text += "---\n"

        text_body = f"""
AgentCare - Chat Session Failed

Session ID: {session_id}
Timestamp: {datetime.utcnow().isoformat()}

ERROR: {error_message}
{registration_text}
--- Complete Chat Transcript ---

{text_messages}
---

Please investigate and resolve the issue.
"""

        await self._send_email(
            to_email=self.admin_alert_email,
            to_name="Product Admin",
            subject=subject,
            html_body=html_body,
            text_body=text_body,
        )

        logger.info(
            "Session failure email sent to admin",
            session_id=session_id,
            admin_email=self.admin_alert_email,
        )


# Singleton instance
email_service = EmailService()
