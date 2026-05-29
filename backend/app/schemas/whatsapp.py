from typing import Any
from pydantic import BaseModel, Field


class WhatsAppProfile(BaseModel):
    name: str


class WhatsAppContact(BaseModel):
    profile: WhatsAppProfile
    wa_id: str


class WhatsAppTextBody(BaseModel):
    body: str


class WhatsAppMessage(BaseModel):
    """Mensaje entrante de WhatsApp."""

    from_number: str = Field(alias="from")
    id: str
    timestamp: str
    type: str
    text: WhatsAppTextBody | None = None

    model_config = {"populate_by_name": True}

    @property
    def is_text(self) -> bool:
        return self.type == "text"

    @property
    def text_body(self) -> str | None:
        return self.text.body if self.text else None


class WhatsAppMetadata(BaseModel):
    display_phone_number: str
    phone_number_id: str


class WhatsAppValue(BaseModel):
    messaging_product: str
    metadata: WhatsAppMetadata
    contacts: list[WhatsAppContact] | None = None
    messages: list[WhatsAppMessage] | None = None
    statuses: list[dict[str, Any]] | None = None


class WhatsAppChange(BaseModel):
    value: WhatsAppValue
    field: str


class WhatsAppEntry(BaseModel):
    id: str
    changes: list[WhatsAppChange]


class WhatsAppWebhookPayload(BaseModel):
    """Payload completo del webhook POST de Meta Cloud API."""

    object: str
    entry: list[WhatsAppEntry]

    def get_first_message(self) -> WhatsAppMessage | None:
        """Extrae el primer mensaje del payload (caso más común)."""
        try:
            return self.entry[0].changes[0].value.messages[0] if (
                self.entry
                and self.entry[0].changes
                and self.entry[0].changes[0].value.messages
            ) else None
        except (IndexError, AttributeError):
            return None

    def get_sender_phone(self) -> str | None:
        """Retorna el número de teléfono del remitente."""
        msg = self.get_first_message()
        return msg.from_number if msg else None
