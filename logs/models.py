"""Camada de serviço para gerenciamento dos registros de log (LogEntry).

Este módulo não define modelos Django — a tabela ``LogEntry`` está em
``core.models``. Aqui concentramos a lógica de negócio de leitura e escrita,
seguindo a convenção de *fat models, thin views* do projeto.
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime
from typing import Any

from django.db.models import QuerySet

from core.models import LogEntry

logger = logging.getLogger(__name__)


class LogManager:
    """Serviço responsável por registrar e consultar entradas de log."""

    @staticmethod
    def gerar_interacao_id() -> str:
        """Gera um identificador único para agrupar eventos de uma mesma interação."""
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
        """Cria uma nova entrada de log e a persiste no banco."""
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
        """Consulta entradas de log aplicando os filtros informados.

        Filtros aceitos:
            - ``usuario_id``
            - ``tipo_interacao``
            - ``feedback_usuario``
            - ``interacao_id``
            - ``data_inicio`` (datetime)
            - ``data_fim`` (datetime)
        """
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
        """Atualiza o campo ``feedback_usuario`` de todos os logs de uma interação."""
        return LogEntry.objects.filter(interacao_id=interacao_id).update(
            feedback_usuario=feedback
        )
