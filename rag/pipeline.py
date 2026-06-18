"""Orquestrador do pipeline RAG — entrada única para consultas dos usuários."""
from __future__ import annotations

import logging
from typing import Any

from core.models import LogEntry, Sessao
from logs.models import LogManager

from .generator import GeradorLLM
from .retriever import Recuperador
from .types import RespostaLLM

logger = logging.getLogger(__name__)

MAX_HISTORICO = 10
CABECALHO_FONTES = "Fontes consultadas:"


class ControladorConsulta:
    """Orquestra a recuperação, geração e registro de interações do usuário."""

    def __init__(
        self,
        recuperador: Recuperador | None = None,
        gerador: GeradorLLM | None = None,
    ) -> None:
        self._recuperador = recuperador or Recuperador()
        self._gerador = gerador or GeradorLLM()

    # ------------------------------------------------------------------
    # Consulta principal
    # ------------------------------------------------------------------
    def processar_mensagem(self, usuario_id: str, mensagem: str) -> str:
        """Processa uma mensagem do usuário e devolve a resposta formatada."""
        interacao_id = LogManager.gerar_interacao_id()
        sessao = self._obter_ou_criar_sessao(usuario_id)

        LogManager.registrar_entrada_log(
            usuario_id=usuario_id,
            tipo_interacao=LogEntry.TipoInteracao.CONSULTA,
            dados_relevantes=mensagem,
            interacao_id=interacao_id,
        )

        try:
            chunks = self._recuperador.consultar_chunks(mensagem)
            resposta = self._gerador.gerar_resposta(chunks, mensagem)
        except Exception as exc:
            logger.exception("Erro ao processar mensagem do usuário %s", usuario_id)
            LogManager.registrar_entrada_log(
                usuario_id=usuario_id,
                tipo_interacao=LogEntry.TipoInteracao.ERRO,
                dados_relevantes=str(exc),
                interacao_id=interacao_id,
            )
            return "Desculpe, ocorreu um erro ao processar sua pergunta."

        texto_formatado = self._formatar_resposta(resposta)

        LogManager.registrar_entrada_log(
            usuario_id=usuario_id,
            tipo_interacao=LogEntry.TipoInteracao.RESPOSTA,
            dados_relevantes=texto_formatado,
            interacao_id=interacao_id,
        )

        self._atualizar_sessao(sessao, interacao_id, mensagem, texto_formatado)
        return texto_formatado

    # ------------------------------------------------------------------
    # Feedback
    # ------------------------------------------------------------------
    def processar_feedback(
        self, usuario_id: str, interacao_id: str, feedback: str
    ) -> None:
        """Registra o feedback do usuário para uma interação específica."""
        LogManager.atualizar_feedback(interacao_id, feedback)
        LogManager.registrar_entrada_log(
            usuario_id=usuario_id,
            tipo_interacao=LogEntry.TipoInteracao.FEEDBACK,
            dados_relevantes=feedback,
            interacao_id=interacao_id,
            feedback_usuario=feedback,
        )

    # ------------------------------------------------------------------
    # Comandos administrativos
    # ------------------------------------------------------------------
    def processar_comando_admin(
        self, comando: str, params: dict[str, Any] | None = None
    ) -> str:
        """Ponto de entrada para comandos administrativos originados do bot/web."""
        LogManager.registrar_entrada_log(
            usuario_id=(params or {}).get("usuario_id", "admin"),
            tipo_interacao=LogEntry.TipoInteracao.ADMIN,
            dados_relevantes=f"comando={comando} params={params}",
            interacao_id=LogManager.gerar_interacao_id(),
        )
        return f"Comando '{comando}' recebido."

    # ------------------------------------------------------------------
    # Helpers privados
    # ------------------------------------------------------------------
    @staticmethod
    def _obter_ou_criar_sessao(usuario_id: str) -> Sessao:
        sessao, _ = Sessao.objects.get_or_create(usuario_id=usuario_id)
        return sessao

    @staticmethod
    def _atualizar_sessao(
        sessao: Sessao,
        interacao_id: str,
        pergunta: str,
        resposta: str,
    ) -> None:
        historico = list(sessao.historico_conversa or [])
        historico.append(
            {
                "interacao_id": interacao_id,
                "pergunta": pergunta,
                "resposta": resposta,
            }
        )
        sessao.historico_conversa = historico[-MAX_HISTORICO:]
        sessao.ultima_interacao_id = interacao_id
        sessao.save()

    @staticmethod
    def _formatar_resposta(resposta: RespostaLLM) -> str:
        if not resposta.ids_documentos_fonte:
            return resposta.texto_resposta

        from core.models import Documento

        nomes = list(
            Documento.objects.filter(id__in=resposta.ids_documentos_fonte)
            .values_list("nome_original", flat=True)
        )
        if not nomes:
            return resposta.texto_resposta

        linhas_fontes = "\n".join(f"- {nome}" for nome in nomes)
        return f"{resposta.texto_resposta}\n\n{CABECALHO_FONTES}\n{linhas_fontes}"
