"""Environment-driven configuration. Secrets live in the environment / a secret manager, never in the DB or Git."""
from __future__ import annotations

import os
from functools import lru_cache

from pydantic import BaseModel

DEV_JWT_SECRET = "dev-only-secret-change-me-before-any-deployment"


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


class Settings(BaseModel):
    app_mode: str = "demo"  # demo | sandbox | production
    hospital_name: str = "MICEI"
    timezone: str = "Africa/Douala"
    currency: str = "XAF"
    database_url: str = "sqlite:///./micei_dev.db"
    jwt_secret: str = DEV_JWT_SECRET
    jwt_ttl_minutes: int = 15            # access token life; the refresh token renews it silently
    session_absolute_hours: int = 8      # default; hospital can change it in Settings (session_policy)
    session_idle_minutes: int = 30
    ehr_connector: str = "local"         # local | mock_ehr (development only)
    mfa_encryption_key: str = ""         # Fernet key(s), comma-separated, newest first
    cors_origins: list[str] = ["http://localhost:5173"]
    upload_dir: str = "./data/uploads"
    stt_api_url: str = ""    # speech-to-text endpoint; empty keeps voice notes inside the hospital
    stt_api_key: str = ""
    stt_model: str = "whisper-1"
    seed_demo_data: bool = True
    seed_admin_email: str = "admin@micei.local"
    seed_admin_password: str = "ChangeMe-Demo-2026"

    # WhatsApp Cloud API (all optional until go-live)
    whatsapp_live_enabled: bool = False
    whatsapp_verify_token: str = ""
    whatsapp_app_secret: str = ""
    whatsapp_access_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_waba_id: str = ""  # WhatsApp Business Account ID (not the phone number ID); only needed for message templates
    whatsapp_graph_version: str = ""  # e.g. the current Graph API version shown in your Meta app dashboard

    run_scheduler: bool = True          # in-process automation loop; set false when running `python -m app.worker`
    backup_dir: str = "./data/backups"
    backup_key: str = ""                # Fernet key; required to create backups
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_security: str = "starttls"      # starttls | ssl | none (none only for a mail server on this machine)
    imap_host: str = ""                  # incoming mail; the address must match one shared mailbox
    imap_port: int = 993
    imap_user: str = ""
    imap_password: str = ""
    imap_address: str = ""
    sms_api_url: str = ""
    sms_api_token: str = ""
    outbound_bulk_enabled: bool = False  # real campaign/newsletter sending; off means every delivery is simulated
    skip_send_approval: bool = False     # let one person submit + approve + schedule their own bulk messages (sandbox/testing only)
    hospital_website: str = "https://micei.org"  # where newsletter buttons point until staff choose a better page
    email_webhook_secret: str = ""     # lets the mail service report bounces to /api/v1/public/email-events (16+ characters)
    voyage_api_key: str = ""           # search the knowledge base by meaning (Voyage AI); empty = local word search
    voyage_model: str = "voyage-4"
    voyage_min_similarity: float = 0.45  # how close a passage must be to count; tune with the Knowledge search test
    pexels_api_key: str = ""           # stock photos for newsletters (free key from pexels.com)
    image_api_url: str = ""            # an OpenAI-style images endpoint for AI-made pictures
    image_api_key: str = ""
    image_model: str = ""
    email_api_key: str = ""            # brevo or resend key, used instead of SMTP when EMAIL_API_PROVIDER is set
    voice_provider: str = ""            # twilio | json | empty = no live calls
    voice_secret: str = ""              # Twilio auth token, or the shared secret of the json provider (server settings only)
    voice_transfer_number: str = ""     # where a call goes when the caller needs a person; empty = a callback is promised instead
    public_base_url: str = "http://localhost:8000"  # address patients reach, used in unsubscribe links
    sms_field_to: str = "to"
    sms_field_text: str = "text"
    sms_sender_id: str = ""

    @property
    def is_production(self) -> bool:
        return self.app_mode == "production"


