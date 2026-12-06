"""Outgoing email. Uses SMTP when configured, otherwise appends to outbox.log.

Env: SMTP_HOST, SMTP_PORT (587), SMTP_USER, SMTP_PASS, MAIL_FROM, ADMIN_NOTIFY_EMAIL.
"""
import logging
import os
import smtplib
import threading
import time
from email.message import EmailMessage

from .db import ROOT

log = logging.getLogger("trinova.mail")
OUTBOX = os.path.join(ROOT, "outbox.log")


def admin_address():
    return os.environ.get("ADMIN_NOTIFY_EMAIL", "")


def _send(to, subject, body):
    host = os.environ.get("SMTP_HOST")
    if not host:
        with open(OUTBOX, "a", encoding="utf-8") as f:
            f.write("=== %s\nTo: %s\nSubject: %s\n\n%s\n\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), to, subject, body))
        return
    msg = EmailMessage()
    msg["From"] = os.environ.get("MAIL_FROM", os.environ.get("SMTP_USER", "no-reply@localhost"))
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    try:
        with smtplib.SMTP(host, int(os.environ.get("SMTP_PORT", "587")), timeout=20) as s:
            s.starttls()
            if os.environ.get("SMTP_USER"):
                s.login(os.environ["SMTP_USER"], os.environ.get("SMTP_PASS", ""))
            s.send_message(msg)
    except Exception:  # never let email break a registration
        log.exception("email to %s failed", to)


def send(to, subject, body):
    if to:
        threading.Thread(target=_send, args=(to, subject, body), daemon=True).start()
