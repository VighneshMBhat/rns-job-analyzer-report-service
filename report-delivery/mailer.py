import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587

def send_email(recipient_email, download_link, filename):
    sender_email = os.environ.get("SMTP_EMAIL", "talentovision.info@gmail.com")
    sender_password = os.environ.get("SMTP_PASSWORD")

    if not sender_password:
        raise ValueError("SMTP_PASSWORD environment variable is not set")

    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = recipient_email
    msg['Subject'] = f"Your Skill Gap Analysis Report: {filename}"

    body = f"""
    <html>
      <body>
        <h2>Hello,</h2>
        <p>Your requested Skill Gap Analysis report is ready.</p>
        <p>You can download it using the link below (valid for 1 hour):</p>
        <p><a href="{download_link}" style="background-color: #4CAF50; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Download Report</a></p>
        <br>
        <p>If the button doesn't work, copy and paste this link into your browser:</p>
        <p>{download_link}</p>
        <br>
        <p>Best regards,<br>Talento Vision Team</p>
      </body>
    </html>
    """

    msg.attach(MIMEText(body, 'html'))

    try:
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(sender_email, sender_password)
        text = msg.as_string()
        server.sendmail(sender_email, recipient_email, text)
        server.quit()
        print(f"Email sent successfully to {recipient_email}")
        return True
    except Exception as e:
        print(f"SMTP Error: {e}")
        raise e
