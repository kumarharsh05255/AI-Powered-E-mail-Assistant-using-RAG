
import os
import re
import html
import base64
from email.mime.text import MIMEText

from dotenv import load_dotenv
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build


load_dotenv()


def get_gmail_service():
    scopes = os.getenv(
        "GOOGLE_OAUTH_SCOPES",
        "",
    ).split(",")

    credentials = Credentials(
        token=None,
        refresh_token=os.getenv("GOOGLE_REFRESH_TOKEN"),
        client_id=os.getenv("GOOGLE_CLIENT_ID"),
        client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
        token_uri=os.getenv("TOKEN_URI"),
        scopes=scopes,
    )

    return build("gmail", "v1", credentials=credentials)


def decode_body(data):
    if not data:
        return ""

    try:
        padding = "=" * (-len(data) % 4)

        return base64.urlsafe_b64decode(
            data + padding
        ).decode("utf-8", errors="ignore")

    except Exception:
        return ""


def html_to_text(content):
    content = re.sub(
        r"<script.*?>.*?</script>|<style.*?>.*?</style>|<!--.*?-->",
        "",
        content,
        flags=re.DOTALL | re.IGNORECASE,
    )

    content = re.sub(
        r"<br\s*/?>|</(p|div|li|tr|h[1-6])>",
        "\n",
        content,
        flags=re.IGNORECASE,
    )

    content = re.sub(r"<[^>]+>", "", content)
    content = html.unescape(content)

    content = re.sub(r"[ \t]+", " ", content)
    content = re.sub(r" *\n *", "\n", content)
    content = re.sub(r"\n{3,}", "\n\n", content)

    return content.strip()


def find_body_parts(payload):
    plain_parts = []
    html_parts = []

    mime_type = payload.get("mimeType", "")
    body_data = payload.get("body", {}).get("data")

    if body_data:
        decoded = decode_body(body_data)

        if mime_type == "text/plain":
            plain_parts.append(decoded)

        elif mime_type == "text/html":
            html_parts.append(decoded)

    for part in payload.get("parts", []):
        child_plain, child_html = find_body_parts(part)

        plain_parts.extend(child_plain)
        html_parts.extend(child_html)

    return plain_parts, html_parts


def get_header_values(headers):
    return {
        header["name"].lower(): header["value"]
        for header in headers
    }


def parse_email(email_data):
    payload = email_data["payload"]

    headers = get_header_values(
        payload.get("headers", [])
    )

    # Extract MIME content only once
    plain_parts, html_parts = find_body_parts(payload)

    # Prefer plain text; use HTML if plain text is unavailable
    if plain_parts:
        body = "\n".join(plain_parts).strip()
    elif html_parts:
        body = html_to_text("\n".join(html_parts))
    else:
        body = ""

    html_body = "\n".join(html_parts).strip()

    return {
        "id": email_data["id"],
        "thread_id": email_data["threadId"],
        "sender": headers.get("from", ""),
        "subject": headers.get("subject", "No Subject"),
        "date": headers.get("date", ""),
        "labels": email_data.get("labelIds", []),
        "body": body,
        "html_body": html_body,
    }


def fetch_emails(limit=10):
    service = get_gmail_service()

    result = service.users().messages().list(
        userId="me",
        maxResults=limit,
    ).execute()

    messages = result.get("messages", [])
    emails = []

    for message in messages:
        email_data = service.users().messages().get(
            userId="me",
            id=message["id"],
            format="full",
        ).execute()

        emails.append(parse_email(email_data))

    return emails


def get_email(email_id):
    service = get_gmail_service()

    email_data = service.users().messages().get(
        userId="me",
        id=email_id,
        format="full",
    ).execute()

    return parse_email(email_data)


def send_reply(email_id, reply_text):
    service = get_gmail_service()

    original_email = service.users().messages().get(
        userId="me",
        id=email_id,
        format="full",
    ).execute()

    headers = get_header_values(
        original_email["payload"].get("headers", [])
    )

    sender = headers.get("from", "")
    subject = headers.get("subject", "")
    message_id = headers.get("message-id", "")

    if not subject.lower().startswith("re:"):
        subject = f"Re: {subject}"

    message = MIMEText(reply_text)
    message["To"] = sender
    message["Subject"] = subject

    if message_id:
        message["In-Reply-To"] = message_id
        message["References"] = message_id

    raw_message = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode("utf-8")

    sent_message = service.users().messages().send(
        userId="me",
        body={
            "raw": raw_message,
            "threadId": original_email["threadId"],
        },
    ).execute()

    return {
        "message_id": sent_message["id"],
        "thread_id": sent_message["threadId"],
        "status": "sent",
    }
