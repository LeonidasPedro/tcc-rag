"""Camada de serviço (repositório) para ``Documento``.

Não define novos modelos Django — a entidade ``Documento`` vive em
``core.models``. Este módulo orquestra persistência de arquivos e a indexação
no FAISS, mantendo as views finas e livres de regra de negócio.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from django.core.files.base import File
from django.db import transaction
from django.db.models import Q, QuerySet

from core.models import Documento

logger = logging.getLogger(__name__)


class RepositorioDocumentos:
    """Serviço de alto nível para gerenciamento de documentos indexáveis."""

    def __init__(self, vector_store: "Any | None" = None) -> None:
        # Importação tardia para evitar carregar dependências pesadas (LangChain/FAISS)
        # quando o Django apenas inicializa o registro de apps.
        from rag.embeddings import VectorStoreManager

        self._vector_store = vector_store or VectorStoreManager.instancia()

    # ------------------------------------------------------------------
    # Criação
    # ------------------------------------------------------------------
    @transaction.atomic
    def adicionar_documento(
        self,
        *,
        arquivo: File,
        nome_original: str,
        tipo_conteudo: str,
        metadados: dict[str, Any] | None = None,
    ) -> Documento:
        """Persiste o arquivo, cria o registro ``Documento`` e dispara a indexação."""
        documento = Documento.objects.create(
            nome_original=nome_original,
            tipo_conteudo=tipo_conteudo,
            metadados=metadados or {},
            arquivo=arquivo,
        )
        try:
            self._indexar(documento)
        except Exception:
            logger.exception(
                "Falha ao indexar documento %s — revertendo criação.", documento.id
            )
            documento.arquivo.delete(save=False)
            documento.delete()
            raise
        return documento

    def _indexar(self, documento: Documento) -> int:
        """Carrega, divide e indexa o arquivo do documento no FAISS."""
        from rag.loaders import carregar_e_dividir

        caminho = Path(documento.arquivo.path)
        chunks = carregar_e_dividir(caminho)
        for chunk in chunks:
            chunk.metadata = dict(chunk.metadata or {})
            chunk.metadata["source"] = documento.nome_original
        return self._vector_store.indexar_documento(str(documento.id), chunks)

    # ------------------------------------------------------------------
    # Remoção
    # ------------------------------------------------------------------
    @transaction.atomic
    def remover_documento(self, id_doc: str) -> None:
        """Remove o documento do banco, do disco e do índice vetorial."""
        documento = self.obter_documento_por_id(id_doc)
        self._vector_store.remover_index_documento(str(documento.id))
        documento.arquivo.delete(save=False)
        documento.delete()

    # ------------------------------------------------------------------
    # Leitura
    # ------------------------------------------------------------------
    @staticmethod
    def obter_documento_por_id(id_doc: str) -> Documento:
        return Documento.objects.get(pk=id_doc)

    @staticmethod
    def buscar_documento_por_termo(termo: str) -> QuerySet[Documento]:
        """Busca por nome original ou tipo de conteúdo."""
        if not termo:
            return Documento.objects.all()
        return Documento.objects.filter(
            Q(nome_original__icontains=termo) | Q(tipo_conteudo__icontains=termo)
        )

    @staticmethod
    def listar_documentos() -> QuerySet[Documento]:
        return Documento.objects.all()

    # ------------------------------------------------------------------
    # Atualização
    # ------------------------------------------------------------------
    @staticmethod
    def atualizar_documento(documento: Documento, **campos: Any) -> Documento:
        """Atualiza campos de metadados do documento (sem reindexar)."""
        for chave, valor in campos.items():
            setattr(documento, chave, valor)
        documento.save()
        return documento
