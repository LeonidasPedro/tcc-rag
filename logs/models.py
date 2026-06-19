"""Serviço de logs."""
from __future__ import annotations

import logging
import uuid
from datetime import datetime
from typing import Any

from django.db.models import QuerySet

from core.models import LogEntry

logger = logging.getLogger(__name__)


class LogManager:
    """Registra e consulta logs."""

    @staticmethod
    def gerar_interacao_id() -> str:
        """Gera id único pra interação."""
        return uuid.uuid4().hex

    @staticmethod
    def registrar_entrada_log(
        *,
        usuario_id: str,
        tipo_interacao: str,
        dados_relevantes: str = "",
        interacao_id: str | None = None,
        feedback_usuario: str = "",
    ) -> LogEntry:
        """Cria log no banco."""
        entry = LogEntry.objects.create(
            usuario_id=usuario_id,
            tipo_interacao=tipo_interacao,
            dados_relevantes=dados_relevantes,
            interacao_id=interacao_id or LogManager.gerar_interacao_id(),
            feedback_usuario=feedback_usuario,
        )
        logger.debug("Log registrado: %s", entry)
        return entry

    @staticmethod
    def consultar_logs(filtros: dict[str, Any] | None = None) -> QuerySet[LogEntry]:
        """Filtra logs."""
        queryset = LogEntry.objects.all()
        if not filtros:
            return queryset

        mapeamento_igualdade = {
            "usuario_id": "usuario_id",
            "tipo_interacao": "tipo_interacao",
            "feedback_usuario": "feedback_usuario",
            "interacao_id": "interacao_id",
        }
        for chave, campo in mapeamento_igualdade.items():
            valor = filtros.get(chave)
            if valor:
                queryset = queryset.filter(**{campo: valor})

        data_inicio = filtros.get("data_inicio")
        if isinstance(data_inicio, datetime):
            queryset = queryset.filter(timestamp__gte=data_inicio)

        data_fim = filtros.get("data_fim")
        if isinstance(data_fim, datetime):
            queryset = queryset.filter(timestamp__lte=data_fim)

        return queryset

    @staticmethod
    def atualizar_feedback(interacao_id: str, feedback: str) -> int:
        """Atualiza feedback nos logs da interação."""
        return LogEntry.objects.filter(interacao_id=interacao_id).update(
            feedback_usuario=feedback
        )
