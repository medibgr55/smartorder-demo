import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import current_app, render_template

def send_email(to_email, subject, html_body):
    msg = MIMEMultipart("alternative")
    msg["From"] = current_app.config["MAIL_FROM"]
    msg["To"] = to_email
    msg["Subject"] = subject

    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP(
        current_app.config["MAIL_HOST"],
        current_app.config["MAIL_PORT"]
    ) as server:
        server.starttls()
        server.login(
            current_app.config["MAIL_USERNAME"],
            current_app.config["MAIL_PASSWORD"]
        )
        server.send_message(msg)