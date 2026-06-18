"""Carregadores de documentos e divisão em chunks para o pipeline RAG."""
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
    """Cria o divisor de texto com os parâmetros padrão do projeto."""
    return RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=SEPARADORES,
    )


def _selecionar_loader(caminho: Path):
    """Seleciona o loader apropriado com base na extensão do arquivo."""
    sufixo = caminho.suffix.lower()
    if sufixo == ".pdf":
        return PyPDFLoader(str(caminho))
    if sufixo == ".docx":
        return Docx2txtLoader(str(caminho))
    if sufixo == ".txt":
        return TextLoader(str(caminho), encoding="utf-8")
    raise ValueError(f"Formato de arquivo não suportado: {sufixo}")


def carregar_e_dividir(caminho_arquivo: str | Path) -> list[Document]:
    """Carrega um arquivo e o divide em chunks prontos para indexação."""
    caminho = Path(caminho_arquivo)
    loader = _selecionar_loader(caminho)
    documentos = loader.load()
    splitter = _criar_splitter()
    return splitter.split_documents(documentos)
