"""Gerador de respostas baseado no LLM da OpenAI."""
from __future__ import annotations

import logging
from typing import Iterable

from django.conf import settings
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI

from .prompt import prompt_template
from .types import ChunkInfo, RespostaLLM

logger = logging.getLogger(__name__)

MODELO_PADRAO = "gpt-4"
TEMPERATURA_PADRAO = 0.0


class GeradorLLM:
    """Gera respostas contextuais a partir de chunks recuperados."""

    def __init__(
        self,
        modelo: str = MODELO_PADRAO,
        temperatura: float = TEMPERATURA_PADRAO,
    ) -> None:
        self._llm = ChatOpenAI(
            model=modelo,
            temperature=temperatura,
            openai_api_key=settings.OPENAI_API_KEY,
        )
        self._chain = prompt_template | self._llm | StrOutputParser()

    def gerar_resposta(
        self, chunks: Iterable[ChunkInfo], pergunta: str
    ) -> RespostaLLM:
        """Gera uma ``RespostaLLM`` usando os chunks fornecidos como contexto."""
        chunks_lista = list(chunks)

        if not chunks_lista:
            from .prompt import MENSAGEM_FORA_DO_CONTEXTO

            return RespostaLLM(texto_resposta=MENSAGEM_FORA_DO_CONTEXTO)

        contexto = self._formatar_contexto(chunks_lista)
        texto = self._chain.invoke({"contexto": contexto, "pergunta": pergunta})

        ids_fontes: list[str] = []
        trechos: dict[str, str] = {}
        for chunk in chunks_lista:
            if chunk.doc_id and chunk.doc_id not in ids_fontes:
                ids_fontes.append(chunk.doc_id)
            if chunk.chunk_id:
                trechos[chunk.chunk_id] = chunk.conteudo

        return RespostaLLM(
            texto_resposta=texto,
            ids_documentos_fonte=ids_fontes,
            trechos_relevantes=trechos,
        )

    @staticmethod
    def _formatar_contexto(chunks: list[ChunkInfo]) -> str:
        partes = []
        for idx, chunk in enumerate(chunks, start=1):
            identificacao = chunk.nome_documento or chunk.doc_id or f"fonte_{idx}"
            partes.append(f"[Fonte {idx} — {identificacao}]\n{chunk.conteudo}")
        return "\n\n".join(partes)
