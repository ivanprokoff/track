import os
import csv
import smtplib
import uuid
import urllib.parse
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formataddr
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger()

SMTP_SERVER = os.getenv('SMTP_SERVER')
SMTP_PORT = int(os.getenv('SMTP_PORT', 587))
SENDER_EMAIL = os.getenv('SENDER_EMAIL')
SENDER_PASSWORD = os.getenv('SENDER_PASSWORD')
TRACKER_BASE_URL = os.getenv('TRACKER_BASE_URL', '').rstrip('/')
CAMPAIGN_NAME = os.getenv('CAMPAIGN_NAME', 'default')

if not all([SMTP_SERVER, SENDER_EMAIL, SENDER_PASSWORD, TRACKER_BASE_URL]):
    raise ValueError("Missing required environment variables")

def load_recipients(path='recipients.csv'):
    """Загружает email из CSV (столбец 'email')"""
    emails = []
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if 'email' in row:
                emails.append(row['email'].strip())
    return emails

def generate_recipient_id(email: str) -> str:
    """Генерирует уникальный ID на основе email + кампании (можно заменить на UUID)"""
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{email}:{CAMPAIGN_NAME}"))

def inject_tracking(html: str, recipient_id: str) -> str:
    """Подменяет ссылки и добавляет пиксель отслеживания"""
    pixel_url = f"{TRACKER_BASE_URL}/track?id={urllib.parse.quote(recipient_id)}&campaign={urllib.parse.quote(CAMPAIGN_NAME)}"
    tracked_html = html + f'<img src="{pixel_url}" width="1" height="1" alt="" style="display:none;" />'

    import re
    def replace_link(match):
        href = match.group(1)
        if href.startswith(('http://', 'https://')):
            safe_url = urllib.parse.quote(href, safe='')
            tracked_href = f"{TRACKER_BASE_URL}/click?id={urllib.parse.quote(recipient_id)}&campaign={urllib.parse.quote(CAMPAIGN_NAME)}&url={safe_url}"
            return f'<a href="{tracked_href}"'
        return match.group(0)

    tracked_html = re.sub(r'<a\s+href=["\']([^"\']+)["\']', replace_link, tracked_html, flags=re.IGNORECASE)
    return tracked_html

def send_email(to_email: str, subject: str, html_body: str):
    recipient_id = generate_recipient_id(to_email)
    tracked_html = inject_tracking(html_body, recipient_id)

    msg = MIMEMultipart('alternative')
    msg['Subject'] = subject
    msg['From'] = formataddr(("Рассылка", SENDER_EMAIL))
    msg['To'] = to_email

    msg.attach(MIMEText(tracked_html, 'html'))

    try:
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.send_message(msg)
        logger.info(f"Отправлено: {to_email}")
    except Exception as e:
        logger.error(f"Ошибка отправки {to_email}: {e}")

def main():
    with open('template.html', 'r', encoding='utf-8') as f:
        html_template = f.read()

    subject = "Тестовая рассылка"

    recipients = load_recipients()
    logger.info(f"Найдено {len(recipients)} получателей")

    for email in recipients:
        if email:
            send_email(email, subject, html_template)

if __name__ == '__main__':
    main()