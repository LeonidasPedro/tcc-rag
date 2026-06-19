"""Tipos do RAG."""
from dataclasses import dataclass, field


@dataclass
class ChunkInfo:
    """Um chunk retornado pela busca."""

    doc_id: str
    chunk_id: str
    similaridade: float
    conteudo: str = ""
    nome_documento: str = ""


@dataclass
class RespostaLLM:
    """Resposta do LLM com fontes."""

    texto_resposta: str
    ids_documentos_fonte: list[str] = field(default_factory=list)
    trechos_relevantes: dict[str, str] = field(default_factory=dict)
