"""Bot do Telegram."""
from __future__ import annotations

import logging

from django.conf import settings
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    MessageHandler,
    filters,
)

from . import handlers

logger = logging.getLogger(__name__)


class TelegramBot:
    """Configura e roda o bot."""

    def __init__(self, token: str | None = None) -> None:
        self._token = token or settings.TELEGRAM_BOT_TOKEN
        if not self._token:
            raise RuntimeError(
                "TELEGRAM_BOT_TOKEN não está configurado nas variáveis de ambiente."
            )
        self._application: Application | None = None

    def _construir_application(self) -> Application:
        application = Application.builder().token(self._token).build()
        application.add_handler(CommandHandler("start", handlers.start))
        application.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, handlers.mensagem)
        )
        application.add_handler(
            CallbackQueryHandler(handlers.feedback, pattern=f"^{handlers.CALLBACK_PREFIXO}:")
        )
        return application

    def iniciar(self) -> None:
        """Inicia o polling (bloqueante)."""
        self._application = self._construir_application()
        logger.info("Iniciando bot do Telegram em modo polling.")
        self._application.run_polling(stop_signals=None)

    async def receber_mensagem(self, update) -> str:
        """Pega texto do update."""
        if update.message and update.message.text:
            return update.message.text
        return ""

    async def enviar_mensagem(self, chat_id: int, texto: str) -> None:
        """Manda mensagem pro chat."""
        if self._application is None:
            self._application = self._construir_application()
        await self._application.bot.send_message(chat_id=chat_id, text=texto)

    async def solicitar_feedback(self, chat_id: int, interacao_id: str) -> None:
        """Manda botões de feedback pro chat."""
        if self._application is None:
            self._application = self._construir_application()
        await self._application.bot.send_message(
            chat_id=chat_id,
            text=handlers.PERGUNTA_FEEDBACK,
            reply_markup=handlers._teclado_feedback(interacao_id),
        )
