"""Canaux d'envoi. Par défaut : simulation (fichiers texte). Le SMTP réel exige --live."""
import os
import smtplib
from email.message import EmailMessage


class DryRunChannel:
    live = False

    def __init__(self, folder="outputs/dryrun"):
        self.folder = folder
        os.makedirs(folder, exist_ok=True)

    def send(self, to, subject, body, mid):
        path = f"{self.folder}/{mid:04d}_{to}.txt"
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"À : {to}\nObjet : {subject}\n\n{body}\n")
        return path


class SMTPChannel:
    """Variables d'environnement : SMTP_HOST, SMTP_PORT (587), SMTP_USER, SMTP_PASSWORD, SMTP_FROM."""
    live = True

    def send(self, to, subject, body, mid):
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = os.environ["SMTP_FROM"], to, subject
        msg.set_content(body)
        with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT", 587))) as s:
            s.starttls()
            s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
            s.send_message(msg)
        return "smtp"
