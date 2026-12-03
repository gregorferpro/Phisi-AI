from pydantic import BaseModel, Field


class MailboxSyncResult(BaseModel):
    fetched: int
    analyzed: int
    skipped: int
    phishing: int
    labeled: int
    unreliable: int = Field(0, description="Correos en un idioma distinto del inglés: resultado poco fiable, sin etiquetar")
    errors: list[str]
    started_at: str
    finished_at: str


class MailboxStatus(BaseModel):
    google_configured: bool = Field(description="El administrador configuró GOOGLE_CLIENT_ID y GOOGLE_CLIENT_SECRET")
    linked: bool
    needs_reauth: bool
    can_send: bool = Field(description="El usuario concedió el permiso para enviar correos")
    user: str | None
    label: str
    apply_label: bool
    lookback_days: int
    max_messages: int
    auto_sync_minutes: int
    store_body: bool
    last_sync: MailboxSyncResult | None
    last_error: str | None


class GoogleStartResponse(BaseModel):
    authorization_url: str
