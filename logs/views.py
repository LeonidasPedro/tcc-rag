"""Views do painel analítico de logs e feedbacks."""
from __future__ import annotations

import csv
from datetime import datetime, time

from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils.timezone import make_aware

from core.models import LogEntry

from .models import LogManager


def _parse_data(valor: str | None, fim_do_dia: bool = False) -> datetime | None:
    if not valor:
        return None
    try:
        data = datetime.strptime(valor, "%Y-%m-%d")
    except ValueError:
        return None
    if fim_do_dia:
        data = datetime.combine(data.date(), time.max)
    return make_aware(data)


def _coletar_filtros(request: HttpRequest) -> dict:
    return {
        "usuario_id": request.GET.get("usuario_id", "").strip(),
        "tipo_interacao": request.GET.get("tipo_interacao", "").strip(),
        "feedback_usuario": request.GET.get("feedback_usuario", "").strip(),
        "data_inicio": _parse_data(request.GET.get("data_inicio")),
        "data_fim": _parse_data(request.GET.get("data_fim"), fim_do_dia=True),
    }


@login_required
def analytics(request: HttpRequest) -> HttpResponse:
    filtros = _coletar_filtros(request)
    queryset = LogManager.consultar_logs(filtros).order_by("-timestamp")

    total = queryset.count()
    positivos = queryset.filter(
        feedback_usuario=LogEntry.FeedbackUsuario.POSITIVO
    ).count()
    negativos = queryset.filter(
        feedback_usuario=LogEntry.FeedbackUsuario.NEGATIVO
    ).count()
    feedbacks_totais = positivos + negativos
    satisfacao = (
        round((positivos / feedbacks_totais) * 100, 1) if feedbacks_totais else None
    )

    contexto = {
        "filtros": request.GET,
        "tipos": LogEntry.TipoInteracao.choices,
        "feedbacks": LogEntry.FeedbackUsuario.choices,
        "logs": queryset[:500],
        "resumo": {
            "total": total,
            "positivos": positivos,
            "negativos": negativos,
            "satisfacao": satisfacao,
        },
    }
    return render(request, "documents/analytics.html", contexto)


@login_required
def exportar_csv(request: HttpRequest) -> HttpResponse:
    filtros = _coletar_filtros(request)
    queryset = LogManager.consultar_logs(filtros).order_by("-timestamp")

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="logs.csv"'

    writer = csv.writer(response)
    writer.writerow(
        [
            "timestamp",
            "usuario_id",
            "tipo_interacao",
            "interacao_id",
            "feedback_usuario",
            "dados_relevantes",
        ]
    )
    for log in queryset.iterator():
        writer.writerow(
            [
                log.timestamp.isoformat(),
                log.usuario_id,
                log.tipo_interacao,
                log.interacao_id,
                log.feedback_usuario,
                log.dados_relevantes,
            ]
        )
    return response
