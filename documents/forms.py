"""Formulários do módulo de documentos."""
from __future__ import annotations

from pathlib import Path

from django import forms

TAMANHO_MAXIMO_BYTES = 5 * 1024 * 1024  # 5MB
EXTENSOES_PERMITIDAS = {".pdf", ".docx", ".txt"}
TIPOS_CONTEUDO_PADRAO = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".txt": "text/plain",
}


class UploadDocumentoForm(forms.Form):
    """Formulário para upload de novos documentos da base de conhecimento."""

    nome_original = forms.CharField(
        label="Nome do documento",
        max_length=255,
        widget=forms.TextInput(attrs={"placeholder": "Ex: Manual de procedimentos"}),
    )
    arquivo = forms.FileField(
        label="Arquivo (PDF, DOCX ou TXT — máximo 5MB)",
    )
    tags = forms.CharField(
        label="Tags",
        required=False,
        help_text="Separe múltiplas tags por vírgula.",
        widget=forms.TextInput(attrs={"placeholder": "rh, manual, processo"}),
    )
    departamento = forms.CharField(
        label="Departamento",
        required=False,
        max_length=100,
    )

    def clean_arquivo(self):
        arquivo = self.cleaned_data["arquivo"]
        sufixo = Path(arquivo.name).suffix.lower()
        if sufixo not in EXTENSOES_PERMITIDAS:
            raise forms.ValidationError(
                "Formato de arquivo não suportado. Use PDF, DOCX ou TXT."
            )
        if arquivo.size > TAMANHO_MAXIMO_BYTES:
            raise forms.ValidationError(
                "O arquivo excede o tamanho máximo permitido de 5MB."
            )
        return arquivo

    def metadados_extraidos(self) -> dict:
        """Devolve um dicionário de metadados a partir dos campos opcionais."""
        tags_raw = self.cleaned_data.get("tags") or ""
        tags = [t.strip() for t in tags_raw.split(",") if t.strip()]
        metadados = {}
        if tags:
            metadados["tags"] = tags
        if self.cleaned_data.get("departamento"):
            metadados["departamento"] = self.cleaned_data["departamento"]
        return metadados

    def tipo_conteudo_inferido(self) -> str:
        sufixo = Path(self.cleaned_data["arquivo"].name).suffix.lower()
        return TIPOS_CONTEUDO_PADRAO.get(sufixo, "application/octet-stream")


class EditarDocumentoForm(forms.Form):
    """Formulário para edição rápida de metadados do documento."""

    nome_original = forms.CharField(label="Nome do documento", max_length=255)
    tags = forms.CharField(label="Tags", required=False)
    departamento = forms.CharField(label="Departamento", required=False, max_length=100)

    def metadados_atualizados(self) -> dict:
        tags_raw = self.cleaned_data.get("tags") or ""
        tags = [t.strip() for t in tags_raw.split(",") if t.strip()]
        metadados = {}
        if tags:
            metadados["tags"] = tags
        if self.cleaned_data.get("departamento"):
            metadados["departamento"] = self.cleaned_data["departamento"]
        return metadados
