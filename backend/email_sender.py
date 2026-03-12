import os
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr

def send_email(to_email: str, subject: str, body: str) -> bool:
    sender = os.environ.get("SMTP_SENDER")
    password = os.environ.get("SMTP_PASSWORD")
    if not sender or not password:
        raise ValueError("SMTP_SENDER / SMTP_PASSWORD not set.")
    if not to_email or "@" not in to_email:
        raise ValueError(f"Invalid recipient email: {to_email}")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = formataddr(("Ticket Support", sender))
    msg["To"] = to_email
    msg["Reply-To"] = sender

    text_part = MIMEText(body, "plain", "utf-8")
    msg.attach(text_part)

    context = ssl.create_default_context()
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context, timeout=30) as server:
        server.login(sender, password)
        server.sendmail(sender, [to_email], msg.as_string())

    return True