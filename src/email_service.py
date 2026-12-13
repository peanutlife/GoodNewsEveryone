# src/email_service.py
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import logging
from src.email_templates import generate_nyt_digest_html

logger = logging.getLogger(__name__)


class EmailService:
    """Service for sending emails to subscribers"""

    def __init__(self, config):
        self.smtp_server = config.MAIL_SERVER
        self.smtp_port = config.MAIL_PORT
        self.use_tls = config.MAIL_USE_TLS
        self.username = config.MAIL_USERNAME
        self.password = config.MAIL_PASSWORD
        self.sender = config.MAIL_DEFAULT_SENDER
        self.last_error = None

    def send_email(self, to_email, subject, html_content, text_content=None, unsubscribe_url=None):
        """Send an email (multipart: plain text first, then HTML)."""
        import os
        if os.environ.get("PEANUT_MAIL", "1") != "1":
            # Master switch: PEANUT_MAIL=0 stops every email the site sends (digest, chapters, sign-in links).
            self.last_error = "mail switched off (PEANUT_MAIL=0)"
            logger.warning("Mail switched off; not sending to %s", to_email)
            return False
        try:
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.sender if '<' in str(self.sender) else f"Peanutlife <{self.sender}>"
            msg['To'] = to_email
            if unsubscribe_url:
                # One-click unsubscribe (RFC 8058): Gmail and Yahoo show an "Unsubscribe" button that POSTs here,
                # so people leave cleanly instead of pressing "Report spam".
                msg['List-Unsubscribe'] = f'<{unsubscribe_url}>'
                msg['List-Unsubscribe-Post'] = 'List-Unsubscribe=One-Click'

            if text_content:
                msg.attach(MIMEText(text_content, 'plain', 'utf-8'))
            html_part = MIMEText(html_content, 'html', 'utf-8')
            msg.attach(html_part)

            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                if self.use_tls:
                    server.starttls()

                if self.username and self.password:
                    server.login(self.username, self.password)

                server.send_message(msg)

            logger.info(f"Email sent successfully to {to_email}")
            return True

        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {e}")
            self.last_error = f"{type(e).__name__}: {e}"[:400]
            return False

    def generate_daily_digest_html(self, articles, unsubscribe_url):
        """Generate HTML for daily digest email using NYT-inspired template"""
        return generate_nyt_digest_html(articles, unsubscribe_url)
