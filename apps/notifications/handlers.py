import logging
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class BaseNotificationHandler(ABC):
    channel = None

    @abstractmethod
    def send(self, user, event: str, payload: dict) -> bool:
        """Envía la notificación. Retorna True si fue exitosa."""


class LogHandler(BaseNotificationHandler):
    channel = 'log'

    def send(self, user, event: str, payload: dict) -> bool:
        logger.info(
            "NOTIFICATION | event=%s | user=%s | platform=%s | payload=%s",
            event,
            user.email,
            user.platform.name,
            payload,
        )
        return True


class EmailHandler(BaseNotificationHandler):
    channel = 'email'

    def send(self, user, event: str, payload: dict) -> bool:
        # Stub — integrar con proveedor de email en el futuro (SendGrid, SES, etc.)
        logger.info("EMAIL stub | to=%s | event=%s", user.email, event)
        return True


# Registro de handlers por canal — agregar nuevos canales aquí sin tocar otra lógica
HANDLER_REGISTRY: dict[str, BaseNotificationHandler] = {
    'log': LogHandler(),
    'email': EmailHandler(),
}


def get_handler(channel: str) -> BaseNotificationHandler:
    handler = HANDLER_REGISTRY.get(channel)
    if not handler:
        raise ValueError(f"Canal de notificación no registrado: '{channel}'")
    return handler
