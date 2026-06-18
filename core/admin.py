"""Registro dos modelos do núcleo no admin do Django."""
from django.contrib import admin

from .models import Documento, LogEntry, Sessao


@admin.register(Documento)
class DocumentoAdmin(admin.ModelAdmin):
    list_display = ("nome_original", "tipo_conteudo", "data_upload")
    search_fields = ("nome_original", "tipo_conteudo")
    list_filter = ("tipo_conteudo", "data_upload")
    readonly_fields = ("id", "data_upload")


@admin.register(Sessao)
class SessaoAdmin(admin.ModelAdmin):
    list_display = ("usuario_id", "ultima_interacao_id", "atualizado_em")
    search_fields = ("usuario_id", "ultima_interacao_id")
    readonly_fields = ("criado_em", "atualizado_em")


@admin.register(LogEntry)
class LogEntryAdmin(admin.ModelAdmin):
    list_display = (
        "timestamp",
        "usuario_id",
        "tipo_interacao",
        "interacao_id",
        "feedback_usuario",
    )
    list_filter = ("tipo_interacao", "feedback_usuario", "timestamp")
    search_fields = ("usuario_id", "interacao_id", "dados_relevantes")
    readonly_fields = ("timestamp",)
