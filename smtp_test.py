import os
import smtplib
import ssl
from email.mime.text import MIMEText

sender = os.environ.get("SMTP_SENDER")
password = os.environ.get("SMTP_PASSWORD")

print("Sender:", sender)
print("Password set:", bool(password))

receiver = input("Enter your email to test: ")

msg = MIMEText("If you received this, SMTP works.")
msg["Subject"] = "SMTP Direct Test"
msg["From"] = sender
msg["To"] = receiver

context = ssl.create_default_context()

try:
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as server:
        server.set_debuglevel(1)  # VERY IMPORTANT (shows full SMTP conversation)
        server.login(sender, password)
        server.sendmail(sender, receiver, msg.as_string())

    print("Email sent successfully.")
except Exception as e:
    print("Error occurred:")
    print(repr(e))