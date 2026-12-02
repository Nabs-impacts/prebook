import html
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from email.message import EmailMessage

import aiosmtplib

from app.core.config import get_settings

logger = logging.getLogger("prebook.email")


@dataclass(frozen=True, slots=True)
class DeliveryEmail:
    recipient: str
    buyer_name: str
    ebook_title: str
    download_url: str


class EmailSender(ABC):
    @abstractmethod
    async def send_delivery_email(self, message: DeliveryEmail) -> None: ...


def build_delivery_text(message: DeliveryEmail) -> str:
    return (
        f"Bonjour {message.buyer_name},\n\n"
        f"Merci pour votre achat. Votre ebook « {message.ebook_title} » est prêt.\n\n"
        f"Téléchargez votre copie personnelle avec le lien suivant :\n"
        f"{message.download_url}\n\n"
        "Ce lien est personnel et limité en nombre de téléchargements.\n\n"
        "L'équipe Prebook"
    )


def build_delivery_html(message: DeliveryEmail) -> str:
    name = html.escape(message.buyer_name)
    title = html.escape(message.ebook_title)
    url = html.escape(message.download_url, quote=True)
    return (
        '<!doctype html><html lang="fr"><body>'
        f"<p>Bonjour {name},</p>"
        f"<p>Merci pour votre achat. Votre ebook <strong>{title}</strong> est prêt.</p>"
        f'<p><a href="{url}">Telecharger votre copie personnelle</a></p>'
        "<p>Ce lien est personnel et limité en nombre de téléchargements.</p>"
        "<p>L'équipe Prebook</p>"
        "</body></html>"
    )


class SMTPEmailSender(EmailSender):
    def __init__(
        self,
        host: str,
        port: int,
        sender: str,
        *,
        username: str | None = None,
        password: str | None = None,
        start_tls: bool = True,
        use_tls: bool = False,
        timeout: int = 30,
    ) -> None:
        self._host = host
        self._port = port
        self._sender = sender
        self._username = username
        self._password = password
        self._start_tls = start_tls
        self._use_tls = use_tls
        self._timeout = timeout

    async def send_delivery_email(self, message: DeliveryEmail) -> None:
        email = EmailMessage()
        email["From"] = self._sender
        email["To"] = message.recipient
        email["Subject"] = f"Votre ebook {message.ebook_title}"
        email.set_content(build_delivery_text(message))
        email.add_alternative(build_delivery_html(message), subtype="html")
        await aiosmtplib.send(
            email,
            hostname=self._host,
            port=self._port,
            username=self._username,
            password=self._password,
            start_tls=self._start_tls,
            use_tls=self._use_tls,
            timeout=self._timeout,
        )


class FakeEmailSender(EmailSender):
    def __init__(self) -> None:
        self.messages: list[DeliveryEmail] = []

    async def send_delivery_email(self, message: DeliveryEmail) -> None:
        self.messages.append(message)


def get_email_sender() -> EmailSender:
    settings = get_settings()
    if not settings.SMTP_HOST:
        return FakeEmailSender()
    return SMTPEmailSender(
        settings.SMTP_HOST,
        settings.SMTP_PORT,
        settings.SMTP_FROM,
        username=settings.SMTP_USERNAME,
        password=settings.SMTP_PASSWORD,
        start_tls=settings.SMTP_STARTTLS,
        use_tls=settings.SMTP_SSL,
        timeout=settings.SMTP_TIMEOUT_SECONDS,
    )
