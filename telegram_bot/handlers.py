"""Handlers do bot do Telegram.

As funções aqui são finas: parseiam o ``Update``, delegam para a camada de
serviço (``ControladorConsulta``) e formatam a resposta. Toda a lógica de
domínio vive em ``rag/`` e ``logs/``.
"""
from __future__ import annotations

import logging

from asgiref.sync import sync_to_async
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from core.models import LogEntry, Sessao
from rag.pipeline import ControladorConsulta

logger = logging.getLogger(__name__)

MENSAGEM_BOAS_VINDAS = (
    "Olá! 👋 Sou o assistente corporativo de suporte por documentos.\n\n"
    "Envie sua pergunta em texto e eu buscarei a resposta na base de "
    "conhecimento. Após cada resposta, você poderá indicar se a "
    "informação foi útil."
)
PERGUNTA_FEEDBACK = "Esta informação foi útil?"
CALLBACK_PREFIXO = "fb"


def _controlador() -> ControladorConsulta:
    """Cria o controlador sob demanda (importação tardia evita ciclos)."""
    return ControladorConsulta()


def _teclado_feedback(interacao_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "👍 Positivo",
                    callback_data=f"{CALLBACK_PREFIXO}:{LogEntry.FeedbackUsuario.POSITIVO}:{interacao_id}",
                ),
                InlineKeyboardButton(
                    "👎 Negativo",
                    callback_data=f"{CALLBACK_PREFIXO}:{LogEntry.FeedbackUsuario.NEGATIVO}:{interacao_id}",
                ),
            ]
        ]
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handler para o comando ``/start``."""
    await update.message.reply_text(MENSAGEM_BOAS_VINDAS)


async def mensagem(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handler para mensagens de texto enviadas ao bot."""
    if update.message is None or update.message.text is None:
        return

    usuario_id = str(update.effective_user.id)
    pergunta = update.message.text.strip()
    if not pergunta:
        return

    try:
        resposta = await sync_to_async(_controlador().processar_mensagem)(
            usuario_id, pergunta
        )
        sessao = await sync_to_async(Sessao.objects.get)(usuario_id=usuario_id)
    except Exception:
        logger.exception("Erro ao processar mensagem do Telegram")
        await update.message.reply_text(
            "Desculpe, ocorreu um erro ao processar sua pergunta."
        )
        return

    await update.message.reply_text(resposta)
    if sessao.ultima_interacao_id:
        await update.message.reply_text(
            PERGUNTA_FEEDBACK,
            reply_markup=_teclado_feedback(sessao.ultima_interacao_id),
        )


async def feedback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handler para os botões inline de feedback."""
    query = update.callback_query
    if query is None or not query.data:
        return

    await query.answer()
    try:
        prefixo, valor, interacao_id = query.data.split(":", 2)
    except ValueError:
        return
    if prefixo != CALLBACK_PREFIXO:
        return

    usuario_id = str(update.effective_user.id)
    try:
        await sync_to_async(_controlador().processar_feedback)(
            usuario_id, interacao_id, valor
        )
    except Exception:
        logger.exception("Erro ao registrar feedback")
        await query.edit_message_text("Não foi possível registrar seu feedback.")
        return

    await query.edit_message_text("Obrigado pelo seu feedback! ✅")
