"""Recuperador de documentos."""
from __future__ import annotations

import logging

from core.models import Documento

from .embeddings import TOP_K_PADRAO, VectorStoreManager
from .types import ChunkInfo

logger = logging.getLogger(__name__)


class Recuperador:
    """Busca documentos relevantes no FAISS."""

    def __init__(self, vector_store: VectorStoreManager | None = None) -> None:
        self._vector_store = vector_store or VectorStoreManager.instancia()

    def consultar_documentos(
        self, consulta: str, top_k: int = TOP_K_PADRAO
    ) -> list[Documento]:

        chunks = self._vector_store.buscar_chunks_similares(consulta, top_k=top_k)
        return self._agrupar_por_documento(chunks)

    def consultar_chunks(
        self, consulta: str, top_k: int = TOP_K_PADRAO
    ) -> list[ChunkInfo]:
        """Retorna chunks direto."""
        return self._vector_store.buscar_chunks_similares(consulta, top_k=top_k)

    @staticmethod
    def _agrupar_por_documento(chunks: list[ChunkInfo]) -> list[Documento]:
        ids_ordenados: list[str] = []
        vistos: set[str] = set()
        for chunk in chunks:
            if chunk.doc_id and chunk.doc_id not in vistos:
                ids_ordenados.append(chunk.doc_id)
                vistos.add(chunk.doc_id)

        if not ids_ordenados:
            return []

        documentos_por_id = {
            str(doc.id): doc for doc in Documento.objects.filter(id__in=ids_ordenados)
        }
        return [
            documentos_por_id[doc_id]
            for doc_id in ids_ordenados
            if doc_id in documentos_por_id
        ]
