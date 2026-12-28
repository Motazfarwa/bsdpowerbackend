"""E-mail au gérant pour chaque demande de devis ou message de contact (SMTP, ex. Gmail)."""
import logging
import smtplib
from email.message import EmailMessage

from .config import settings

log = logging.getLogger("bsdepower")


def _one_line(value) -> str:
    return " ".join(str(value or "").split())


def send_lead_email(title: str, data: dict) -> None:
    if not (settings.smtp_user and settings.smtp_password and settings.notify_email):
        log.warning("SMTP non configuré : e-mail « %s » non envoyé.", title)
        return
    lines = [title, ""]
    for key, value in data.items():
        if key == "rgpd" or value in (None, "", [], False):
            continue
        if isinstance(value, list):
            value = ", ".join(map(str, value))
        lines.append(f"{key} : {value}")

    msg = EmailMessage()
    msg["Subject"] = ("[BsdEpower] " + _one_line(title))[:150]
    msg["From"] = f"BsdEpower <{settings.smtp_user}>"
    msg["To"] = settings.notify_email
    customer = _one_line(data.get("email"))
    if "@" in customer and " " not in customer:
        msg["Reply-To"] = customer
    msg.set_content("\n".join(lines))
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
            smtp.starttls()
            smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(msg)
    except Exception:
        log.exception("Échec de l'envoi de l'e-mail « %s ».", title)
