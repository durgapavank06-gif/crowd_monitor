"""
CrowdSense — Alerting Module

Handles email alerts, CSV logging, and snapshot saving.
"""

import os
import csv
import smtplib
import logging
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage

import cv2

import config

logger = logging.getLogger(__name__)


def log_alert(count, risk):
    """Append an alert row to the CSV log file."""
    with open(config.LOG_FILE, 'a', newline='') as f:
        csv.writer(f).writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"), count, risk
        ])
    logger.info("Alert logged: count=%d, risk=%s", count, risk)


def save_snapshot(frame):
    """Save a JPEG snapshot and return its file path."""
    filename = (
        f"{config.SNAPSHOT_DIR}/"
        f"alert_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    )
    cv2.imwrite(filename, frame)
    logger.debug("Snapshot saved: %s", filename)
    return filename


def init_log_file():
    """Create the CSV log file with headers if it doesn't exist."""
    if not os.path.exists(config.LOG_FILE):
        with open(config.LOG_FILE, 'w', newline='') as f:
            csv.writer(f).writerow(["Timestamp", "People Count", "Risk Level"])
        logger.info("Created alert log file: %s", config.LOG_FILE)


def send_alert_email(count, risk, snapshot_path=None):
    """Send an HTML alert email with an optional snapshot attachment."""
    try:
        msg = MIMEMultipart("related")
        msg["Subject"] = f"CrowdSense ALERT: {risk}!"
        msg["From"] = config.SENDER_EMAIL
        msg["To"] = config.RECEIVER_EMAIL
        body = f"""
        <html><body style="font-family:Arial;background:#0d1117;color:#c9d1d9;padding:20px;">
        <div style="max-width:500px;margin:auto;border:2px solid #ef4444;border-radius:8px;padding:24px;">
            <h2 style="color:#ef4444;">⚠️ CROWD ALERT — {risk}</h2>
            <p>High crowd density detected at <strong>CAM-01</strong>.</p>
            <p>People: <strong style="color:#ef4444;">{count}</strong></p>
            <p>Time: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
            {"<img src='cid:snapshot' style='width:100%;margin-top:12px;border-radius:4px;'/>" if snapshot_path else ""}
            <p style="color:#58677a;font-size:12px;margin-top:12px;">CrowdSense AI Monitoring System</p>
        </div></body></html>
        """
        msg.attach(MIMEText(body, "html"))
        if snapshot_path and os.path.exists(snapshot_path):
            with open(snapshot_path, 'rb') as f:
                img = MIMEImage(f.read())
                img.add_header('Content-ID', '<snapshot>')
                msg.attach(img)
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
            s.login(config.SENDER_EMAIL, config.SENDER_PASSWORD)
            s.sendmail(config.SENDER_EMAIL, config.RECEIVER_EMAIL, msg.as_string())
        logger.info("Alert email sent — count=%d, risk=%s", count, risk)
    except Exception as e:
        logger.error("Email failed: %s", e)
