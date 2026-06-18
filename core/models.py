"""Modelos de domínio compartilhados pelo sistema RAG."""
import uuid

from django.db import models


class Documento(models.Model):
    """Representa um documento carregado na base de conhecimento."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nome_original = models.CharField(max_length=255)
    tipo_conteudo = models.CharField(max_length=100)
    data_upload = models.DateTimeField(auto_now_add=True)
    metadados = models.JSONField(default=dict, blank=True)
    arquivo = models.FileField(upload_to="uploaded_documents/")

    class Meta:
        verbose_name = "Documento"
        verbose_name_plural = "Documentos"
        ordering = ["-data_upload"]

    def __str__(self) -> str:
        return self.nome_original


class Sessao(models.Model):
    """Sessão de conversação associada a um usuário do Telegram."""

    usuario_id = models.CharField(max_length=64, db_index=True)
    historico_conversa = models.JSONField(default=list, blank=True)
    ultima_interacao_id = models.CharField(max_length=64, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Sessão"
        verbose_name_plural = "Sessões"
        ordering = ["-atualizado_em"]

    def __str__(self) -> str:
        return f"Sessão {self.usuario_id}"


class LogEntry(models.Model):
    """Registro de auditoria de interações e ações administrativas."""

    class TipoInteracao(models.TextChoices):
        CONSULTA = "consulta", "Consulta"
        RESPOSTA = "resposta", "Resposta"
        FEEDBACK = "feedback", "Feedback"
        UPLOAD = "upload", "Upload de documento"
        REMOCAO = "remocao", "Remoção de documento"
        ADMIN = "admin", "Ação administrativa"
        ERRO = "erro", "Erro"

    class FeedbackUsuario(models.TextChoices):
        POSITIVO = "positivo", "Positivo"
        NEGATIVO = "negativo", "Negativo"

    timestamp = models.DateTimeField(auto_now_add=True)
    usuario_id = models.CharField(max_length=64, db_index=True)
    tipo_interacao = models.CharField(max_length=32, choices=TipoInteracao.choices)
    dados_relevantes = models.TextField(blank=True)
    interacao_id = models.CharField(max_length=64, db_index=True)
    feedback_usuario = models.CharField(
        max_length=16, choices=FeedbackUsuario.choices, blank=True
    )

    class Meta:
        verbose_name = "Entrada de log"
        verbose_name_plural = "Entradas de log"
        ordering = ["-timestamp"]

    def __str__(self) -> str:
        return f"{self.timestamp:%Y-%m-%d %H:%M} {self.tipo_interacao} {self.usuario_id}"
