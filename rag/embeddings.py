"""Gerenciamento do índice vetorial FAISS utilizado pelo pipeline RAG."""
from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Iterable

from django.conf import settings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings

from .types import ChunkInfo

logger = logging.getLogger(__name__)

NOME_INDICE = "index"
TOP_K_PADRAO = 4


class VectorStoreManager:
    """Encapsula o ciclo de vida do índice FAISS em disco.

    Mantém um único índice compartilhado entre todos os documentos, usando o
    metadado ``doc_id`` para permitir remoção seletiva. O índice é persistido
    em ``settings.FAISS_INDEX_DIR`` e carregado automaticamente na inicialização.
    """

    _lock = threading.Lock()
    _instancia: "VectorStoreManager | None" = None

    def __init__(self, diretorio_indice: Path | None = None) -> None:
        self.diretorio_indice = Path(diretorio_indice or settings.FAISS_INDEX_DIR)
        self.diretorio_indice.mkdir(parents=True, exist_ok=True)
        self._embeddings = OpenAIEmbeddings(openai_api_key=settings.OPENAI_API_KEY)
        self._mtime_carregado: float = 0.0
        self._store: FAISS | None = self._carregar_se_existir()

    # ------------------------------------------------------------------
    # Acesso singleton
    # ------------------------------------------------------------------
    @classmethod
    def instancia(cls) -> "VectorStoreManager":
        """Retorna uma instância única (singleton) do gerenciador."""
        with cls._lock:
            if cls._instancia is None:
                cls._instancia = cls()
            return cls._instancia

    # ------------------------------------------------------------------
    # Persistência
    # ------------------------------------------------------------------
    def _caminho_arquivo_indice(self) -> Path:
        return self.diretorio_indice / f"{NOME_INDICE}.faiss"

    def _carregar_se_existir(self) -> FAISS | None:
        arquivo = self._caminho_arquivo_indice()
        if not arquivo.exists():
            self._mtime_carregado = 0.0
            return None
        try:
            store = FAISS.load_local(
                str(self.diretorio_indice),
                self._embeddings,
                index_name=NOME_INDICE,
                allow_dangerous_deserialization=True,
            )
            self._mtime_carregado = arquivo.stat().st_mtime
            return store
        except Exception:
            logger.exception("Falha ao carregar índice FAISS existente.")
            return None

    def _persistir(self) -> None:
        if self._store is None:
            return
        self._store.save_local(str(self.diretorio_indice), index_name=NOME_INDICE)
        arquivo = self._caminho_arquivo_indice()
        if arquivo.exists():
            self._mtime_carregado = arquivo.stat().st_mtime

    def _recarregar_se_disco_mudou(self) -> None:
        """Recarrega o índice em memória se o arquivo no disco foi atualizado.

        Permite que processos distintos (ex.: bot do Telegram e web admin)
        permaneçam sincronizados sem necessidade de reinicialização manual.
        """
        arquivo = self._caminho_arquivo_indice()
        if not arquivo.exists():
            if self._store is not None:
                with self._lock:
                    self._store = None
                    self._mtime_carregado = 0.0
            return

        mtime_atual = arquivo.stat().st_mtime
        if mtime_atual <= self._mtime_carregado:
            return

        with self._lock:
            mtime_atual = arquivo.stat().st_mtime
            if mtime_atual <= self._mtime_carregado:
                return
            logger.info(
                "Índice FAISS no disco foi atualizado (mtime=%s) — recarregando.",
                mtime_atual,
            )
            try:
                self._store = FAISS.load_local(
                    str(self.diretorio_indice),
                    self._embeddings,
                    index_name=NOME_INDICE,
                    allow_dangerous_deserialization=True,
                )
                self._mtime_carregado = mtime_atual
            except Exception:
                logger.exception("Falha ao recarregar índice FAISS atualizado.")

    # ------------------------------------------------------------------
    # Operações públicas
    # ------------------------------------------------------------------
    def indexar_documento(self, doc_id: str, chunks: Iterable[Document]) -> int:
        """Indexa os chunks de um documento, associando o ``doc_id`` aos metadados.

        Retorna a quantidade de chunks indexados.
        """
        chunks_lista = list(chunks)
        if not chunks_lista:
            return 0

        for idx, chunk in enumerate(chunks_lista):
            chunk.metadata = dict(chunk.metadata or {})
            chunk.metadata["doc_id"] = str(doc_id)
            chunk.metadata.setdefault("chunk_id", f"{doc_id}:{idx}")

        with self._lock:
            if self._store is None:
                self._store = FAISS.from_documents(chunks_lista, self._embeddings)
            else:
                self._store.add_documents(chunks_lista)
            self._persistir()

        logger.info("Indexados %d chunks para o documento %s", len(chunks_lista), doc_id)
        return len(chunks_lista)

    def buscar_chunks_similares(
        self, consulta: str, top_k: int = TOP_K_PADRAO
    ) -> list[ChunkInfo]:
        """Busca os chunks mais similares à consulta textual fornecida."""
        self._recarregar_se_disco_mudou()
        if self._store is None:
            return []

        resultados = self._store.similarity_search_with_score(consulta, k=top_k)
        chunks: list[ChunkInfo] = []
        for documento, score in resultados:
            metadata = documento.metadata or {}
            chunks.append(
                ChunkInfo(
                    doc_id=str(metadata.get("doc_id", "")),
                    chunk_id=str(metadata.get("chunk_id", "")),
                    similaridade=float(score),
                    conteudo=documento.page_content,
                    nome_documento=str(metadata.get("source", "")),
                )
            )
        return chunks

    def remover_index_documento(self, doc_id: str) -> int:
        """Remove todos os chunks associados a um ``doc_id`` do índice."""
        if self._store is None:
            return 0

        doc_id_str = str(doc_id)
        ids_para_remover = [
            identificador
            for identificador, documento in self._store.docstore._dict.items()
            if (documento.metadata or {}).get("doc_id") == doc_id_str
        ]

        if not ids_para_remover:
            return 0

        with self._lock:
            self._store.delete(ids_para_remover)
            self._persistir()

        logger.info(
            "Removidos %d chunks do documento %s do índice.",
            len(ids_para_remover),
            doc_id,
        )
        return len(ids_para_remover)
