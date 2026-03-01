import smtplib
import os
from email.mime.text import MIMEText
from dotenv import load_dotenv

load_dotenv()

sender = os.environ.get("SENDER_EMAIL", "")
password = os.environ.get("SENDER_PASSWORD", "")
receiver = os.environ.get("RECEIVER_EMAIL", "")

if not all([sender, password, receiver]):
    print("Error: Set SENDER_EMAIL, SENDER_PASSWORD, RECEIVER_EMAIL in .env")
    exit(1)

msg = MIMEText('Test email from CrowdSense')
msg['Subject'] = 'CrowdSense Test'
msg['From'] = sender
msg['To'] = receiver

with smtplib.SMTP_SSL('smtp.gmail.com', 465) as s:
    s.login(sender, password)
    s.sendmail(sender, receiver, msg.as_string())

print('Email sent successfully!')