from __future__ import annotations

from dataclasses import dataclass


@dataclass
class WhatsAppInboundMessage:
    from_contact: str
    message_id: str
    content: str


class WhatsAppGateway:
    async def send_template(self, to: str, template_name: str, variables: dict[str, str]) -> None:
        raise NotImplementedError("Outbound WhatsApp is out of MVP scope.")
