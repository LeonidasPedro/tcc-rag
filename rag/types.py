"""Estruturas de dados em memória utilizadas pelo pipeline RAG."""
from dataclasses import dataclass, field


@dataclass
class ChunkInfo:
    """Informações de um trecho relevante retornado pela busca vetorial."""

    doc_id: str
    chunk_id: str
    similaridade: float
    conteudo: str = ""
    nome_documento: str = ""


@dataclass
class RespostaLLM:
    """Resposta gerada pelo LLM, incluindo referências às fontes."""

    texto_resposta: str
    ids_documentos_fonte: list[str] = field(default_factory=list)
    trechos_relevantes: dict[str, str] = field(default_factory=dict)
