"""Carrega e divide documentos em chunks."""
from pathlib import Path

from langchain_community.document_loaders import (
    Docx2txtLoader,
    PyPDFLoader,
    TextLoader,
)
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

CHUNK_SIZE = 512
CHUNK_OVERLAP = 30
SEPARADORES = ["\n\n", "\n", ".", " "]


def _criar_splitter() -> RecursiveCharacterTextSplitter:
    """Cria splitter padrão."""
    return RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=SEPARADORES,
    )


def _selecionar_loader(caminho: Path):
    """Escolhe loader pela extensão."""
    sufixo = caminho.suffix.lower()
    if sufixo == ".pdf":
        return PyPDFLoader(str(caminho))
    if sufixo == ".docx":
        return Docx2txtLoader(str(caminho))
    if sufixo == ".txt":
        return TextLoader(str(caminho), encoding="utf-8")
    raise ValueError(f"Formato de arquivo não suportado: {sufixo}")


def carregar_e_dividir(caminho_arquivo: str | Path) -> list[Document]:
    """Carrega arquivo e retorna lista de chunks."""
    caminho = Path(caminho_arquivo)
    loader = _selecionar_loader(caminho)
    documentos = loader.load()
    splitter = _criar_splitter()
    return splitter.split_documents(documentos)
