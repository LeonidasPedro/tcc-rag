"""Repositório de documentos."""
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
    """CRUD de documentos com indexação no FAISS."""

    def __init__(self, vector_store: "Any | None" = None) -> None:
        # import tardio pra não pesar na inicialização do django
        from rag.embeddings import VectorStoreManager

        self._vector_store = vector_store or VectorStoreManager.instancia()

    @transaction.atomic
    def adicionar_documento(
        self,
        *,
        arquivo: File,
        nome_original: str,
        tipo_conteudo: str,
        metadados: dict[str, Any] | None = None,
    ) -> Documento:
        """Salva arquivo e indexa no FAISS."""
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
        from rag.loaders import carregar_e_dividir

        caminho = Path(documento.arquivo.path)
        chunks = carregar_e_dividir(caminho)
        for chunk in chunks:
            chunk.metadata = dict(chunk.metadata or {})
            chunk.metadata["source"] = documento.nome_original
        return self._vector_store.indexar_documento(str(documento.id), chunks)

    @transaction.atomic
    def remover_documento(self, id_doc: str) -> None:
        documento = self.obter_documento_por_id(id_doc)
        self._vector_store.remover_index_documento(str(documento.id))
        documento.arquivo.delete(save=False)
        documento.delete()

    @staticmethod
    def obter_documento_por_id(id_doc: str) -> Documento:
        return Documento.objects.get(pk=id_doc)

    @staticmethod
    def buscar_documento_por_termo(termo: str) -> QuerySet[Documento]:
        if not termo:
            return Documento.objects.all()
        return Documento.objects.filter(
            Q(nome_original__icontains=termo) | Q(tipo_conteudo__icontains=termo)
        )

    @staticmethod
    def listar_documentos() -> QuerySet[Documento]:
        return Documento.objects.all()

    @staticmethod
    def atualizar_documento(documento: Documento, **campos: Any) -> Documento:
        for chave, valor in campos.items():
            setattr(documento, chave, valor)
        documento.save()
        return documento