@lru_cache
def get_settings() -> Settings:
    s = Settings(
        app_mode=os.getenv("APP_MODE", "demo").lower(),
        hospital_name=os.getenv("HOSPITAL_NAME", "MICEI"),
        database_url=os.getenv("DATABASE_URL", "sqlite:///./micei_dev.db"),
        jwt_secret=os.getenv("JWT_SECRET", DEV_JWT_SECRET),
        jwt_ttl_minutes=int(os.getenv("JWT_TTL_MINUTES", "15")),
        session_absolute_hours=int(os.getenv("SESSION_ABSOLUTE_HOURS", "8")), session_idle_minutes=int(os.getenv("SESSION_IDLE_MINUTES", "30")),
        cors_origins=[o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()],
        ehr_connector=os.getenv("EHR_CONNECTOR", "local"),
        mfa_encryption_key=os.getenv("MFA_ENCRYPTION_KEY", ""),
        upload_dir=os.getenv("UPLOAD_DIR", "./data/uploads"),
        stt_api_url=os.getenv("STT_API_URL") or ("https://api.groq.com/openai/v1/audio/transcriptions" if os.getenv("STT_PROVIDER", "").lower() == "groq" else ""),
        stt_api_key=os.getenv("STT_API_KEY") or (os.getenv("GROQ_API_KEY", "") if os.getenv("STT_PROVIDER", "").lower() == "groq" else ""),
        stt_model=os.getenv("STT_MODEL") or ("whisper-large-v3-turbo" if os.getenv("STT_PROVIDER", "").lower() == "groq" else "whisper-1"),
        seed_demo_data=_bool("SEED_DEMO_DATA", True),
        seed_admin_email=os.getenv("SEED_ADMIN_EMAIL", "admin@micei.local"),
        seed_admin_password=os.getenv("SEED_ADMIN_PASSWORD", "ChangeMe-Demo-2026"),
        whatsapp_live_enabled=_bool("WHATSAPP_LIVE_ENABLED", False),
        whatsapp_verify_token=os.getenv("WHATSAPP_VERIFY_TOKEN", ""),
        whatsapp_app_secret=os.getenv("WHATSAPP_APP_SECRET", ""),
        whatsapp_access_token=os.getenv("WHATSAPP_ACCESS_TOKEN", ""),
        whatsapp_phone_number_id=os.getenv("WHATSAPP_PHONE_NUMBER_ID", ""),
        whatsapp_graph_version=os.getenv("WHATSAPP_GRAPH_VERSION", ""),
        whatsapp_waba_id=os.getenv("WHATSAPP_WABA_ID", ""),
        run_scheduler=_bool("RUN_SCHEDULER", True),
        backup_dir=os.getenv("BACKUP_DIR", "./data/backups"),
        backup_key=os.getenv("BACKUP_KEY", ""),
        smtp_host=(f"api:{os.getenv('EMAIL_API_PROVIDER', '').lower()}" if os.getenv("EMAIL_API_PROVIDER") and os.getenv("EMAIL_API_KEY") else os.getenv("SMTP_HOST", "")), smtp_port=int(os.getenv("SMTP_PORT", "587")),
        smtp_user=os.getenv("SMTP_USER", ""), smtp_password=os.getenv("SMTP_PASSWORD", ""),
        smtp_from=os.getenv("SMTP_FROM", ""), smtp_security=os.getenv("SMTP_SECURITY", "starttls").lower(),
        outbound_bulk_enabled=_bool("OUTBOUND_BULK_ENABLED", False),
        skip_send_approval=_bool("SKIP_SEND_APPROVAL", False),
        email_api_key=os.getenv("EMAIL_API_KEY", ""), email_webhook_secret=os.getenv("EMAIL_WEBHOOK_SECRET", ""),
        voyage_api_key=os.getenv("VOYAGE_API_KEY", ""), voyage_model=os.getenv("VOYAGE_MODEL") or "voyage-4",
        voyage_min_similarity=float(os.getenv("VOYAGE_MIN_SIMILARITY") or 0.45),
        hospital_website=os.getenv("HOSPITAL_WEBSITE", "https://micei.org"), pexels_api_key=os.getenv("PEXELS_API_KEY", ""), image_api_url=os.getenv("IMAGE_API_URL", ""), image_api_key=os.getenv("IMAGE_API_KEY", ""), image_model=os.getenv("IMAGE_MODEL", ""),
        voice_provider=os.getenv("VOICE_PROVIDER", "").lower(), voice_secret=os.getenv("VOICE_SECRET") or os.getenv("TWILIO_AUTH_TOKEN", ""), voice_transfer_number=os.getenv("VOICE_TRANSFER_NUMBER", ""),
        public_base_url=os.getenv("PUBLIC_BASE_URL") or os.getenv("RENDER_EXTERNAL_URL") or "http://localhost:8000",
        imap_host=os.getenv("IMAP_HOST", ""), imap_port=int(os.getenv("IMAP_PORT", "993")), imap_user=os.getenv("IMAP_USER", ""),
        imap_password=os.getenv("IMAP_PASSWORD", ""), imap_address=os.getenv("IMAP_ADDRESS", ""),
        sms_api_url=os.getenv("SMS_API_URL", ""), sms_api_token=os.getenv("SMS_API_TOKEN", ""),
        sms_field_to=os.getenv("SMS_FIELD_TO", "to"), sms_field_text=os.getenv("SMS_FIELD_TEXT", "text"),
        sms_sender_id=os.getenv("SMS_SENDER_ID", ""),
    )
    if s.app_mode not in ("demo", "sandbox", "production"):
        raise RuntimeError("APP_MODE must be demo, sandbox or production")
    if s.is_production:
        if s.jwt_secret == DEV_JWT_SECRET or len(s.jwt_secret) < 32:
            raise RuntimeError("Refusing to start in production with the development JWT secret")
        if s.ehr_connector == "mock_ehr":
            raise RuntimeError("Refusing to start in production with the mock records connector")
        if not s.mfa_encryption_key:
            raise RuntimeError("Refusing to start in production without MFA_ENCRYPTION_KEY")
        if s.seed_demo_data:
            raise RuntimeError("Refusing to start in production with SEED_DEMO_DATA enabled")
    return s
