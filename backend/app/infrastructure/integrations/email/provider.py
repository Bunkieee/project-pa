from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime
from email import message_from_bytes
from email.message import Message
import imaplib
from typing import Any, cast

from app.core.settings import get_settings

@dataclass
class EmailMessage:
    message_id: str
    sender: str
    subject: str
    body: str
    received_at: datetime


class EmailProvider:
    async def fetch_new_messages(self) -> list[EmailMessage]:
        raise NotImplementedError


class MockEmailProvider(EmailProvider):
    async def fetch_new_messages(self) -> list[EmailMessage]:
        return [
            EmailMessage(
                message_id=f"mock-{int(datetime.now(UTC).timestamp())}",
                sender="supplier@example.com",
                subject="Levering update",
                body="De levering schuift naar volgende week.",
                received_at=datetime.now(UTC),
            )
        ]


class ImapEmailProvider(EmailProvider):
    async def fetch_new_messages(self) -> list[EmailMessage]:
        settings = get_settings()
        if not settings.imap_host or not settings.imap_username or not settings.imap_password:
            return []
        return await asyncio.to_thread(
            self._fetch_sync,
            settings.imap_host,
            settings.imap_port,
            settings.imap_username,
            settings.imap_password,
            settings.imap_mailbox,
        )

    def _fetch_sync(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
        mailbox: str,
    ) -> list[EmailMessage]:
        client: imaplib.IMAP4_SSL | None = None
        try:
            client = imaplib.IMAP4_SSL(host, port)
            client.login(username, password)
            client.select(mailbox)
            status, data = client.search(None, "UNSEEN")
            if status != "OK" or not data or not data[0]:
                return []

            messages: list[EmailMessage] = []
            for uid in data[0].split():
                fetch_status, raw_parts = client.fetch(uid, "(RFC822)")
                if fetch_status != "OK" or not raw_parts:
                    continue
                raw_email = _extract_raw_email(raw_parts)
                if raw_email is None:
                    continue
                msg = cast(Message, message_from_bytes(raw_email))
                sender = str(msg.get("From", "unknown"))
                subject = str(msg.get("Subject", "(no subject)"))
                body = _extract_body(msg)
                message_id = str(msg.get("Message-ID", uid.decode("utf-8")))
                messages.append(
                    EmailMessage(
                        message_id=message_id.strip("<>"),
                        sender=sender,
                        subject=subject,
                        body=body,
                        received_at=datetime.now(UTC),
                    )
                )
            return messages
        finally:
            if client is not None:
                try:
                    client.logout()
                except Exception:
                    pass


def _extract_body(msg: Message) -> str:
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            disposition = str(part.get("Content-Disposition", ""))
            if content_type == "text/plain" and "attachment" not in disposition:
                payload = part.get_payload(decode=True)
                if payload is None:
                    continue
                charset = part.get_content_charset() or "utf-8"
                return payload.decode(charset, errors="ignore")
    payload = msg.get_payload(decode=True)
    if payload is None:
        return ""
    charset = msg.get_content_charset() or "utf-8"
    return payload.decode(charset, errors="ignore")


def _extract_raw_email(raw_parts: list[Any]) -> bytes | None:
    for part in raw_parts:
        if isinstance(part, tuple) and len(part) > 1 and isinstance(part[1], bytes):
            return cast(bytes, part[1])
    return None


def get_email_provider() -> EmailProvider:
    settings = get_settings()
    if settings.email_provider == "imap":
        return ImapEmailProvider()
    return MockEmailProvider()
