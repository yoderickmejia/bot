from pydantic import BaseModel, Field


class TwilioInboundMessage(BaseModel):
    """Mensaje entrante de WhatsApp recibido vía webhook de Twilio.

    Twilio envía los datos como application/x-www-form-urlencoded con campos
    en PascalCase. Los más relevantes para nosotros: From, Body, NumMedia.
    """

    message_sid: str | None = Field(default=None, alias="MessageSid")
    from_: str = Field(alias="From")  # ej: "whatsapp:+50688887777"
    to: str | None = Field(default=None, alias="To")
    body: str | None = Field(default=None, alias="Body")
    num_media: int = Field(default=0, alias="NumMedia")
    profile_name: str | None = Field(default=None, alias="ProfileName")
    wa_id: str | None = Field(default=None, alias="WaId")

    model_config = {"populate_by_name": True, "extra": "ignore"}

    @property
    def from_number(self) -> str:
        """Teléfono del remitente en E.164 (sin el prefijo 'whatsapp:')."""
        return self.from_.removeprefix("whatsapp:").strip()

    @property
    def is_text(self) -> bool:
        """True si es un mensaje de solo texto (sin adjuntos de media)."""
        return self.num_media == 0

    @property
    def text_body(self) -> str | None:
        return self.body
